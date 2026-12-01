#!/usr/bin/env python3
"""Per-session index (``sessions/<folder>/session.json``), catalog viewer and search.

Each session folder carries one small ``session.json``. The commands below read
those files only, so listing and searching never re-parse the markdown. The
workbench root and its config are resolved by ``workbench.py``.

Commands (run from inside the workbench, or set WORKBENCH_ROOT):

  update <folder> [--date YYYY-MM-DD]
      Re-derive the configured reference ids (tickets, page ids, ...), report
      paths and the cost total from this folder's own summary.md / links.md,
      stamp last_worked, and keep the agent-written fields (title, kind,
      purpose, keywords). Writes only ``sessions/<folder>/session.json``.
      Run at session closeout.
  backfill
      One-time seed of session.json for folders that have none. Never
      overwrites an existing file.
  list [--sort last_worked|created|cost|folder] [--kind KIND]
  search TERM... [--deep]
  html [--open]
      Build reports/session-catalog/index.html (gitignored) from all indexes.

``<folder>`` is the path relative to ``sessions/``, e.g. ``incident/2026-10-30-x``.
"""

from __future__ import annotations

import argparse
import datetime as dt
import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workbench import CONFIG, ROOT  # noqa: E402

REPO_ROOT = ROOT
SESSIONS_DIR = REPO_ROOT / "sessions"
README = SESSIONS_DIR / "README.md"
INDEX_NAME = "session.json"
HTML_OUT = REPO_ROOT / "reports" / "session-catalog" / "index.html"
SCHEMA = 1
KINDS = tuple(CONFIG["kinds"])
AGENT_FIELDS = ("title", "kind", "purpose", "achieved", "status", "milestones", "keywords")

REFS = CONFIG["references"]
REF_PATTERNS = {r["field"]: re.compile(r["pattern"]) for r in REFS}
REPORT_RE = re.compile(r"reports/[A-Za-z0-9_.\-/]+")
# Working files, not reports (for example per-session token-usage records).
EXCLUDED_REPORTS = tuple(CONFIG["excluded_reports"])
DATE_PREFIX_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})-")
USD_RE = re.compile(r"^\$\s*([\d,]+(?:\.\d+)?)")
COST_MARKER_RE = re.compile(r"^\*\*Cost logging:\*\* (on|off)\s*$", re.MULTILINE)
TRAILING_NUMBER_RE = re.compile(r"(\d+)$")


