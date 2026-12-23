import os
import sqlite3
import json
import shutil
import re
from pathlib import Path
from contextlib import contextmanager
from datetime import datetime, timezone

root = Path(os.environ.get("DEMO_HOME", "data")).resolve()


def now():
    return datetime.now(timezone.utc).isoformat()


def dump(x):
    return json.dumps(x, ensure_ascii=False, allow_nan=False)


def save(path, x):
    path.write_text(dump(x), encoding="utf8")


def lines(path):
    return [json.loads(line) for line in path.read_text("utf8").splitlines()]


def folder(sid):
    if not re.fullmatch("[a-f0-9]{32}", sid):
        raise ValueError("会话编号错误")
    return root / "sessions" / sid


@contextmanager
def db():
    c = sqlite3.connect(root / "app.db", timeout=10)
    try:
        with c:
            yield c
    finally:
        c.close()


def init():
    root.mkdir(exist_ok=True, parents=True)
    with db() as c:
        c.executescript("""pragma journal_mode=WAL;
        create table if not exists sessions(id text primary key,doc text);
        create table if not exists events(sid text,t real,kind text,doc text);
        create index if not exists times on events(sid,t);
        create table if not exists settings(k text primary key,v text);""")
        c.execute(
            """update sessions set doc=json_set(doc,'$.status','不完整','$.error','上次录制意外中断，已保留原文件') where json_extract(doc,'$.status')='录制中'"""
        )


def setting(k, v=None):
    with db() as c:
        if v is not None:
            c.execute("replace into settings values(?,?)", (k, dump(v)))
        row = c.execute("select v from settings where k=?", (k,)).fetchone()
        return json.loads(row[0]) if row else None


def put(s):
    with db() as c:
        c.execute("replace into sessions values(?,?)", (s["id"], dump(s)))


def get(sid):
    with db() as c:
        row = c.execute("select doc from sessions where id=?", (sid,)).fetchone()
        if not row:
            raise ValueError("没有找到会话")
        return json.loads(row[0])


def listing():
    with db() as c:
        return [
            {
                k: v
                for k, v in json.loads(d).items()
                if k not in ("actions", "wave", "thumbs")
            }
            for (d,) in c.execute("select doc from sessions order by rowid desc")
        ]


def index(sid, events):
    with db() as c:
        c.executemany(
            "insert into events values(?,?,?,?)",
            [(sid, e["t_ms"], e["type"], dump(e)) for e in events],
        )


def delete(sid):
    get(sid)
    with db() as c:
        c.execute("pragma secure_delete=on")
        if folder(sid).exists():
            shutil.rmtree(folder(sid))
        c.execute("delete from events where sid=?", (sid,))
        c.execute("delete from sessions where id=?", (sid,))
    with db() as c:
        c.execute("pragma wal_checkpoint(truncate)")


def check(s, segments):
    prev = 0
    ids = set()
    for g in segments:
        if not re.fullmatch(r"seg_[a-f0-9]{32}", g["id"]) or g["id"] in ids:
            raise ValueError("片段编号无效")
        ids.add(g["id"])
        if not (
            type(g["a"]) == type(g["b"]) == int
            and prev <= g["a"] < g["b"] <= s["frames"]
        ):
            raise ValueError("片段重叠或越界")
        if g["outcome"] not in ["success", "failure", "unknown", "aborted"]:
            raise ValueError("结果无效")
        prev = g["b"]
