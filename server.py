import hashlib
import json
import os
import re
import secrets
import sqlite3
import subprocess
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from fastapi import Depends, FastAPI, Form, HTTPException, Request, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.routing import APIRoute
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

from payroll import ROOT, check, sample

HOME = Path(os.getenv("PM_HOME", Path.home() / ".payrunmirror"))
app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(
    TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "testserver"]
)


@app.middleware("http")
async def headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.update(
        {
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": "default-src 'self'; frame-ancestors 'none'; object-src 'none'; base-uri 'none'",
            "Referrer-Policy": "no-referrer",
        }
    )
    return response


def init():
    HOME.mkdir(mode=0o700, parents=True, exist_ok=True)
    path = HOME / "accounts.json"
    if not path.exists():
        with os.fdopen(
            os.open(path, os.O_CREAT | os.O_WRONLY | os.O_EXCL, 0o600), "w"
        ) as f:
            json.dump(
                {
                    name: secrets.token_urlsafe(32)
                    for name in ["reviewer:analyst", "manager:lead", "employee:E00001"]
                },
                f,
                indent=2,
            )
    with database() as q:
        q(
            "CREATE TABLE IF NOT EXISTS runs(id TEXT PRIMARY KEY,version INTEGER,created TEXT,body TEXT)"
        )


@contextmanager
def database():
    url = os.getenv("PM_POSTGRES")
    if url:
        import psycopg

        db = psycopg.connect(url)
    else:
        db = sqlite3.connect(HOME / "runs.db", timeout=10)
    try:
        with db:
            yield lambda sql, args=(): db.execute(
                sql.replace("?", "%s") if url else sql, args
            )
    finally:
        db.close()


