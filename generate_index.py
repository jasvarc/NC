#!/usr/bin/env python3
"""Vygeneruje index.html so zoznamom NC aplikácií zoskupených podľa riadiaceho systému.

Spúšťa sa automaticky pri každom push do main (GitHub Actions), lokálne: python generate_index.py
Pravidlá (rovnaké ako v projekte animacie):
- zahrnie len priečinky, v ktorých existuje index.html
- ignoruje priečinky začínajúce na "." alebo "_"
- ignoruje presmerovania: index.html s <meta http-equiv="refresh">
- priečinok má tvar <system>-<nazov>; skupina = text pred prvou pomlčkou (napr. tnc640-programovacia_stanica)
- názov odkazu = <title> z index.html aplikácie, inak názov priečinka
- popis karty = <meta name="description"> alebo <meta name="claude:search">, ak existuje
- ukážkové programy: súbory *.H / *.h / *.nc v <priečinok>/programy/ (aj v podpriečinkoch) sa zobrazia pod kartou
  s odkazom "otvoriť" (aplikácia ich načíta cez ?pgm=programy/NAZOV.H) a "stiahnuť"
- priečinok bez pomlčky patrí do skupiny "Ostatné"
"""
import html
import json
import re
from collections import defaultdict
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent
PAGE_TITLE = "NC programovanie"
PAGE_SUB = "Webové nástroje na programovanie CNC strojov – editor, cykly a simulácia priamo v prehliadači."
OTHER_LABEL = "Ostatné"
DEFAULT_ACCENT = "#ff8a00"
PROGRAM_EXT = {".h", ".nc", ".i"}

# kľúč = prefix priečinka (malými písmenami) -> (zobrazovaný názov, akcentová farba)
SYSTEMS = {
    "tnc640":  ("Heidenhain TNC 640", "#ff8a00"),
    "tnc530":  ("Heidenhain iTNC 530", "#f3b453"),
    "tnc":     ("Heidenhain TNC",     "#ff8a00"),
    "sinumerik": ("Siemens Sinumerik", "#5fd6c8"),
    "fanuc":   ("Fanuc",              "#e8e06a"),
    "nastroje": ("Nástroje a výpočty", "#6fb4ff"),
}


def group_of(dirname: str):
    if "-" not in dirname:
        return "", OTHER_LABEL, "#8d98b3"
    key = dirname.split("-", 1)[0].strip().lower()
    if not key:
        return "", OTHER_LABEL, "#8d98b3"
    if key in SYSTEMS:
        return (key, *SYSTEMS[key])
    return key, key[:1].upper() + key[1:], DEFAULT_ACCENT


def plural(n: int, one: str, few: str, many: str) -> str:
    if n == 1:
        return f"{n} {one}"
    if 2 <= n <= 4:
        return f"{n} {few}"
    return f"{n} {many}"


def meta_content(text: str, name: str) -> str:
    m = re.search(r"""<meta\s+name\s*=\s*["']%s["']\s+content\s*=\s*["'](.*?)["']""" % re.escape(name), text, re.I | re.S)
    return " ".join(html.unescape(m.group(1)).split()) if m else ""


groups = defaultdict(list)  # kľúč -> [(dirname, title, desc, [programy])]
meta = {}

for d in sorted(ROOT.iterdir(), key=lambda p: p.name.lower()):
    if not d.is_dir() or d.name.startswith((".", "_")):
        continue
    page = d / "index.html"
    if not page.is_file():
        continue
    text = page.read_text(encoding="utf-8", errors="ignore")
    if re.search(r"""<meta[^>]+http-equiv\s*=\s*["']?refresh""", text, re.I):
        continue
    m = re.search(r"<title>(.*?)</title>", text, re.I | re.S)
    title = " ".join(m.group(1).split()) if m else ""
    desc = meta_content(text, "description") or meta_content(text, "claude:search")
    pdir = d / "programy"
    progs = sorted((p.relative_to(pdir).as_posix() for p in pdir.rglob("*")
                    if p.is_file() and p.suffix.lower() in PROGRAM_EXT and not any(s.startswith((".", "_")) for s in p.relative_to(pdir).parts)),
                   key=lambda s: (s.count("/"), s.lower())) if pdir.is_dir() else []
    if pdir.is_dir():
        # manifest pre aplikáciu (záložný zoznam súborov, keď GitHub API nie je k dispozícii)
        (pdir / "index.json").write_text(json.dumps(
            [{"path": p, "size": (pdir / p).stat().st_size} for p in progs], ensure_ascii=False, indent=1), encoding="utf-8")
    key, label, accent = group_of(d.name)
    meta[key] = (label, accent)
    groups[key].append((d.name, title or d.name, desc, progs))

total = sum(len(v) for v in groups.values())
nprog = sum(len(it[3]) for v in groups.values() for it in v)
ordered_keys = sorted(groups, key=lambda k: (k == "", meta[k][0].lower()))

