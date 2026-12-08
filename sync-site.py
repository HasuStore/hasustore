import html, json, os, re
from datetime import datetime
from urllib.parse import quote
from zoneinfo import ZoneInfo

DH = ZoneInfo("Asia/Dhaka")
OWNER_EMAIL = "abulhasnatsifat@gmail.com"
ROOT = os.path.dirname(os.path.abspath(__file__))
CAT = json.load(open(os.path.join(ROOT, "catalog.json"), encoding="utf-8"))
APPS = CAT["apps"]
by_pkg = {a["pkg"]: a for a in APPS}
print("catalog apps:", len(APPS))


def fmt_ver(v):
    parts = str(v).split(".")
    return ".".join(str(int(p)) if p.isdigit() else p for p in parts)


def fmt_size(b):
    b = int(b)
    if b >= 1024 * 1024:
        return "%.1f MB" % (b / 1048576)
    return "%d KB" % round(b / 1024)


def fmt_date(ts):
    dt = datetime.fromtimestamp(int(ts), tz=DH)
    return "%d %s" % (dt.day, dt.strftime("%b %Y"))


def mailto_for(name, pkg):
    subject = "HasuOS website — download access request: " + name
    body = "Hi, please send me the APK for " + name + " (" + pkg + "). Thank you."
    return "mailto:" + OWNER_EMAIL + "?subject=" + quote(subject, safe="") + "&body=" + quote(body, safe="")


def rep(pattern, text, func, label):
    new, n = re.subn(pattern, func, text, count=1, flags=re.S)
    if n == 0:
        print("WARN no match:", label)
    return new


def sync_detail(path, a):
    s = open(path, encoding="utf-8").read()
    pkg = a["pkg"]
    name = a["name"]
    ver = fmt_ver(a["versionName"])
    size = fmt_size(a["size"])
    date = fmt_date(a["ts"])
    changes = html.escape(a["changes"], quote=False)
    mailto = mailto_for(name, pkg)
    s = rep(r'(<b id="v">)[^<]*(</b>)', lambda m: m.group(1) + ver + m.group(2), s, "v " + pkg)
    s = rep(r'(<span class="chip" id="sz">)[^<]*(</span>)', lambda m: m.group(1) + size + m.group(2), s, "sz " + pkg)
    s = rep(r'(<span class="chip" id="sz">[^<]*</span>\s*<span class="chip">)[^<]*(</span>)', lambda m: m.group(1) + pkg + m.group(2), s, "pkg " + pkg)
    s = rep(r'(<span id="wnV">)[^<]*(</span>)', lambda m: m.group(1) + ver + m.group(2), s, "wnV " + pkg)
    s = rep(r'(<p id="wn">).*?(</p>)', lambda m: m.group(1) + changes + m.group(2), s, "wn " + pkg)
    if '<span class="btn" id="dlBtn">' in s:
        s = rep(r'<span class="btn" id="dlBtn">(.*?)</span>', lambda m: '<a class="btn" id="dlBtn" href="' + mailto + '">' + m.group(1) + '</a>', s, "dl " + pkg)
    else:
        s = rep(r'(<a class="btn" id="dlBtn" href=")[^"]*(")', lambda m: m.group(1) + mailto + m.group(2), s, "dl-href " + pkg)
    s = rep(r'(<a class="btn ghost" href=")mailto:[^"]*(")', lambda m: m.group(1) + mailto + m.group(2), s, "email " + pkg)
    s = re.sub(r'\s*<span class="chip">Updated [^<]*</span>', '', s, count=1)
    s = rep(r'(<div class="chips">.*?)(\s*</div>)', lambda m: m.group(1) + '\n    <span class="chip">Updated ' + date + '</span>' + m.group(2), s, "updated " + pkg)
    open(path, "w", encoding="utf-8").write(s)
    return ver, size, date


def make_detail(a):
    tpl_path = os.path.join(ROOT, "docs/app/hasu.os.keyboard.html")
    tpl = open(tpl_path, encoding="utf-8").read()
    name = a["name"]
    pkg = a["pkg"]
    tpl = tpl.replace("<title>HasuBoard — HasuOS</title>", "<title>" + html.escape(name) + " — HasuOS</title>")
    tpl = tpl.replace('<div class="ic">B</div>', '<div class="ic">' + html.escape(name[0]) + '</div>')
    tpl = tpl.replace("<h1>HasuBoard</h1>", "<h1>" + html.escape(name) + "</h1>")
    tpl = tpl.replace('<a class="tag" href="#">Keyboard</a>', '<a class="tag" href="#">' + html.escape(a["tag"]) + '</a>')
    tpl = re.sub(r'(<h3>[^<]*About this app</h3>\s*<p>).*?(</p>)', lambda m: m.group(1) + html.escape(a["desc"], quote=False) + m.group(2), tpl, count=1, flags=re.S)
    mailto = mailto_for(name, pkg)
    tpl = re.sub(r'href="mailto:[^"]*"', 'href="' + mailto + '"', tpl, count=1)
    path = os.path.join(ROOT, "docs/app", pkg + ".html")
    open(path, "w", encoding="utf-8").write(tpl)
    return sync_detail(path, a)


