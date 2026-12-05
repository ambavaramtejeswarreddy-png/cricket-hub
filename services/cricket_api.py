import os
import time
import threading
import requests

class CricketAPI:
    """CricAPI adapter with conservative caching; never fabricates match scores."""
    BASE_URL = "https://api.cricapi.com/v1"
    CACHE_SECONDS = int(os.getenv("CRICKET_CACHE_SECONDS", "900"))  # 15 minutes by default

    def __init__(self):
        self.key = os.getenv("CRICKET_API_KEY", "").strip()
        self._cache = {}
        self._lock = threading.Lock()

    def _get(self, endpoint, params=None):
        if not self.key:
            return None, "Cricket API key not configured. Add CRICKET_API_KEY to your .env file."
        cache_key = (endpoint, tuple(sorted((params or {}).items())))
        now = time.time()
        with self._lock:
            cached = self._cache.get(cache_key)
            if cached and now - cached[0] < self.CACHE_SECONDS:
                return cached[1], cached[2]
        query = {"apikey": self.key, "offset": 0}
        if params:
            query.update(params)
        try:
            response = requests.get(f"{self.BASE_URL}/{endpoint}", params=query, timeout=15)
            response.raise_for_status()
            payload = response.json()
            if payload.get("status") != "success":
                return None, payload.get("reason", "The cricket data provider returned an error.")
            data, error = payload.get("data", []), None
            with self._lock:
                self._cache[cache_key] = (now, data, error)
            return data, error
        except requests.RequestException as exc:
            return None, f"Could not reach the cricket data provider: {exc}"

    def current_matches(self):
        data, error = self._get("currentMatches")
        if error:
            return [], error
        return data if isinstance(data, list) else [], None

    def match_info(self, match_id):
        data, error = self._get("match_info", {"id": match_id})
        if error:
            return None, error
        if isinstance(data, list):
            return (data[0] if data else None), None
        return data, None
