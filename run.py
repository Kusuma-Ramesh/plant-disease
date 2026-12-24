"""Start the LeafScan web app on http://localhost:8000 and open it in the browser."""
import threading, webbrowser
import uvicorn
from backend.main import app

if __name__ == "__main__":
    threading.Timer(1.5, webbrowser.open, ["http://localhost:8000"]).start()
    uvicorn.run(app, host="127.0.0.1", port=8000)