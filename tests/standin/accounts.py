"""A stand-in for the accounts service (Supabase), for tests only: it answers the site's own requests from memory, so
every signed-in page can be used by a script without a real account. Nothing leaves this machine.

    Accounts(games={"4019": "2026-12-31T00:00Z"}).install(context)     # before the first page opens

It covers what the site asks for (site/js/account.js, social.js, feed.js) with the same rules as the database
(docs/plans/accounts_schema.sql, accounts_social.sql): own rows only, unique handles, house rules, calls before tip."""
import json
import re
from datetime import datetime, timedelta, timezone
from urllib.parse import parse_qsl, urlsplit

ME, FAN, TWO = (f"00000000-0000-4000-8000-00000000000{i}" for i in (1, 2, 3))
EMAIL = "tester@example.test"
RULES = re.compile(r"https?://|www\.|parlay|sportsbook|draftkings|fanduel|\bodds\b|take the (over|under)", re.I)
UNIQUE = {"profiles": [("id",), ("handle",)], "prefs": [("id",)], "likes": [("post_id", "user_id")],
          "follows": [("follower", "followee")], "reports": [("post_id", "user_id")], "calls": [("user_id", "game_id", "market")]}
OWNER = {"profiles": "id", "prefs": "id", "posts": "user_id", "likes": "user_id", "follows": "follower", "reports": "user_id", "calls": "user_id"}
PRIVATE = {"prefs", "calls", "reports"}
HEAD = {"access-control-allow-origin": "*", "access-control-allow-headers": "*", "access-control-allow-methods": "*"}


