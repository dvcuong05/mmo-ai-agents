import json
import os
import threading
import time
import pipeline
from contextlib import closing
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from engine import ROLES, config, connect, event, now, rank, rows, run, recover

gate = None
if os.getenv("HIVE_MODE") == "production":
    import auth

PORT = 8787
busy = threading.Lock()


def trigger(mode="full"):
    if not busy.acquire(False):
        return

    def cycle():
        try:
            with closing(connect()) as db:
                run(db, mode)
        finally:
            busy.release()
    threading.Thread(target=cycle, daemon=True).start()


def schedule():
    with closing(connect()) as db:
        recover(db)
    cold = True
    while True:
        with closing(connect()) as db:
            cfg = config(db)
            due = db.execute("select 1 from tasks where status in ('pending','retry') and ready<=?",
                             (int(time.time()),)).fetchone()
            latest = db.execute("select max(created) from tasks where agent='Global'").fetchone()[0]
        if cfg["paused"] == "0" and not busy.locked():
            def elapsed(ts):
                return (datetime.fromisoformat(now()) - datetime.fromisoformat(ts)).total_seconds()
            if not cfg["last"] or elapsed(cfg["last"]) >= 21600 or not latest:
                trigger()
            elif due:
                trigger("resume")
            elif cold or elapsed(latest) >= 7200:
                trigger("market")
            cold = False
        threading.Event().wait(30)


def snapshot(db):
    day = now()[:10]
    skills = pipeline.memory(db)
    received = db.execute("select coalesce(sum(amount),0) from ledger where amount>0").fetchone()[0]
    return dict(target=pipeline.TARGET, received=received, memory=skills,
        projects=pipeline.opportunities(skills),
        tasks=rows(db, "select * from tasks order by status in ('pending','running','retry') desc,id desc limit 40"),
        cfg=config(db), roles=ROLES, busy=busy.locked(), day=day,
        jobs=rows(db, """select jobs.*,eligibility,coalesce(blocked,0) blocked from jobs
                       left join screening on job=jobs.id
                       order by blocked,vote desc,score desc,posted desc"""),
        products=rows(db, "select * from products order by agent"),
        ledger=rows(db, "select * from ledger order by id desc"),
        log=rows(db, "select * from log order by id desc"),
        reports=rows(db, """
          select day,sum(income) income,sum(cost) cost,sum(done) done,sum(errors) errors from (
            select ? day,0 income,0 cost,0 done,0 errors
            union all select substr(ts,1,10),max(amount,0),max(-amount,0),0,0 from ledger
            union all select substr(ts,1,10),0,0,ok,1-ok from log where agent!='Boss'
          ) group by day order by day desc""", (day,)))


def change(db, data):
    action = data["action"]
    if action == "ledger":
        amount, agent, note = int(data["amount"]), data["agent"], data["note"].strip()
        if not 0 < abs(amount) <= 10**12 or agent not in ROLES or not 0 < len(note) <= 200:
            raise ValueError
        skill = data.get("skill", "")
        if skill and skill not in pipeline.OFFERS:
            raise ValueError
        entry = db.execute("insert into ledger values(NULL,?,?,?,?)", (now(), agent, amount, note))
        if skill:
            db.execute("insert into allocation values(?,?)", (entry.lastrowid, skill))
        event(db, "Boss", f"{agent} · {amount:+,} đ · {note}")
    elif action == "outcome":
        skill, outcome = data["skill"], data["outcome"]
        if skill not in pipeline.OFFERS or outcome not in ("good", "skip"):
            raise ValueError
        db.execute("insert into outcomes(ts,skill,outcome) values(?,?,?)", (now(), skill, outcome))
        label = "Ưu tiên" if outcome == "good" else "Giảm ưu tiên"
        event(db, "Boss", label + " · " + pipeline.OFFERS[skill][0])
    elif action == "undo":
        db.execute("delete from outcomes where id=(select max(id) from outcomes)")
        event(db, "Boss", "Hoàn tác phản hồi dịch vụ gần nhất")
    elif action == "vote":
        if data["vote"] not in (-1, 0, 1) or not db.execute(
                "update jobs set vote=? where id=?", (data["vote"], data["id"])).rowcount:
            raise ValueError
        rank(db)
        event(db, "Boss", f"Đánh giá tin {data['id']} · {data['vote']}")
    elif action == "settings":
        if not 0 < len(data["skills"].strip()) <= 300:
            raise ValueError
        for k in ("cost", "price", "fee"):
            if not 0 <= int(data[k]) <= (100 if k == "fee" else 10**12):
                raise ValueError
            data[k] = str(int(data[k]))
        for k in ("cost", "price", "fee", "skills"):
            db.execute("update config set value=? where key=?", (data[k], k))
        rank(db)
        event(db, "Boss", "Cập nhật cấu hình")
    elif action == "pause":
        status = "0" if config(db)["paused"] == "1" else "1"
        db.execute("update config set value=? where key='paused'", (status,))
        event(db, "Boss", "Tạm dừng" if status == "1" else "Tiếp tục")
    elif action == "run":
        trigger()
    else:
        raise ValueError


