"""Password-protected, single-owner cloud demo. No production multi-user claims."""
import hmac
import os
import time
from collections import deque
from pathlib import Path
from threading import Lock
from flask import Response, jsonify, request
from app import create_app
from lite_engine import LiteEngine

ROOT = Path(__file__).resolve().parent

def make_cloud_app(config=None, engine=None, password=None):
    password = os.environ.get("ECOSORT_DEMO_PASSWORD", "") if password is None else password
    if len(password) < 16:
        raise RuntimeError("Set ECOSORT_DEMO_PASSWORD to a unique password of at least 16 characters.")
    settings = {"MODEL_DIR": ROOT / "models", "DATABASE": Path(os.environ.get("ECOSORT_DATABASE", "/tmp/ecosort/history.sqlite3"))}
    if config:
        settings.update(config)
    engine = engine if engine is not None else LiteEngine(settings["MODEL_DIR"])
    app = create_app(settings, classifier=engine)
    recent = deque()
    lock = Lock()

    @app.get("/healthz")
    def health():
        ready = bool(engine.status().get("ready"))
        return jsonify(ready=ready), 200 if ready else 503

    @app.before_request
    def guard():
        if request.endpoint == "health":
            return None
        auth = request.authorization
        if not auth or auth.type != "basic" or not hmac.compare_digest((auth.username or "").encode(), b"ecosort") or not hmac.compare_digest((auth.password or "").encode(), password.encode()):
            return Response("EcoSort demo sign-in required.", 401, {"WWW-Authenticate": 'Basic realm="EcoSort Demo", charset="UTF-8"', "Cache-Control": "no-store"})
        if request.method not in {"GET", "HEAD", "OPTIONS"}:
            if request.headers.get("Sec-Fetch-Site") == "cross-site":
                return jsonify(error="Cross-site request rejected."), 403
            origin = request.headers.get("Origin")
            if origin and origin not in {"https://" + request.host, request.host_url.rstrip("/")}:
                return jsonify(error="Cross-origin request rejected."), 403
        if request.endpoint == "classify":
            with lock:
                now = time.monotonic()
                while recent and recent[0] <= now - 60:
                    recent.popleft()
                if len(recent) >= 12:
                    return jsonify(error="Demo limit reached. Please wait one minute."), 429
                recent.append(now)

    @app.after_request
    def private_cache(response):
        response.headers["Cache-Control"] = "no-store"
        return response

    return app
