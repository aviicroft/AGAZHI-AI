"""Local test environment with persistent SQLite and built React assets."""

import os, sys, getpass, threading
from pathlib import Path

root = Path(__file__).resolve().parent
os.chdir(root / "backend")
sys.path.insert(0, str(root / "backend"))
from alembic import command
from alembic.config import Config
from fastapi.staticfiles import StaticFiles
import uvicorn
from main import db, app, bootstrap, users, rows

if not (root / "frontend/dist/index.html").exists():
    raise SystemExit("Build frontend first with npm run build --prefix frontend")
command.upgrade(Config("alembic.ini"), "head")
with db.begin() as conn:
    empty = not rows(conn, users)
if empty:
    password = os.getenv("ADMIN_PASSWORD") or getpass.getpass(
        "Create password for admin (12 to 128 characters): "
    )
    if not 12 <= len(password) <= 128:
        raise SystemExit("Invalid password length")
    bootstrap(password)
sys.path.insert(0, str(root / "test-sites"))
from shop import serve

for site, port in [("A", 8101), ("B", 8102)]:
    server = serve(site, port)
    threading.Thread(target=server.serve_forever, daemon=True).start()
app.mount("/", StaticFiles(directory=root / "frontend/dist", html=True))
uvicorn.run(app, host="127.0.0.1", port=8080, access_log=False)
