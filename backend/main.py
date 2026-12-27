import os, json, time, hmac, logging, secrets, sys
from typing import Literal
from datetime import datetime, timezone, timedelta
from fastapi import (
    FastAPI,
    Depends,
    HTTPException,
    Request,
    Response,
    BackgroundTasks,
    WebSocket,
)
from fastapi.responses import PlainTextResponse, JSONResponse
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, Field, ConfigDict, FutureDatetime
from sqlalchemy.exc import IntegrityError
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
import jwt
from schema_v1 import (
    db,
    now,
    uid,
    users,
    cases,
    threads,
    messages,
    events,
    findings,
    rows,
    audit,
    add,
    snapshot,
)
from connectors import Connector, channels
import agents, reports

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
secret = os.getenv("JWT_SECRET") or secrets.token_urlsafe(48)
if len(secret) < 32:
    raise RuntimeError("JWT_SECRET must have at least 32 characters")
ph = PasswordHasher()
logging.getLogger("httpx").setLevel(logging.WARNING)


@app.exception_handler(RequestValidationError)
async def invalid(req, exc):
    return JSONResponse(
        {"detail": "Invalid fields. Check length, scope and expiry."}, 422
    )


@app.exception_handler(IntegrityError)
async def conflict(req, exc):
    return JSONResponse({"detail": "Duplicate or invalid reference"}, 409)


@app.middleware("http")
async def log(req, call_next):
    res = await call_next(req)
    res.headers.update(
        {"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"}
    )
    logging.getLogger("uvicorn.error").info(
        json.dumps(dict(method=req.method, status=res.status_code))
    )
    return res


def require(ok, status=403, reason="Access denied"):
    if not ok:
        raise HTTPException(status, reason)


def one(conn, t, key):
    item = conn.execute(t.select().where(t.c.id == key)).mappings().first()
    require(item, 404, "Record unavailable")
    return dict(item)


class Form(BaseModel):
    model_config = ConfigDict(extra="forbid", str_max_length=512)


class Login(Form):
    name: str = Field(pattern=r"^[a-zA-Z0-9_-]{2,40}$")
    password: str = Field(min_length=12, max_length=128)


class User(Login):
    role: Literal["Administrator", "Investigator", "Reviewer"]


def create_user(conn, x, actor):
    key = add(conn, users, name=x.name, password=ph.hash(x.password), role=x.role)
    audit(conn, None, actor, "Create user", user=key, role=x.role)
    return key


def bootstrap(password):
    with db.begin() as conn:
        if not rows(conn, users):
            create_user(
                conn,
                User(name="admin", password=password, role="Administrator"),
                "setup",
            )


if __name__ == "__main__":
    import getpass

    bootstrap(
        os.getenv("ADMIN_PASSWORD")
        or getpass.getpass("First admin password (12+ characters): ")
    )


@app.get("/api/health")
def health():
    with db.execution_options(read_only=True).begin() as conn:
        conn.execute(users.select().limit(0))
    return {"database": db.dialect.name, "status": "online"}


@app.post("/api/login")
def login(x: Login):
    with db.begin() as conn:
        result = rows(conn, users, users.c.name == x.name, users.c.enabled == True)
        require(result, 401, "Invalid login")
        u = result[0]
        try:
            ph.verify(u["password"], x.password)
        except VerifyMismatchError:
            raise HTTPException(401, "Invalid login")
        audit(conn, None, u["name"], "Login")
        return {
            "token": jwt.encode(
                {"sub": u["id"], "exp": int(time.time()) + 3600},
                secret,
                algorithm="HS256",
            )
        }


def authenticate(token):
    try:
        key = jwt.decode(token, secret, algorithms=["HS256"])["sub"]
    except jwt.InvalidTokenError:
        raise HTTPException(401, "Sign in again")
    with db.execution_options(read_only=True).begin() as conn:
        u = one(conn, users, key)
        require(u["enabled"], 401)
        return u


def auth(req: Request):
    return authenticate(req.headers.get("authorization", "").removeprefix("Bearer "))


@app.post("/api/users")
def provision(x: User, u=Depends(auth)):
    require(u["role"] == "Administrator")
    with db.begin() as conn:
        return create_user(conn, x, u["name"])