def _load_validator():
    spec = importlib.util.spec_from_file_location(
        "validate_sessions", Path(__file__).with_name("validate-sessions.py")
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def session_dirs() -> list[Path]:
    dirs, _categories = _load_validator().discover_sessions(SESSIONS_DIR)
    return dirs


def rel(folder: Path) -> str:
    return folder.relative_to(SESSIONS_DIR).as_posix()


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8") if path.is_file() else ""


# ---------------------------------------------------------------- derivation

def parse_cost_log(summary: str) -> dict | None:
    """Parse the `## Session cost log` table. None when the section is absent."""
    lines = summary.splitlines()
    try:
        start = next(i for i, l in enumerate(lines) if l.strip() == "## Session cost log")
    except StopIteration:
        return None
    header: list[str] | None = None
    rows: list[list] = []
    unpriced = 0
    for line in lines[start + 1:]:
        s = line.strip()
        if s.startswith("## "):
            break
        if not s.startswith("|"):
            continue
        cells = [c.strip() for c in s.strip("|").split("|")]
        if header is None:
            header = [c.lower() for c in cells]
            continue
        if set("".join(cells)) <= set("-: "):
            continue
        cost_col = next((i for i, h in enumerate(header) if h.startswith("cost")), None)
        id_col = next(
            (i for i, h in enumerate(header) if h.startswith("session") and "date" not in h),
            None,
        )
        if cost_col is None or cost_col >= len(cells):
            continue
        match = USD_RE.match(cells[cost_col])
        if match:
            usd = round(float(match.group(1).replace(",", "")), 2)
            sid = cells[id_col].strip("` ") if id_col is not None and id_col < len(cells) else ""
            rows.append([cells[0], sid, usd])
        else:
            unpriced += 1
    total = round(sum(r[2] for r in rows), 2)
    return {"total_usd": total, "priced_rows": len(rows), "unpriced_rows": unpriced, "rows": rows}


def ref_ids(ref: dict, text: str) -> list[str]:
    pattern = REF_PATTERNS[ref["field"]]
    found = {m.group(1) if pattern.groups else m.group(0) for m in pattern.finditer(text)}
    if ref.get("sort") == "numeric-suffix":
        def key(value: str):
            match = TRAILING_NUMBER_RE.search(value)
            return (int(match.group(1)) if match else -1, value)
        return sorted(found, key=key)
    return sorted(found)


def derive(folder: Path) -> dict:
    summary = read(folder / "summary.md")
    links = read(folder / "links.md")
    text = summary + "\n" + links
    derived: dict = {ref["field"]: ref_ids(ref, text) for ref in REFS}
    found = {
        p for p in (raw.rstrip(".,;:)/-") for raw in REPORT_RE.findall(text))
        if (REPO_ROOT / p).exists() and not p.startswith(EXCLUDED_REPORTS)
    }
    # Drop a folder entry when a more specific path under it is already listed.
    reports = [p for p in found if not any(o.startswith(p + "/") for o in found)]
    marker = COST_MARKER_RE.search(summary)
    derived.update({
        "reports": sorted(reports),
        "cost_logging": marker.group(1) if marker else None,
        "cost": parse_cost_log(summary),
    })
    return derived


def h1_title(folder: Path) -> str:
    for line in read(folder / "summary.md").splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return folder.name


def folder_date(folder: Path) -> str | None:
    match = DATE_PREFIX_RE.match(folder.name)
    return match.group(1) if match else None


def git_dates(folder: Path) -> tuple[str | None, str | None]:
    """(first commit date, last commit date) touching the folder, YYYY-MM-DD."""
    out = subprocess.run(
        ["git", "log", "--format=%as", "--", str(folder.relative_to(REPO_ROOT))],
        cwd=REPO_ROOT, capture_output=True, text=True, check=False,
    ).stdout.split()
    return (out[-1], out[0]) if out else (None, None)


def readme_catalog() -> dict[str, tuple[str, str]]:
    """Map folder -> (kind, purpose) from the sessions/README.md catalog tables."""
    kind = None
    result: dict[str, tuple[str, str]] = {}
    row_re = re.compile(r"^\|\s*\[[^\]]+\]\(([^)]+)\)\s*\|(.*)\|\s*$")
    for line in read(README).splitlines():
        s = line.strip()
        if s.startswith("### "):
            heading = s[4:].strip().lower()
            kind = next((k for k in KINDS if heading.startswith(k)), None)
            continue
        match = row_re.match(s)
        if match and kind:
            target = match.group(1).removesuffix("/summary.md").strip("/")
            result[target] = (kind, match.group(2).strip())
    return result


# ---------------------------------------------------------------- read/write

def index_path(folder: Path) -> Path:
    return folder / INDEX_NAME


def load(folder: Path) -> dict | None:
    path = index_path(folder)
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None


def write(folder: Path, data: dict) -> None:
    ordered = {
        "schema": SCHEMA,
        "folder": rel(folder),
        "title": data.get("title", ""),
        "kind": data.get("kind", ""),
        "purpose": data.get("purpose", ""),
        "achieved": data.get("achieved", ""),
        "status": data.get("status", ""),
        "milestones": data.get("milestones", []),
        "keywords": data.get("keywords", []),
        "created": data.get("created"),
        "last_worked": data.get("last_worked"),
    }
    for ref in REFS:
        ordered[ref["field"]] = data.get(ref["field"], [])
    ordered.update({
        "reports": data.get("reports", []),
        "cost_logging": data.get("cost_logging"),
        "cost": data.get("cost"),
    })
    # One key per line (readable diffs), each value compact (small files).
    body = ",\n".join(
        f"{json.dumps(k)}:{json.dumps(v, ensure_ascii=False, separators=(',', ':'))}"
        for k, v in ordered.items()
    )
    index_path(folder).write_text("{\n" + body + "\n}\n", encoding="utf-8")


def load_all() -> list[dict]:
    items = []
    for folder in session_dirs():
        data = load(folder)
        if data:
            items.append(data)
    return items


# ---------------------------------------------------------------- commands

def resolve_folder(name: str) -> Path:
    folder = (SESSIONS_DIR / name.strip("/\\")).resolve()
    if folder not in [d.resolve() for d in session_dirs()]:
        sys.exit(f"Not a session folder: sessions/{name}")
    return folder


def cmd_update(args) -> int:
    folder = resolve_folder(args.folder)
    today = args.date or dt.date.today().isoformat()
    data = load(folder) or {}
    if not data:
        catalog = readme_catalog().get(rel(folder))
        data = {
            "title": h1_title(folder),
            "kind": catalog[0] if catalog else "",
            "purpose": catalog[1] if catalog else "",
            "keywords": [],
            "created": folder_date(folder) or today,
        }
    data.update(derive(folder))
    data["last_worked"] = max(today, data.get("created") or today)
    write(folder, data)
    print(f"Updated sessions/{rel(folder)}/{INDEX_NAME}")
    if not data.get("purpose") or data.get("kind") not in KINDS:
        print(f"  Fill in purpose and kind ({' | '.join(KINDS)}) before validating.")
    return 0


def cmd_backfill(_args) -> int:
    catalog = readme_catalog()
    written = skipped = 0
    for folder in session_dirs():
        if index_path(folder).exists():
            skipped += 1
            continue
        first, last = git_dates(folder)
        created = folder_date(folder) or first or dt.date.today().isoformat()
        kind, purpose = catalog.get(rel(folder), ("", ""))
        data = {
            "title": h1_title(folder),
            "kind": kind,
            "purpose": purpose,
            "keywords": [],
            "created": created,
            "last_worked": max(filter(None, [created, last])),
        }
        data.update(derive(folder))
        write(folder, data)
        written += 1
        print(f"  wrote sessions/{rel(folder)}/{INDEX_NAME}")
    print(f"Backfill: {written} written, {skipped} already had an index.")
    return 0


def fmt_cost(item: dict) -> str:
    cost = item.get("cost")
    if not cost:
        return "-"
    if not cost["priced_rows"]:
        return f"TBD ({cost['unpriced_rows']} unpriced)"
    text = f"${cost['total_usd']:,.2f}"
    return text + (f" (+{cost['unpriced_rows']} unpriced)" if cost["unpriced_rows"] else "")


def sort_key(field: str):
    if field == "cost":
        return lambda i: (i.get("cost") or {}).get("total_usd", -1)
    return lambda i: i.get(field) or ""


def cmd_list(args) -> int:
    items = [i for i in load_all() if not args.kind or i.get("kind") == args.kind]
    items.sort(key=sort_key(args.sort), reverse=args.sort != "folder")
    width = max((len(i["folder"]) for i in items), default=6)
    print(f"{'Folder':<{width}}  {'Kind':<9}  {'Created':<10}  {'Last':<10}  {'Rpts':>4}  Cost")
    for i in items:
        print(
            f"{i['folder']:<{width}}  {i.get('kind',''):<9}  {i.get('created') or '':<10}  "
            f"{i.get('last_worked') or '':<10}  {len(i.get('reports', [])):>4}  {fmt_cost(i)}"
        )
    print(f"\n{len(items)} sessions. Total logged cost: ${grand_total(items):,.2f}")
    return 0


def grand_total(items: list[dict]) -> float:
    """Sum priced cost rows, counting a session id shared by two folders once."""
    seen: set[str] = set()
    total = 0.0
    for item in items:
        for _date, sid, usd in (item.get("cost") or {}).get("rows", []):
            key = sid or f"{item['folder']}:{_date}:{usd}"
            if key not in seen:
                seen.add(key)
                total += usd
    return round(total, 2)


FIELD_WEIGHTS = (
    ("title", 5), ("purpose", 4), ("keywords", 4), ("achieved", 3), ("status", 3),
    ("folder", 3), *((ref["field"], 3) for ref in REFS), ("milestones", 2), ("reports", 2),
)


def score(item: dict, terms: list[str]) -> int:
    total = 0
    for term in terms:
        hit = 0
        for field, weight in FIELD_WEIGHTS:
            value = item.get(field)
            if isinstance(value, list):
                text = " ".join(" ".join(v) if isinstance(v, list) else str(v) for v in value)
            else:
                text = str(value or "")
            if term in text.lower():
                hit = max(hit, weight)
        if not hit:
            return 0
        total += hit
    return total


def cmd_search(args) -> int:
    terms = [t.lower() for t in args.terms]
    results = [(score(i, terms), i) for i in load_all()]
    hits = sorted(((s, i) for s, i in results if s), key=lambda x: -x[0])
    for _s, item in hits:
        print(f"{item['folder']}  [{item.get('kind')}, last {item.get('last_worked')}]")
        print(f"  {item.get('purpose', '')[:200]}")
    found = {i["folder"] for _s, i in hits}
    if args.deep:
        for folder in session_dirs():
            if rel(folder) in found:
                continue
            body = " ".join(
                read(folder / f).lower() for f in ("summary.md", "links.md", "transcript-notes.md")
            )
            if all(t in body for t in terms):
                print(f"{rel(folder)}  [deep match in markdown]")
                found.add(rel(folder))
    if not found:
        print("No session matches." + ("" if args.deep else " Try --deep."))
    return 0


def cmd_html(args) -> int:
    items = sorted(load_all(), key=sort_key("last_worked"), reverse=True)
    payload = {
        "generated": dt.datetime.now().strftime("%Y-%m-%d %H:%M"),
        "root": REPO_ROOT.as_uri(),
        "name": CONFIG.get("name") or REPO_ROOT.name,
        "kinds": list(KINDS),
        "refs": [
            {
                "field": r["field"], "label": r["label"], "pattern": r["pattern"],
                "url": r.get("url", ""), "chip": r.get("chip", "{id}"),
                "linkify_text": bool(r.get("linkify_text")),
            }
            for r in REFS
        ],
        "total": grand_total(items),
        "items": items,
    }
    data = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    HTML_OUT.parent.mkdir(parents=True, exist_ok=True)
    HTML_OUT.write_text(HTML_TEMPLATE.replace("__DATA__", data), encoding="utf-8")
    print(f"Wrote {HTML_OUT.relative_to(REPO_ROOT).as_posix()} ({len(items)} sessions)")
    if args.open:
        import webbrowser
        webbrowser.open(HTML_OUT.as_uri())
    return 0


HTML_TEMPLATE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Session Catalog</title>
<style>
:root{--bg:#fafaf9;--fg:#1c1917;--muted:#78716c;--line:#e7e5e4;--card:#fff;--accent:#2563eb;
--rec:#0f766e;--one:#6d28d9;--inc:#b91c1c}
@media (prefers-color-scheme:dark){:root{--bg:#1c1917;--fg:#f5f5f4;--muted:#a8a29e;--line:#3f3a36;
--card:#262220;--accent:#60a5fa;--rec:#2dd4bf;--one:#a78bfa;--inc:#f87171}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);font:14px/1.45 system-ui,Segoe UI,sans-serif}
main{max-width:1280px;margin:0 auto;padding:24px 16px}
h1{font-size:20px;margin:0 0 4px}
.sub{color:var(--muted);margin:0 0 16px}
.bar{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:12px}
input,select{font:inherit;color:var(--fg);background:var(--card);border:1px solid var(--line);
border-radius:6px;padding:7px 10px}
input{flex:1;min-width:220px}
.wrap{overflow-x:auto;border:1px solid var(--line);border-radius:8px;background:var(--card)}
table{border-collapse:collapse;width:100%}
th,td{text-align:left;padding:8px 10px;border-bottom:1px solid var(--line);vertical-align:top}
th{cursor:pointer;user-select:none;white-space:nowrap;font-weight:600;position:sticky;top:0;background:var(--card)}
th.sorted::after{content:attr(data-dir);color:var(--muted);margin-left:4px}
td.num,th.num{text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}
td.date{white-space:nowrap;font-variant-numeric:tabular-nums}
a{color:var(--accent);text-decoration:none}a:hover{text-decoration:underline}
.kind{font-size:12px;font-weight:600}
.k-recurring{color:var(--rec)}.k-one-off{color:var(--one)}.k-incident{color:var(--inc)}
td p{margin:6px 0;max-width:680px}
.purpose{color:var(--fg)}
.lbl{display:inline-block;min-width:68px;font-size:11px;font-weight:600;text-transform:uppercase;
letter-spacing:.04em;color:var(--muted)}
.meta{color:var(--muted);font-size:12px;margin-top:4px}
details{margin-top:6px}
details summary{cursor:pointer;color:var(--muted);font-size:12px}
details ul{margin:4px 0 0;padding-left:18px;font-size:12px}
.ms{list-style:none;margin:6px 0 0;padding:0;font-size:13px;max-width:680px}
.ms li{display:flex;gap:12px;padding:3px 0;border-left:2px solid var(--line);padding-left:10px}
.ms .d{color:var(--muted);font-variant-numeric:tabular-nums;white-space:nowrap}
.chips{margin-top:4px}
.chips a,.chips span{display:inline-block;border:1px solid var(--line);border-radius:999px;padding:1px 8px;
margin:2px 4px 2px 0;font-size:12px}
tfoot td{font-weight:600}
</style></head><body><main>
<h1 id="title">Session Catalog</h1>
<p class="sub" id="sub"></p>
<div class="bar">
<input id="q" type="search">
<select id="kind"></select>
</div>
<div class="wrap"><table>
<thead><tr><th data-k="folder">Session</th><th data-k="kind">Kind</th>
<th data-k="created">Created</th><th data-k="last_worked">Last worked</th>
<th data-k="reports" class="num">Reports</th><th data-k="cost" class="num">Cost (USD)</th></tr></thead>
<tbody id="rows"></tbody><tfoot><tr><td colspan="5" id="count"></td><td class="num" id="sum"></td></tr></tfoot>
</table></div>
</main>
<script id="data" type="application/json">__DATA__</script>
<script>
const D=JSON.parse(document.getElementById('data').textContent);
const esc=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'})[c]);
const url=p=>D.root+'/'+p.split('/').map(encodeURIComponent).join('/');
const REFS=(D.refs||[]).map(r=>{let p=r.pattern,f='g';if(p.startsWith('(?i)')){p=p.slice(4);f='gi'}
 let re=null;try{re=new RegExp(p,f)}catch(e){}return Object.assign({},r,{re})});
const href=(r,id)=>r.url?r.url.split('{id}').join(encodeURIComponent(id)):'';
const link=s=>{let out=esc(s);for(const r of REFS){if(!r.linkify_text||!r.url||!r.re)continue;
 out=out.replace(r.re,(m,g1)=>`<a href="${href(r,typeof g1==='string'?g1:m)}" target="_blank" rel="noopener">${m}</a>`)}return out};
let sortK='last_worked',dir=-1;
try{const s=JSON.parse(localStorage.getItem('sc-sort'));if(s){sortK=s.k;dir=s.d}}catch(e){}
const hay=i=>[i.folder,i.title,i.purpose,i.achieved,i.status,(i.milestones||[]).flat().join(' '),(i.keywords||[]).join(' '),
 ...REFS.map(r=>(i[r.field]||[]).join(' ')),(i.reports||[]).join(' ')].join(' ').toLowerCase();
D.items.forEach(i=>i._h=hay(i));
const val=(i,k)=>k==='cost'?(i.cost?i.cost.total_usd:-1):k==='reports'?(i.reports||[]).length:(i[k]||'');
function total(items){const seen=new Set();let t=0;for(const i of items)for(const [d,s,u] of (i.cost?.rows||[])){
const key=s||i.folder+d+u;if(!seen.has(key)){seen.add(key);t+=u}}return t}
function render(){
 const terms=document.getElementById('q').value.toLowerCase().split(/\\s+/).filter(Boolean);
 const kind=document.getElementById('kind').value;
 const items=D.items.filter(i=>(!kind||i.kind===kind)&&terms.every(t=>i._h.includes(t)))
  .sort((a,b)=>{const x=val(a,sortK),y=val(b,sortK);return (x<y?-1:x>y?1:0)*dir});
 document.getElementById('rows').innerHTML=items.map(i=>{
  const c=i.cost;const cost=!c?'<span class="meta">-</span>':!c.priced_rows?`<span class="meta">TBD (${c.unpriced_rows} unpriced)</span>`:('$'+c.total_usd.toFixed(2)+(c.unpriced_rows?`<div class="meta">+${c.unpriced_rows} unpriced</div>`:''));
  const R=i.reports||[],M=i.milestones||[];
  const ms=M.map(([d,a])=>`<li><span class="d">${esc(d)}</span><span>${link(a)}</span></li>`).join('');
  const refCount=[...REFS.map(r=>{const n=(i[r.field]||[]).length;return n?`${n} ${esc(r.label)}`:''}),
   R.length?`${R.length} reports`:''].filter(Boolean).join(' · ');
  const refs=REFS.map(r=>{const v=i[r.field]||[];return v.length?`<div class="chips">${v.map(id=>{
    const t=esc((r.chip||'{id}').split('{id}').join(id)),u=href(r,id);
    return u?`<a href="${u}" target="_blank" rel="noopener">${t}</a>`:`<span>${t}</span>`}).join('')}</div>`:''}).join('')
   +(R.length?`<ul>${R.map(r=>`<li><a href="${url(r)}">${esc(r)}</a></li>`).join('')}</ul>`:'');
  return `<tr><td><a href="${url('sessions/'+i.folder+'/summary.md')}"><b>${esc(i.title)}</b></a>
   <div class="meta">${esc(i.folder)}</div>
   <p class="purpose">${i.achieved||i.status?'<span class="lbl">Purpose</span>':''}${link(i.purpose)}</p>
   ${i.achieved?`<p><span class="lbl">Achieved</span>${link(i.achieved)}</p>`:''}
   ${i.status?`<p><span class="lbl">Status</span>${link(i.status)}</p>`:''}
   ${ms?`<details><summary>Milestones (${M.length})</summary><ol class="ms">${ms}</ol></details>`:''}
   ${refCount?`<details><summary>References: ${refCount}</summary>${refs}</details>`:''}
   ${(i.keywords||[]).length?`<div class="meta">${esc(i.keywords.join(' · '))}</div>`:''}</td>
   <td><span class="kind k-${esc(i.kind)}">${esc(i.kind)}</span></td>
   <td class="date">${esc(i.created)}</td><td class="date">${esc(i.last_worked)}</td>
   <td class="num">${(i.reports||[]).length}</td><td class="num">${cost}</td></tr>`}).join('');
 document.getElementById('count').textContent=`${items.length} of ${D.items.length} sessions`;
 document.getElementById('sum').textContent='$'+total(items).toFixed(2);
 document.querySelectorAll('th').forEach(th=>{th.classList.toggle('sorted',th.dataset.k===sortK);th.dataset.dir=dir>0?'▲':'▼'});
}
document.querySelectorAll('th').forEach(th=>th.onclick=()=>{
 if(sortK===th.dataset.k)dir=-dir;else{sortK=th.dataset.k;dir=['folder','kind'].includes(sortK)?1:-1}
 try{localStorage.setItem('sc-sort',JSON.stringify({k:sortK,d:dir}))}catch(e){}render()});
document.getElementById('title').textContent=`Session Catalog - ${D.name}`;
document.getElementById('q').placeholder='Search title, purpose, keywords, '+REFS.map(r=>r.label).concat(['report path']).join(', ');
document.getElementById('kind').innerHTML='<option value="">All kinds</option>'+(D.kinds||[]).map(k=>`<option>${esc(k)}</option>`).join('');
document.getElementById('q').oninput=render;document.getElementById('kind').onchange=render;
document.getElementById('sub').textContent=`Built ${D.generated} from sessions/**/session.json. Cost total counts a shared session once.`;
render();
</script></body></html>
"""


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("update"); p.add_argument("folder"); p.add_argument("--date")
    p.set_defaults(func=cmd_update)
    sub.add_parser("backfill").set_defaults(func=cmd_backfill)
    p = sub.add_parser("list")
    p.add_argument("--sort", default="last_worked", choices=["last_worked", "created", "cost", "folder"])
    p.add_argument("--kind", choices=KINDS); p.set_defaults(func=cmd_list)
    p = sub.add_parser("search"); p.add_argument("terms", nargs="+"); p.add_argument("--deep", action="store_true")
    p.set_defaults(func=cmd_search)
    p = sub.add_parser("html"); p.add_argument("--open", action="store_true"); p.set_defaults(func=cmd_html)
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
