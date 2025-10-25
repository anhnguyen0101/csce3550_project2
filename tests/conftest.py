# tests/conftest.py
import os
import sys
import sqlite3
import threading
import time
from http.server import HTTPServer
from pathlib import Path
import urllib.request
import urllib.error
import json
import pytest

# ---------- HTTP helpers (stdlib only) ----------
def http_get_json(url, timeout=2.0):
    req = urllib.request.Request(url, method="GET")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = resp.read()
        ctype = resp.headers.get("Content-Type", "")
        assert "application/json" in ctype or ctype == ""  # jwks has JSON; / may be JSON too
        return json.loads(data.decode("utf-8")) if data else {}

def http_post_json(url, payload=None, headers=None, timeout=2.0):
    if payload is None:
        payload = {}
    body = json.dumps(payload).encode("utf-8")
    hdrs = {"Content-Type": "application/json"}
    if headers:
        hdrs.update(headers)
    req = urllib.request.Request(url, data=body, headers=hdrs, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = resp.read()
        ctype = resp.headers.get("Content-Type", "")
        if "application/json" in ctype:
            return json.loads(data.decode("utf-8"))
        # Fallback: raw token string
        return data.decode("utf-8")

@pytest.fixture(scope="session")
def server_env(tmp_path_factory):
    """
    Session-scoped fixture:
      - chdir to a temp dir (so DB gets created here)
      - import app.* AFTER chdir (DB_PATH = os.getcwd())
      - start HTTP server in background thread
      - yield base_url and modules
    """
    tmpdir = tmp_path_factory.mktemp("jwks_run")
    os.chdir(tmpdir)  # very important: DB_PATH is computed at import time

    # Ensure the project root (parent of 'app') is on sys.path
    repo_root = Path(__file__).resolve().parents[1]
    if str(repo_root) not in sys.path:
        sys.path.insert(0, str(repo_root))

    # Import after chdir so DB_PATH points to this temp dir
    from app import db as app_db
    from app import main as app_main

    # Init + seed required keys
    app_db.init_db()
    app_db.ensure_seed_keys()

    # Start server on ephemeral port
    server = HTTPServer(("127.0.0.1", 0), app_main.MyServer)
    host, port = server.server_address
    base_url = f"http://{host}:{port}"

    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()

    # Wait briefly until the server responds
    deadline = time.time() + 2.0
    while time.time() < deadline:
        try:
            http_get_json(base_url + "/")
            break
        except Exception:
            time.sleep(0.05)

    yield {
        "base_url": base_url,
        "db": app_db,
        "server": server,
        "tmpdir": tmpdir,
        "http_get_json": http_get_json,
        "http_post_json": http_post_json,
    }

    server.shutdown()
    server.server_close()