@app.post("/api/users/{key}/toggle")
def toggle(key: str, u=Depends(auth)):
    require(u["role"] == "Administrator" and key != u["id"])
    with db.begin() as conn:
        target = one(conn, users, key)
        conn.execute(
            users.update()
            .where(users.c.id == key)
            .values(enabled=not target["enabled"])
        )
        audit(
            conn,
            None,
            u["name"],
            "Toggle access",
            user=key,
            enabled=not target["enabled"],
        )


def access(conn, cid, u, write=False):
    c = (
        conn.execute(cases.select().where(cases.c.id == cid).with_for_update())
        .mappings()
        .first()
    )
    require(
        c
        and (
            u["role"] == "Administrator"
            or u["id"] == c["owner"]
            or u["id"] == c["reviewer"]
        ),
        404,
        "Case unavailable",
    )
    require(not write or u["role"] != "Reviewer")
    return dict(c)


@app.get("/api/home")
def home(u=Depends(auth)):
    with db.execution_options(read_only=True).begin() as conn:
        admin = u["role"] == "Administrator"
        allowed = [
            c
            for c in rows(conn, cases)
            if admin or u["id"] in (c["owner"], c["reviewer"])
        ]
        people = [
            {k: r[k] for k in ("name", "role", "id", "enabled")}
            for r in rows(conn, users)
            if admin
            or r["id"] == u["id"]
            or (u["role"] == "Investigator" and r["role"] == "Reviewer")
        ]
        return dict(
            me=u["id"],
            people=people,
            cases=allowed,
            ai=agents.ready(),
            database=db.dialect.name,
            channels=[Connector(p).status() for p in channels],
            system=rows(conn, events, events.c.case_id == None) if admin else [],
        )


class Scope(Form):
    reference: str = Field(pattern=r"^[\w-]{2,60}$")
    title: str = Field(min_length=2, max_length=100)
    complaint: str = ""
    category: str = ""
    contact: str = ""
    website: str = ""
    background: str = ""
    previous: str = ""
    objective: Literal[
        "Product availability", "Product description", "Product variations"
    ]
    limit: int = Field(ge=1, le=100)
    expiry: FutureDatetime
    reviewer: str | None = None
    owner: str | None = None
    consent: Literal[True]
    escalation: str = "Pause on unsafe requests or conflicts"
    status: Literal["Open", "Closed"] = "Open"


def save(conn, x, u, cid=None):
    require(u["role"] != "Reviewer")
    require(x.expiry.tzinfo and x.title.strip(), 422)
    owner = x.owner or u["id"]
    require(
        owner == u["id"]
        or (
            u["role"] == "Administrator"
            and one(conn, users, owner)["role"] == "Investigator"
        )
    )
    if x.reviewer:
        require(one(conn, users, x.reviewer)["role"] == "Reviewer")
    data = dict(
        reference=x.reference,
        owner=owner,
        reviewer=x.reviewer,
        scope=x.model_dump(mode="json"),
        modified=now(),
    )
    if cid:
        access(conn, cid, u, True)
        conn.execute(cases.update().where(cases.c.id == cid).values(**data))
        conn.execute(
            threads.update()
            .where(threads.c.case_id == cid, threads.c.state != "COMPLETED")
            .values(state="DRAFT", manual=False, revision=uid())
        )
    else:
        cid = add(conn, cases, **data)
    audit(conn, cid, u["name"], "Scope recorded", **data)
    return cid


@app.post("/api/cases")
def create(x: Scope, u=Depends(auth)):
    with db.begin() as conn:
        return save(conn, x, u)


@app.put("/api/cases/{cid}")
def edit(cid: str, x: Scope, u=Depends(auth)):
    with db.begin() as conn:
        return save(conn, x, u, cid)


@app.get("/api/cases/{cid}")
def detail(cid: str, u=Depends(auth)):
    with db.execution_options(read_only=True).begin() as conn:
        return snapshot(conn, access(conn, cid, u))


class Participant(Form):
    platform: Literal[
        "Lab A",
        "Lab B",
        "Telegram",
        "WhatsApp",
        "Messenger",
        "Instagram",
        "X",
        "Shop A",
        "Shop B",
    ]
    account: str = Field(pattern=r"^[\w-]{2,64}$")
    consent: Literal[True]