# --- main page: SNAPSHOT is a JSON array assigned in docs/index.html ---
idx_path = os.path.join(ROOT, "docs/index.html")
idx = open(idx_path, encoding="utf-8").read()
m = re.search(r'\bSNAPSHOT\s*=\s*\[', idx)
if not m:
    pos = idx.find("SNAPSHOT")
    print("SNAPSHOT context:", repr(idx[pos - 100:pos + 400]) if pos >= 0 else "no SNAPSHOT text in file")
    raise SystemExit("SNAPSHOT declaration not found in docs/index.html")
start = m.end() - 1
depth = 0
i = start
in_str = False
esc = False
while i < len(idx):
    c = idx[i]
    if in_str:
        if esc:
            esc = False
        elif c == "\\":
            esc = True
        elif c == '"':
            in_str = False
    else:
        if c == '"':
            in_str = True
        elif c == '[':
            depth += 1
        elif c == ']':
            depth -= 1
            if depth == 0:
                break
    i += 1
arr_text = idx[start:i + 1]
try:
    entries = json.loads(arr_text)
except Exception as exc:
    print("SNAPSHOT array could not be parsed as JSON:", exc)
    print("array starts:", repr(arr_text[:600]))
    raise
print("snapshot entries:", len(entries))
print("snapshot entry keys:", sorted(entries[0].keys()) if entries else [])
print("snapshot first entry:", entries[0].get("name"), entries[0].get("pkg"))
FIX_PKG = {"HasuBoard": "hasu.os.keyboard", "HasuPhone": "hasu.os.call", "HasuCam": "com.hasucam.camera"}
have = {e.get("pkg") for e in entries}
for e in entries:
    if e.get("name") in FIX_PKG:
        e["pkg"] = FIX_PKG[e["name"]]
    if e.get("pkg") in by_pkg:
        a = by_pkg[e["pkg"]]
        e["versionName"] = fmt_ver(a["versionName"])
        e["size"] = int(a["size"])
new_entries = []
key_order = ["name", "pkg", "tag", "desc", "versionName", "size"]
for a in APPS:
    if a["pkg"] not in have:
        vals = {"name": a["name"], "pkg": a["pkg"], "tag": a["tag"], "desc": a["desc"], "versionName": fmt_ver(a["versionName"]), "size": int(a["size"])}
        new_entries.append({k: vals[k] for k in key_order})
        print("new card:", a["name"], a["pkg"], fmt_ver(a["versionName"]), fmt_size(a["size"]))
entries.extend(new_entries)
total = len(entries)
new_arr = json.dumps(entries, ensure_ascii=False, separators=(", ", ": "))
idx = idx[:start] + new_arr + idx[i + 1:]
print("snapshot replaced, total apps:", total)
# counts
idx, n_all = re.subn(r'All apps \(\d+\)', "All apps (%d)" % total, idx, count=1)
print("all-apps count replacements:", n_all)
idx, n_63 = re.subn(r'\b63 apps\b', "%d apps" % total, idx)
print("63-apps replacements:", n_63)
idx, n_stat = re.subn(r'(<b id="statApps">)\d+(</b>)', lambda m: m.group(1) + str(total) + m.group(2), idx, count=1)
print("statApps replacements:", n_stat)
# Get HasuStore hero button only: email request, never an APK link
store_mailto = mailto_for("HasuStore", "hasu.os.store")
idx, n1 = re.subn(r'(<a class="btn" href=")#store(">[^<]*Get HasuStore</a>)', lambda m: m.group(1) + store_mailto + m.group(2), idx, count=1)
print("get-hasustore links fixed:", n1)
print("store download button present:", bool(re.search(r'Download HasuStore</a>', idx)))
open(idx_path, "w", encoding="utf-8").write(idx)
for e in entries:
    if e.get("name") in FIX_PKG:
        print("fixed link:", e["name"], e["pkg"])

# --- detail pages ---
updated = 0
created = []
for a in APPS:
    path = os.path.join(ROOT, "docs/app", a["pkg"] + ".html")
    if os.path.exists(path):
        ver, size, date = sync_detail(path, a)
        updated += 1
    else:
        ver, size, date = make_detail(a)
        created.append(a["pkg"])
    if a["pkg"] in ("hasu.os.keyboard", "hasu.os.call", "com.hasucam.camera", "com.hasu.volpanel.direct", "com.hasu.guard"):
        print("detail:", a["name"], a["pkg"], "v" + ver, size, "Updated", date)
print("detail pages updated:", updated)
print("detail pages created:", created)
print("hasu drive kept:", os.path.exists(os.path.join(ROOT, "docs/app/hasu.os.drive.html")))
print("SYNC DONE")
