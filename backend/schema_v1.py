import os, uuid
from datetime import datetime, timezone
from dotenv import load_dotenv
from sqlalchemy import (
    MetaData,
    Table,
    Column,
    String,
    ForeignKey,
    JSON,
    Boolean,
    create_engine,
    event,
)
from pathlib import Path

load_dotenv(Path(__file__).resolve().parents[1] / ".env")
db = create_engine(
    os.getenv("DATABASE_URL") or "sqlite:///agazhi.db", pool_pre_ping=True
)
if db.dialect.name == "sqlite":

    @event.listens_for(db, "connect")
    def configure(conn, _):
        conn.isolation_level = None
        conn.execute("pragma busy_timeout=20000")
        conn.execute("pragma foreign_keys=on")

    @event.listens_for(db, "begin")
    def begin(conn):
        conn.exec_driver_sql(
            "BEGIN"
            if conn.get_execution_options().get("read_only")
            else "BEGIN IMMEDIATE"
        )


meta = MetaData()


def uid():
    return str(uuid.uuid4())


def now():
    return datetime.now(timezone.utc).isoformat()


def table(name, *cols):
    return Table(
        name,
        meta,
        Column("id", String(36), primary_key=True, default=uid),
        Column("created", String, default=now, nullable=False),
        *cols,
    )


def field(name, **opts):
    return Column(name, String, nullable=False, **opts)


def ref(name, target, optional=False):
    return Column(
        name, String(36), ForeignKey(target + ".id"), index=True, nullable=optional
    )


users = table(
    "users",
    field("name", unique=True),
    field("password"),
    field("role"),
    Column("enabled", Boolean, default=True),
)
cases = table(
    "cases",
    field("reference", unique=True),
    ref("owner", "users"),
    ref("reviewer", "users", True),
    Column("scope", JSON),
    field("modified", default=now),
)
threads = table(
    "threads",
    ref("case_id", "cases"),
    field("platform"),
    field("account"),
    field("state", default="DRAFT"),
    field("revision", default=uid),
    Column("manual", Boolean, default=False),
)
messages = table(
    "messages",
    ref("case_id", "cases"),
    ref("thread", "threads"),
    field("direction"),
    field("body"),
    Column("external", String, unique=True),
    Column("raw", JSON),
)
findings = table(
    "findings",
    ref("case_id", "cases"),
    ref("source", "messages"),
    ref("related", "messages", True),
    field("kind"),
    field("value"),
    field("normalized"),
    field("classification"),
    field("reason"),
    field("status", default="PENDING"),
)
events = table(
    "events",
    ref("case_id", "cases", True),
    field("actor"),
    field("action"),
    Column("details", JSON),
)


def rows(conn, t, *filters):
    return [
        dict(x)
        for x in conn.execute(
            t.select().where(*filters).order_by(t.c.created, t.c.id)
        ).mappings()
    ]


def add(conn, t, **kw):
    key = uid()
    conn.execute(t.insert().values(id=key, **kw))
    return key


def audit(conn, cid, actor, action, **details):
    add(conn, events, case_id=cid, actor=actor, action=action, details=details)


def snapshot(conn, c):
    cid = c["id"]
    data = {
        t.name: rows(conn, t, t.c.case_id == cid)
        for t in (threads, messages, findings, events)
    }
    data["profiles"] = []
    for t in data["threads"]:
        ids = {m["id"] for m in data["messages"] if m["thread"] == t["id"]}
        links = [
            f for f in data["findings"] if f["source"] in ids or f["related"] in ids
        ]
        data["profiles"].append(
            dict(
                account=t["account"],
                platform=t["platform"],
                sources=sorted(ids),
                findings=[f["id"] for f in links],
                pending=sum(f["status"] == "PENDING" for f in links),
                question="Verify claims independently. Shared values do not establish identity.",
            )
        )
    return dict(case=c, **data)
