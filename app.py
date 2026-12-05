import os
from datetime import datetime
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv
from config import Config
from services.cricket_api import CricketAPI

load_dotenv()
app = Flask(__name__, instance_relative_config=True)
app.config.from_object(Config)
os.makedirs(app.instance_path, exist_ok=True)

def db():
    import sqlite3
    conn = sqlite3.connect(app.config["DATABASE"])
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with db() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL, email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL, role TEXT NOT NULL DEFAULT 'user',
            favorite_team TEXT, created_at TEXT NOT NULL)""")
        con.execute("""CREATE TABLE IF NOT EXISTS favorites (
            id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL,
            team TEXT NOT NULL, UNIQUE(user_id, team),
            FOREIGN KEY(user_id) REFERENCES users(id))""")
        admin_email = os.getenv("ADMIN_EMAIL", "").strip().lower()
        admin_password = os.getenv("ADMIN_PASSWORD", "")
        if admin_email and admin_password:
            exists = con.execute("SELECT id FROM users WHERE email=?", (admin_email,)).fetchone()
            if not exists:
                con.execute("INSERT INTO users(name,email,password_hash,role,created_at) VALUES(?,?,?,?,?)",
                    ("Administrator", admin_email, generate_password_hash(admin_password), "admin", datetime.utcnow().isoformat()))

init_db()
cricket = CricketAPI()

def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("user_id"):
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper

def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if session.get("role") != "admin":
            flash("Administrator access required.", "warning")
            return redirect(url_for("index"))
        return fn(*args, **kwargs)
    return wrapper

@app.context_processor
def inject_globals():
    return {"current_user": session.get("name"), "current_role": session.get("role")}

@app.route("/")
def index():
    matches, error = cricket.current_matches()
    return render_template("index.html", matches=matches[:6], api_error=error)

@app.route("/live")
def live():
    matches, error = cricket.current_matches()

    # Show only matches that have started and have not ended.
    live_matches = [
        match for match in matches
        if match.get("matchStarted") is True
        and match.get("matchEnded") is False
    ]

    return render_template(
        "live.html",
        matches=live_matches,
        api_error=error
    )
@app.route("/matches")
def matches():
    category = request.args.get("category", "all")
    data, error = cricket.current_matches()
    # Provider response may include mixed formats; category filtering is applied when format metadata exists.
    if category != "all":
        data = [m for m in data if category.lower() in str(m.get("matchType", "")).lower()]
    return render_template("matches.html", matches=data, category=category, api_error=error)

@app.route("/leagues")
def leagues():
    return render_template("leagues.html")

@app.route("/scorecard/<match_id>")
def scorecard(match_id):
    match, error = cricket.match_info(match_id)
    return render_template("scorecard.html", match=match, api_error=error, match_id=match_id)

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if not name or not email or len(password) < 8:
            flash("Enter your name, a valid email and a password of at least 8 characters.", "danger")
            return render_template("register.html")
        try:
            with db() as con:
                con.execute("INSERT INTO users(name,email,password_hash,created_at) VALUES(?,?,?,?)",
                    (name, email, generate_password_hash(password), datetime.utcnow().isoformat()))
            flash("Account created. You can now log in.", "success")
            return redirect(url_for("login"))
        except Exception:
            flash("That email may already be registered.", "danger")
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        with db() as con:
            user = con.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
        if user and check_password_hash(user["password_hash"], password):
            session.clear()
            session.update(user_id=user["id"], name=user["name"], role=user["role"])
            return redirect(url_for("admin") if user["role"] == "admin" else url_for("profile"))
        flash("Email or password is incorrect.", "danger")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("index"))

@app.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    if request.method == "POST":
        team = request.form.get("favorite_team", "").strip()
        with db() as con:
            con.execute("UPDATE users SET favorite_team=? WHERE id=?", (team, session["user_id"]))
        flash("Your preferences have been saved.", "success")
    with db() as con:
        user = con.execute("SELECT name,email,role,favorite_team,created_at FROM users WHERE id=?", (session["user_id"],)).fetchone()
    return render_template("profile.html", user=user)

@app.route("/admin")
@login_required
@admin_required
def admin():
    with db() as con:
        users = con.execute("SELECT id,name,email,role,created_at FROM users ORDER BY id DESC").fetchall()
    return render_template("admin.html", users=users)

@app.route("/api/matches")
def api_matches():
    matches, error = cricket.current_matches()
    response = jsonify({"matches": matches, "error": error, "updated_at": datetime.utcnow().isoformat() + "Z"})
    response.headers["Cache-Control"] = "no-store"
    return response

@app.route("/health")
def health():
    return jsonify(status="ok")

if __name__ == "__main__":
    app.run(debug=os.getenv("FLASK_DEBUG", "true").lower() == "true")