class Handler(BaseHTTPRequestHandler):
    def reply(self, obj, code=200, token=None):
        html = isinstance(obj, bytes)
        raw = obj if html else json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", ("text/html" if html else "application/json")+"; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; "
                         "script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; "
                         "base-uri 'none'; frame-ancestors 'none'; form-action 'self'")
        self.send_header("Content-Length", str(len(raw)))
        if gate:
            self.send_header("Strict-Transport-Security", "max-age=31536000")
        if token is not None:
            self.send_header("Set-Cookie", f"{auth.COOKIE}={token}; Path=/; Secure; HttpOnly; "
                             f"SameSite=Strict; Max-Age={auth.LIFETIME if token else 0}")
        self.end_headers()
        self.wfile.write(raw)

    def log_request(self, code="-", size="-"):
        # Never log URLs, cookies, request bodies or activation codes.
        if code != 403 and self.path != "/api":
            self.log_message("Response %s", code)

    def authorize(self):
        if not gate:
            return self.headers.get("Host") in (f"127.0.0.1:{PORT}", f"localhost:{PORT}")
        self.ip = auth.client_ip(self.headers)
        return self.ip and (self.command != "POST" or
                            self.headers.get("Origin") == "https://" + auth.HOST)

    def signed_in(self, action=""):
        return not gate or gate.session(self.headers.get("Cookie", ""), self.ip, action)

    def do_GET(self):
        if not self.authorize():
            return self.reply({}, 403)
        if gate and (self.path == "/setup" or (self.path == "/" and not self.signed_in())):
            setup = self.path == "/setup" or not gate.initialized()
            page = Path("login.html").read_text().replace("{{SETUP}}", str(setup).lower())
            return self.reply(page.encode())
        if self.path == "/":
            return self.reply(Path("index.html").read_text().replace("{{AUTH}}", str(bool(gate)).lower()).encode())
        if self.path.startswith("/kit/"):
            if not self.signed_in():
                return self.reply({}, 401)
            kind = self.path[5:]
            if kind not in pipeline.OFFERS:
                return self.reply({}, 404)
            raw = pipeline.pack(kind)
            self.send_response(200)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Type", "application/zip")
            self.send_header("Content-Disposition", f'attachment; filename="hive-{kind}.zip"')
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            return self.wfile.write(raw)
        if self.path == "/session":
            return self.reply({}, 200 if self.signed_in() else 401)
        if self.path == "/api":
            if not self.signed_in():
                return self.reply({}, 401)
            with closing(connect()) as db:
                db.execute("begin")
                return self.reply(snapshot(db))
        self.reply({}, 404)

    def do_POST(self):
        if not self.authorize() or self.headers.get("X-Local") != "1" or (
                self.headers.get_content_type() != "application/json"):
            return self.reply({}, 403)
        try:
            n = int(self.headers["Content-Length"])
            if not 0 < n <= 4096:
                raise ValueError
            data = json.loads(self.rfile.read(n))
            if not isinstance(data, dict):
                raise ValueError
            if gate and self.path in ("/login", "/setup"):
                if not all(isinstance(v, str) for v in data.values()):
                    raise ValueError
                status, token = gate.login(self.ip, data, self.path == "/setup")
                return self.reply({}, status, token or None)
            if gate and self.path in ("/logout", "/touch"):
                logout = self.path == "/logout"
                valid = self.signed_in("logout" if logout else "touch")
                return self.reply({}, 200 if valid else 401, "" if logout else None)
            if self.path != "/api" or not self.signed_in("touch"):
                return self.reply({}, 401)
            with closing(connect()) as db, db:
                change(db, data)
            self.reply({})
        except (ValueError, KeyError, TypeError, AttributeError, OverflowError, RecursionError):
            self.reply({}, 400)


if __name__ == "__main__":
    os.chdir(Path(__file__).parent)
    os.umask(0o077)
    Path("data").mkdir(exist_ok=True)
    if os.getenv("HIVE_MODE") == "production":
        gate = auth.production()
    server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    threading.Thread(target=schedule, daemon=True).start()
    print(f"http://127.0.0.1:{PORT}", flush=True)
    server.serve_forever()
