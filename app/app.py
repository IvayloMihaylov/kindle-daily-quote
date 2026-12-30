"""Daily Quote for the Kindle Experimental Browser.

Standard library only: no Flask, no database, no JavaScript.
Every page is finished HTML by the time it leaves the NAS.

  /         today's quote, the same all day (Europe/London)
  /random   a different quote on every load
  /health   "ok", used by Docker to check the app is alive
"""

import hashlib
import html
import json
import os
import random
import threading
import zoneinfo
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, quote as url_quote, urlsplit

DATA_DIR = os.environ.get("DATA_DIR", "/app/data")
QUOTES_FILE = os.path.join(DATA_DIR, "quotes.json")
STATE_FILE = os.path.join(DATA_DIR, "daily-state.json")
PORT = int(os.environ.get("PORT", "8085"))
TZ = zoneinfo.ZoneInfo(os.environ.get("TZ", "Europe/London"))
# Seconds between automatic page reloads. 0 switches the refresh tag off.
REFRESH_SECONDS = int(os.environ.get("REFRESH_SECONDS", "3600"))

LOCK = threading.Lock()
CACHE = {"stamp": None, "quotes": [], "error": ""}
MEMORY_STATE = {}

# Kindle-safe page: plain blocks and one table, CSS 2.1 only.
PAGE = """<!DOCTYPE html PUBLIC "-//W3C//DTD HTML 4.01//EN" "http://www.w3.org/TR/html4/strict.dtd">
<html lang="en">
<head>
<meta http-equiv="Content-Type" content="text/html; charset=utf-8">
<meta name="viewport" content="width=758">
%(refresh)s<title>Daily Quote</title>
<style type="text/css">
html, body { height: 100%%; margin: 0; padding: 0; }
body { background: #FFFFFF; color: #000000; font-family: Georgia, "Times New Roman", serif; }
table { width: 100%%; height: 92%%; border-collapse: collapse; }
td { padding: 0 50px; text-align: center; }
.date { height: 70px; font-size: 22px; vertical-align: bottom; }
.main { vertical-align: middle; }
.quote { margin: 0; line-height: 1.4; }
.xl { font-size: 46px; }
.l { font-size: 40px; }
.m { font-size: 34px; }
.s { font-size: 28px; }
.xs { font-size: 23px; }
.rule { width: 90px; margin: 30px auto 22px auto; border-top: 2px solid #000000; font-size: 1px; line-height: 1px; }
.book { margin: 0; font-size: 25px; font-style: italic; }
.author { margin: 8px 0 0 0; font-size: 23px; }
.nav { height: 90px; font-size: 25px; vertical-align: middle; }
a { color: #000000; padding: 14px 24px; border: 2px solid #000000; text-decoration: none; }
</style>
</head>
<body>
<table cellspacing="0" cellpadding="0">
<tr><td class="date">%(heading)s</td></tr>
<tr><td class="main">%(content)s</td></tr>
<tr><td class="nav">%(nav)s</td></tr>
</table>
</body>
</html>
"""


def load_quotes():
    """Return (enabled quotes, error). Re-reads the file only when it changes.

    If an edit breaks the JSON, the last good copy keeps being shown.
    """
    try:
        info = os.stat(QUOTES_FILE)
        stamp = (info.st_mtime_ns, info.st_size)
        if stamp != CACHE["stamp"]:
            with open(QUOTES_FILE, encoding="utf-8-sig") as f:
                entries = json.load(f)
            if not isinstance(entries, list):
                raise ValueError("the file must be a list: [ {...}, {...} ]")
            quotes, seen = [], set()
            for number, q in enumerate(entries, 1):
                if not isinstance(q, dict):
                    raise ValueError("entry %d is not a { } block" % number)
                text = str(q.get("quote", "")).strip()
                if q.get("enabled", True) is not True or not text:
                    continue
                qid = str(q.get("id") or hashlib.sha256(text.encode()).hexdigest()[:12])
                if qid in seen:  # a copied id must not hide a quote
                    qid += "-" + hashlib.sha256(text.encode()).hexdigest()[:8]
                    if qid in seen:
                        continue
                seen.add(qid)
                quotes.append(dict(q, id=qid, quote=text))
            CACHE.update(stamp=stamp, quotes=quotes, error="")
    except (OSError, ValueError) as exc:
        if str(exc) != CACHE["error"]:
            print("quotes.json problem:", exc, flush=True)
        CACHE["error"] = str(exc)
    return CACHE["quotes"], CACHE["error"]


