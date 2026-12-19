#!/usr/bin/env python3
"""Retro Google (2004) front-end backed by Serper.dev.
Run:  SERPER_API_KEY=your_key python3 server.py   ->  http://localhost:8000
"""
import os, json, html, urllib.request, urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

KEY = os.environ.get("SERPER_API_KEY", "")
PORT = int(os.environ.get("PORT", 8000))
HERE = os.path.dirname(os.path.abspath(__file__))
e = html.escape

def serper(q, page=1, hl="en"):
    req = urllib.request.Request(
        "https://google.serper.dev/search",
        data=json.dumps({"q": q, "page": page, "num": 10, "hl": hl}).encode(),
        headers={"X-API-KEY": KEY, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.load(r)

def page(q, data, pg):
    org = data.get("organic", [])
    out = [f'''<html><head><meta charset="utf-8"><title>Google Search: {e(q)}</title>
<style><!--body,td,a,p,.h{{font-family:arial,sans-serif}} .h{{font-size:20px}} .q{{color:#00c}} .l{{font-size:16px}} .a{{color:#008000}}--></style></head>
<body bgcolor="#ffffff" text="#000000" link="#0000cc" vlink="#551a8b" alink="#ff0000">
<table border=0 cellpadding=0 cellspacing=0 width=100%><tr><td valign=top><a href="/"><img src="/logo_small.png" width="150" height="63" border="0" alt="Google" onerror="this.outerHTML='<font size=6 face=arial><b><font color=#0000ff>G</font><font color=#ff0000>o</font><font color=#ffcc00>o</font><font color=#0000ff>g</font><font color=#00aa00>l</font><font color=#ff0000>e</font></b></font>'"></a>&nbsp;</td>
<td valign=top><form action="/search"><input name="q" size=55 maxlength=256 value="{e(q)}"> <input type=submit value="Google Search" name="btnG"></form></td></tr></table>
<table width=100% bgcolor="#e5ecf9" cellpadding=0 cellspacing=0 border=0><tr><td><font size=-1>&nbsp;<b>Web</b></font></td>
<td align=right><font size=-1>Results <b>{(pg-1)*10+1}</b> - <b>{(pg-1)*10+len(org)}</b> for <b>{e(q)}</b></font>&nbsp;</td></tr></table><br>''']
    kg = data.get("answerBox")
    if kg:
        out.append(f'<table border=0 cellpadding=6 bgcolor="#fff8dd" width="80%"><tr><td><font size=-1>{e(kg.get("answer") or kg.get("snippet") or "")}</font></td></tr></table><br>')
    for r in org:
        u = r.get("link", "")
        out.append(f'''<p><a href="{e(u)}" class=l>{e(r.get("title",""))}</a><br><font size=-1>{e(r.get("snippet",""))}<br><font color="#008000">{e(u)}</font></font></p>''')
    if not org:
        out.append("<p>Your search did not match any documents.</p>")
    qs = urllib.parse.quote_plus(q)
    nav = ["<center><br><font size=-1>"]
    if pg > 1: nav.append(f'<a href="/search?q={qs}&page={pg-1}">&lt; Previous</a> &nbsp;')
    nav.append(f'Result Page: <b>{pg}</b> &nbsp;<a href="/search?q={qs}&page={pg+1}">Next &gt;</a></font>')
    out += nav + ["</center><br><center><font size=-1><a href='/'>Google Home</a> - <a href='#'>About Google</a></font><p><font size=-2>©2004 Google</font></center></body></html>"]
    return "\n".join(out)

class H(BaseHTTPRequestHandler):
    def send(self, code, body, ctype="text/html; charset=utf-8", extra=None):
        b = body if isinstance(body, bytes) else body.encode()
        self.send_response(code); self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(b)))
        for k, v in (extra or {}).items(): self.send_header(k, v)
        self.end_headers(); self.wfile.write(b)

    def do_GET(self):
        u = urllib.parse.urlparse(self.path); p = urllib.parse.parse_qs(u.query)
        if u.path == "/search":
            q = (p.get("q", [""])[0]).strip()
            if not q: return self.send(302, "", extra={"Location": "/"})
            if not KEY: return self.send(500, "<h3>Set SERPER_API_KEY first.</h3>")
            try: pg = max(1, int(p.get("page", ["1"])[0]))
            except ValueError: pg = 1
            try: data = serper(q, pg, p.get("hl", ["en"])[0])
            except Exception as ex: return self.send(502, f"<h3>Serper error</h3><pre>{e(str(ex))}</pre>")
            if "btnI" in p and data.get("organic"):
                return self.send(302, "", extra={"Location": data["organic"][0]["link"]})
            return self.send(200, page(q, data, pg))
        name = "index.html" if u.path in ("/", "/index.html") else u.path.lstrip("/")
        f = os.path.normpath(os.path.join(HERE, name))
        if f.startswith(HERE) and os.path.isfile(f):
            ct = {"html": "text/html", "gif": "image/gif", "png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg", "svg": "image/svg+xml"}.get(f.rsplit(".", 1)[-1], "application/octet-stream")
            return self.send(200, open(f, "rb").read(), ct)
        self.send(404, "Not found")

if __name__ == "__main__":
    print(f"http://localhost:{PORT}  (key set: {bool(KEY)})")
    ThreadingHTTPServer(("", PORT), H).serve_forever()
