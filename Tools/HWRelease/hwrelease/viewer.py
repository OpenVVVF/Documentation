"""Generate the PCB Tool page from the release manifest.

The page is a self-contained HTML file written to
Docs/Tools/PCB-Tool/pcb-tool.html. It lists every exported board by part
number; selecting one shows the board renders, the interactive assembly (iBOM)
embedded in an iframe (fullscreenable / openable in a new tab), and links to
the schematic, BOM, gerbers, DRC, STEP, and the source tag in the hardware
repository.

Artifact links are relative to the built docgen site root (../../ from the
page), where docgen copies Data/Releases alongside the documents.
"""

import json
from pathlib import Path
from typing import Dict, Optional

from . import core

VIEWER_REL = Path("Docs") / "Tools" / "PCB-Tool" / "pcb-tool.html"
BOM_TOOL_REL = Path("Docs") / "Tools" / "BOM-Tool" / "bom-tool.html"

# Depth of <section>/Tools/<name>/ below the built site root.
_ROOT = "../../"

_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>PCB Tool - OpenVVVF</title>
<link rel="icon" type="image/svg+xml" href="{root}brand/icon.svg">
<style>
@font-face {{ font-family: "Saira"; src: url("{root}brand/fonts/Saira-400.ttf") format("truetype"); font-weight: 400; font-display: swap; }}
@font-face {{ font-family: "Saira"; src: url("{root}brand/fonts/Saira-700.ttf") format("truetype"); font-weight: 700; font-display: swap; }}
:root {{
  --bg: #ffffff; --surface: #f8f9fa; --surface-2: #f1f3f5;
  --border: #d1d5db; --border-light: #e9ecef;
  --text: #1a1a1a; --text-muted: #5a5a5a;
  --accent: #fc0f27; --accent-dark: #c40d20;
  --font-body: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
  --font-brand: "Saira", var(--font-body);
}}
* {{ box-sizing: border-box; }}
body {{ margin: 0; font-family: var(--font-body); color: var(--text); background: var(--bg); }}
header {{
  display: flex; align-items: center; gap: 12px;
  padding: 12px 20px; border-bottom: 1px solid var(--border-light); background: var(--surface);
}}
header img {{ height: 28px; }}
header h1 {{ font-family: var(--font-brand); font-size: 20px; font-weight: 700; margin: 0; }}
header h1 .sep {{ color: var(--text-muted); font-weight: 400; margin: 0 6px; }}
.layout {{ display: flex; min-height: calc(100vh - 54px); }}
aside {{
  width: 300px; flex-shrink: 0; border-right: 1px solid var(--border-light);
  background: var(--surface); padding: 12px; overflow-y: auto;
}}
aside input {{
  width: 100%; padding: 8px 10px; margin-bottom: 10px;
  border: 1px solid var(--border); border-radius: 6px; font-size: 14px;
}}
.chassis {{ font-family: var(--font-brand); font-weight: 700; font-size: 12px;
  text-transform: uppercase; letter-spacing: 0.06em; color: var(--text-muted); margin: 14px 4px 6px; }}
