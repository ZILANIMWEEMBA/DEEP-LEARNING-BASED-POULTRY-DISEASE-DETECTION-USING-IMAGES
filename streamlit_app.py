cat > streamlit_app.py << 'EOF'
"""Streamlit Community Cloud entry point.

Starts the FastAPI backend in a background thread inside this same process
(only once per server), waits until it is healthy, then runs the normal
Streamlit frontend. Locally you can still run backend and frontend separately.
"""
import os
import runpy
import sys
import threading
import time
import urllib.request
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)
os.environ.setdefault("API_BASE_URL", "http://127.0.0.1:8000")

# Streamlit Cloud "Secrets" are exposed as environment variables; make sure the
# three we need are set before the backend reads its settings.
for key in ("SECRET_KEY", "ADMIN_EMAIL", "ADMIN_PASSWORD"):
    if key not in os.environ and key in st.secrets:
        os.environ[key] = str(st.secrets[key])


@st.cache_resource(show_spinner="Starting the AI backend (first start takes about a minute)...")
def start_backend() -> bool:
    import uvicorn

    from backend.main import app

    config = uvicorn.Config(app, host="127.0.0.1", port=8000, log_level="warning")
    server = uvicorn.Server(config)
    server.install_signal_handlers = lambda: None  # not allowed outside the main thread
    threading.Thread(target=server.run, daemon=True).start()
    for _ in range(120):
        try:
            urllib.request.urlopen("http://127.0.0.1:8000/health", timeout=2)
            return True
        except Exception:
            time.sleep(1)
    return False


if not start_backend():
    st.error("The backend did not start. Open Manage app, then Logs, to see why.")
    st.stop()

runpy.run_path(str(ROOT / "frontend" / "app.py"), run_name="__main__")
EOF