def unique_accounts(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("Repeated account name")
    return obj


def invalid_key():
    return HTTPException(401, "Invalid access key", headers={"WWW-Authenticate": "Bearer"})


def auth(authorization: str):
    scheme, _, credential = authorization.partition(" ")
    if scheme.lower() != "bearer" or not credential or not credential.isascii():
        raise invalid_key()

    try:
        accounts = json.loads(
            (HOME / "accounts.json").read_text(encoding="utf-8-sig"),
            object_pairs_hook=unique_accounts,
        )
        if (
            not isinstance(accounts, dict)
            or not accounts
            or not all(
                re.fullmatch(r"(reviewer|manager|employee):[A-Za-z0-9][A-Za-z0-9_.-]{0,47}", name)
                and isinstance(key, str)
                and len(key) >= 32
                and key.isascii()
                and key.isprintable()
                and key == key.strip()
                for name, key in accounts.items()
            )
            or len(set(accounts.values())) != len(accounts)
        ):
            raise ValueError("Invalid account configuration")
    except (OSError, ValueError, RecursionError):
        raise HTTPException(
            503,
            "Check accounts.json for readable, unique account IDs and valid keys.",
            headers={"X-PayRunMirror-Auth": "unavailable"},
        ) from None
    for name, key in accounts.items():
        if secrets.compare_digest(credential, key):
            return name
    raise invalid_key()


def role(user, *roles):
    if user.split(":")[0] not in roles:
        raise HTTPException(403, "Access denied")


class PayrollRoute(APIRoute):
    """Check the caller before FastAPI consumes JSON or spools file uploads."""

    def get_route_handler(self):
        handle = super().get_route_handler()

        async def authorized(request: Request):
            origins = request.headers.getlist("origin")
            if origins and origins != [f"http://{request.headers.get('host')}"]:
                raise HTTPException(403, "Local requests only.")
            values = request.headers.getlist("authorization")
            if len(values) != 1:
                raise invalid_key()
            user = await run_in_threadpool(auth, values[0])
            if self.path == "/api/import":
                role(user, "reviewer")
            request.state.account = user
            return await handle(request)

        return authorized


# StaticFiles serves only the public dashboard. All API routes below use this gate.
app.router.route_class = PayrollRoute


def current_account(request: Request):
    return request.state.account


def now():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def event(run, user, what, note=""):
    run["history"].append(dict(at=now(), actor=user, action=what, note=note))


def load(q, id):
    row = q("SELECT body FROM runs WHERE id=?", (id,)).fetchone()
    if not row:
        raise HTTPException(404, "Run not found")
    return json.loads(row[0])


def save(q, r):
    old = r["version"]
    r["version"] += 1
    if (
        q(
            "UPDATE runs SET body=?,version=? WHERE id=? AND version=?",
            (json.dumps(r), old + 1, r["id"], old),
        ).rowcount
        != 1
    ):
        raise HTTPException(409, "Run changed. Refresh first.")


def summary(r):
    return {
        k: r[k] for k in ["id", "period", "created", "employees", "approved", "demo"]
    } | {
        "count": len(r["items"]),
        "pending": sum(x.get("status") != "Accepted" for x in r["items"]),
    }


@app.get("/api")
def index(user=Depends(current_account)):
    role(user, "reviewer", "manager", "employee")
    with database() as q:
        rows = [
            summary(json.loads(row[0]))
            for row in q("SELECT body FROM runs ORDER BY created DESC,id")
        ]
    if user.startswith("employee:"):
        rows = [
            {k: r[k] for k in ["period", "id", "approved", "demo"]}
            for r in rows
            if not r["approved"]
        ]
    return dict(user=user, runs=rows)


@app.get("/api/{id}")
def detail(id: str, user=Depends(current_account)):
    role(user, "reviewer", "manager")
    with database() as q:
        return load(q, id)


def make(user, period, files, policy, demo=False):
    try:
        r = check(period, files, *policy)
    except ValueError as e:
        raise HTTPException(422, str(e))
    except (OSError, subprocess.SubprocessError):
        raise HTTPException(503, "Verification unavailable. Check the Rust build.")
    r.update(
        id=uuid.uuid4().hex,
        created=now(),
        version=1,
        approved=False,
        demo=demo,
        history=[],
        hashes={k: hashlib.sha256(v).hexdigest() for k, v in files.items()},
    )
    event(r, user, "Verified inputs")
    with database() as q:
        q("INSERT INTO runs VALUES(?,?,?,?)", (r["id"], 1, r["created"], json.dumps(r)))
    return r


@app.post("/api/demo")
def demo(user=Depends(current_account)):
    role(user, "reviewer")
    return make(user, "2026-03", sample()[0], [], True)


@app.post("/api/import")
async def ingest(
    request: Request,
    approved: UploadFile,
    proposed: UploadFile,
    previous: UploadFile | None = None,
    parallel: UploadFile | None = None,
    period: str = Form(),
    multiplier: int = Form(150),
    variation: int = Form(10),
    tolerance: int = Form(0),
    user=Depends(current_account),
):
    role(user, "reviewer")
    # FastAPI binds a scalar parameter to only one of any repeated parts.
    form = await request.form()
    allowed = {"approved", "proposed", "previous", "parallel",
               "period", "multiplier", "variation", "tolerance"}
    if set(form) - allowed or len(form.multi_items()) != len(form):
        raise HTTPException(422, "Unknown or repeated import field")
    files = {}
    for name, file in dict(
        approved=approved, proposed=proposed, previous=previous, parallel=parallel
    ).items():
        if file:
            files[name] = await file.read(12000001)
            if len(files[name]) > 12000000:
                raise HTTPException(413, "File exceeds 12 MB")
    return await run_in_threadpool(
        make, user, period, files, [multiplier, variation, tolerance]
    )


class Action(BaseModel):
    action: str
    note: str = Field(min_length=3, max_length=500)
    index: int = Field(default=-1, strict=True)
    version: int = Field(default=0, strict=True)


@app.post("/api/{id}")
def update(id: str, a: Action, user=Depends(current_account)):
    # Deny unauthorized actions before looking up the run or its revision.
    if a.action == "Request":
        role(user, "employee")
    elif a.action == "Approve":
        role(user, "manager")
    else:
        role(user, "reviewer")
    note = a.note.strip()
    if len(note) < 3:
        raise HTTPException(422, "Provide a review note")
    with database() as q:
        r = load(q, id)
        if r["approved"]:
            raise HTTPException(409, "Approved run is locked")
        if a.action == "Request":
            employee = user.split(":", 1)[1]
            r["items"].append(
                dict(
                    employee=employee,
                    rule="Employee request",
                    currency="",
                    expected="",
                    actual="",
                    difference="",
                    unit="note",
                    request=note,
                )
            )
            event(r, user, "Correction requested", note)
            save(q, r)
            return {"received": True}
        if a.version != r["version"]:
            raise HTTPException(409, "Run changed. Refresh first.")
        if a.action == "Approve":
            if any(x.get("status") != "Accepted" for x in r["items"]):
                raise HTTPException(409, "Resolve every finding before approval")
            r["approved"] = True
            event(r, user, "Approved verification", note)
        else:
            if a.action not in (
                "Accepted",
                "Correction needed",
                "Open",
            ) or not 0 <= a.index < len(r["items"]):
                raise HTTPException(422, "Invalid review")
            x = r["items"][a.index]
            x.update(status=a.action, reviewer=user, note=note)
            event(
                r,
                user,
                f"{a.index + 1} · {x['employee']} · {x['rule']} · {a.action}",
                note,
            )
        save(q, r)
        return r


@app.delete("/api/{id}")
def purge(id: str, version: int, user=Depends(current_account)):
    role(user, "manager")
    with database() as q:
        if q("DELETE FROM runs WHERE id=? AND version=?", (id, version)).rowcount != 1:
            raise HTTPException(409, "Refresh before deleting")
    return {"removed": True}


app.mount("/", StaticFiles(directory=ROOT / "static", html=True))
if __name__ == "__main__":
    import uvicorn

    init()
    print("Account keys:", HOME / "accounts.json")
    uvicorn.run(app, host="127.0.0.1", port=8787, access_log=False)