.pn {{
  display: block; width: 100%; text-align: left; cursor: pointer;
  padding: 8px 10px; margin-bottom: 4px; border: 1px solid var(--border-light);
  border-radius: 6px; background: #fff; font-size: 13px;
}}
.pn small {{ display: block; color: var(--text-muted); }}
.pn:hover {{ border-color: var(--accent); }}
.pn.active {{ border-color: var(--accent); background: #fff5f6; box-shadow: inset 3px 0 0 var(--accent); }}
main {{ flex: 1; padding: 24px 28px; overflow-y: auto; }}
main h2 {{ font-family: var(--font-brand); margin: 0 0 4px; }}
.meta {{ color: var(--text-muted); font-size: 14px; margin-bottom: 18px; }}
.actions {{ display: flex; flex-wrap: wrap; gap: 10px; margin-bottom: 24px; }}
.actions a, .actions button {{
  display: inline-block; padding: 9px 16px; border-radius: 6px; font-size: 14px;
  text-decoration: none; border: 1px solid var(--border); color: var(--text);
  background: #fff; cursor: pointer; font-family: var(--font-body);
}}
.actions a.primary {{ background: var(--accent); border-color: var(--accent); color: #fff; font-weight: 600; }}
.actions a.primary:hover {{ background: var(--accent-dark); }}
.actions a:hover, .actions button:hover {{ border-color: var(--accent); }}
.renders {{ display: flex; flex-wrap: wrap; gap: 16px; margin-bottom: 24px; }}
.renders figure {{ margin: 0; }}
.renders img {{
  max-width: 420px; width: 100%; border: 1px solid var(--border-light);
  border-radius: 8px; background: var(--surface-2);
}}
.renders figcaption {{ font-size: 13px; color: var(--text-muted); margin-top: 6px; text-align: center; }}
.ibom-wrap {{
  border: 1px solid var(--border-light); border-radius: 8px; overflow: hidden;
  background: #fff;
}}
.ibom-wrap:fullscreen {{ border-radius: 0; }}
.ibom-wrap iframe {{ display: block; width: 100%; height: 70vh; border: 0; }}
.ibom-wrap:fullscreen iframe {{ height: 100vh; }}
.empty {{ color: var(--text-muted); margin-top: 40px; }}
.fabspec {{
  max-width: 720px; border: 1px solid var(--border-light); border-radius: 8px;
  background: var(--surface); padding: 4px 18px 12px; font-size: 14px;
}}
.fabspec table {{ border-collapse: collapse; margin: 10px 0; }}
.fabspec th, .fabspec td {{
  border: 1px solid var(--border-light); padding: 6px 12px; text-align: left;
}}
.fabspec th {{ background: var(--surface-2); font-family: var(--font-brand);
  text-transform: capitalize; }}
@media (max-width: 800px) {{
  .layout {{ flex-direction: column; }}
  aside {{ width: 100%; border-right: none; border-bottom: 1px solid var(--border-light); }}
}}
</style>
</head>
<body>
<header>
  <a href="{root}index.html"><img src="{root}brand/logo.png" alt="OpenVVVF"></a>
  <h1><span class="sep">/</span>PCB Tool</h1>
</header>
<div class="layout">
  <aside>
    <input id="filter" type="search" placeholder="Filter part numbers..." oninput="renderList()">
    <div id="list"></div>
  </aside>
  <main id="main"><p class="empty">Select a PCB on the left.</p></main>
</div>
<script>
const MANIFEST = {manifest};
const ROOT = "{root}";

const ARTIFACTS = [
  ["schematic_pdf", "Schematic PDF", true],
  ["bom_csv", "BOM (CSV)", true],
  ["gerber_zip", "Gerbers (ZIP)", true],
  ["pcba_zip", "PCBA Package (ZIP)", true],
  ["assembly_bom", "Assembly BOM (CSV)", true],
  ["placement_csv", "Placement / CPL (CSV)", true],
  ["drc", "DRC Report", true],
  ["step", "STEP Model", false],
];

function entries() {{
  return Object.values(MANIFEST).filter(e => e.board)
           .sort((a, b) => a.chassis.localeCompare(b.chassis) ||
                           a.part_number.localeCompare(b.part_number));
}}

function renderList() {{
  const q = document.getElementById("filter").value.trim().toLowerCase();
  const list = document.getElementById("list");
  list.innerHTML = "";
  let lastChassis = null;
  for (const e of entries()) {{
    if (q && !e.part_number.toLowerCase().includes(q) && !e.board.toLowerCase().includes(q)) continue;
    if (e.chassis !== lastChassis) {{
      const h = document.createElement("div");
      h.className = "chassis";
      h.textContent = "Chassis " + e.chassis;
      list.appendChild(h);
      lastChassis = e.chassis;
    }}
    const b = document.createElement("button");
    b.className = "pn" + (location.hash === "#" + e.part_number ? " active" : "");
    b.innerHTML = e.part_number + "<small>" + e.board + "</small>";
    b.onclick = () => {{ location.hash = e.part_number; }};
    list.appendChild(b);
  }}
}}

function renderCaption(filename, board) {{
  const m = filename.replace(/\\.png$/, "").slice(board.length);
  if (m === "" || m === "-Front") return "Front";
  if (m === "-Back") return "Back";
  return m.replace(/^-/, "").replace(/-/g, " ");
}}

function renderSortKey(filename, board) {{
  const c = renderCaption(filename, board);
  return c === "Front" ? 0 : c === "Back" ? 1 : 2;
}}

function renderMain() {{
  const pn = location.hash.slice(1);
  const e = MANIFEST[pn];
  const main = document.getElementById("main");
  if (!e) {{ main.innerHTML = '<p class="empty">Select a PCB on the left.</p>'; renderList(); return; }}
  const base = ROOT + e.dir + "/";
  const a = e.artifacts || {{}};
  let html = "<h2>" + e.part_number + "</h2>";
  html += '<div class="meta">' + e.board + " · Chassis " + e.chassis +
          " · Rev " + e.rev + " · source tag <code>" + e.source_tag + "</code></div>";
  html += '<div class="actions">';
  if (a.ibom)
    html += '<a class="primary" href="' + base + a.ibom + '" target="_blank" rel="noopener">Open Interactive Assembly \\u2197</a>';
  if (a.ibom)
    html += "<button onclick=\\"document.getElementById('ibom-wrap').requestFullscreen()\\">Fullscreen</button>";
  if (e.source_url)
    html += '<a href="' + e.source_url + '" target="_blank" rel="noopener">Open Source (' + e.source_tag + ') \\u2197</a>';
  for (const [key, label, newTab] of ARTIFACTS) {{
    if (!a[key]) continue;
    html += '<a href="' + base + a[key] + '"' +
            (newTab ? ' target="_blank" rel="noopener"' : ' download') + '>' + label + "</a>";
  }}
  html += "</div>";
  if (a.renders && a.renders.length) {{
    const sorted = a.renders.slice().sort((x, y) => renderSortKey(x, e.board) - renderSortKey(y, e.board));
    html += '<div class="renders">';
    for (const r of sorted) {{
      const cap = renderCaption(r, e.board);
      html += '<figure><a href="' + base + r + '" target="_blank" rel="noopener"><img src="' + base + r + '" alt="' + cap + '"></a>' +
              "<figcaption>" + cap + "</figcaption></figure>";
    }}
    html += "</div>";
  }}
  if (a.ibom)
    html += '<div class="ibom-wrap" id="ibom-wrap"><iframe src="' + base + a.ibom + '" title="Interactive assembly"></iframe></div>';
  if (a.fab_spec) {{
    const spec = a.fab_spec;
    const rows = Object.entries(spec.options || {{}});
    const notes = (spec.notes || []).concat(spec.default_notes || []);
    if (rows.length || notes.length) {{
      html += '<h3 style="margin-top:24px">Ordering specifications</h3><div class="fabspec">';
      if (rows.length) {{
        html += "<table>";
        for (const [k, v] of rows)
          html += "<tr><th>" + k.replace(/_/g, " ") + "</th><td>" + v + "</td></tr>";
        html += "</table>";
      }}
      if (notes.length) {{
        html += "<ul>";
        for (const n of notes) html += "<li>" + n + "</li>";
        html += "</ul>";
      }}
      html += "</div>";
    }}
  }}
  main.innerHTML = html;
  renderList();
}}

window.addEventListener("hashchange", renderMain);
renderMain();
</script>
</body>
</html>
"""


def render_viewer_html(manifest: Dict[str, dict], root: str = _ROOT) -> str:
    data = json.dumps(manifest, sort_keys=True)
    return _PAGE.format(root=root, manifest=data)


_BOM_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>BOM Tool - OpenVVVF</title>
<link rel="icon" type="image/svg+xml" href="{root}brand/icon.svg">
<style>
@font-face {{ font-family: "Saira"; src: url("{root}brand/fonts/Saira-400.ttf") format("truetype"); font-weight: 400; font-display: swap; }}
@font-face {{ font-family: "Saira"; src: url("{root}brand/fonts/Saira-700.ttf") format("truetype"); font-weight: 700; font-display: swap; }}
:root {{
  --bg: #ffffff; --surface: #f8f9fa; --surface-2: #f1f3f5;
  --border: #d1d5db; --border-light: #e9ecef;
  --text: #1a1a1a; --text-muted: #5a5a5a;
  --accent: #fc0f27; --accent-dark: #c40d20;
  --font-body: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
  --font-brand: "Saira", var(--font-body);
}}
* {{ box-sizing: border-box; }}
body {{ margin: 0; font-family: var(--font-body); color: var(--text); background: var(--bg); }}
header {{
  display: flex; align-items: center; gap: 12px;
  padding: 12px 20px; border-bottom: 1px solid var(--border-light); background: var(--surface);
}}
header img {{ height: 28px; }}
header h1 {{ font-family: var(--font-brand); font-size: 20px; font-weight: 700; margin: 0; }}
header h1 .sep {{ color: var(--text-muted); font-weight: 400; margin: 0 6px; }}
.layout {{ display: flex; min-height: calc(100vh - 54px); }}
aside {{
  width: 300px; flex-shrink: 0; border-right: 1px solid var(--border-light);
  background: var(--surface); padding: 12px; overflow-y: auto;
}}
.sel {{ margin-bottom: 12px; }}
.sel label {{
  display: block; font-family: var(--font-brand); font-weight: 700; font-size: 12px;
  text-transform: uppercase; letter-spacing: 0.06em; color: var(--text-muted); margin-bottom: 4px;
}}
.sel select {{
  width: 100%; padding: 8px 10px; border: 1px solid var(--border);
  border-radius: 6px; font-size: 14px; background: #fff;
}}
.vendors-label {{
  font-family: var(--font-brand); font-weight: 700; font-size: 12px;
  text-transform: uppercase; letter-spacing: 0.06em; color: var(--text-muted); margin: 16px 4px 6px;
}}
.vn {{
  display: block; width: 100%; text-align: left; cursor: pointer;
  padding: 8px 10px; margin-bottom: 4px; border: 1px solid var(--border-light);
  border-radius: 6px; background: #fff; font-size: 13px;
}}
.vn small {{ display: block; color: var(--text-muted); }}
.vn:hover {{ border-color: var(--accent); }}
.vn.active {{ border-color: var(--accent); background: #fff5f6; box-shadow: inset 3px 0 0 var(--accent); }}
main {{ flex: 1; padding: 24px 28px; overflow-y: auto; }}
.meta {{ color: var(--text-muted); font-size: 14px; margin-bottom: 16px; }}
.actions {{ display: flex; flex-wrap: wrap; gap: 10px; margin-bottom: 20px; }}
.actions a, .actions button {{
  display: inline-block; padding: 9px 16px; border-radius: 6px; font-size: 14px;
  text-decoration: none; border: 1px solid var(--border); color: var(--text);
  background: #fff; cursor: pointer; font-family: var(--font-body);
}}
.actions a:hover, .actions button:hover {{ border-color: var(--accent); }}
.actions a.download {{ background: var(--accent); border-color: var(--accent); color: #fff; font-weight: 600; }}
.actions a.download:hover {{ background: var(--accent-dark); }}
.actions a.cart {{ background: var(--accent); border-color: var(--accent); color: #fff; font-weight: 600; }}
.actions a.cart:hover {{ background: var(--accent-dark); }}
.config-code {{ max-width: 980px; margin: 0 0 18px; }}
.config-code > label {{ display: block; color: var(--text-muted); font-size: 12px; font-weight: 600; margin-bottom: 5px; }}
.config-code-row {{ display: flex; gap: 8px; align-items: center; }}
.config-code input {{ flex: 1; min-width: 0; padding: 9px 11px; border: 1px solid var(--border); border-radius: 6px; font: 13px monospace; }}
.config-code-row button {{ white-space: nowrap; }}
#config-code-help {{ color: var(--text-muted); font-size: 12px; margin: 5px 0 0; overflow-wrap: anywhere; }}
.sub-order {{ display: flex; flex-wrap: wrap; gap: 10px; margin: 0 0 14px; }}
.sub-order button, .sub-order a {{
  padding: 6px 12px; border-radius: 6px; font-size: 13px; border: 1px solid var(--border);
  background: #fff; color: var(--text); cursor: pointer; text-decoration: none;
  font-family: var(--font-body);
}}
.sub-order button:hover, .sub-order a:hover {{ border-color: var(--accent); }}
table {{ border-collapse: collapse; width: 100%; font-size: 13px; }}
th, td {{ border: 1px solid var(--border-light); padding: 6px 10px; text-align: left; }}
th {{ background: var(--surface); font-family: var(--font-brand); position: sticky; top: 0; }}
tr:nth-child(even) {{ background: var(--surface); }}
.empty {{ color: var(--text-muted); margin-top: 40px; }}
#content {{ display: flex; gap: 24px; align-items: flex-start; }}
#preview {{ flex: 1; min-width: 0; overflow-x: auto; }}
.pcba-links {{ display: flex; flex-direction: column; gap: 4px; min-width: 118px; }}
.pcba-links a {{ white-space: nowrap; }}
.extras {{ margin: 18px 0; padding-top: 14px; border-top: 1px solid var(--border-light); align-items: flex-start; }}
.extras-body {{ flex: 1; min-width: 0; }}
.extras .extras-title {{ display: block; min-width: 0; margin: 5px 0 8px; }}
.extra-list {{ overflow: hidden; border: 1px solid var(--border-light); border-radius: 8px; background: #fff; }}
.extra-row {{ display: flex; align-items: center; gap: 12px; padding: 10px 12px; }}
.extra-row + .extra-row {{ border-top: 1px solid var(--border-light); }}
.extra-row.is-disabled {{ background: var(--surface); }}
.extras .extra-choice {{ display: flex; flex: 1; align-items: flex-start; gap: 9px; min-width: 0; margin: 0; cursor: pointer; }}
.extra-row.is-disabled .extra-choice {{ cursor: default; }}
.extra-choice input {{ flex-shrink: 0; width: 15px; height: 15px; margin: 2px 0 0; accent-color: var(--accent); }}
.extra-copy {{ display: flex; flex-direction: column; gap: 2px; min-width: 0; }}
.extra-name {{ font-size: 13px; font-weight: 600; }}
.extra-compatibility {{ color: var(--text-muted); font-size: 12px; font-weight: 400; }}
.extra-actions {{ display: flex; align-items: center; justify-content: flex-end; gap: 10px; flex-wrap: wrap; }}
.extra-actions a {{ color: var(--accent-dark); font-size: 12px; white-space: nowrap; }}
.extra-status {{ padding: 2px 7px; border: 1px solid var(--border); border-radius: 10px; color: var(--text-muted); font-size: 10px; font-weight: 600; text-transform: uppercase; letter-spacing: .04em; white-space: nowrap; }}
.extra-status.is-development {{ border-color: #f3c2c8; color: var(--accent-dark); background: #fff5f6; }}
.package-summary {{ margin: 12px 0; color: var(--text-muted); font-size: 12px; }}
.package-summary span {{ display: block; }}
.package-summary code {{ color: var(--text); overflow-wrap: anywhere; }}
.guide-col {{ width: 560px; flex-shrink: 0; }}
.guide {{
  flex-direction: column; gap: 14px; display: flex;
  position: sticky; top: 16px; max-height: calc(100vh - 110px); overflow-y: auto;
}}
.guide img {{
  width: 100%; border: 1px solid var(--border-light); border-radius: 8px;
  background: var(--surface-2);
}}
.guide .copy-paste {{
  align-self: flex-start; padding: 9px 16px; border-radius: 6px; font-size: 14px;
  border: 1px solid var(--border); background: #fff; cursor: pointer;
}}
.guide .copy-paste:hover {{ border-color: var(--accent); }}
.guide.collapsed {{ display: none !important; }}
#guide-toggle {{
  margin: 0 0 12px; padding: 8px 14px; border-radius: 6px; font-size: 13px;
  border: 1px solid var(--border); background: var(--surface); cursor: pointer;
  color: var(--text-muted); font-family: var(--font-body);
}}
#guide-toggle:hover {{ border-color: var(--accent); color: var(--text); }}
.guide-bar {{ display: flex; gap: 10px; align-items: center; margin-bottom: 12px; }}
.guide-bar #guide-toggle {{ margin: 0; }}
#guide-order-link {{
  padding: 8px 14px; border-radius: 6px; font-size: 13px; font-weight: 600;
  background: var(--accent); border: 1px solid var(--accent); color: #fff; text-decoration: none;
}}
#guide-order-link:hover {{ background: var(--accent-dark); }}
.guide-step {{ display: flex; gap: 14px; align-items: flex-start; }}
.step-num {{
  flex-shrink: 0; width: 28px; height: 28px; border-radius: 50%;
  background: var(--accent); color: #fff; font-weight: 700; font-size: 14px;
  display: flex; align-items: center; justify-content: center; margin-top: 2px;
}}
.step-body {{ flex: 1; min-width: 0; }}
.step-cap {{ margin: 4px 0 8px; font-size: 14px; }}
.step-body img {{ width: 100%; border: 1px solid var(--border-light); border-radius: 8px; }}
.mech-cards {{ display: flex; flex-wrap: wrap; gap: 14px; margin-bottom: 20px; }}
.mech-card {{
  width: 300px; border: 1px solid var(--border-light); border-radius: 8px;
  background: var(--surface); padding: 12px 14px; font-size: 13px;
}}
.mech-card img {{ width: 100%; border-radius: 6px; background: #fff;
  border: 1px solid var(--border-light); }}
.mech-card h4 {{ margin: 10px 0 4px; font-family: var(--font-brand); }}
.mech-meta {{ color: var(--text-muted); margin-bottom: 8px; }}
.mech-card ul {{ margin: 0 0 8px; padding-left: 18px; }}
.mech-notes {{ color: var(--text-muted); margin-bottom: 8px; }}
.mech-links {{ display: flex; gap: 12px; align-items: center; }}
.mech-links a {{ color: var(--accent); }}
.chips {{ display: flex; flex-wrap: wrap; gap: 8px; margin: 8px 0 12px; }}
.chip {{
  padding: 3px 11px; border-radius: 12px; font-size: 12.5px;
  border: 1px solid var(--border-light); background: var(--surface);
  color: var(--text-muted);
}}
.chip strong {{ color: var(--text); font-weight: 600; }}
tr.unpriced td {{ color: var(--text-muted); }}
#subassembly:disabled {{ opacity: 0.6; }}
.configurator {{ max-width: 900px; margin: 0 0 24px; padding: 20px; border: 1px solid var(--border-light); border-radius: 10px; background: var(--surface); }}
.configurator > h2 {{ font-family: var(--font-brand); margin: 0 0 4px; }}
.configurator > p {{ color: var(--text-muted); margin: 0 0 18px; }}
.config-step {{ display: flex; align-items: center; gap: 12px; margin: 12px 0; }}
.config-step label {{ min-width: 240px; font-weight: 600; }}
.config-step select {{ max-width: 520px; }}
.release-controls {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 12px; margin-bottom: 18px; padding-bottom: 16px; border-bottom: 1px solid var(--border-light); }}
header h1 a {{ color: inherit; text-decoration: none; }}
#config-view {{ width: 100%; max-width: 960px; margin: 0 auto; }}
#config-view .configurator, #config-view .config-code {{ max-width: none; }}
.config-home aside, .config-home #results-view {{ display: none; }}
.config-home main {{ padding-top: 40px; }}
body:not(.config-home) #config-view {{ display: none; }}
.config-home-actions {{ display: flex; justify-content: flex-end; }}
#view-results {{ padding: 11px 20px; border: 1px solid var(--accent); border-radius: 6px; background: var(--accent); color: #fff; font-weight: 600; cursor: pointer; }}
#view-results:hover {{ background: var(--accent-dark); }}
#view-results:disabled {{ opacity: .5; cursor: default; }}
.results-summary {{ display: flex; align-items: center; gap: 14px; flex-wrap: wrap; margin-bottom: 14px; padding: 12px 14px; border: 1px solid var(--border-light); border-radius: 8px; background: var(--surface); }}
.results-code {{ flex: 1; min-width: 240px; }}
.results-code span {{ display: block; margin-bottom: 3px; color: var(--text-muted); font-size: 10px; font-weight: 700; letter-spacing: .06em; text-transform: uppercase; }}
#result-config-code {{ overflow-wrap: anywhere; font-size: 13px; }}
#result-price {{ font-size: 14px; white-space: nowrap; }}
.results-summary button {{ padding: 7px 10px; border: 1px solid var(--border); border-radius: 6px; background: #fff; color: var(--text); cursor: pointer; white-space: nowrap; }}
.results-summary button:hover {{ border-color: var(--accent); }}
@media (max-width: 800px) {{
  .layout {{ flex-direction: column; }}
  aside {{ width: 100%; border-right: none; border-bottom: 1px solid var(--border-light); }}
}}
@media (max-width: 1200px) {{
  #content {{ flex-direction: column; }}
  .guide-col {{ width: 100%; }}
  .guide {{ position: static; max-height: none; }}
}}
</style>
</head>
<body class="config-home">
<header>
  <a href="{root}index.html"><img src="{root}brand/logo.png" alt="OpenVVVF"></a>
  <h1><span class="sep">/</span><a href="?view=home" onclick="showConfiguration(); return false;">BOM Tool</a></h1>
</header>
<div class="layout">
  <aside>
    <div class="sel"><label for="subassembly">Board / subassembly</label><select id="subassembly" onchange="onSubassembly()"></select></div>
    <div class="vendors-label">Vendors</div>
    <div id="vendors"></div>
  </aside>
  <main>
    <section id="config-view">
      <section class="configurator">
        <h2>Configure your Gen7 C2</h2>
        <p>Choose the hardware you need, then review pricing and manufacturing files.</p>
        <div class="release-controls">
          <div class="sel"><label for="chassis">Chassis</label><select id="chassis" onchange="onChassis()"></select></div>
          <div class="sel"><label for="rev">Revision</label><select id="rev" onchange="onRev()"></select></div>
        </div>
        <div id="build-options"></div>
        <div id="optional-extras"></div>
        <div id="power-options"></div>
        <div class="sel config-step" id="spares-wrap"><span class="step-num">6</span><label>Add spare parts</label><select id="spares" onchange="onSpares()"></select></div>
      </section>
      <section class="config-code" id="config-code-section">
        <label for="config-code">Save or restore a configuration</label>
        <div class="config-code-row">
          <input id="config-code" spellcheck="false" autocomplete="off">
          <button onclick="copyConfigCode()">Copy</button>
          <button onclick="applyConfigCode()">Apply</button>
        </div>
        <p id="config-code-help">Copy this configuration or paste a code to restore it.</p>
      </section>
      <div class="config-home-actions">
        <button id="view-results" onclick="showResults()">View parts &amp; pricing</button>
      </div>
    </section>
    <section id="results-view">
      <div class="results-summary">
        <div class="results-code"><span>Configuration</span><code id="result-config-code"></code></div>
        <strong id="result-price"></strong>
        <button onclick="copyConfigCode(this)">Copy code</button>
        <button onclick="showConfiguration()">Change configuration</button>
      </div>
      <div class="meta" id="meta"></div>
      <div class="actions" id="actions"></div>
      <div id="content">
        <div id="preview"><p class="empty">Select a vendor on the left to preview its BOM.</p></div>
        <div class="guide-col" id="guide-col" style="display:none">
          <div class="guide-bar">
            <button id="guide-toggle" onclick="toggleGuide()">Hide walkthrough</button>
            <a id="guide-order-link" target="_blank" rel="noopener" style="display:none"></a>
          </div>
          <div class="guide" id="guide"></div>
        </div>
      </div>
    </section>
  </main>
</div>
<script>
// Ordering walkthrough: hand-maintained files next to this page,
// ordering-<vendor>-<n>.png (screenshot) + ordering-<vendor>-<n>.txt
// (caption). Either may exist alone; the walkthrough stops at the first n
// where neither exists.
const ORDER_GUIDE_MAX_STEPS = 12;
// Walkthrough file key per vendor (files are ordering-<key>-<n>.png/.txt).
const GUIDE_KEYS = {{pcb: "jlc"}};

function guideKey() {{ return GUIDE_KEYS[state.vendor] || state.vendor; }}

function loadImg(src) {{
  return new Promise(res => {{
    const i = new Image();
    i.onload = () => res(i);
    i.onerror = () => res(null);
    i.src = src;
  }});
}}

async function renderGuide() {{
  const div = document.getElementById("guide");
  const col = document.getElementById("guide-col");
  div.innerHTML = "";
  if (!state.vendor) {{ col.style.display = "none"; return; }}
  const vendor = guideKey();
  const selected = state.vendor;
  for (let n = 1; n <= ORDER_GUIDE_MAX_STEPS; n++) {{
    const [img, cap] = await Promise.all([
      loadImg("ordering-" + vendor + "-" + n + ".png"),
      fetch("ordering-" + vendor + "-" + n + ".txt")
        .then(r => r.ok ? r.text() : null).catch(() => null),
    ]);
    if (!img && !cap) break;
    if (state.vendor !== selected) return;  // switched vendors mid-load
    const step = document.createElement("div");
    step.className = "guide-step";
    const num = document.createElement("div");
    num.className = "step-num";
    num.textContent = n;
    step.appendChild(num);
    const body = document.createElement("div");
    body.className = "step-body";
    if (cap) {{
      const p = document.createElement("p");
      p.className = "step-cap";
      p.textContent = cap.trim();
      body.appendChild(p);
    }}
    if (img) body.appendChild(img);
    step.appendChild(body);
    div.appendChild(step);
  }}
  div.style.display = "flex";
  col.style.display = div.children.length ? "block" : "none";
  const toggle = document.getElementById("guide-toggle");
  toggle.textContent = "Hide walkthrough";
  div.classList.remove("collapsed");
  const orderLink = document.getElementById("guide-order-link");
  const ext = (ORDER_LINKS[state.vendor] || []).find(([, url]) => url.startsWith("http"));
  if (ext) {{
    orderLink.textContent = ext[0];
    orderLink.href = ext[1];
    orderLink.style.display = "inline-block";
  }} else {{
    orderLink.style.display = "none";
  }}
}}

function toggleGuide() {{
  const div = document.getElementById("guide");
  const toggle = document.getElementById("guide-toggle");
  const collapsed = div.classList.toggle("collapsed");
  toggle.textContent = collapsed ? "Show walkthrough" : "Hide walkthrough";
}}

const MANIFEST = {manifest};
const OPTIONAL_EXTRAS = {optional_extras};
const ROOT = "{root}";
const VENDOR_LABELS = {{mouser: "Mouser", mcmaster: "McMaster-Carr", sendcutsend: "SendCutSend",
  digikey: "DigiKey", pcb: "PCBs", printed: "3D Printed"}};
const PRICE_NAMES = {{mouser: "Mouser", mcmaster: "McMaster-Carr", sendcutsend: "SendCutSend",
  digikey: "Digi-Key", assembly: "In-House Assembly", pcb: "PCB Fabrication"}};

const ORDER_LINKS = {{
  mouser: [["Upload at the Mouser BOM Tool \\u2197", "https://www.mouser.com/bom/"]],
  digikey: [["Upload at DigiKey Lists \\u2197", "https://www.digikey.com/en/mylists/"]],
  mcmaster: [["Open McMaster-Carr order page \\u2197", "https://www.mcmaster.com/order"]],
  sendcutsend: [["Order parts at SendCutSend \\u2197", "https://sendcutsend.com/"]],
  pcb: [["View boards in PCB Tool \\u2197", "../PCB-Tool/pcb-tool.html"],
        ["Order PCBs at JLCPCB \\u2197", "https://jlcpcb.com/"]],
}};

// Paste-to-import targets for the copy buttons (no anonymous cart URLs exist).
const IMPORT_URLS = {{mouser: "https://www.mouser.com/bom/", mcmaster: "https://www.mcmaster.com/order"}};
// Maintainer-created shared carts, looked up per chassis+rev from
// shared-carts.json next to this page (committed by hand, not generated).
const SHARED_CART_LABELS = {{
  mouser: "Open ready-made Mouser cart \\u2197",
  sendcutsend: "Open ready-made SendCutSend cart \\u2197",
  digikey: "Open shared DigiKey list \\u2197",
}};

let state = {{chassis: null, rev: null, variant: "base", spares: "none", addons: [], vendor: null, subassembly: "all", view: "home"}};
let subDoc = null;  // Subassembly_Pricing.json for the current chassis/rev/variant
const subDocCache = {{}};
let sharedCarts = null;  // null until fetched; {{}} when the file is absent
let previewRows = null, previewKey = null;  // parsed CSV of the current preview

function releases() {{
  // Chassis releases with vendor BOMs, plus boardless chassis whose content
  // is only mech parts (the parts live on separate mech manifest entries).
  const mechRevs = new Set(Object.values(MANIFEST).filter(e => e.mech)
    .map(e => e.chassis + "|" + e.rev));
  return Object.values(MANIFEST).filter(e => !e.board && !e.mech && e.artifacts &&
    (e.artifacts.vendor_boms || mechRevs.has(e.chassis + "|" + e.rev)));
}}

function fill(sel, values, current) {{
  sel.innerHTML = "";
  for (const v of values) {{
    const o = document.createElement("option");
    o.value = v; o.textContent = v;
    if (v === current) o.selected = true;
    sel.appendChild(o);
  }}
}}

function current() {{
  return releases().find(e => e.chassis === state.chassis && e.rev === state.rev);
}}

async function loadSharedCarts() {{
  if (sharedCarts !== null) return sharedCarts;  // fetched once, then cached
  try {{
    const r = await fetch("shared-carts.json");
    sharedCarts = r.ok ? await r.json() : {{}};
  }} catch (err) {{ sharedCarts = {{}}; }}
  return sharedCarts;
}}

function sharedCartButtons(actions) {{
  const byVendor = (((sharedCarts || {{}})[state.chassis]) || {{}})[state.rev] || null;
  if (!byVendor) return;  // no entry for this chassis/rev: stay silent
  for (const [v, label] of Object.entries(SHARED_CART_LABELS)) {{
    const url = byVendor[v];
    if (!url) continue;
    const a = document.createElement("a");
    a.className = "cart";
    a.href = url;
    a.target = "_blank"; a.rel = "noopener";
    a.textContent = label;
    actions.appendChild(a);
  }}
}}

function init() {{
  const rel = releases();
  if (!rel.length) {{
    document.getElementById("meta").textContent = "No chassis BOM exports yet - run: hwrelease update";
    return;
  }}
  const params = new URLSearchParams(location.search);
  const h = location.hash.slice(1);
  state.view = params.get("view") === "home" ? "home" :
    (params.get("view") === "results" || params.has("variant") || VENDOR_LABELS[h] ? "results" : "home");
  loadSharedCarts().then(() => renderVendors());
  state.chassis = state.chassis || rel[0].chassis;
  fill(document.getElementById("chassis"), [...new Set(rel.map(e => e.chassis))].sort(), state.chassis);
  onChassis();
  setView(state.view, false);
  const config = params.get("config");
  if (config) {{
    try {{
      restoreConfigCode(config);
      document.getElementById("config-code-help").textContent = "Restored: " + currentConfigCode();
      setView("results", false);
    }} catch (error) {{ document.getElementById("config-code-help").textContent = error.message; }}
  }}
  if (VENDOR_LABELS[h]) {{
    state.vendor = h;
    renderVendors();
    renderGuide();
    renderPreview();
  }}
}}

window.addEventListener("hashchange", () => {{
  const h = location.hash.slice(1);
  if (VENDOR_LABELS[h] && h !== state.vendor) {{
    state.vendor = h;
    state.subassembly = "all";
    document.getElementById("subassembly").value = "all";
    renderVendors();
    renderGuide();
    renderPreview();
    setView("results");
  }}
}});

window.addEventListener("popstate", () => {{
  const view = new URLSearchParams(location.search).get("view");
  setView(view === "results" ? "results" : "home", false);
}});

function onChassis() {{
  state.chassis = document.getElementById("chassis").value;
  const rel = releases().filter(e => e.chassis === state.chassis);
  const revs = [...new Set(rel.map(e => e.rev))].sort();
  state.rev = revs[revs.length - 1];  // default to the newest revision
  fill(document.getElementById("rev"), revs, state.rev);
  onRev();
}}

function buildOptionData() {{
  const artifacts = (current() || {{}}).artifacts || {{}};
  return {{
    schema: artifacts.build_options || {{}},
    variants: artifacts.build_variant_options || {{}},
    defaultName: artifacts.default_build_variant || "",
  }};
}}

function optionsForVariant(name, data) {{
  const key = name === "base" ? data.defaultName : name;
  return data.variants[key] || null;
}}

function selectBuildOption(group, value) {{
  const data = buildOptionData();
  const desired = {{...(currentBuildOptions() || {{}}), [group]: value}};
  const candidates = ["base"].concat(Object.keys((current().artifacts || {{}}).builds || {{}}));
  const exact = name => {{
    const options = optionsForVariant(name, data);
    return options && Object.entries(desired).every(([key, val]) => options[key] === val);
  }};
  let chosen = candidates.find(exact);
  if (!chosen) chosen = candidates.find(name => {{
    const options = optionsForVariant(name, data);
    return options && options[group] === value &&
      (!desired.scope || options.scope === desired.scope);
  }});
  if (!chosen) return;
  state.variant = chosen;
  onVariant();
}}

function currentBuildOptions() {{
  const data = buildOptionData();
  return optionsForVariant(state.variant, data);
}}

function renderBuildOptions() {{
  const baseContainer = document.getElementById("build-options");
  const powerContainer = document.getElementById("power-options");
  const data = buildOptionData();
  const options = currentBuildOptions();
  baseContainer.innerHTML = "";
  powerContainer.innerHTML = "";
  if (!options) return;
  const steps = {{scope: 1, io: 2, igbt: 4, capacitor: 5}};
  const ordered = Object.entries(data.schema).sort((left, right) =>
    (steps[left[0]] || 4) - (steps[right[0]] || 4));
  for (const [group, config] of ordered) {{
    if (!(group in options)) continue;
    const container = steps[group] >= 4 ? powerContainer : baseContainer;
    const wrapper = document.createElement("div");
    wrapper.className = "sel config-step";
    const step = document.createElement("span");
    step.className = "step-num";
    step.textContent = steps[group] || 4;
    wrapper.appendChild(step);
    const label = document.createElement("label");
    label.textContent = config.label || group;
    const select = document.createElement("select");
    for (const [value, text] of Object.entries(config.choices || {{}})) {{
      const option = document.createElement("option");
      option.value = value;
      option.textContent = text;
      select.appendChild(option);
    }}
    for (const [value, text] of Object.entries(config.unavailable_choices || {{}})) {{
      const option = document.createElement("option");
      option.value = value;
      option.textContent = text;
      option.disabled = true;
      select.appendChild(option);
    }}
    select.value = options[group];
    select.onchange = () => selectBuildOption(group, select.value);
    wrapper.appendChild(label);
    wrapper.appendChild(select);
    container.appendChild(wrapper);
  }}
}}

function buildForOptions(selected) {{
  const data = buildOptionData();
  const candidates = ["base"].concat(Object.keys((current().artifacts || {{}}).builds || {{}}));
  return candidates.find(name => {{
    const options = optionsForVariant(name, data);
    return options && Object.entries(selected).every(([key, value]) => options[key] === value);
  }});
}}

function toggleConfigAddon(code, enabled) {{
  state.addons = state.addons.filter(item => item !== code);
  if (enabled) state.addons.push(code);
  state.addons.sort();
  const extra = OPTIONAL_EXTRAS.find(item => item.code === code && item.chassis === state.chassis);
  if (extra && extra.build_suffix) {{
    const data = buildOptionData();
    const currentName = state.variant === "base" ? data.defaultName : state.variant;
    const suffix = "-" + extra.build_suffix;
    if (enabled) state.variant = currentName + suffix;
    else if (currentName.endsWith(suffix))
      state.variant = currentName.slice(0, -suffix.length) || "base";
  }}
  onVariant();
}}

function extraCompatible(extra, options) {{
  if (extra.compatible_scopes && !extra.compatible_scopes.includes(options.scope)) return false;
  return !(extra.incompatible_scopes || []).includes(options.scope);
}}

function extraCompatibilityLabel(extra) {{
  const labels = {{control: "Control module only", inverter: "Full inverter only"}};
  const compatible = ["control", "inverter"].filter(scope => extraCompatible(extra, {{scope}}));
  return compatible.length === 1 ? labels[compatible[0]] : "";
}}

function renderOptionalExtras() {{
  const container = document.getElementById("optional-extras");
  const selectedOptions = currentBuildOptions() || {{}};
  const extras = OPTIONAL_EXTRAS.filter(extra =>
    extra.chassis === state.chassis && extraCompatible(extra, selectedOptions) &&
    (extra.available === true || (extra.status || "").toLowerCase() === "released"));
  state.addons = state.addons.filter(code => extras.some(extra =>
    extra.code === code && extraCompatible(extra, selectedOptions) &&
    (!extra.build_suffix || state.variant.endsWith("-" + extra.build_suffix)) &&
    (extra.available === true || (extra.status || "").toLowerCase() === "released")));
  for (const extra of extras) {{
    const available = extraCompatible(extra, selectedOptions) &&
      (extra.available === true || (extra.status || "").toLowerCase() === "released");
    if (available && extra.build_suffix && state.variant.endsWith("-" + extra.build_suffix) &&
        !state.addons.includes(extra.code))
      state.addons.push(extra.code);
  }}
  state.addons.sort();
  if (!extras.length) {{ container.innerHTML = ""; return; }}
  let html = '<div class="extras config-step"><span class="step-num">3</span>' +
    '<div class="extras-body"><label class="extras-title">Optional add-ons</label><div class="extra-list">';
  for (const extra of extras) {{
    const released = extra.available === true || (extra.status || "").toLowerCase() === "released";
    const available = extraCompatible(extra, selectedOptions) && released;
    const statusClass = (extra.status || "").toLowerCase() === "in development" ? " is-development" : "";
    html += '<div class="extra-row' + (available ? "" : " is-disabled") + '">' +
      '<label class="extra-choice"><input type="checkbox" data-addon="' + (extra.code || "") + '"' +
      (state.addons.includes(extra.code) ? " checked" : "") + (available ? "" : " disabled") + '>' +
      '<span class="extra-copy"><span class="extra-name">' + extra.name + '</span>' +
      '<span class="extra-compatibility">' + extraCompatibilityLabel(extra) + '</span></span></label>' +
      '<div class="extra-actions">';
    if (extra.status)
      html += '<span class="extra-status' + statusClass + '">' + extra.status + '</span>';
    if (extra.part_number)
      html += '<a href="../PCB-Tool/pcb-tool.html#' + extra.part_number + '">PCB details ↗</a>';
    html += '</div></div>';
  }}
  container.innerHTML = html + "</div></div></div>";
  for (const input of container.querySelectorAll("[data-addon]"))
    input.onchange = () => toggleConfigAddon(input.dataset.addon, input.checked);
}}

function availableSpares() {{
  return availableSparesFor(state.variant);
}}

function renderSparesOptions() {{
  const tiers = availableSpares();
  if (!tiers.includes(state.spares)) state.spares = "none";
  const select = document.getElementById("spares");
  fill(select, ["none"].concat(tiers), state.spares);
  for (const option of select.options)
    option.textContent = option.value === "none" ? "None" :
      option.value[0].toUpperCase() + option.value.slice(1);
  document.getElementById("spares-wrap").style.display = tiers.length ? "flex" : "none";
}}

function renderStepNumbers() {{
  let number = 1;
  for (const row of document.querySelectorAll(".configurator .config-step")) {{
    if (getComputedStyle(row).display === "none") continue;
    const badge = row.querySelector(".step-num");
    if (badge) badge.textContent = number++;
  }}
}}

function onRev() {{
  state.rev = document.getElementById("rev").value;
  const artifacts = current().artifacts || {{}};
  const builds = Object.keys(artifacts.builds || {{}});
  const params = new URLSearchParams(location.search);
  const requested = params.get("variant");
  state.variant = ["base"].concat(builds).includes(requested) ? requested : "base";
  state.spares = params.get("spares") || "none";
  renderOptionalExtras();
  onVariant();
}}

function setView(view, push = true) {{
  state.view = view === "results" ? "results" : "home";
  document.body.classList.toggle("config-home", state.view === "home");
  const url = new URL(location.href);
  url.searchParams.set("view", state.view);
  if (push) history.pushState(null, "", url);
  else history.replaceState(null, "", url);
}}

function showResults() {{
  if (!currentConfigCode()) return;
  setView("results");
}}

function showConfiguration() {{
  setView("home");
}}

function updateShareURL() {{
  const url = new URL(location.href);
  url.searchParams.delete("config");
  url.searchParams.set("view", state.view);
  if (state.variant === "base") url.searchParams.delete("variant");
  else url.searchParams.set("variant", state.variant);
  if (state.spares === "none") url.searchParams.delete("spares");
  else url.searchParams.set("spares", state.spares);
  history.replaceState(null, "", url);
}}

function onVariant() {{
  updateShareURL();
  state.vendor = null;
  state.subassembly = "all";
  renderBuildOptions();
  renderSparesOptions();
  renderOptionalExtras();
  renderStepNumbers();
  renderVendors();
  renderGuide();
  loadSubassemblies();
  document.getElementById("preview").innerHTML =
    '<p class="empty">Select a vendor on the left to preview its BOM.</p>';
}}

function onSpares() {{
  state.spares = document.getElementById("spares").value;
  updateShareURL();
  state.vendor = null;
  state.subassembly = "all";
  renderVendors();
  renderGuide();
  loadSubassemblies();
  document.getElementById("preview").innerHTML =
    '<p class="empty">Select a vendor on the left to preview its BOM.</p>';
}}

function selectedPriceKey() {{
  if (state.spares === "none") return state.variant;
  return state.variant === "base" ? state.spares : state.variant + ":" + state.spares;
}}

const CONFIG_FAMILY = "OVV7C2";
const SPARE_CODES = {{none: "SPRN", standard: "SPRS", generous: "SPRG"}};

function optionCode(data, group, value) {{
  const codes = (data.schema[group] || {{}}).codes || {{}};
  const token = codes[value];
  if (!token) throw new Error("No configuration code is registered for " + group + "=" + value);
  return token;
}}

function optionValueForCode(data, group, token) {{
  const codes = (data.schema[group] || {{}}).codes || {{}};
  const match = Object.entries(codes).find(([, value]) => value === token);
  if (!match) throw new Error("Unknown " + group + " token: " + token);
  return match[0];
}}

function currentConfigCode() {{
  const data = buildOptionData();
  const options = currentBuildOptions();
  if (!options || !data.schema.scope) return "";
  const parts = [CONFIG_FAMILY, optionCode(data, "scope", options.scope)];
  for (const group of ["io", "igbt", "capacitor"])
    if (group in options) parts.push(optionCode(data, group, options[group]));
  parts.push(SPARE_CODES[state.spares] || "SPRN");
  return parts.join("-") + state.addons.slice().sort().map(code => "+" + code).join("");
}}

function renderConfigCode() {{
  const code = currentConfigCode();
  const section = document.getElementById("config-code-section");
  section.style.display = code ? "block" : "none";
  const input = document.getElementById("config-code");
  if (document.activeElement !== input) input.value = code;
  document.getElementById("result-config-code").textContent = code;
  document.getElementById("view-results").disabled = !code;
}}

async function copyConfigCode(button) {{
  const code = currentConfigCode();
  if (!code) return;
  await navigator.clipboard.writeText(code);
  if (button) {{
    button.textContent = "Copied!";
    setTimeout(() => button.textContent = "Copy code", 1500);
  }} else document.getElementById("config-code-help").textContent = "Copied: " + code;
}}

function availableSparesFor(variant) {{
  const artifacts = (current() || {{}}).artifacts || {{}};
  if (variant === "base") return Object.keys(artifacts.variants || {{}});
  return Object.keys((artifacts.build_spares || {{}})[variant] || {{}});
}}

function restoreConfigCode(raw) {{
  const data = buildOptionData();
  if (!data.schema.scope) throw new Error("This release does not support configuration codes.");
  const normalized = raw.trim().replace(/\\s+/g, "").replace(/_/g, "-").toUpperCase();
  const segments = normalized.split("+");
  const tokens = segments.shift().split("-");
  if (tokens[0] !== CONFIG_FAMILY) throw new Error("Expected configuration family " + CONFIG_FAMILY);
  const selected = {{scope: optionValueForCode(data, "scope", tokens[1] || "")}};
  const fields = selected.scope === "control" ? ["io", "spares"] : ["io", "igbt", "capacitor", "spares"];
  let index = 2;
  let spares = "none";
  for (const group of fields) {{
    const token = tokens[index++];
    if (!token) throw new Error("Configuration is missing the " + group + " field.");
    if (group === "spares") {{
      const match = Object.entries(SPARE_CODES).find(([, code]) => code === token);
      if (!match) throw new Error("Unknown spares token: " + token);
      spares = match[0];
    }} else selected[group] = optionValueForCode(data, group, token);
  }}
  if (index !== tokens.length) throw new Error("Unexpected trailing configuration field: " + tokens[index]);
  let build = buildForOptions(selected);
  if (!build) throw new Error("That option combination is not available in this release.");
  const addons = [];
  for (const code of segments) {{
    if (!code) throw new Error("Empty add-on suffix.");
    if (addons.includes(code)) throw new Error("Duplicate add-on: " + code);
    const extra = OPTIONAL_EXTRAS.find(item => item.code === code && item.chassis === state.chassis);
    if (!extra) throw new Error("Unknown add-on: " + code);
    if (extra.compatible_scopes && !extra.compatible_scopes.includes(selected.scope))
      throw new Error(code + " is not compatible with the selected assembly scope.");
    if ((extra.incompatible_scopes || []).includes(selected.scope))
      throw new Error(code + " is incompatible with the native C2 power stage.");
    if (extra.available !== true && (extra.status || "").toLowerCase() !== "released")
      throw new Error(code + " is not available in this release.");
    if (extra.build_suffix) build += "-" + extra.build_suffix;
    addons.push(code);
  }}
  if (spares !== "none" && !availableSparesFor(build).includes(spares))
    throw new Error("The " + spares + " spares policy is not available for " + build + ".");
  state.variant = build;
  state.spares = spares;
  state.addons = addons.sort();
  onVariant();
}}

function applyConfigCode() {{
  const help = document.getElementById("config-code-help");
  try {{
    restoreConfigCode(document.getElementById("config-code").value);
    help.textContent = "Restored: " + currentConfigCode();
    showResults();
  }} catch (error) {{ help.textContent = error.message; }}
}}

function boms() {{
  const a = (current() || {{}}).artifacts || {{}};
  if (state.spares !== "none") {{
    if (state.variant === "base") return (a.variants || {{}})[state.spares] || {{}};
    return ((a.build_spares || {{}})[state.variant] || {{}})[state.spares] || {{}};
  }}
  if (state.variant === "base") return a.vendor_boms || {{}};
  return (a.builds || {{}})[state.variant] || {{}};
}}

// Per-subassembly pricing mirrors the selected build and optional spares tier.
function subassemblyPath() {{
  const sp = (current() || {{}}).artifacts.subassembly_pricing || null;
  if (!sp) return null;
  if (state.spares !== "none") {{
    if (state.variant === "base") return (sp.tiers || {{}})[state.spares] || null;
    return ((sp.build_tiers || {{}})[state.variant] || {{}})[state.spares] || null;
  }}
  if (state.variant === "base") return sp.base || null;
  return (sp.builds || {{}})[state.variant] || null;
}}

async function loadSubassemblies() {{
  const key = state.chassis + "|" + state.rev + "|" + selectedPriceKey();
  subDoc = null;
  renderSubOptions();
  const path = subassemblyPath();
  if (!path) return;
  const e = current();
  const url = ROOT + e.dir + "/" + path;
  let doc = subDocCache[url];
  if (doc === undefined) {{
    try {{
      const r = await fetch(url);
      doc = r.ok ? await r.json() : null;
    }} catch (err) {{ doc = null; }}
    subDocCache[url] = doc;
  }}
  if (key !== state.chassis + "|" + state.rev + "|" + selectedPriceKey()) return;  // changed mid-fetch
  subDoc = doc;
  renderSubOptions();
  renderVendors();
}}

function renderSubOptions() {{
  const sel = document.getElementById("subassembly");
  sel.innerHTML = "";
  if (!subDoc) {{
    // Releases exported before per-subassembly pricing have no JSON yet.
    const o = document.createElement("option");
    o.value = "all";
    o.textContent = "All together (no per-board data yet)";
    o.disabled = true;
    o.selected = true;
    sel.appendChild(o);
    return;
  }}
  const all = document.createElement("option");
  all.value = "all";
  all.textContent = "All together — $" + subDoc.total;
  sel.appendChild(all);
  for (const [slug, sub] of Object.entries(subDoc.subassemblies || {{}})) {{
    const o = document.createElement("option");
    o.value = slug;
    o.textContent = sub.name + " — $" + sub.total;
    sel.appendChild(o);
  }}
  sel.value = state.subassembly;
}}

function onSubassembly() {{
  state.subassembly = document.getElementById("subassembly").value;
  renderVendors();
  renderPreview();
}}

function renderPreview() {{
  if (state.subassembly !== "all") {{ renderSubassembly(); return; }}
  loadPreview();
}}

function renderSubassembly() {{
  const div = document.getElementById("preview");
  const sub = subDoc && (subDoc.subassemblies || {{}})[state.subassembly];
  if (!sub) {{ div.innerHTML = '<p class="empty">No pricing data for this subassembly.</p>'; return; }}
  const mouserOnly = state.vendor === "mouser";
  const allLines = sub.lines || [];
  const lines = mouserOnly ? allLines.filter(line => line.vendor === "mouser") : allLines;
  const total = mouserOnly ? ((sub.vendors || {{}}).mouser || "0.00") : sub.total;
  let html = "<h3>" + sub.name + (mouserOnly ? " — Mouser" : "") + " — $" + total + "</h3>";
  const vendorChips = Object.entries(sub.vendors || {{}})
    .filter(([vendor]) => !mouserOnly || vendor === "mouser");
  if (vendorChips.length) {{
    html += '<div class="chips">';
    for (const [v, amt] of vendorChips)
      html += '<span class="chip">' + (PRICE_NAMES[v] || v) + " <strong>$" + amt + "</strong></span>";
    html += "</div>";
  }}
  if (!lines.length) {{
    div.innerHTML = html + '<p class="empty">No Mouser parts are used in this subassembly.</p>';
    return;
  }}
  const nUnpriced = lines.filter(l => l.unit == null).length;
  html += '<p class="meta">Prices assume ordering only this subassembly: pack sizes are ' +
    "rounded up per subassembly, so the subassemblies can add up to more than the " +
    "whole-BOM estimate." +
    (nUnpriced ? " " + nUnpriced + " unpriced line" + (nUnpriced > 1 ? "s" : "") +
    " excluded." : "") + "</p>";
  html += "<table><thead><tr>" +
    "<th>Internal P/N</th><th>Description</th><th>Qty</th><th>Order Qty</th>" +
    "<th>Unit</th><th>Total</th><th>Vendor</th></tr></thead><tbody>";
  for (const l of lines) {{
    const unpriced = l.unit == null;
    html += "<tr" + (unpriced ? ' class="unpriced"' : "") + ">" +
      "<td>" + (l.pn || "") + "</td>" +
      "<td>" + (l.description || "") + "</td>" +
      "<td>" + l.qty + "</td>" +
      "<td>" + l.order_qty + "</td>" +
      "<td>" + (unpriced ? "—" : "$" + l.unit) + "</td>" +
      "<td>" + (unpriced ? "—" : "$" + l.total) + "</td>" +
      "<td>" + (PRICE_NAMES[l.vendor] || l.vendor) + (unpriced ? " (unpriced)" : "") + "</td>" +
      "</tr>";
  }}
  html += "</tbody></table>";
  div.innerHTML = html;

  // Per-vendor "copy for paste-import" buttons cover only this subassembly.
  const holder = document.createElement("div");
  holder.className = "sub-order";
  for (const v of (mouserOnly ? ["mouser"] : ["mouser", "mcmaster"])) {{
    const vendorLines = allLines.filter(l => l.vendor === v && (l.vendor_pn || "").trim());
    if (!vendorLines.length) continue;  // older pricing JSONs have no vendor_pn yet
    const delim = v === "mcmaster" ? "," : "\\t";
    const b = document.createElement("button");
    const label = "Copy " + PRICE_NAMES[v] + " order list (" + vendorLines.length + " lines)";
    b.textContent = label;
    b.onclick = async () => {{
      window.open(IMPORT_URLS[v], "_blank", "noopener");  // sync: popup blockers
      await navigator.clipboard.writeText(
        vendorLines.map(l => l.vendor_pn.trim() + delim + l.order_qty).join("\\n") + "\\n");
      b.textContent = "Copied!";
      setTimeout(() => b.textContent = label, 2000);
    }};
    holder.appendChild(b);
    const a = document.createElement("a");
    a.href = IMPORT_URLS[v];
    a.target = "_blank"; a.rel = "noopener";
    a.textContent = "Open " + (PRICE_NAMES[v] || v) + " import \\u2197";
    holder.appendChild(a);
  }}
  if (holder.children.length) div.insertBefore(holder, div.querySelector("table"));
}}

function orderListText(vendor, rows) {{
  // Paste format for the vendor's BOM import: "<pn><delim><qty>" per line.
  const h = rows[0].map(x => x.trim().toLowerCase());
  let pnCol, qtyCol, delim;
  if (vendor === "mouser") {{
    pnCol = h.indexOf("mouser part number"); qtyCol = h.indexOf("qty"); delim = "\\t";
  }} else if (vendor === "mcmaster") {{
    pnCol = h.indexOf("vendor p/n"); qtyCol = h.indexOf("order qty"); delim = ",";
  }} else return "";
  if (pnCol < 0 || qtyCol < 0) return "";
  const lines = rows.slice(1).filter(r => (r[pnCol] || "").trim());
  return lines.map(r => r[pnCol].trim() + delim + r[qtyCol]).join("\\n") +
         (lines.length ? "\\n" : "");
}}

async function copyOrderList(vendor, btn) {{
  // Open the import page synchronously so popup blockers see the user click.
  window.open(IMPORT_URLS[vendor], "_blank", "noopener");
  const key = state.chassis + "|" + state.rev + "|" + selectedPriceKey() + "|" + vendor;
  let rows = previewKey === key ? previewRows : null;
  if (!rows) {{
    const e = current();
    const map = boms();
    if (!e || !map[vendor]) return;
    const r = await fetch(ROOT + e.dir + "/" + map[vendor]);
    rows = parseCSV(await r.text());
  }}
  const text = orderListText(vendor, rows);
  const done = () => setTimeout(() => btn.textContent = "Copy order list", 2000);
  if (!text) {{ btn.textContent = "Nothing to copy"; done(); return; }}
  await navigator.clipboard.writeText(text);
  btn.textContent = "Copied!";
  done();
}}

function renderVendors() {{
  renderConfigCode();
  const e = current();
  const box = document.getElementById("vendors");
  box.innerHTML = "";
  const map = boms();
  const activeVendors = new Set();
  if (subDoc) {{
    for (const sub of Object.values(subDoc.subassemblies || {{}}))
      for (const line of sub.lines || []) activeVendors.add(line.vendor);
  }}
  const est = ((e.artifacts || {{}}).price_estimate) || {{}};
  const estVendors = est.vendors || {{}};
  const estVariants = est.variants || {{}};
  const priceKey = selectedPriceKey();
  const varVend = ((est.variant_vendors || {{}})[priceKey]) || null;
  const priceFor = key => priceKey === "base"
    ? estVendors[PRICE_NAMES[key]]
    : (varVend && varVend[key] !== undefined ? varVend[key] : "");
  let meta = "Chassis " + e.chassis + " · Rev " + e.rev + " · source tag <code>" + e.source_tag + "</code>" +
    (e.source_url ? ' · <a href="' + e.source_url + '" target="_blank" rel="noopener">source \\u2197</a>' : "");
  const varTotal = priceKey === "base" ? (est.total || estVariants.base) : estVariants[priceKey];
  document.getElementById("result-price").textContent = varTotal ?
    "Est. total (" + (est.qty || 1) + " unit" + ((est.qty || 1) > 1 ? "s" : "") +
    ", " + priceKey + "): $" + varTotal : "";
  document.getElementById("meta").innerHTML = meta;
  if (subDoc && state.vendor && !activeVendors.has(state.vendor)) {{
    state.vendor = null;
    document.getElementById("preview").innerHTML =
      '<p class="empty">Select a vendor on the left to preview its BOM.</p>';
  }}
  for (const [key, label] of Object.entries(VENDOR_LABELS)) {{
    if (subDoc && !activeVendors.has(key)) continue;
    if (!map[key] && !(key === "printed" && mechParts("3d_print").length)) continue;
    const b = document.createElement("button");
    b.className = "vn" + (state.vendor === key ? " active" : "");
    b.innerHTML = label + (priceFor(key) ? "<small>$" + priceFor(key) + "</small>" : "");
    b.onclick = () => {{
      state.vendor = key;
      if (key !== "mouser") {{
        state.subassembly = "all";
        document.getElementById("subassembly").value = "all";
      }}
      renderVendors();
      renderGuide();
      renderPreview();
    }};
    box.appendChild(b);
  }}
  const actions = document.getElementById("actions");
  actions.innerHTML = "";
  sharedCartButtons(actions);
  for (const [label, url] of (ORDER_LINKS[state.vendor] || [])) {{
    const a = document.createElement("a");
    a.href = url;
    a.target = "_blank"; a.rel = "noopener";
    a.textContent = label;
    actions.appendChild(a);
  }}
  if (state.vendor && map[state.vendor] && !(state.vendor === "mouser" && state.subassembly !== "all")) {{
    const a = document.createElement("a");
    a.className = "download";
    a.href = ROOT + e.dir + "/" + map[state.vendor];
    a.download = "";
    a.textContent = "Download CSV";
    actions.appendChild(a);
  }}
  if (state.vendor === "mouser" && map.mouser && state.subassembly === "all") {{
    // Paste the whole BOM into Mouser's Part List Import (pn<tab>qty lines).
    const b = document.createElement("button");
    b.textContent = "Copy order list";
    b.onclick = () => copyOrderList("mouser", b);
    actions.appendChild(b);
  }}
  if (state.vendor === "mcmaster" && map.mcmaster_paste) {{
    const b = document.createElement("button");
    b.textContent = "Copy order paste";
    b.onclick = async () => {{
      const r = await fetch(ROOT + e.dir + "/" + map.mcmaster_paste);
      await navigator.clipboard.writeText(await r.text());
      b.textContent = "Copied!";
      setTimeout(() => b.textContent = "Copy order paste", 2000);
    }};
    actions.appendChild(b);
  }}
}}

function parseCSV(text) {{
  const rows = []; let row = [], cur = "", q = false;
  for (let i = 0; i < text.length; i++) {{
    const c = text[i];
    if (q) {{
      if (c === '"') {{ if (text[i+1] === '"') {{ cur += '"'; i++; }} else q = false; }}
      else cur += c;
    }} else if (c === '"') q = true;
    else if (c === ",") {{ row.push(cur); cur = ""; }}
    else if (c === "\\n") {{ row.push(cur); rows.push(row); row = []; cur = ""; }}
    else if (c !== "\\r") cur += c;
  }}
  if (cur || row.length) {{ row.push(cur); rows.push(row); }}
  return rows;
}}

const includedPartCache = {{}};

async function selectedPartNumbers() {{
  const key = state.chassis + "|" + state.rev + "|" + selectedPriceKey();
  if (includedPartCache[key]) return includedPartCache[key];
  const e = current();
  const path = (boms() || {{}}).consolidated;
  if (!e || !path) return null;
  const response = await fetch(ROOT + e.dir + "/" + path);
  if (!response.ok) return null;
  const rows = parseCSV(await response.text());
  const indexes = ["Internal P/N", "Manufacturer Part No.", "Vendor P/N", "Description"]
    .map(name => rows[0].indexOf(name)).filter(index => index >= 0);
  const included = new Set();
  for (const row of rows.slice(1))
    for (const index of indexes)
      if (row[index]) included.add(row[index]);
  includedPartCache[key] = included;
  return included;
}}

async function loadPreview() {{
  const e = current();
  const map = boms();
  const div = document.getElementById("preview");
  if (!state.vendor) return;
  const selected = state.chassis + "|" + state.rev + "|" + selectedPriceKey() + "|" + state.vendor;
  if (state.vendor === "sendcutsend" || state.vendor === "printed") {{
    const included = await selectedPartNumbers();
    if (selected !== state.chassis + "|" + state.rev + "|" + selectedPriceKey() + "|" + state.vendor)
      return;
    const proc = state.vendor === "printed" ? "3d_print" : "laser_cut";
    div.innerHTML = mechCards(proc, included) ||
      '<p class="empty">No fabricated parts are used in this configuration.</p>';
    return;
  }}
  if (!map[state.vendor]) return;
  const r = await fetch(ROOT + e.dir + "/" + map[state.vendor]);
  const rows = parseCSV(await r.text());
  if (state.subassembly !== "all" ||
      selected !== state.chassis + "|" + state.rev + "|" + selectedPriceKey() + "|" + state.vendor)
    return;  // selection changed mid-fetch; leave the newer view in place
  previewRows = rows;
  previewKey = selected;
  // On the PCBs view, append fabrication and assembly downloads per board.
  let gerberFor = null, pcbaFor = null, notesFor = {{}}, stepFor = null;
  if (state.vendor === "pcb") {{
    gerberFor = {{}};
    pcbaFor = {{}};
    const release = current();
    for (const b of Object.values(MANIFEST)) {{
      if (b.board && b.source_tag === release.source_tag && b.artifacts) {{
        if (b.artifacts.gerber_zip)
          gerberFor[b.part_number] = ROOT + b.dir + "/" + b.artifacts.gerber_zip;
        pcbaFor[b.part_number] = {{
          zip: b.artifacts.pcba_zip ? ROOT + b.dir + "/" + b.artifacts.pcba_zip : null,
          bom: b.artifacts.assembly_bom ? ROOT + b.dir + "/" + b.artifacts.assembly_bom : null,
          placement: b.artifacts.placement_csv ? ROOT + b.dir + "/" + b.artifacts.placement_csv : null,
        }};
        const spec = b.artifacts.fab_spec;
        if (spec && (spec.notes || []).length)
          notesFor[b.part_number] = spec.notes.join(" ");
      }}
    }}
  }}
  // On the SendCutSend view, append a STEP download column per mech part row.
  if (state.vendor === "sendcutsend") {{
    stepFor = [];
    for (const p of Object.values(MANIFEST)) {{
      if (p.mech && p.chassis === state.chassis && p.rev === state.rev &&
          p.artifacts && p.artifacts.step)
        stepFor.push([p.part_number, ROOT + p.dir + "/" + p.artifacts.step]);
    }}
  }}
  let html = "<table><thead><tr>";
  for (const h of rows[0]) html += "<th>" + h + "</th>";
  if (gerberFor) html += "<th>Gerbers</th><th>PCBA</th><th>Notes</th>";
  if (stepFor) html += "<th>STEP</th>";
  html += "</tr></thead><tbody>";
  for (const row of rows.slice(1, 501)) {{
    html += "<tr>";
    for (const c of row) html += "<td>" + c + "</td>";
    if (gerberFor) {{
      const url = gerberFor[row[1]];
      html += "<td>" + (url ? '<a href="' + url + '" download>Download zip</a>' : "") + "</td>";
      const pcba = pcbaFor[row[1]] || {{}};
      const links = [];
      if (pcba.zip) links.push('<a href="' + pcba.zip + '" download>PCBA zip</a>');
      if (pcba.bom) links.push('<a href="' + pcba.bom + '" download>Assembly BOM</a>');
      if (pcba.placement) links.push('<a href="' + pcba.placement + '" download>Placement CPL</a>');
      html += '<td><div class="pcba-links">' + links.join("") + "</div></td>";
      html += "<td>" + (notesFor[row[1]] || "") + "</td>";
    }}
    if (stepFor) {{
      const hit = stepFor.find(([pn]) => row.includes(pn));
      html += "<td>" + (hit ? '<a href="' + hit[1] + '" download>Download STEP</a>' : "") + "</td>";
    }}
    html += "</tr>";
  }}
  html += "</tbody></table>";
  if (rows.length > 501) html += '<p class="meta">Showing 500 of ' + (rows.length - 1) + " rows.</p>";
  div.innerHTML = html;
}}

function includedPartMatches(included, partNumber, partName = "") {{
  const normalized = value => value.toLowerCase().replace(/[^a-z0-9]/g, "");
  const names = [partNumber];
  if (partName) names.push(partName);
  for (const name of names) {{
    const bare = normalized(name.replace(/^HW-[A-Z0-9]+-/, ""));
    for (const value of included) {{
      const candidate = normalized(value);
      if (candidate === normalized(name) || candidate.endsWith(bare)) return true;
    }}
  }}
  return false;
}}

function mechParts(proc, included = null) {{
  // proc: "laser_cut" | "3d_print" | null (all)
  return Object.values(MANIFEST).filter(x => {{
    if (!x.mech || x.chassis !== state.chassis || x.rev !== state.rev) return false;
    if (included && !includedPartMatches(included, x.part_number,
        (x.artifacts.info_fields || {{}}).PartName || "")) return false;
    if (!proc) return true;
    const p = (x.artifacts.fab_spec || {{}}).process ||
              (x.artifacts.info_fields || {{}}).Process || "";
    const is3d = p === "3d_print" || p === "3D Printing" ||
                 x.part_number.includes("-PRINTED-");
    return proc === "3d_print" ? is3d : !is3d;
  }});
}}

function mechCards(proc, included = null) {{
  const parts = mechParts(proc, included);
  if (!parts.length) return "";
  let html = '<div class="mech-cards">';
  for (const p of parts) {{
    const a = p.artifacts || {{}};
    const f = a.info_fields || {{}};
    const spec = a.fab_spec || {{}};
    const services = spec.services || {{}};
    const base = ROOT + p.dir + "/";
    html += '<div class="mech-card">';
    if (a.image) html += '<img src="' + base + a.image + '" alt="' + p.part_number + '">';
    html += "<h4>" + p.part_number + "</h4>";
    const bits = [];
    if (f.Qty) bits.push("Qty " + f.Qty);
    const mat = spec.material || a.material || f.Material;
    if (mat) bits.push(mat);
    if (spec.thickness_mm || f.Thickness_mm) bits.push((spec.thickness_mm || f.Thickness_mm) + " mm");
    if (spec.process) bits.push(spec.process);
    else if (f.Process) bits.push(f.Process);
    if (bits.length) html += '<div class="mech-meta">' + bits.join(" · ") + "</div>";
    const svc = [];
    for (const [name, val] of Object.entries(services)) {{
      if (val === true) svc.push(name);
      else if (Array.isArray(val))
        for (const item of val)
          svc.push(name + ": " + (typeof item === "string" ? item :
            (item.thread || item.for || "") + " - " + (item.holes || "")));
    }}
    if (svc.length) html += "<ul>" + svc.map(s => "<li>" + s + "</li>").join("") + "</ul>";
    const notes = spec.notes || [];
    if (notes.length) html += '<div class="mech-notes">' + notes.join(" ") + "</div>";
    html += '<div class="mech-links">';
    if (a.stl) html += '<a href="stl-viewer.html?file=' + ROOT + p.dir + "/" + a.stl +
                       '" target="_blank" rel="noopener">3D view \\u2197</a>';
    if (a.step) html += '<a href="' + base + a.step + '" download>STEP</a>';
    if (f.UnitPrice) html += "<span>$" + f.UnitPrice + " ea</span>";
    html += "</div></div>";
  }}
  return html + "</div>";
}}

init();
</script>
</body>
</html>
"""


def render_bom_tool_html(manifest: Dict[str, dict], root: str = _ROOT,
                         optional_extras=None) -> str:
    data = json.dumps(manifest, sort_keys=True)
    extras = json.dumps(list(optional_extras or []), sort_keys=True)
    return _BOM_PAGE.format(root=root, manifest=data, optional_extras=extras)


def build_viewer(manifest_path: Optional[Path] = None,
                 out_path: Optional[Path] = None) -> int:
    manifest_path = manifest_path or core.MANIFEST_PATH
    out_path = out_path or core.REPO_ROOT / VIEWER_REL
    manifest = core.load_manifest(manifest_path)
    if not manifest:
        print("Manifest is empty - run: hwrelease update")
        return 1
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(render_viewer_html(manifest))
    print(f"Wrote {out_path.relative_to(core.REPO_ROOT)} "
          f"({sum(1 for e in manifest.values() if 'board' in e)} board revision(s))")
    bom_path = out_path.parent.parent / "BOM-Tool" / "bom-tool.html"
    bom_path.parent.mkdir(parents=True, exist_ok=True)
    optional_extras = core.load_products().get("optional_extras", [])
    bom_path.write_text(render_bom_tool_html(manifest, optional_extras=optional_extras))
    print(f"Wrote {bom_path.relative_to(core.REPO_ROOT)} "
          f"({sum(1 for e in manifest.values() if 'board' not in e and 'mech' not in e)} chassis release(s))")
    return 0