@app.post("/api/cases/{cid}/threads")
def start(cid: str, x: Participant, u=Depends(auth)):
    with db.begin() as conn:
        c = access(conn, cid, u, True)
        valid(c)
        if x.platform in channels:
            adapter = Connector(x.platform)
            require(
                x.platform != "X" and adapter.configured() and adapter.peer == x.account
            )
        tid = add(conn, threads, case_id=cid, platform=x.platform, account=x.account)
        audit(
            conn,
            cid,
            u["name"],
            "Participant approved for review",
            thread=tid,
            **x.model_dump(),
        )
        return tid


def valid(c):
    require(
        c["scope"]["status"] == "Open"
        and datetime.fromisoformat(c["scope"]["expiry"]) > datetime.now(timezone.utc),
        409,
        "Scope closed or expired",
    )


def locked(conn, tid, u=None):
    cid = one(conn, threads, tid)["case_id"]
    c = access(conn, cid, u or {"role": "Administrator"}, True)
    return c, one(conn, threads, tid)


def change(conn, t, state, actor, manual=False):
    conn.execute(
        threads.update()
        .where(threads.c.id == t["id"])
        .values(state=state, manual=manual, revision=uid())
    )
    audit(conn, t["case_id"], actor, state, thread=t["id"], manual=manual)


transitions = {
    "submit": (["DRAFT"], "PENDING_APPROVAL"),
    "approve": (["PENDING_APPROVAL"], "ACTIVE"),
    "pause": (["ACTIVE"], "PAUSED"),
    "resume": (["PAUSED"], "ACTIVE"),
    "takeover": (["ACTIVE", "PAUSED"], "ACTIVE"),
    "complete": (
        ["ACTIVE", "PAUSED", "FAILED", "DRAFT", "PENDING_APPROVAL"],
        "COMPLETED",
    ),
}


@app.post("/api/threads/{tid}/control/{action}")
def control(tid: str, action: str, u=Depends(auth)):
    with db.begin() as conn:
        c, t = locked(conn, tid, u)
        require(action in transitions, 422)
        before, after = transitions[action]
        require(t["state"] in before, 409, "Invalid transition")
        if action not in ("complete", "pause"):
            valid(c)
        change(conn, t, after, u["name"], action == "takeover")


def guard(conn, c, t):
    valid(c)
    require(one(conn, users, c["owner"])["enabled"], 403, "Case owner disabled")
    require(t["state"] == "ACTIVE", 409, "Approval required")
    require(
        len(
            rows(
                conn,
                messages,
                messages.c.thread == t["id"],
                messages.c.direction != "Incoming",
            )
        )
        < c["scope"]["limit"],
        409,
        "Reply limit reached",
    )


def record(conn, t, body, direction="Incoming", external=None, raw=None):
    cid = t["case_id"]
    key = add(
        conn,
        messages,
        case_id=cid,
        thread=t["id"],
        direction=direction,
        body=body,
        external=external,
        raw=raw,
    )
    audit(conn, cid, "Conversation", direction, source=key)
    if direction == "Incoming":
        agents.analyse(conn, cid, t["id"], key, body)
    return key


class Text(Form):
    body: str = Field(min_length=1, max_length=500, pattern=r"^[^\x00-\x08\x0b-\x1f]+$")
    manual: bool = False


@app.post("/api/threads/{tid}/messages")
def incoming(tid: str, x: Text, bg: BackgroundTasks, u=Depends(auth)):
    with db.begin() as conn:
        c, t = locked(conn, tid, u)
        guard(conn, c, t)
        require(
            t["platform"].startswith("Lab")
            and x.body.strip()
            and (not x.manual or t["manual"])
        )
        mid = record(conn, t, x.body, "Manual" if x.manual else "Incoming")
        audit(conn, c["id"], u["name"], "Lab entry", source=mid)
        if agents.ready() and not t["manual"]:
            bg.add_task(reply, tid, mid, t["revision"])
    return mid


