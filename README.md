# JWKS Server 

## Tech & Versions
- **Language:** Python 3.11+
- **OS tested:** macOS (Apple Silicon)
- **Framework / Server:** Python standard library `http.server`
- **Database:** SQLite (via Python stdlib `sqlite3`)
- **Crypto:** `cryptography` (RSA keygen, PEM), `PyJWT` (RS256 signing)
- **Testing:** `pytest`, `coverage`

---

## Setup

### 🧪 How to run 

> Replace the two paths below with your own before running.

```bash
# --- Set your paths (edit these two lines) ---
REPO_DIR="/absolute/path/to/your/project_2"
GRADEBOT_BIN="/absolute/path/to/CSCE3550_Darwin_arm64/gradebot"
```

#### 0) Make sure you’re at the repo root
```bash
# go to the repo folder
cd "$REPO_DIR"

# should print the same path as REPO_DIR
pwd
```

#### 1) Activate venv & install deps (first time)
```bash
# create & activate venv
python3 -m venv .venv
source .venv/bin/activate

# install requirements
python -m pip install --upgrade pip
pip install -r requirements.txt
```

#### 2) Free port 8080 (optional but handy)
```bash
# kill anything already listening on 8080 (safe to run even if nothing is there)
lsof -i :8080 | awk 'NR>1 {print $2}' | xargs -r kill -9
```

#### 3) Start the server (creates the DB & seeds keys)
```bash
# ensure DB goes to the current folder (the repo root)
unset JWKS_DB_PATH

# start clean (optional)
rm -f totally_not_my_privateKeys.db

# launch the server (leave this terminal running)
python -m app.main
```
```
# Expected output:
# Server running on http://localhost:8080
# (First run creates totally_not_my_privateKeys.db with table "keys"
#  and seeds one expired + one valid key.)
```

#### (Optional) Quick DB sanity check — open a new terminal tab/window
```bash
# open a NEW terminal and run:
cd "$REPO_DIR"

# should list: keys
sqlite3 totally_not_my_privateKeys.db ".tables"

# should print at least two rows (one expired, one valid)
sqlite3 totally_not_my_privateKeys.db "SELECT kid,exp FROM keys;"
```

#### 4) Try the endpoints (same new terminal)
```bash
cd "$REPO_DIR"

# valid token (uses a non-expired key)
curl -s -X POST http://localhost:8080/auth

# expired-key token (its kid will NOT appear in JWKS)
curl -s -X POST "http://localhost:8080/auth?expired=1"

# JWKS — only non-expired keys published
curl -s http://localhost:8080/.well-known/jwks.json
```
```
# Expected:
# /auth           -> JSON object with "token"
# /auth?expired=1 -> token too, but its "kid" won't be in JWKS
# /.well-known/jwks.json -> { "keys": [ {kty,use,alg,kid,n,e}, ... ] }
```

#### 5) Run tests & coverage
```bash
cd "$REPO_DIR"
source .venv/bin/activate

# run tests
python -m pytest -q

# coverage
python -m coverage run -m pytest
python -m coverage report -m
```

#### 6) Run Gradebot (from the repo root)
```bash
cd "$REPO_DIR"

# run the checker with explicit flags
"$GRADEBOT_BIN"   project2   --port=8080   --database-file="totally_not_my_privateKeys.db"   --code-dir="."
```
```bash
# If macOS blocks the binary on first run:
xattr -d com.apple.quarantine "$GRADEBOT_BIN" || true
chmod +x "$GRADEBOT_BIN" || true
```
---

## Troubleshooting
- **“SQL logic error: no such table: keys”**  
  The checker is looking at a DB in a different folder. Start both server and gradebot from the **same directory**, or set `JWKS_DB_PATH` to point into the checker’s folder.

- **“No source files found with SQL insertion parameters”**  
  Run gradebot from the **repo root** (or pass `--code-dir="."`) so it can scan `app/*.py`.

- **`file is not a database`**  
  You accidentally created a text file with a `.db` extension. Delete it and restart:
  ```bash
  rm totally_not_my_privateKeys.db
  python -m app.main
  ```

- **Port already in use**  
  Edit `PORT` in `app/main.py` (e.g., 8081) and pass `--port=8081` to gradebot.

---