class Accounts:
    def __init__(self, signed_in=True, profile=True, games=None, now=None):
        self.now = now or datetime.now(timezone.utc)
        self.signed_in, self.games, self.files, self.asked = signed_in, games or {}, {}, []
        ago = lambda **k: (self.now - timedelta(**k)).isoformat()
        who = lambda i, h, n, b=None: {"id": i, "handle": h, "name": n, "bio": b, "avatar": None, "created": ago(days=9), "over18": True}
        post = lambda i, u, t, p=None, **k: {"id": i, "user_id": u, "text": t, "parent_id": p, "created": ago(**k), "hidden": False}
        self.t = {"profiles": [who(FAN, "test_fan", "Test Fan", "A made-up account for tests"), who(TWO, "test_two", "Test Two")],
                  "posts": [post(1, FAN, "Hello from a made-up account", hours=5), post(2, TWO, "A second made-up post", hours=3)],
                  "likes": [], "follows": [], "reports": [], "calls": [], "prefs": []}
        if profile:
            self.t["profiles"].append(who(ME, "tester", "Tester"))
            self.t["posts"] += [post(3, ME, "My own made-up post", hours=2), post(4, FAN, "A reply to it", 3, hours=1)]
            self.t["likes"].append({"post_id": 3, "user_id": FAN, "created": ago(minutes=50)})
            self.t["follows"].append({"follower": FAN, "followee": ME, "created": ago(minutes=40)})
            self.t["calls"] = [{"id": i, "user_id": ME, "game_id": f"old{i}", "market": "win", "side": "home", "made_at": ago(days=1 + i // 5),
                                "hit": i % 3 > 0, "model_hit": i % 4 > 0} for i in range(22)]

    def install(self, cx):
        """Route the service's address on a browser context; signed_in puts a made-up session in the browser first."""
        cx.route(re.compile(r"https://[a-z0-9]+\.supabase\.co/"), self.handle)
        if self.signed_in:
            a = {"access": "test", "refresh": "test", "exp": 4102444800000, "uid": ME, "email": EMAIL}
            cx.add_init_script("if (location.protocol !== 'about:' && !sessionStorage.getItem('st')) { sessionStorage.setItem('st', '1'); localStorage.setItem('tn-auth', '%s'); }" % json.dumps(a))
        return self

    def handle(self, route):
        rq, u = route.request, urlsplit(route.request.url)
        self.asked.append((rq.method, u.path, u.query))
        if rq.method == "OPTIONS":
            return route.fulfill(status=204, headers=HEAD)
        try:
            code, out = self.answer(rq.method, u.path, parse_qsl(u.query, keep_blank_values=True), rq)
        except Refused as e:
            code, out = e.code, {"message": str(e)}
        if isinstance(out, bytes):
            return route.fulfill(status=code, headers={**HEAD, "content-type": "image/jpeg"}, body=out)
        route.fulfill(status=code, headers={**HEAD, "content-type": "application/json"}, body="" if out is None else json.dumps(out))

    def answer(self, method, path, q, rq):
        if path == "/auth/v1/settings":
            return 200, {"external": {"google": False}}
        if path == "/auth/v1/otp":
            return 200, {}
        if path == "/auth/v1/user":
            return 200, {"id": ME, "email": EMAIL}
        if path == "/auth/v1/token":
            return 200, {"access_token": "test", "refresh_token": "test", "expires_in": 3600, "user": {"id": ME, "email": EMAIL}}
        if path.startswith("/storage/v1/object/"):
            key = path.replace("/public/", "/")
            if method == "POST":
                self.files[key] = rq.post_data_buffer or b""
            elif method == "DELETE":
                self.files.pop(key, None)
            else:
                return (200, self.files[key]) if key in self.files else (404, {})
            return 200, {}
        if path == "/rest/v1/rpc/delete_me":
            for k, rows in self.t.items():
                gone = {r["id"] for r in rows if k == "posts" and r["user_id"] == ME}
                self.t[k] = [r for r in rows if r.get(OWNER[k]) != ME and r.get("followee") != ME and r.get("parent_id") not in gone]
            return 204, None
        m = re.match(r"/rest/v1/(\w+)$", path)
        if not m or m.group(1) not in self.t:
            raise Refused(f"the stand-in does not know {method} {path}", 501)
        return self.table(m.group(1), method, dict(q), json.loads(rq.post_data) if rq.post_data else None)

    def table(self, name, method, q, body):
        rows, own = self.t[name], OWNER[name]
        opts = {k: q.pop(k, None) for k in ("select", "order", "limit", "on_conflict")}
        fits = lambda r: all(self.fits(r.get(k), v) for k, v in q.items())
        if method == "GET":
            out = [r for r in rows if fits(r) and (name not in PRIVATE or r[own] == ME) and (not r.get("hidden") or r[own] == ME)]
            if opts["order"]:
                k, _, way = opts["order"].partition(".")
                out.sort(key=lambda r: str(r.get(k)), reverse=way == "desc")
            return 200, [self.pick(r, opts["select"], own) for r in out[:int(opts["limit"] or 1000)]]
        if method == "DELETE":
            gone = [r for r in rows if fits(r) and r[own] == ME]
            self.t[name] = [r for r in rows if r not in gone]
            return 204, None
        if method == "PATCH":
            for r in rows:
                if fits(r) and r[own] == ME:
                    r.update(body)
            return 204, None
        row = {own: ME, "created": self.now.isoformat(), **body}
        if row[own] != ME:
            raise Refused("new row violates row-level security policy", 403)
        if name == "posts":
            if RULES.search(row["text"]):
                raise Refused("house rules: no links, bookmakers or betting advice")
            row = {"parent_id": None, "hidden": False, **row, "id": 1 + max([r["id"] for r in rows] or [0])}
        if name == "profiles":
            row = {"name": None, "bio": None, "avatar": None, **row}
        if name == "calls":
            tip = self.games.get(row["game_id"])
            if not tip or datetime.fromisoformat(tip.replace("Z", "+00:00")) <= self.now:
                raise Refused("new row violates row-level security policy", 403)
            row = {"hit": None, "model_hit": None, "made_at": self.now.isoformat(), **row}
        for keys in UNIQUE.get(name, []):
            old = next((r for r in rows if all(r.get(k) == row.get(k) for k in keys)), None)
            if old is not None:
                if opts["on_conflict"]:
                    old.update(row)
                    return 201, None
                raise Refused("duplicate key value violates unique constraint", 409)
        rows.append(row)
        return 201, None

    @staticmethod
    def fits(v, cond):
        op, _, want = cond.partition(".")
        if op == "eq":
            return str(v) == want
        if op == "in":
            return str(v) in want[1:-1].split(",")
        if op == "is":
            return v is None
        raise Refused(f"the stand-in does not know the filter {cond}", 501)

    def pick(self, r, select, own):
        out, cols = {}, select or "*"
        for name, inner in re.findall(r"(\w+)(?:!\w+)?\(([^)]*)\)", cols):
            p = next((p for p in self.t[name] if p["id"] == r[own]), {})
            out[name] = {k: p.get(k) for k in inner.split(",")}
        flat = [c for c in re.sub(r"\w+(?:!\w+)?\([^)]*\)", "", cols).split(",") if c]
        return {**(dict(r) if flat == ["*"] else {c: r.get(c) for c in flat}), **out}


class Refused(Exception):
    def __init__(self, text, code=400):
        super().__init__(text)
        self.code = code
