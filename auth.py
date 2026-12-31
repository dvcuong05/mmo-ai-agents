"""Single owner, SSH-issued activation codes and server-side sessions."""
import hashlib
import hmac
import ipaddress
import os
import secrets
import sqlite3
import sys
import threading
import time
from contextlib import closing
from http.cookies import SimpleCookie, CookieError
from pathlib import Path

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError

HOST = "mmo.kynangso.com"
COOKIE = "__Host-hive"
IDLE = 1800
LIFETIME = 43200
HASHER = PasswordHasher(time_cost=3, memory_cost=32768, parallelism=1)
# Serialize Argon2 work to bound memory even under parallel login attempts.
VERIFY = threading.Lock()


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def client_ip(headers):
    if headers.get("Host") != HOST or headers.get("X-Forwarded-Proto") != "https":
        return None
    try:
        return str(ipaddress.ip_address(headers.get("CF-Connecting-IP", "")))
    except ValueError:
        return None


def audit(db, ip, action):
    db.execute("insert into audit values(?,?,?)", (int(time.time()), ip, action))
    db.execute("delete from audit where rowid <= (select max(rowid)-2000 from audit)")


class Auth:
    def __init__(self, owner, path="data/auth.sqlite"):
        self.owner = owner.strip().casefold()
        if not self.owner or "@" not in self.owner:
            raise ValueError("Missing owner")
        self.path = path
        with closing(self.connect()) as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS owner(id INTEGER PRIMARY KEY CHECK(id=1),
              password TEXT, code TEXT, expiry INTEGER);
            INSERT OR IGNORE INTO owner(id) VALUES(1);
            CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY, issued INTEGER, active INTEGER);
            CREATE TABLE IF NOT EXISTS attempts(ip TEXT PRIMARY KEY, failures INTEGER, last INTEGER);
            CREATE TABLE IF NOT EXISTS audit(ts INTEGER, ip TEXT, action TEXT);
            """)

    def connect(self):
        return sqlite3.connect(self.path, timeout=5)

    def initialized(self):
        with closing(self.connect()) as db:
            return bool(db.execute("select password from owner").fetchone()[0])

    def issue(self, reset=False):
        code = secrets.token_urlsafe(24)
        with closing(self.connect()) as db, db:
            db.execute("begin immediate")
            if bool(db.execute("select password from owner").fetchone()[0]) != reset:
                raise ValueError("Use reset for an existing password or setup for a new account.")
            db.execute("update owner set code=?, expiry=?", (digest(code), int(time.time())+900))
            if reset:
                db.execute("delete from sessions")
            audit(db, "SSH", "reset issued" if reset else "setup issued")
        return code

    def login(self, ip, data, setup=False):
        if not VERIFY.acquire(blocking=False):
            return 429, ""
        try:
            with closing(self.connect()) as db, db:
                db.execute("begin immediate")
                now = int(time.time())
                db.execute("delete from attempts where last<=?", (now-900,))
                row = db.execute("select failures,last from attempts where ip=?", (ip,)).fetchone()
                if row and row[0] >= 5 and now-row[1] < min(300, 5*2**min(row[0]-5, 6)):
                    return 429, ""
                if db.execute("select count(*) from audit where ts>? and action='failed'",
                              (now-60,)).fetchone()[0] >= 40:
                    return 429, ""
                hashed, code, expiry = db.execute("select password,code,expiry from owner").fetchone()
                pw = data.get("password", "")
                valid = (data.get("email", "").strip().casefold() == self.owner
                         and 15 <= len(pw) <= 128)
                if setup:
                    valid = (valid and code and expiry > now and data.get("confirm") == pw
                             and hmac.compare_digest(digest(data.get("code", "").strip()), code))
                    if valid:
                        db.execute("update owner set password=?,code=NULL,expiry=NULL",
                                   (HASHER.hash(pw),))
                        audit(db, ip, "password set")
                elif valid and hashed:
                    try:
                        valid = HASHER.verify(hashed, pw)
                    except VerificationError:
                        valid = False
                else:
                    valid = False
                if not valid:
                    db.execute("""insert into attempts values(?,1,?) on conflict(ip)
                                  do update set failures=failures+1,last=excluded.last""", (ip, now))
                    audit(db, ip, "failed")
                    return 401, ""
                token = secrets.token_urlsafe(32)
                db.execute("delete from attempts where ip=?", (ip,))
                db.execute("delete from sessions")
                db.execute("insert into sessions values(?,?,?)", (digest(token), now, now))
                audit(db, ip, "login")
                return 200, token
        finally:
            VERIFY.release()

    def session(self, cookie, ip, action=""):
        try:
            key = digest(SimpleCookie(cookie)[COOKIE].value)
        except (CookieError, KeyError, ValueError):
            return False
        with closing(self.connect()) as db, db:
            now = int(time.time())
            row = db.execute("select issued,active from sessions where token=?", (key,)).fetchone()
            if not row:
                return False
            expired = now-row[0] >= LIFETIME or now-row[1] >= IDLE
            if expired or action == "logout":
                db.execute("delete from sessions where token=?", (key,))
                audit(db, ip, "expired" if expired else "logout")
            elif action == "touch":
                db.execute("update sessions set active=? where token=?", (now, key))
            return not expired


def production():
    return Auth(Path("/run/hive/owner").read_text())


if __name__ == "__main__":
    os.umask(0o077)
    auth = production()
    if sys.argv[1:] == ["history"]:
        with closing(auth.connect()) as db:
            for row in db.execute("select datetime(ts,'unixepoch','+7 hours'),ip,action "
                                  "from audit order by rowid desc limit 40"):
                print(*row)
    elif sys.argv[1:] in (["setup"], ["reset"]) and sys.stdout.isatty():
        try:
            print("15 minutes, single use:", auth.issue(sys.argv[1] == "reset"))
        except ValueError as exc:
            sys.exit(str(exc))
    else:
        sys.exit("Interactive SSH terminal required: setup | reset | history")
