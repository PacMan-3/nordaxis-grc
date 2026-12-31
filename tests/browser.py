"""Run with python -m tests.browser. Test data and ephemeral codes never touch the live workspace."""

import os
import secrets
import subprocess
import tempfile
import threading
import time
from pathlib import Path

import uvicorn

from nordaxis.api import create_app


def check():
    with tempfile.TemporaryDirectory() as temp:
        codes = {r: secrets.token_urlsafe(18) for r in ("analyst", "reviewer")}
        app = create_app(Path(temp) / "test.db", codes)
        server = uvicorn.Server(
            uvicorn.Config(app, host="127.0.0.1", port=8766, log_level="warning")
        )
        t = threading.Thread(target=server.run, daemon=True)
        t.start()
        for _ in range(150):
            if server.started:
                break
            time.sleep(0.05)
        if not server.started:
            raise RuntimeError("Test port unavailable")
        try:
            subprocess.run(
                ["node", "tests/smoke.cjs"],
                env={
                    **os.environ,
                    **{"NX_TEST_" + k.upper(): v for k, v in codes.items()},
                },
                check=True,
                timeout=130,
            )
        finally:
            server.should_exit = True
            t.join(8)


if __name__ == "__main__":
    check()