def read_state():
    try:
        with open(STATE_FILE, encoding="utf-8") as f:
            state = json.load(f)
        if isinstance(state, dict) and isinstance(state.get("shown"), list):
            return state
    except (OSError, ValueError):
        pass
    return dict(MEMORY_STATE)


def save_state(state):
    MEMORY_STATE.clear()
    MEMORY_STATE.update(state)
    try:
        with open(STATE_FILE + ".tmp", "w", encoding="utf-8") as f:
            json.dump(state, f, indent=2)
        os.replace(STATE_FILE + ".tmp", STATE_FILE)
    except OSError as exc:
        print("Could not save daily-state.json:", exc, flush=True)


def quote_of_the_day(quotes, today):
    """Same quote all day; every enabled quote is used once before any repeats.

    The ids already used are kept in daily-state.json, so adding quotes or
    restarting the container neither changes today's quote nor causes repeats.
    """
    by_id = {q["id"]: q for q in quotes}
    state = read_state()
    if state.get("date") == today and state.get("id") in by_id:
        return by_id[state["id"]]
    cycle = int(state.get("cycle", 1))
    shown = [i for i in state.get("shown", []) if i in by_id]
    waiting = [i for i in by_id if i not in shown]
    if not waiting:
        cycle += 1
        shown = []
        waiting = [i for i in by_id if i != state.get("id")] or list(by_id)
    # A fixed shuffle: mixed-up order, but no dice-rolling.
    pick = min(waiting, key=lambda i: hashlib.sha256(("%d:%s" % (cycle, i)).encode()).hexdigest())
    save_state({"date": today, "id": pick, "cycle": cycle, "shown": shown + [pick]})
    return by_id[pick]


def size_class(text):
    n = len(text)
    return "xl" if n <= 90 else "l" if n <= 170 else "m" if n <= 290 else "s" if n <= 460 else "xs"


def render(heading, content, nav, refresh=""):
    return PAGE % {"heading": heading, "content": content, "nav": nav, "refresh": refresh}


def quote_page(q, heading, nav):
    esc = lambda key: html.escape(str(q.get(key, "")))
    content = '<p class="quote %s">%s</p><div class="rule">&nbsp;</div>' % (size_class(q["quote"]), esc("quote"))
    content += '<p class="book">%s</p><p class="author">%s</p>' % (esc("book_title"), esc("author"))
    # The refresh always leads to today's quote, so a random one doesn't stick.
    refresh = ""
    if REFRESH_SECONDS > 0:
        refresh = '<meta http-equiv="refresh" content="%d;url=/">\n' % REFRESH_SECONDS
    return render(heading, content, nav, refresh)


class Handler(BaseHTTPRequestHandler):
    server_version = "DailyQuote"
    sys_version = ""
    timeout = 15

    def do_GET(self):
        url = urlsplit(self.path)
        if url.path == "/health":
            return self.reply(200, "ok", "text/plain")
        if url.path not in ("/", "/random"):
            return self.reply(404, "Not found", "text/plain")

        with LOCK:
            quotes, error = load_quotes()
            if not quotes:
                why = html.escape(error or "No quote has \"enabled\": true.")
                body = '<p class="quote s">There is no quote to show.</p><p class="author">quotes.json: %s</p>' % why
                return self.reply(503, render("Daily Quote", body, '<a href="/">Try again</a>'))
            now = datetime.now(TZ)
            today = quote_of_the_day(quotes, now.strftime("%Y-%m-%d"))

        if url.path == "/":
            q, heading = today, "%s %d %s" % (now.strftime("%A"), now.day, now.strftime("%B %Y"))
            back = ""
        else:
            last = parse_qs(url.query).get("not", [today["id"]])[0]
            q = random.choice([x for x in quotes if x["id"] != last] or quotes)
            heading, back = "Random quote", '<a href="/">Today</a> &nbsp; '
        # Naming the current quote in the link stops an instant repeat, and makes
        # the address change so an old browser can't show a stored copy.
        link = "/random?not=%s&amp;r=%d" % (url_quote(q["id"], safe=""), random.randrange(10**6))
        self.reply(200, quote_page(q, heading, back + '<a href="%s">Another quote</a>' % link))

    do_HEAD = do_GET

    def reply(self, status, text, kind="text/html"):
        body = text.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store, no-cache, must-revalidate")
        self.send_header("Pragma", "no-cache")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    print("Daily Quote is running on port", PORT, flush=True)
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
