"""Private on-host store with per-workspace keys; never starts a network service."""
from contextlib import contextmanager, closing
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import sqlite3

NAME=re.compile(r"[a-z][a-z0-9_-]{1,31}")
TOKEN=re.compile(r"[A-Za-z0-9_-]{43}")
STATES=("unreviewed","reviewed","follow_up")


class Store:
    def __init__(self, path):
        self.root=Path(path).absolute()
        if not self.root.is_dir() or self.root.is_symlink() or self.root.resolve()!=self.root:
            raise ValueError("Use a private dedicated folder, not a link")
        st=self.root.stat()
        if st.st_uid!=os.getuid() or st.st_mode & 0o077:
            raise ValueError("Private folder owned by the operator required (0700)")
        self.db=self.root/"team.sqlite3"
        fd=os.open(self.db,os.O_CREAT|os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,0o600)
        try:
            import stat
            info=os.fstat(fd)
            if not stat.S_ISREG(info.st_mode) or info.st_uid!=os.getuid() or info.st_mode & 0o077:
                raise ValueError("Private regular database required")
        finally:
            os.close(fd)
        with self.open() as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS credentials(hash TEXT PRIMARY KEY, workspace TEXT NOT NULL, role TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS audits(workspace TEXT NOT NULL, id TEXT NOT NULL, report TEXT NOT NULL,
                state TEXT NOT NULL DEFAULT 'unreviewed', created TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY(workspace,id));
            """)

    @contextmanager
    def open(self):
        with closing(sqlite3.connect(self.db, timeout=5)) as db, db:
            db.execute("PRAGMA secure_delete=ON")
            yield db

    @staticmethod
    def digest(token):
        return hashlib.sha256(token.encode("ascii")).hexdigest()

    def issue(self, name, role):
        if not NAME.fullmatch(name) or role not in ("operator","importer"):
            raise ValueError("Invalid workspace or role")
        token=secrets.token_urlsafe(32)
        with self.open() as db:
            # One key per workspace/role. Reissuing rotates atomically.
            db.execute("BEGIN IMMEDIATE")
            db.execute("DELETE FROM credentials WHERE workspace=? AND role=?", (name,role))
            db.execute("INSERT INTO credentials VALUES (?,?,?)",(self.digest(token),name,role))
        return token

    def revoke(self, name, role):
        with self.open() as db:
            db.execute("DELETE FROM credentials WHERE workspace=? AND role=?", (name,role))

    def resolve(self, token):
        if not TOKEN.fullmatch(token):
            return None
        with self.open() as db:
            return db.execute("SELECT workspace,role FROM credentials WHERE hash=?",(self.digest(token),)).fetchone()

    def put(self, space, report):
        with self.open() as db:
            return db.execute("INSERT OR IGNORE INTO audits(workspace,id,report) VALUES (?,?,?)",
                (space,report["audit_id"],json.dumps(report,ensure_ascii=False))).rowcount==1

    def get(self, space, key):
        with self.open() as db:
            x=db.execute("SELECT report,state,created FROM audits WHERE workspace=? AND id=?",(space,key)).fetchone()
        return dict(report=json.loads(x[0]),state=x[1],created_utc=x[2]) if x else None

    def recent(self, space):
        with self.open() as db:
            rows=db.execute("SELECT id,state,created FROM audits WHERE workspace=? ORDER BY created DESC,id LIMIT 30",(space,)).fetchall()
        return [dict(audit_id=x[0],state=x[1],created_utc=x[2]) for x in rows]

    def review(self, space, key, status):
        if status not in STATES:
            raise ValueError("Unknown review status")
        with self.open() as db:
            return db.execute("UPDATE audits SET state=? WHERE workspace=? AND id=?",(status,space,key)).rowcount==1

    def aged(self, space, days, apply=False):
        if not NAME.fullmatch(space) or not isinstance(days,int) or not 1<=days<=3650:
            raise ValueError("Provide a valid workspace and 1–3650 days")
        age="-"+str(days)+" days"
        with self.open() as db:
            if apply:
                return db.execute("DELETE FROM audits WHERE workspace=? AND created < datetime('now',?)",(space,age)).rowcount
            return db.execute("SELECT COUNT(*) FROM audits WHERE workspace=? AND created < datetime('now',?)",(space,age)).fetchone()[0]

    def purge(self, space, key):
        with self.open() as db:
            return db.execute("DELETE FROM audits WHERE workspace=? AND id=?",(space,key)).rowcount==1
