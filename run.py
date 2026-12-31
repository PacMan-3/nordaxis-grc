import sys
import threading
import time
import webbrowser
from pathlib import Path

import uvicorn

if __name__ == "__main__":
    if not (Path(__file__).parent / "web/public/build.js").exists():
        sys.exit("Build the web client first. See README.md.")
    config = uvicorn.Config(
        "nordaxis.api:create_app",
        factory=True,
        host="127.0.0.1",
        port=8765,
        access_log=False,
    )
    server = uvicorn.Server(config)

    def open_workbench():
        while not server.started:
            time.sleep(0.1)
        webbrowser.open("http://127.0.0.1:8765/")

    if "--open" in sys.argv:
        threading.Thread(target=open_workbench, daemon=True).start()
    server.run()