def reply(tid, mid, rev):
    try:
        with db.begin() as conn:
            c, t = locked(conn, tid)
            guard(conn, c, t)
            if t["manual"] or t["revision"] != rev:
                return
            history = rows(conn, messages, messages.c.thread == tid)
            if history[-1]["id"] != mid:
                return
            if rows(
                conn,
                findings,
                findings.c.source == mid,
                findings.c.kind == "CONTRADICTION",
            ):
                change(conn, t, "PAUSED", "Conflicting claims")
                return
        try:
            body = agents.decide([m["body"] for m in history], c["scope"]["objective"])
        except Exception:
            body = None
        with db.begin() as conn:
            c, t = locked(conn, tid)
            guard(conn, c, t)
            if (
                t["manual"]
                or t["revision"] != rev
                or rows(conn, messages, messages.c.thread == tid)[-1]["id"] != mid
            ):
                return
            if not body:
                change(conn, t, "PAUSED", "AI unavailable or escalation")
                return
            external = None
            if t["platform"] in channels:
                try:
                    external = (
                        t["platform"]
                        + ":out:"
                        + Connector(t["platform"]).send(t["account"], body)
                    )
                except Exception as e:
                    audit(
                        conn,
                        c["id"],
                        "Connector",
                        "Delivery unconfirmed",
                        error=type(e).__name__,
                        source=mid,
                    )
                    change(conn, t, "FAILED", "Connector")
                    return
            out = record(conn, t, body, "AI", external)
            audit(
                conn,
                c["id"],
                "Conversation",
                "Reply recorded",
                source=mid,
                response=out,
                outcome="API accepted" if external else "Local only",
            )
    except HTTPException:
        return


class Review(Form):
    status: Literal["ACCEPTED", "REJECTED", "PENDING"]
    remark: str = Field(min_length=1)


@app.post("/api/findings/{fid}")
def review(fid: str, x: Review, u=Depends(auth)):
    with db.begin() as conn:
        cid = one(conn, findings, fid)["case_id"]
        access(conn, cid, u)
        conn.execute(
            findings.update().where(findings.c.id == fid).values(status=x.status)
        )
        audit(conn, cid, u["name"], "Review", finding=fid, **x.model_dump())


@app.post("/api/cases/{cid}/export/{fmt}")
def export(cid: str, fmt: Literal["zip", "pdf", "csv", "xlsx"], u=Depends(auth)):
    with db.begin() as conn:
        d = snapshot(conn, access(conn, cid, u))
        require(d["messages"], 409, "Record a message first")
        d["export"] = dict(id=uid(), created=now(), format=fmt)
        b = reports.report(d, fmt)
        audit(conn, cid, u["name"], "Export", sha256=reports.digest(b), **d["export"])
        return Response(
            b,
            media_type="application/octet-stream",
            headers={"Content-Disposition": f'attachment; filename="case.{fmt}"'},
        )


@app.get("/hooks/{platform}")
def challenge(platform: str, request: Request):
    a = Connector(platform)
    q = request.query_params
    require(
        platform in channels[1:4]
        and a.configured()
        and q.get("hub.mode") == "subscribe"
        and hmac.compare_digest(
            q.get("hub.verify_token", "").encode(), a.value("VERIFY").encode()
        )
    )
    return PlainTextResponse(q.get("hub.challenge", ""))


@app.post("/hooks/{platform}")
async def webhook(platform: str, request: Request, bg: BackgroundTasks):
    require(platform in channels)
    body = await request.body()
    require(len(body) < 65536, 413)
    a = Connector(platform)
    a.verify(request.headers, body)
    try:
        raw = json.loads(body)
        items = list(a.receive(raw))
        require(len(items) == 1, 422, "One authorized text event required")
        key, content, stamp = items[0]
        text = Text(body=content)
        require(abs(time.time() - int(stamp)) < 300, 403)
    except (ValueError, TypeError, KeyError, AttributeError):
        raise HTTPException(422, "Unsupported event")
    with db.begin() as conn:
        candidates = rows(
            conn,
            threads,
            threads.c.platform == platform,
            threads.c.account == a.peer,
            threads.c.state == "ACTIVE",
        )
        require(len(candidates) == 1, 409, "Require exactly one active route")
        tid = candidates[0]["id"]
        c, t = locked(conn, tid)
        external = platform + ":in:" + a.peer + ":" + str(key)
        if rows(conn, messages, messages.c.external == external):
            return {"duplicate": True}
        guard(conn, c, t)
        mid = record(conn, t, text.body, external=external, raw=body.decode())
        if agents.ready() and not t["manual"]:
            bg.add_task(reply, tid, mid, t["revision"])
    return {"recorded": True}


