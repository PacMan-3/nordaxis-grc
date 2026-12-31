"""HTTP adapter. Demo sessions are process-local and mutations require a same-origin custom header."""

import os
import secrets
import time
from datetime import date
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Query, Request, Response
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .cloud import oscal
from .quant import simulate
from .recovery import tabletop
from .reports import brief, workbook
from .scenario import archive, baseline, state
from .store import Conflict, Denied, Store

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "web" / "public"


class Login(BaseModel):
    role: Literal["analyst", "reviewer"]
    code: str = Field(max_length=128)


class Decision(BaseModel):
    model_config = ConfigDict(extra="forbid")
    operation: str
    version: int = 0
    note: str = Field(min_length=5, max_length=480)
    due: date | None = None
    revised: int | None = Field(default=None, ge=1, le=5)
    name: str = Field(default="", max_length=48)
    service: str = Field(default="", max_length=64)
    sensitivity: int = Field(default=3, ge=1, le=5)
    criticality: int = Field(default=3, ge=1, le=5)
    answers: list[str] = Field(default_factory=list, max_length=6)


def create_app(path=None, codes=None):
    app = FastAPI(title="NordAxis Financial", version="1.0")
    app.add_middleware(
        TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "testserver"]
    )
    db = Store(path or os.environ.get("DATABASE_URL") or ROOT / "state" / "cases.db")
    db.seed(baseline()[3])
    sessions = {}
    if codes is None:
        codes = {
            r: os.getenv("NORDAXIS_" + r.upper()) or secrets.token_urlsafe(9)
            for r in ("analyst", "reviewer")
        }
        print("NordAxis | Local exercise login codes for this process", flush=True)
        for r, v in codes.items():
            if not os.getenv("NORDAXIS_" + r.upper()):
                print(r, v, flush=True)
    if len(set(codes.values())) != 2:
        raise ValueError("Keep the two role codes distinct.")

    def role(req):
        user, expiry = sessions.get(req.cookies.get("nx"), ("viewer", 0))
        return user if time.monotonic() < expiry else "viewer"

    @app.middleware("http")
    async def headers(req, call_next):
        if req.method not in ("GET", "HEAD") and (
            req.headers.get("x-nordaxis") != "case"
            or req.headers.get("sec-fetch-site") == "cross-site"
        ):
            return Response(status_code=403)
        res = await call_next(req)
        res.headers["X-Content-Type-Options"] = "nosniff"
        res.headers["Cache-Control"] = "no-store"
        res.headers["X-Frame-Options"] = "DENY"
        if req.url.path != "/docs":
            res.headers["Content-Security-Policy"] = (
                "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'none'; object-src 'none'"
            )
        return res

    @app.post("/api/login")
    def login(data: Login, response: Response, request: Request):
        if not secrets.compare_digest(data.code.encode(), codes[data.role].encode()):
            raise HTTPException(401, "Incorrect session code.")
        token = secrets.token_urlsafe(32)
        sessions.pop(request.cookies.get("nx"), None)
        sessions[token] = (data.role, time.monotonic() + 14400)
        response.set_cookie(
            "nx", token, httponly=True, samesite="strict", max_age=14400
        )
        return {"role": data.role}

    @app.post("/api/logout")
    def logout(request: Request, response: Response):
        sessions.pop(request.cookies.get("nx"), None)
        response.delete_cookie("nx")
        return {"role": "viewer"}

    @app.get("/api/case")
    def read(request: Request):
        return {**state(db), "role": role(request)}

    @app.post("/api/record/{kind}/{key}")
    def record(kind: str, key: str, cmd: Decision, request: Request):
        try:
            return db.change(role(request), kind, key, cmd)
        except Conflict as e:
            raise HTTPException(409, str(e)) from e
        except Denied as e:
            raise HTTPException(403, str(e)) from e
        except ValueError as e:
            raise HTTPException(422, str(e)) from e

    @app.get("/api/exceptions/{key}")
    def exceptions(key: str, retest: bool = False):
        for t in baseline()[1]:
            if t["id"] == key:
                return t["retest_exceptions" if retest else "exceptions"]
        raise HTTPException(404)

    @app.get("/api/quant")
    def model(
        budget: int = Query(350000, ge=0, le=2000000),
        frequency: float = Query(1, ge=0.25, le=2),
        severity: float = Query(1, ge=0.25, le=2),
        effect: float = Query(1, ge=0, le=1.4),
    ):
        return simulate(
            frequency=frequency, severity=severity, effect=effect, budget=budget
        )

    @app.get("/api/continuity")
    def continuity(delay: int = Query(0, ge=0, le=240), accelerated: bool = False):
        return tabletop(delay, accelerated)

    @app.get("/api/oscal")
    def results():
        return oscal()

    @app.get("/api/export/{ext}")
    def export(ext: Literal["xlsx", "pdf", "zip"]):
        exporter, mime = {
            "xlsx": (
                workbook,
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            ),
            "pdf": (brief, "application/pdf"),
            "zip": (archive, "application/zip"),
        }[ext]
        return Response(
            exporter(state(db)),
            media_type=mime,
            headers={
                "Content-Disposition": f'attachment; filename="NordAxis-Q3.{ext}"'
            },
        )

    @app.get("/")
    def index():
        return FileResponse(PUBLIC / "index.html")

    app.mount("/static", StaticFiles(directory=PUBLIC), name="web")
    return app