sections = []
for key in ordered_keys:
    label, accent = meta[key]
    items = sorted(groups[key], key=lambda it: it[1].lower())
    cards = []
    for name, title, desc, progs in items:
        base = quote(name) + "/"
        d_html = f'<span class="d">{html.escape(desc)}</span>' if desc else ""
        card = (f'        <li>\n          <a class="card app" href="{base}">'
                f'<span class="tx"><span class="t">{html.escape(title)}</span>{d_html}</span>'
                f'<span class="go" aria-hidden="true">→</span></a>')
        if progs:
            rows = "\n".join(
                f'            <li><code>{html.escape(p)}</code>'
                f'<a href="{base}?pgm={quote("programy/" + p)}">otvoriť</a>'
                f'<a href="{base}programy/{quote(p)}" download>stiahnuť</a></li>'
                for p in progs
            )
            card += (f'\n          <details class="pg"><summary>Programy ({len(progs)})</summary>\n'
                     f'          <ul>\n{rows}\n          </ul></details>')
        cards.append(card + "\n        </li>")
    sections.append(
        f'    <section style="--acc:{accent}">\n'
        f'      <h2><i></i>{html.escape(label)}<small>{len(items)}</small></h2>\n'
        f'      <ul class="grid">\n' + "\n".join(cards) + '\n      </ul>\n'
        f'    </section>'
    )

body = "\n".join(sections) if sections else '    <p class="empty">Zatiaľ tu nie sú žiadne aplikácie.</p>'
summary = plural(total, "aplikácia", "aplikácie", "aplikácií")
if nprog:
    summary += " · " + plural(nprog, "program", "programy", "programov")

CSS = """
:root{--bg:#14181c;--panel:#23282f;--line:#3a424d;--text:#e6e9ee;--muted:#9aa4b1;--acc0:#ff8a00}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;min-height:100vh;color:var(--text);background:var(--bg);
  background-image:radial-gradient(ellipse at 50% -10%,#2b313a 0%,#1b1f24 45%,#14181c 100%);background-attachment:fixed;
  font:16px/1.5 system-ui,"Segoe UI",Roboto,Helvetica,Arial,sans-serif}
.wrap{max-width:1100px;margin:0 auto;padding:16px 16px 40px}
.card{background:var(--panel);border:1px solid var(--line);border-radius:12px;box-shadow:0 10px 30px rgba(0,0,0,.35)}
header.top{padding:18px 20px;margin:8px 0 28px}
h1{margin:0;font-size:16px;font-weight:700;letter-spacing:.16em;text-transform:uppercase;color:var(--acc0)}
.sub{color:var(--muted);margin:6px 0 0}
.sum{color:var(--muted);font-size:14px;margin:10px 0 0;font-variant-numeric:tabular-nums}
section{margin-bottom:30px}
h2{display:flex;align-items:center;gap:10px;margin:0 0 12px;font-size:15px;font-weight:650;
  letter-spacing:.08em;text-transform:uppercase;color:var(--muted)}
h2 i{width:10px;height:10px;border-radius:50%;background:var(--acc);box-shadow:0 0 12px var(--acc)}
h2 small{font-size:13px;letter-spacing:0;border:1px solid var(--line);border-radius:999px;padding:0 9px;font-weight:500}
ul{list-style:none;margin:0;padding:0}
ul.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(320px,1fr));gap:12px}
a.app{display:flex;align-items:center;justify-content:space-between;gap:12px;padding:16px 18px;min-height:64px;
  text-decoration:none;color:var(--text);transition:border-color .15s,transform .15s}
a.app:hover,a.app:focus-visible{border-color:var(--acc);transform:translateY(-2px)}
a:focus-visible{outline:3px solid var(--acc);outline-offset:2px}
.tx{display:flex;flex-direction:column;gap:4px}
.t{font-weight:650}
.d{color:var(--muted);font-size:13.5px;line-height:1.4}
.go{color:var(--acc);font-size:20px;line-height:1}
details.pg{margin:6px 4px 0;font-size:14px;color:var(--muted)}
details.pg summary{cursor:pointer;padding:4px 2px}
details.pg li{display:flex;gap:12px;align-items:center;padding:3px 0 3px 14px}
details.pg code{flex:1;color:var(--text);font:13px ui-monospace,Consolas,monospace}
details.pg a{color:var(--acc);text-decoration:none}
details.pg a:hover{text-decoration:underline}
.pata{color:var(--muted);font-size:13px;text-align:center;margin:36px 0 0}
@media (max-width:520px){ul.grid{grid-template-columns:1fr}}
@media (prefers-reduced-motion:reduce){a.app{transition:none}a.app:hover{transform:none}}
"""

doc = f"""<!DOCTYPE html>
<html lang="sk">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="theme-color" content="#14181c">
  <title>{html.escape(PAGE_TITLE)}</title>
  <style>{CSS}</style>
</head>
<body>
  <div class="wrap">
    <header class="top card">
      <h1>{html.escape(PAGE_TITLE)}</h1>
      <p class="sub">{html.escape(PAGE_SUB)}</p>
      <p class="sum">{summary}</p>
    </header>
{body}
    <p class="pata">Programy si pred spustením na stroji vždy over v simulácii stroja. Aplikácie nenahrádzajú manuál výrobcu.</p>
  </div>
</body>
</html>
"""

(ROOT / "index.html").write_text(doc, encoding="utf-8")
print(f"index.html vygenerovaný, aplikácií: {total}, programov: {nprog}")