@app.websocket("/api/updates")
async def updates(ws: WebSocket):
    import asyncio

    await ws.accept()
    try:
        token = await asyncio.wait_for(ws.receive_text(), 5)
        last = None
        while True:
            u = authenticate(token)
            with db.execution_options(read_only=True).begin() as conn:
                ids = [
                    c["id"]
                    for c in rows(conn, cases)
                    if u["role"] == "Administrator"
                    or u["id"] in (c["owner"], c["reviewer"])
                ]
                count = len(rows(conn, events, events.c.case_id.in_(ids)))
            if count != last:
                await ws.send_json(count)
                last = count
            await asyncio.wait_for(ws.receive_text(), 20)
    except Exception:
        if ws.client_state.name == "CONNECTED":
            await ws.close(code=1008)


@app.post("/api/threads/{tid}/shop")
def shop(tid: str, alternate: bool = False, u=Depends(auth)):
    from shops import visit

    with db.begin() as conn:
        c, t = locked(conn, tid, u)
        guard(conn, c, t)
        require(t["platform"] in ("Shop A", "Shop B") and not t["manual"])
    question = "Is this product available?"

    def submit(exchange):
        with db.begin() as conn:
            current, thread = locked(conn, tid, u)
            guard(conn, current, thread)
            require(
                thread["revision"] == t["revision"] and not thread["manual"],
                409,
                "Authorization changed",
            )
            info, result = exchange()
            record(conn, thread, question, "Browser", raw=info)
            record(conn, thread, result, raw=info)
            audit(conn, current["id"], u["name"], "Shop enquiry", **info)

    try:
        visit(t["platform"], alternate, question, submit)
    except HTTPException:
        raise
    except Exception as exc:
        with db.begin() as conn:
            current, thread = locked(conn, tid, u)
            audit(
                conn,
                current["id"],
                u["name"],
                "Shop stopped",
                thread=tid,
                error=type(exc).__name__,
            )
            if thread["revision"] == t["revision"]:
                change(conn, thread, "FAILED", "Browser")
        return JSONResponse(
            {"detail": "Shop stopped. Check server, layout or access challenge."}, 409
        )


def cross_case_pairs(conn, cid, u):
    # Global reviews remain visible only to users with both case assignments.
    visible = {
        r["id"]: r["reference"]
        for r in rows(conn, cases)
        if u["role"] == "Administrator" or u["id"] in (r["owner"], r["reviewer"])
    }
    require(cid in visible, 404, "Case unavailable")
    candidates = rows(
        conn,
        findings,
        findings.c.case_id.in_(visible),
        findings.c.related.is_(None),
        findings.c.classification == "DIRECTLY_OBSERVED",
    )
    sources = {
        m["id"]: m for m in rows(conn, messages, messages.c.case_id.in_(visible))
    }
    accounts = {t["id"]: t for t in rows(conn, threads, threads.c.case_id.in_(visible))}
    reviews = {
        e["details"]["pair"]: e
        for e in rows(conn, events, events.c.action == "Cross-case review")
    }

    def support(f):
        m = sources[f["source"]]
        t = accounts[m["thread"]]
        return dict(
            case=visible[f["case_id"]],
            source=m["id"],
            body=m["body"],
            account=t["account"],
            platform=t["platform"],
        )

    index = {}
    for f in candidates:
        if f["case_id"] != cid:
            index.setdefault((f["kind"], f["normalized"]), []).append(f)
    for f in candidates:
        if f["case_id"] != cid:
            continue
        for other in index.get((f["kind"], f["normalized"]), []):
            key = "_".join(sorted([f["id"], other["id"]]))
            yield dict(
                id=key,
                kind=f["kind"],
                value=f["value"],
                support=[support(f), support(other)],
                review=reviews.get(key),
            )


@app.get("/api/cases/{cid}/matches")
def cross_case(cid: str, u=Depends(auth)):
    with db.begin() as conn:
        return list(cross_case_pairs(conn, cid, u))


@app.post("/api/cases/{cid}/matches/{key}")
def cross_review(cid: str, key: str, x: Review, u=Depends(auth)):
    with db.begin() as conn:
        require(
            any(pair["id"] == key for pair in cross_case_pairs(conn, cid, u)),
            404,
            "Match unavailable",
        )
        audit(conn, None, u["name"], "Cross-case review", pair=key, **x.model_dump())
