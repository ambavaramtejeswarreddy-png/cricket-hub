import os
class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "change-this-development-secret")
    DATABASE = os.path.join(os.path.dirname(__file__), "instance", "cricket_hub.db")
