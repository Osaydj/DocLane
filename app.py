from __future__ import annotations

import html
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

import core
from rc_fields import FIELD_ORDER, fields_csv_bytes, fields_json_bytes

st.set_page_config(page_title="DocLane · PDF & OCR tools", page_icon="📄", layout="wide",
                   initial_sidebar_state="collapsed")

BLUE = "#2F5BFF"
MAX_BATCH_FILES = 10
MAX_BATCH_TOTAL_MB = 150
MAX_PREVIEW_FILE_MB = 40

st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
:root { --blue:#2F5BFF; --blue-dark:#1F44D6; --blue-soft:#EEF2FF; --ink:#111827; --text:#374151; --muted:#6B7280; --line:#E5E7EF; --bg:#F6F7FB; }
html, body, [data-testid="stAppViewContainer"], [data-testid="stMarkdownContainer"] { font-family:Inter, ui-sans-serif, system-ui, sans-serif; }
[data-testid="stAppViewContainer"] { background:var(--bg); color:var(--ink); }
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"], [data-testid="collapsedControl"] { display:none !important; }
[data-testid="stHeader"] { background:transparent; height:0; }
[data-testid="stToolbar"], [data-testid="stDecoration"], #MainMenu, footer { visibility:hidden; height:0; }
.block-container { max-width:1240px; padding-top:0 !important; padding-bottom:3rem; }

.dl-top { display:flex; align-items:center; gap:1rem; padding:1rem 0; border-bottom:1px solid var(--line); margin-bottom:1.6rem; flex-wrap:wrap; }
.dl-brand { display:flex; align-items:center; gap:.6rem; font-weight:800; font-size:1.15rem; color:var(--ink) !important; text-decoration:none !important; }
.dl-mark { width:34px; height:34px; border-radius:9px; background:var(--blue); color:#fff; display:grid; place-items:center; font-size:.8rem; font-weight:800; }
.dl-tag { color:var(--muted); font-size:.85rem; }
.dl-status { margin-left:auto; display:flex; align-items:center; gap:.45rem; font-size:.82rem; color:var(--text); }
.dl-dot { width:8px; height:8px; border-radius:50%; background:#16A34A; display:inline-block; }
.dl-dot.off { background:#DC2626; }

.dl-chip { display:inline-block; padding:.35rem .75rem; border-radius:999px; background:var(--blue-soft); color:var(--blue); font-size:.8rem; font-weight:700; margin-bottom:.9rem; }
h1.dl-h1, .dl-h1 { font-family:Inter, sans-serif !important; font-size:clamp(2.2rem,4.6vw,3.4rem) !important; line-height:1.04 !important; letter-spacing:-.035em; font-weight:800 !important; color:#111827 !important; margin:0 0 1rem; padding:0 !important; }
.dl-h1 .dl-accent { color:var(--blue) !important; }
.dl-numlist { display:flex; flex-direction:column; gap:.4rem; margin:.25rem 0 1rem; }
.dl-numchg { display:flex; align-items:center; gap:.6rem; padding:.55rem .8rem; background:#fff; border:1px solid #E5E7EB; border-radius:10px; font-size:.92rem; }
.dl-numchg .dl-ctx { color:#6B7280; flex:1; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
.dl-numchg .dl-old { background:#FEE2E2; color:#B91C1C; padding:.1rem .45rem; border-radius:6px; text-decoration:line-through; font-family:'JetBrains Mono',monospace; }
.dl-numchg .dl-new { background:#DCFCE7; color:#166534; padding:.1rem .45rem; border-radius:6px; font-weight:700; font-family:'JetBrains Mono',monospace; }
.dl-numchg .dl-arrow { color:#9CA3AF; }
[class*="st-key-sticky_"] { position:sticky; top:1rem; z-index:2; }
[data-testid="stHeaderActionElements"] { display:none !important; }
h1.dl-tool-title { font-family:Inter, sans-serif !important; font-weight:800 !important; padding:0 !important; }
.dl-lead { font-size:1.1rem; line-height:1.6; color:#4B5563; margin:0 0 1.3rem; max-width:560px; }
.dl-h2 { font-size:2rem; font-weight:800; letter-spacing:-.03em; color:var(--ink); margin:2.4rem 0 .4rem; }
.dl-sub { color:var(--muted); font-size:.95rem; margin-bottom:.6rem; }

.dl-card-top { display:flex; justify-content:space-between; align-items:center; margin-bottom:.7rem; }
.dl-icon { width:42px; height:42px; border-radius:11px; display:grid; place-items:center; }
.dl-badge { padding:.2rem .55rem; border-radius:999px; font-size:.7rem; font-weight:700; }
.dl-badge.hot { background:#FEF3C7; color:#92400E; }
.dl-badge.soon { background:#F3F4F6; color:#6B7280; }
.dl-card-name { font-size:1.05rem; font-weight:700; color:var(--ink); margin-bottom:.25rem; }
.dl-card-desc { font-size:.88rem; color:var(--muted); line-height:1.45; min-height:2.6em; }

.dl-tool-eyebrow { color:var(--blue); font-size:.75rem; font-weight:800; letter-spacing:.08em; text-transform:uppercase; margin:.4rem 0 .3rem; }
.dl-tool-title { font-size:2.3rem; font-weight:800; letter-spacing:-.03em; color:var(--ink); margin:0 0 .4rem; }
.dl-tool-desc { color:#4B5563; font-size:1rem; line-height:1.6; max-width:760px; margin-bottom:1rem; }
.dl-label { font-size:.85rem; font-weight:700; color:var(--text); margin:.2rem 0 .3rem; }

.dl-result { background:#ECFDF5; border:1px solid #A7F3D0; border-radius:14px; padding:1rem 1.2rem; margin:1rem 0; }
.dl-result b { color:#065F46; font-size:1.05rem; }
.dl-result div { color:#047857; font-size:.9rem; margin-top:.2rem; }
.dl-signal { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:.5rem; margin:.6rem 0 1rem; }
.dl-signal div { background:#fff; border:1px solid var(--line); border-radius:10px; padding:.6rem .75rem; font-size:.82rem; color:#4B5563; }
.dl-signal strong { display:block; color:var(--ink); }
.dl-footer { color:#9CA3AF; font-size:.78rem; margin-top:2.5rem; padding-top:1rem; border-top:1px solid var(--line); }

.stButton > button, .stDownloadButton > button { border-radius:12px !important; min-height:2.9rem; font-weight:700 !important; font-family:Inter, sans-serif !important; }
.stButton > button[kind="primary"], .stDownloadButton > button[kind="primary"] { background:var(--blue) !important; border-color:var(--blue) !important; color:#fff !important; }
.stButton > button[kind="primary"]:hover, .stDownloadButton > button[kind="primary"]:hover { background:var(--blue-dark) !important; }
div[data-testid="stVerticalBlockBorderWrapper"] { border-radius:16px !important; background:#fff; border-color:var(--line) !important; }
div[data-testid="stFileUploaderDropzone"] { background:#F5F7FF; border:2px dashed #A5B4FC; border-radius:16px; padding:1.6rem; }
[data-testid="stMetric"] { background:#fff; border:1px solid var(--line); border-radius:12px; padding:.75rem .9rem; }
[data-testid="stExpander"] { background:#fff; border:1px solid var(--line) !important; border-radius:12px !important; }
@media (max-width:900px) { .dl-signal { grid-template-columns:1fr; } }
</style>
""",
    unsafe_allow_html=True,
)

# --------------------------------------------------------------------------- tool registry
ICONS = {
    "scan": "M4 7V5a1 1 0 0 1 1-1h2M17 4h2a1 1 0 0 1 1 1v2M20 17v2a1 1 0 0 1-1 1h-2M7 20H5a1 1 0 0 1-1-1v-2M4 12h16",
    "files": "M8 4h10v14H8zM5 7v13h10",
    "img": "M4 5h16v14H4zM8 10h.01M20 15l-5-5L5 19",
    "crop": "M6 2v14a2 2 0 0 0 2 2h14M2 6h14a2 2 0 0 1 2 2v14",
    "truck": "M2 7h11v9H2zM13 10h4l3 3v3h-7zM6 19a2 2 0 1 0 0-4 2 2 0 0 0 0 4zM17 19a2 2 0 1 0 0-4 2 2 0 0 0 0 4z",
    "doc": "M14 3H6a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V9zM14 3v6h6M8 13h8M8 17h5",
    "table": "M3 5h18v14H3zM3 10h18M9 5v14M15 5v14",
    "merge": "M8 3v6a4 4 0 0 0 4 4a4 4 0 0 1 4 4v4M16 3v6M12 13v8",
    "split": "M12 3v18M5 8l-3 4 3 4M19 8l3 4-3 4",
    "compare": "M4 4h7v16H4zM13 4h7v16h-7M7 8h2M7 12h2M16 8h2M16 12h2M16 16h2",
    "rot": "M21 12a9 9 0 1 1-3-6.7L21 8M21 3v5h-5",
    "zip": "M4 14l8 6 8-6M4 10l8-6 8 6M12 4v16",
    "lock": "M6 11h12v10H6zM8 11V7a4 4 0 0 1 8 0v4",
    "unlock": "M6 11h12v10H6zM8 11V7a4 4 0 0 1 7.5-2",
    "form": "M9 4h6v3H9zM7 5H5v16h14V5h-2M8 11h8M8 15h5M15 16l1.5 1.5L19 15",
    "redact": "M4 5h16v14H4zM7 9h10M7 13h6M7 9v0",
    "pen": "M3 21c3-1 5-3 7-6l7-7 3 3-7 7c-3 2-5 4-6 7zM15 6l3 3",
}
CAT_COLORS = {"OCR": ("#EEF2FF", BLUE), "Convert": ("#ECFDF5", "#047857"),
              "Organize": ("#FFF7ED", "#C2410C"), "Secure": ("#FDF2F8", "#BE185D")}

TOOLS = [
    {"id": "ocr", "cat": "OCR", "name": "Make PDF searchable", "icon": "scan", "hot": True, "live": True,
     "desc": "Add a text layer to scanned or image-only PDFs.",
     "long": "Adds an invisible text layer so you, your search bar and your automation can read every word. The page looks exactly the same."},
    {"id": "batch", "cat": "OCR", "name": "Batch OCR", "icon": "files", "live": True,
     "desc": f"Make up to {MAX_BATCH_FILES} PDFs searchable at once.",
     "long": "Each file is checked on its own. OCR runs only where it is needed, and you get one .zip back with a summary report."},
    {"id": "img", "cat": "OCR", "name": "Image to text", "icon": "img", "live": True,
     "desc": "Pull text out of photos, screenshots and scans.",
     "long": "Upload JPG, PNG or TIFF images and get the text back, or turn them into one searchable PDF."},
    {"id": "area", "cat": "OCR", "name": "Area OCR", "icon": "crop", "live": True,
     "desc": "Read only one part of a page, like a rate or a reference #.",
     "long": "Pick a page, set a box around the part you need and read just that area."},
    {"id": "rc", "cat": "OCR", "name": "Extract RC data", "icon": "truck", "hot": True, "live": True,
     "desc": "Find load #, lanes, dates and rate in a rate confirmation.",
     "long": "Reads a rate confirmation (scanned is fine) and pulls the common fields into a table you can check and download."},
    {"id": "word", "cat": "Convert", "name": "PDF to Word", "icon": "doc", "hot": True, "live": True,
     "desc": "Editable .docx, even from scanned PDFs.",
     "long": "Runs OCR first when the PDF is scanned, then rebuilds the pages as an editable Word document."},
    {"id": "excel", "cat": "Convert", "name": "PDF to Excel", "icon": "table", "live": True,
     "desc": "Turn tables in a PDF into spreadsheet rows.",
     "long": "Finds the tables on each page and puts each one on its own sheet in an .xlsx file. Works best on clear, ruled tables."},
    {"id": "merge", "cat": "Organize", "name": "Merge PDFs", "icon": "merge", "hot": True, "live": True,
     "desc": "Join RC, BOL and POD into one file.",
     "long": "Put files in the order you want and get one combined PDF, ready to send with an invoice."},
    {"id": "split", "cat": "Organize", "name": "Split & extract pages", "icon": "split", "live": True,
     "desc": "Pull out only the pages you need.",
     "long": "Split a PDF by page ranges, into single pages, or pull chosen pages into one new file."},
    {"id": "organize", "cat": "Organize", "name": "Reorder & rotate", "icon": "rot", "live": True,
     "desc": "Fix sideways or out-of-order pages.",
     "long": "Rotate, reorder or remove pages. Check the thumbnails, set each page, then save a new PDF."},
    {"id": "compare", "cat": "Organize", "name": "Compare PDFs", "icon": "compare", "hot": True, "live": True,
     "desc": "See exactly what changed between two versions.",
     "long": "Upload the original and the revised file. Every added, removed or changed word is highlighted side by side, and changed numbers like rates and dates are listed first. Scans work too."},
    {"id": "cropp", "cat": "Organize", "name": "Crop pages", "icon": "crop", "live": True,
     "desc": "Trim margins and fax borders.",
     "long": "Trim the edges of every page or a single page. The preview shows exactly what stays."},
    {"id": "compress", "cat": "Organize", "name": "Compress PDF", "icon": "zip", "live": True,
     "desc": "Shrink big scans for email and portals.",
     "long": "Make large scans small enough to email or upload to a broker portal. You never get back a bigger file."},
    {"id": "protect", "cat": "Secure", "name": "Add a password", "icon": "lock", "live": True,
     "desc": "Lock a PDF before you send it.",
     "long": "Require a password to open the PDF (AES-256). Choose whether people can print or copy text."},
    {"id": "unlock", "cat": "Secure", "name": "Remove a password", "icon": "unlock", "live": True,
     "desc": "Unlock a PDF you have the password for.",
     "long": "Enter the password you already have and save a copy that opens without it. This does not crack passwords."},
    {"id": "sign", "cat": "Secure", "name": "Sign & stamp", "icon": "pen", "live": True,
     "desc": "Add a signature, text or a date stamp.",
     "long": "Place a signature image, a typed signature, text, or a RECEIVED / PAID stamp anywhere on a page. This is a visual signature, not a certified digital signature."},
    {"id": "fill", "cat": "Secure", "name": "Fill & sign forms", "icon": "form", "hot": True, "live": True,
     "desc": "Fill W-9s, carrier packets and any PDF form, then sign.",
     "long": "Type into the form's fields, tick boxes, add a signature, and lock the answers so they can't be changed. No fillable fields? Type anywhere on the page instead, even on a scan."},
    {"id": "redact", "cat": "Secure", "name": "Redact", "icon": "redact", "hot": True, "live": True,
     "desc": "Permanently remove bank #s, SSNs and rates.",
     "long": "Finds account numbers, SSNs, tax IDs and anything you type, then deletes the text and the pixels under a black box. Not just a box drawn on top: the hidden data is gone."},
]
TOOL_BY_ID = {tool["id"]: tool for tool in TOOLS}

deps = core.check_dependencies()
ocr_ready = all(deps.values())


@st.cache_data(show_spinner=False)
def installed_languages() -> list[str]:
    return core.available_languages()


@st.cache_data(show_spinner=False, max_entries=96)
def page_png(pdf_bytes: bytes, page_number: int, scale: float = 1.5) -> bytes:
    return core.render_pdf_page_png(pdf_bytes, page_number, scale)


# --------------------------------------------------------------------------- navigation
def current_tool() -> str | None:
    tool = st.query_params.get("tool")
    return tool if tool in TOOL_BY_ID and TOOL_BY_ID[tool].get("live") else None


def open_tool(tool_id: str) -> None:
    st.query_params["tool"] = tool_id


def go_home() -> None:
    st.query_params.clear()


def header() -> None:
    status = "OCR ready" if ocr_ready else "OCR unavailable"
    st.markdown(
        f"""
<div class="dl-top">
  <a class="dl-brand" href="?" target="_self"><span class="dl-mark">DL</span>DocLane</a>
  <span class="dl-tag">PDF &amp; OCR tools for trucking back offices</span>
  <span class="dl-status"><span class="dl-dot{'' if ocr_ready else ' off'}"></span>{status}</span>
</div>
""",
        unsafe_allow_html=True,
    )


def footer() -> None:
    st.markdown(
        '<div class="dl-footer">DocLane · Developed by Osayd Jahanzeb · Built for trucking companies handling read-only PDFs · '
        "Files are processed in temporary storage and never saved.</div>",
        unsafe_allow_html=True,
    )


def icon_html(tool: dict, size: int = 22) -> str:
    bg, fg = CAT_COLORS[tool["cat"]]
    return (f'<span class="dl-icon" style="background:{bg}"><svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" '
            f'stroke="{fg}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
            f'<path d="{ICONS[tool["icon"]]}"></path></svg></span>')


# --------------------------------------------------------------------------- home
SLIDER_HTML = """
<!doctype html><html><head>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@500;600;700&family=JetBrains+Mono:wght@500&display=swap" rel="stylesheet">
<style>
*{box-sizing:border-box}
body{margin:0;padding:6px 18px 30px;font-family:Inter,sans-serif;background:transparent}
.wrap{position:relative;height:360px;border-radius:18px;overflow:hidden;box-shadow:0 18px 40px rgba(17,24,39,.13);
  user-select:none;-webkit-user-select:none;touch-action:none;cursor:ew-resize;background:#fff}
.doc{position:absolute;inset:0;padding:58px 30px 28px;font-family:'JetBrains Mono',monospace}
.before{background:#E4E6EA;color:#6B7280}
.before .inner{filter:blur(.7px)}
.after{background:#fff;color:#111827;clip-path:inset(0 45% 0 0)}
.t{font-size:18px;letter-spacing:.02em}.k{margin-top:15px;font-size:11px;letter-spacing:.04em}.v{font-size:15px;margin-top:3px}
.after .k{color:#2F5BFF;font-family:Inter,sans-serif;font-weight:700}
.after .v{display:inline-block;background:#E8EEFF;padding:2px 6px;border-radius:4px}
.badge{position:absolute;bottom:18px;padding:7px 11px;border-radius:8px;font-size:12px;font-weight:700;font-family:Inter,sans-serif;white-space:nowrap}
.warn{right:18px;background:#FEE2E2;color:#B91C1C}
.ok{left:18px;background:#DCFCE7;color:#166534}
.tag{position:absolute;top:14px;padding:5px 11px;border-radius:999px;color:#fff;font-size:12px;font-weight:700;z-index:3}
.line{position:absolute;top:0;bottom:0;left:55%;width:3px;margin-left:-1.5px;background:#2F5BFF;z-index:4;pointer-events:none}
.knob{position:absolute;top:50%;left:50%;width:40px;height:40px;margin:-20px 0 0 -20px;border-radius:50%;background:#2F5BFF;
  box-shadow:0 4px 14px rgba(47,91,255,.45);display:flex;align-items:center;justify-content:center;color:#fff;font-size:15px;font-weight:700}
.wrap:focus-within .knob{outline:3px solid #BFD0FF}
input{position:absolute;inset:0;width:100%;height:100%;margin:0;opacity:0;cursor:ew-resize;z-index:5}
.hint{margin-top:10px;font-size:13px;color:#6B7280;font-weight:500;text-align:center}
</style></head><body>
<div class="wrap" id="wrap">
 <div class="doc before"><div class="inner"><div class="t">RATE CONFIRMATION</div>
  <div class="k">LOAD #</div><div class="v">448812</div>
  <div class="k">PICKUP</div><div class="v">Dallas, TX · 12/08 08:00</div>
  <div class="k">DELIVERY</div><div class="v">Atlanta, GA · 12/09 14:00</div>
  <div class="k">RATE</div><div class="v">$2,450.00 all-in</div></div>
  <div class="badge warn">Image only · no text</div></div>
 <div class="doc after" id="after"><div class="t">RATE CONFIRMATION</div>
  <div class="k">LOAD #</div><div class="v">448812</div>
  <div class="k">PICKUP</div><div class="v">Dallas, TX · 12/08 08:00</div>
  <div class="k">DELIVERY</div><div class="v">Atlanta, GA · 12/09 14:00</div>
  <div class="k">RATE</div><div class="v">$2,450.00 all-in</div>
  <div class="badge ok">Searchable text</div></div>
 <div class="tag" style="left:14px;background:#2F5BFF">After DocLane</div>
 <div class="tag" style="right:14px;background:rgba(17,24,39,.78)">Before</div>
 <div class="line" id="line"><div class="knob">&#8596;</div></div>
 <input type="range" min="0" max="100" value="55" step="0.5" id="s" aria-label="Drag to compare before and after">
</div>
<div class="hint">Drag the handle to compare</div>
<script>
const s=document.getElementById('s'),a=document.getElementById('after'),l=document.getElementById('line');
function set(v){v=Math.max(0,Math.min(100,v));a.style.clipPath='inset(0 '+(100-v)+'% 0 0)';l.style.left=v+'%';}
s.addEventListener('input',()=>set(+s.value));
let t0=null;const from=80,to=55;
function intro(ts){if(t0===null)t0=ts;const p=Math.min((ts-t0)/900,1),e=1-Math.pow(1-p,3);
  const v=from+(to-from)*e;s.value=v;set(v);if(p<1)requestAnimationFrame(intro);}
set(from);setTimeout(()=>requestAnimationFrame(intro),400);
</script></body></html>
"""


def render_home() -> None:
    left, right = st.columns([1, 1.1], gap="large")
    with left:
        st.markdown(
            f"""
<div style="padding-top:1.2rem">
<div class="dl-chip">{sum(1 for t in TOOLS if t.get('live'))} free PDF tools · nothing saved</div>
<h1 class="dl-h1">You can read it.<br><span class="dl-accent">Your automation can't.</span></h1>
<p class="dl-lead">Make scanned RCs, BOLs and PODs searchable, turn PDFs into Word or Excel, and merge, split, compress, lock or sign them. Free, in your browser, nothing saved.</p>
</div>
""",
            unsafe_allow_html=True,
        )
        b1, b2 = st.columns(2)
        b1.button("Make a PDF readable", type="primary", use_container_width=True, on_click=open_tool, args=("ocr",))
        b2.button("PDF to Word", use_container_width=True, on_click=open_tool, args=("word",))
    with right:
        components.html(SLIDER_HTML, height=430)

    st.markdown('<div class="dl-h2">Pick a tool</div>', unsafe_allow_html=True)
    categories = ["All", "OCR", "Convert", "Organize", "Secure"]
    choice = st.pills("Filter tools", categories, default="All", key="cat_filter", label_visibility="collapsed") or "All"
    shown = [t for t in TOOLS if choice == "All" or t["cat"] == choice]

    for start in range(0, len(shown), 3):
        columns = st.columns(3, gap="medium")
        for column, tool in zip(columns, shown[start:start + 3]):
            with column, st.container(border=True):
                badge = ""
                if not tool.get("live"):
                    badge = '<span class="dl-badge soon">Coming soon</span>'
                elif tool.get("hot"):
                    badge = '<span class="dl-badge hot">Most used</span>'
                st.markdown(
                    f'<div class="dl-card-top">{icon_html(tool)}{badge}</div>'
                    f'<div class="dl-card-name">{tool["name"]}</div><div class="dl-card-desc">{tool["desc"]}</div>',
                    unsafe_allow_html=True,
                )
                if tool.get("live"):
                    st.button("Open", key=f"open_{tool['id']}", use_container_width=True, on_click=open_tool, args=(tool["id"],))
                else:
                    st.button("Coming soon", key=f"soon_{tool['id']}", use_container_width=True, disabled=True)

    with st.expander("System status"):
        cols = st.columns(len(deps))
        for col, (name, ok) in zip(cols, deps.items()):
            col.metric(name, "Ready" if ok else "Missing")
        st.caption("OCR languages installed: " + ", ".join(core.language_label(c) for c in installed_languages()))


# --------------------------------------------------------------------------- shared tool widgets
def tool_header(tool: dict) -> None:
    st.button("← All tools", on_click=go_home, key="back_home")
    st.markdown(
        f'<div class="dl-tool-eyebrow">{tool["cat"]}</div><h1 class="dl-tool-title">{tool["name"]}</h1>'
        f'<div class="dl-tool-desc">{tool["long"]}</div>',
        unsafe_allow_html=True,
    )
    if not ocr_ready:
        missing = ", ".join(name for name, ok in deps.items() if not ok)
        st.error(f"OCR components are missing on this server: {missing}.")


def language_picker(key: str) -> list[str]:
    codes = installed_languages()
    picked = st.multiselect("Document language", codes, default=["eng"] if "eng" in codes else codes[:1],
                            format_func=core.language_label, key=f"{key}_langs",
                            help="Pick every language that appears in the document.")
    return picked or ["eng"]


def ocr_options(key: str) -> dict:
    languages = language_picker(key)
    c1, c2 = st.columns(2)
    deskew = c1.checkbox("Straighten pages", value=True, key=f"{key}_deskew")
    rotate = c2.checkbox("Auto-rotate pages", value=True, key=f"{key}_rotate")
    force = st.checkbox("Redo OCR even if the PDF already has text", value=False, key=f"{key}_force",
                        help="Use this when the existing text layer is wrong or garbled.")
    return {"languages": languages, "deskew": deskew, "rotate": rotate, "force": force}


def stem(name: str) -> str:
    return Path(name).stem or "document"


def run_pdf_ocr(data: bytes, name: str, options: dict) -> dict:
    return core.process_pdf_bytes(data, name, languages=options["languages"], deskew=options["deskew"],
                                  rotate=options["rotate"], force=options["force"])


def result_signature(*parts) -> str:
    return "|".join(str(p) for p in parts)


def show_preview(pdf_bytes: bytes, page: int, label: str) -> None:
    if len(pdf_bytes) / (1024 * 1024) > MAX_PREVIEW_FILE_MB:
        st.info(f"{label} preview is off for files over {MAX_PREVIEW_FILE_MB} MB.")
        return
    try:
        st.image(page_png(pdf_bytes, page), use_container_width=True)
    except Exception as exc:
        st.warning(f"Preview unavailable: {exc}")


def render_readability(result: dict) -> None:
    d = result["diagnostics"]
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Readability", f"{d['score']}/100", d["label"], delta_color="off")
    m2.metric("OCR", "Applied" if result["ocr_used"] else "Not needed")
    m3.metric("Readable text", f"{core.meaningful_chars(result['text']):,} chars")
    m4.metric("Pages to review", d["review_pages"])
    st.progress(d["score"] / 100)
    if d["signals"]:
        cards = "".join(f'<div><strong>{s["title"]}</strong>{s["detail"]}</div>' for s in d["signals"][:4])
        st.markdown(f'<div class="dl-signal">{cards}</div>', unsafe_allow_html=True)
    with st.expander("Page-by-page report"):
        st.dataframe(d["page_report"], use_container_width=True, hide_index=True)


def render_before_after(result: dict, key: str) -> None:
    pages = max(result["source_pages"], result["output_pages"], 1)
    page = st.selectbox("Preview page", list(range(1, pages + 1)), format_func=lambda p: f"Page {p} of {pages}",
                        key=f"{key}_page") if pages > 1 else 1
    left, right = st.columns(2)
    with left:
        st.markdown(f'<div class="dl-label">Original · {core.human_size(result["source_size"])}</div>', unsafe_allow_html=True)
        show_preview(result["source_pdf_bytes"], page, "Original")
    with right:
        state = "OCR applied" if result["ocr_used"] else "already searchable"
        st.markdown(f'<div class="dl-label">Searchable · {core.human_size(result["output_size"])} · {state}</div>', unsafe_allow_html=True)
        show_preview(result["pdf_bytes"], page, "Searchable")


def render_fields(result: dict, key: str) -> None:
    fields = result.get("fields", {})
    st.markdown(f'<div class="dl-label">{len(fields)} of {len(FIELD_ORDER)} RC fields found</div>', unsafe_allow_html=True)
    if not fields:
        st.info("No common rate confirmation fields were matched in this document.")
        return
    rows = [{"Field": f, "Value": fields[f]} for f in FIELD_ORDER if f in fields]
    st.dataframe(rows, use_container_width=True, hide_index=True)
    missing = [f for f in FIELD_ORDER if f not in fields]
    if missing:
        st.caption("Not found: " + ", ".join(missing) + ". Always compare with the original RC.")
    c1, c2 = st.columns(2)
    c1.download_button("Download fields (.csv)", fields_csv_bytes(result["source_filename"], fields),
                       f"{stem(result['source_filename'])}_rc_fields.csv", "text/csv", use_container_width=True, key=f"{key}_csv")
    c2.download_button("Download fields (.json)", fields_json_bytes(result["source_filename"], fields),
                       f"{stem(result['source_filename'])}_rc_fields.json", "application/json", use_container_width=True, key=f"{key}_json")


def success_box(title: str, detail: str) -> None:
    st.markdown(f'<div class="dl-result"><b>{title}</b><div>{detail}</div></div>', unsafe_allow_html=True)


# --------------------------------------------------------------------------- tools
def tool_ocr() -> None:
    left, right = st.columns([1, 1.2], gap="large")
    with left:
        options = ocr_options("ocr")
    with right:
        upload = st.file_uploader("Scanned PDF", type=["pdf"], key="ocr_file", label_visibility="collapsed")
        run = st.button("Make it searchable", type="primary", use_container_width=True, disabled=upload is None or not ocr_ready)
    if upload and run:
        try:
            with st.status("Adding a text layer…", expanded=False) as status:
                st.session_state["ocr_result"] = run_pdf_ocr(upload.getvalue(), upload.name, options)
                status.update(label="Done", state="complete")
        except Exception as exc:
            st.error(f"Could not process this PDF: {exc}")
    result = st.session_state.get("ocr_result")
    if result and upload and result["source_filename"] == Path(upload.name).name:
        success_box("Your searchable PDF is ready",
                    "It looks the same, but every word can now be searched, copied and read by automation."
                    + ("" if result["diagnostics"]["automation_ready"] else " Check the pages flagged below before you rely on it."))
        c1, c2 = st.columns(2)
        c1.download_button("Download searchable PDF", result["pdf_bytes"], result["filename"], "application/pdf",
                           type="primary", use_container_width=True, key="ocr_dl_pdf")
        c2.download_button("Download text (.txt)", result["text"].encode("utf-8"), f"{stem(result['source_filename'])}.txt",
                           "text/plain", use_container_width=True, key="ocr_dl_txt")
        render_readability(result)
        render_before_after(result, "ocr")
        with st.expander("Read the extracted text"):
            st.text_area("Text", result["text"], height=300, label_visibility="collapsed", key="ocr_text")


def tool_batch() -> None:
    left, right = st.columns([1, 1.2], gap="large")
    with left:
        options = ocr_options("batch")
    with right:
        files = st.file_uploader("PDFs", type=["pdf"], accept_multiple_files=True, key="batch_files", label_visibility="collapsed")
        total_mb = sum(len(f.getvalue()) for f in files) / (1024 * 1024) if files else 0
        too_many, too_big = len(files or []) > MAX_BATCH_FILES, total_mb > MAX_BATCH_TOTAL_MB
        if files:
            st.caption(f"{len(files)} file(s) · {total_mb:.1f} MB of {MAX_BATCH_TOTAL_MB} MB")
        if too_many:
            st.error(f"Please upload {MAX_BATCH_FILES} files or fewer.")
        if too_big:
            st.error(f"Please keep the batch under {MAX_BATCH_TOTAL_MB} MB.")
        run = st.button("Run batch", type="primary", use_container_width=True,
                        disabled=not files or too_many or too_big or not ocr_ready)
    if files and run:
        results = []
        progress = st.progress(0.0, text="Starting…")
        for index, file in enumerate(files, start=1):
            progress.progress((index - 1) / len(files), text=f"{index} of {len(files)} · {file.name}")
            try:
                results.append({"ok": True, "source_name": file.name, "result": run_pdf_ocr(file.getvalue(), file.name, options)})
            except Exception as exc:
                results.append({"ok": False, "source_name": file.name, "error": str(exc)})
        progress.progress(1.0, text="Batch complete")
        st.session_state["batch_results"] = results
        st.session_state["batch_sig"] = result_signature(*[(f.name, f.size) for f in files])
    results = st.session_state.get("batch_results")
    if not (results and files) or st.session_state.get("batch_sig") != result_signature(*[(f.name, f.size) for f in files]):
        return
    ok = [r for r in results if r["ok"]]
    failed = [r for r in results if not r["ok"]]
    success_box(f"{len(ok)} of {len(results)} files processed", "Download everything as one .zip, or inspect a single file below.")
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Processed", len(ok))
    m2.metric("OCR applied", sum(1 for r in ok if r["result"]["ocr_used"]))
    m3.metric("Ready for automation", sum(1 for r in ok if r["result"]["diagnostics"]["automation_ready"]))
    m4.metric("Failed", len(failed))
    if ok:
        st.download_button("Download all (.zip)", core.build_batch_zip(results), "DocLane_searchable_batch.zip",
                           "application/zip", type="primary", use_container_width=True, key="batch_zip")
        table = [{"File": r["source_name"], "OCR": "Applied" if r["result"]["ocr_used"] else "Not needed",
                  "Score": r["result"]["diagnostics"]["score"],
                  "Status": "Ready" if r["result"]["diagnostics"]["automation_ready"] else "Review"} for r in ok]
        st.dataframe(table, use_container_width=True, hide_index=True)
        name = st.selectbox("Inspect a file", [r["source_name"] for r in ok], key="batch_pick")
        picked = next(r["result"] for r in ok if r["source_name"] == name)
        render_readability(picked)
        render_before_after(picked, "batch")
    for r in failed:
        st.error(f"{r['source_name']}: {r['error']}")


IMAGE_TYPES = ["png", "jpg", "jpeg", "tif", "tiff", "bmp", "webp"]


def tool_img() -> None:
    left, right = st.columns([1, 1.2], gap="large")
    with left:
        languages = language_picker("img")
        output = st.radio("Output", ["Text", "One searchable PDF"], horizontal=True, key="img_output")
    with right:
        files = st.file_uploader("Images", type=IMAGE_TYPES, accept_multiple_files=True, key="img_files",
                                 label_visibility="collapsed")
        run = st.button("Extract text" if output == "Text" else "Create searchable PDF", type="primary",
                        use_container_width=True, disabled=not files or not ocr_ready)
    if files and run:
        payload = [(f.name, f.getvalue()) for f in files]
        try:
            with st.status("Reading your images…", expanded=False) as status:
                if output == "Text":
                    st.session_state["img_result"] = {"kind": "text", "items": core.images_to_text(payload, languages)}
                else:
                    st.session_state["img_result"] = {"kind": "pdf", "pdf": core.images_to_searchable_pdf(payload, languages)}
                st.session_state["img_sig"] = result_signature(output, *[(f.name, f.size) for f in files])
                status.update(label="Done", state="complete")
        except Exception as exc:
            st.error(f"Could not read these images: {exc}")
    result = st.session_state.get("img_result")
    if not (result and files) or st.session_state.get("img_sig") != result_signature(output, *[(f.name, f.size) for f in files]):
        return
    if result["kind"] == "pdf":
        success_box("Searchable PDF created", f"{len(files)} image(s) combined into one PDF, in upload order.")
        st.download_button("Download searchable PDF", result["pdf"], "DocLane_images.pdf", "application/pdf",
                           type="primary", use_container_width=True, key="img_dl_pdf")
        show_preview(result["pdf"], 1, "PDF")
        return
    items = result["items"]
    combined = "\n\n".join(f"===== {i['name']} =====\n{i['text']}" for i in items if i["ok"])
    success_box("Text extracted", f"{sum(1 for i in items if i['ok'])} of {len(items)} image(s) read.")
    st.download_button("Download all text (.txt)", combined.encode("utf-8"), "DocLane_image_text.txt", "text/plain",
                       type="primary", use_container_width=True, key="img_dl_txt")
    for index, item in enumerate(items):
        with st.expander(item["name"], expanded=index == 0):
            if item["ok"]:
                st.text_area("Text", item["text"] or "(no text found)", height=220, label_visibility="collapsed", key=f"img_t{index}")
            else:
                st.error(item["error"])


def tool_area() -> None:
    left, right = st.columns([1, 1.2], gap="large")
    with left:
        upload = st.file_uploader("PDF or image", type=["pdf"] + IMAGE_TYPES, key="area_file")
        languages = language_picker("area")
    if not upload:
        with right:
            st.info("Upload a PDF or an image, then set the box around the part you want to read.")
        return
    data = upload.getvalue()
    is_pdf = upload.name.lower().endswith(".pdf")
    with left:
        page = 1
        if is_pdf:
            count = core.pdf_page_count(data)
            if count > 1:
                page = st.number_input("Page", 1, count, 1, key="area_page")
        horiz = st.slider("Left and right edges (%)", 0, 100, (5, 95), key="area_x")
        vert = st.slider("Top and bottom edges (%)", 0, 100, (5, 30), key="area_y")
        box = (horiz[0] / 100, vert[0] / 100, max(horiz[1], horiz[0] + 1) / 100, max(vert[1], vert[0] + 1) / 100)
        run = st.button("Read this area", type="primary", use_container_width=True, disabled=not ocr_ready)
    preview = page_png(data, int(page), 1.2) if is_pdf else core._to_png(data)
    with right:
        st.image(core.draw_box(preview, box), use_container_width=True)
    signature = result_signature(upload.name, len(data), page, box)
    if run:
        try:
            sharp = page_png(data, int(page), 3.0) if is_pdf else core._to_png(data)
            text = core.tesseract_image(core.crop_image(sharp, box), languages, psm=6)
            st.session_state["area_result"] = {"sig": signature, "text": text}
        except Exception as exc:
            st.error(f"Could not read this area: {exc}")
    saved = st.session_state.get("area_result")
    if saved and saved["sig"] == signature:
        text = saved["text"]
        success_box("Area read", "Copy the text below, or download it.")
        st.text_area("Text in this area", text or "(no text found in this area)", height=160, key="area_text_out")
        st.download_button("Download text (.txt)", (text or "").encode("utf-8"), f"{stem(upload.name)}_area.txt",
                           "text/plain", use_container_width=True, key="area_dl")


def tool_rc() -> None:
    left, right = st.columns([1, 1.2], gap="large")
    with left:
        st.markdown('<div class="dl-label">Fields we look for</div>', unsafe_allow_html=True)
        st.caption(", ".join(FIELD_ORDER))
        languages = language_picker("rc")
    with right:
        upload = st.file_uploader("Rate confirmation PDF", type=["pdf"], key="rc_file", label_visibility="collapsed")
        run = st.button("Find RC fields", type="primary", use_container_width=True, disabled=upload is None or not ocr_ready)
    if upload and run:
        try:
            with st.status("Reading the rate confirmation…", expanded=False) as status:
                st.session_state["rc_result"] = run_pdf_ocr(upload.getvalue(), upload.name,
                                                            {"languages": languages, "deskew": True, "rotate": True, "force": False})
                status.update(label="Done", state="complete")
        except Exception as exc:
            st.error(f"Could not process this PDF: {exc}")
    result = st.session_state.get("rc_result")
    if result and upload and result["source_filename"] == Path(upload.name).name:
        success_box("Rate confirmation read", "These are pattern matches. Check them against the original before you log the load.")
        render_fields(result, "rc")
        st.download_button("Download searchable PDF", result["pdf_bytes"], result["filename"], "application/pdf",
                           use_container_width=True, key="rc_dl_pdf")
        render_before_after(result, "rc")


def tool_word() -> None:
    left, right = st.columns([1, 1.2], gap="large")
    with left:
        layout = st.radio("Layout", ["Keep the page layout", "Plain text, easy to edit"], key="word_layout")
        languages = language_picker("word")
    with right:
        upload = st.file_uploader("PDF", type=["pdf"], key="word_file", label_visibility="collapsed")
        run = st.button("Convert to Word", type="primary", use_container_width=True, disabled=upload is None or not ocr_ready)
    if upload and run:
        try:
            with st.status("Converting…", expanded=False) as status:
                status.update(label="Checking for text (OCR if needed)…")
                searchable = run_pdf_ocr(upload.getvalue(), upload.name,
                                         {"languages": languages, "deskew": True, "rotate": True, "force": False})
                status.update(label="Building the Word file…")
                docx = core.pdf_to_word(searchable["pdf_bytes"], keep_layout=layout.startswith("Keep"),
                                        scanned=searchable["ocr_used"])
                if core.docx_text_chars(docx) < 1 and core.meaningful_chars(searchable["text"]) > 0:
                    raise RuntimeError("The Word file came out without text. Please try the plain text option.")
                st.session_state["word_result"] = {"name": Path(upload.name).name, "docx": docx, "ocr": searchable["ocr_used"]}
                status.update(label="Done", state="complete")
        except Exception as exc:
            st.error(f"Could not convert this PDF: {exc}")
    result = st.session_state.get("word_result")
    if result and upload and result["name"] == Path(upload.name).name:
        success_box("Your Word file is ready", ("OCR was run first because the PDF was scanned. " if result["ocr"] else "")
                    + "Check fonts and spacing; complex layouts may shift a little.")
        st.download_button("Download Word (.docx)", result["docx"], f"{stem(result['name'])}.docx",
                           "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                           type="primary", use_container_width=True, key="word_dl")


def table_frame(rows: list[list[str]]):
    import pandas as pd

    width = max(len(r) for r in rows)
    rows = [r + [""] * (width - len(r)) for r in rows]
    header, seen = [], {}
    for index, name in enumerate(rows[0]):
        name = name or f"Column {index + 1}"
        seen[name] = seen.get(name, 0) + 1
        header.append(name if seen[name] == 1 else f"{name} ({seen[name]})")
    return pd.DataFrame(rows[1:], columns=header)


def tool_excel() -> None:
    left, right = st.columns([1, 1.2], gap="large")
    with left:
        languages = language_picker("excel")
        st.caption("Tip: tables with clear lines between cells convert best.")
    with right:
        upload = st.file_uploader("PDF", type=["pdf"], key="excel_file", label_visibility="collapsed")
        run = st.button("Convert to Excel", type="primary", use_container_width=True, disabled=upload is None or not ocr_ready)
    if upload and run:
        try:
            with st.status("Finding tables…", expanded=False) as status:
                searchable = run_pdf_ocr(upload.getvalue(), upload.name,
                                         {"languages": languages, "deskew": True, "rotate": True, "force": False})
                tables = core.find_tables(searchable["pdf_bytes"])
                st.session_state["excel_result"] = {
                    "name": Path(upload.name).name, "tables": tables,
                    "xlsx": core.tables_to_xlsx(tables, searchable["text"]),
                    "csv": core.tables_to_csv_zip(tables) if tables else None,
                }
                status.update(label="Done", state="complete")
        except Exception as exc:
            st.error(f"Could not convert this PDF: {exc}")
    result = st.session_state.get("excel_result")
    if not (result and upload and result["name"] == Path(upload.name).name):
        return
    tables = result["tables"]
    if tables:
        success_box(f"{len(tables)} table(s) found", "Each table is on its own sheet.")
    else:
        st.warning("No tables were detected. The Excel file lists the page text line by line instead.")
    c1, c2 = st.columns(2)
    c1.download_button("Download Excel (.xlsx)", result["xlsx"], f"{stem(result['name'])}.xlsx",
                       "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                       type="primary", use_container_width=True, key="excel_dl")
    if result["csv"]:
        c2.download_button("Download CSV files (.zip)", result["csv"], f"{stem(result['name'])}_tables.zip",
                           "application/zip", use_container_width=True, key="excel_csv")
    for index, table in enumerate(tables[:5], start=1):
        with st.expander(f"Table {index} · page {table['page']}", expanded=index == 1):
            st.dataframe(table_frame(table["rows"]), use_container_width=True, hide_index=True)


# --------------------------------------------------------------------------- round two: organize & secure
def pdf_upload(key: str, label: str = "PDF"):
    return st.file_uploader(label, type=["pdf"], key=key, label_visibility="collapsed")


def page_count_or_error(data: bytes, name: str) -> int | None:
    try:
        if core.is_encrypted(data):
            st.error(f"{name} is password-protected. Use Remove a password first.")
            return None
        return core.pdf_page_count(data)
    except Exception as exc:
        st.error(f"Could not open {name}: {exc}")
        return None


def thumbnails(pdf_bytes: bytes, limit: int = 24, columns: int = 6, captions: list[str] | None = None) -> None:
    count = core.pdf_page_count(pdf_bytes)
    shown = min(count, limit)
    for start in range(0, shown, columns):
        cols = st.columns(columns)
        for offset, col in enumerate(cols):
            index = start + offset
            if index >= shown:
                break
            caption = captions[index] if captions and index < len(captions) else f"Page {index + 1}"
            col.image(page_png(pdf_bytes, index + 1, 0.4), caption=caption, use_container_width=True)
    if count > limit:
        st.caption(f"Showing the first {limit} of {count} pages.")


def pdf_result(data: bytes, file_name: str, title: str, detail: str, key: str, preview: bool = True) -> None:
    success_box(title, detail)
    st.download_button("Download PDF", data, file_name, "application/pdf", type="primary",
                       use_container_width=True, key=f"{key}_dl")
    if preview:
        with st.expander("Preview pages", expanded=True):
            thumbnails(data, limit=12)


def tool_merge() -> None:
    files = st.file_uploader("PDFs to merge", type=["pdf"], accept_multiple_files=True, key="merge_files",
                             label_visibility="collapsed")
    if not files:
        st.info("Upload two or more PDFs. You can set their order next.")
        return
    rows = []
    for index, f in enumerate(files, start=1):
        count = page_count_or_error(f.getvalue(), f.name)
        if count is None:
            return
        rows.append({"Order": index, "File": f.name, "Pages": count, "Size": core.human_size(f.size)})
    st.markdown('<div class="dl-label">Set the order (change the numbers)</div>', unsafe_allow_html=True)
    edited = st.data_editor(rows, hide_index=True, use_container_width=True, key="merge_order",
                            disabled=["File", "Pages", "Size"],
                            column_config={"Order": st.column_config.NumberColumn(min_value=1, max_value=len(rows), step=1)})
    order = sorted(range(len(rows)), key=lambda i: (edited[i]["Order"] or 999, edited[i]["Order"] == i + 1, i))
    st.caption("Merge order: " + "  →  ".join(files[i].name for i in order))
    signature = result_signature(*[(files[i].name, files[i].size) for i in order])
    if st.button("Merge PDFs", type="primary", use_container_width=True, disabled=len(files) < 2):
        try:
            with st.spinner("Merging…"):
                merged = core.merge_pdfs([(files[i].name, files[i].getvalue()) for i in order])
            st.session_state["merge_result"] = {"sig": signature, "pdf": merged}
        except Exception as exc:
            st.error(f"Could not merge: {exc}")
    saved = st.session_state.get("merge_result")
    if saved and saved["sig"] == signature:
        total = sum(r["Pages"] for r in rows)
        pdf_result(saved["pdf"], "DocLane_merged.pdf", "Merged",
                   f"{len(files)} files · {total} pages · {core.human_size(len(saved['pdf']))}", "merge")


def tool_split() -> None:
    upload = pdf_upload("split_file")
    if not upload:
        st.info("Upload a PDF to split.")
        return
    data = upload.getvalue()
    count = page_count_or_error(data, upload.name)
    if count is None:
        return
    st.caption(f"{upload.name} · {count} pages")
    mode = st.radio("How to split", ["Pull pages into one new file", "One file per range", "Every page as its own file"],
                    key="split_mode")
    ranges = ""
    if mode != "Every page as its own file":
        ranges = st.text_input("Pages", value="1" if mode.startswith("Pull") else f"1-{max(1, count // 2)}, {min(count, count // 2 + 1)}-{count}",
                               key=f"split_ranges_{mode[:4]}_{upload.name}_{count}", help="Examples: 1-3, 5, 8-  (8- means page 8 to the end)")
    signature = result_signature(upload.name, upload.size, mode, ranges)
    if st.button("Split PDF", type="primary", use_container_width=True):
        try:
            if mode == "Every page as its own file":
                groups = [[i] for i in range(count)]
            else:
                groups = core.parse_page_ranges(ranges, count)
            base = stem(upload.name)
            if mode.startswith("Pull"):
                pages = [i for g in groups for i in g]
                result = {"kind": "pdf", "pdf": core.extract_pages(data, pages), "pages": len(pages)}
            else:
                parts = core.split_pdf(data, groups, base)
                result = {"kind": "zip", "zip": core.zip_files(parts), "parts": [(n, len(b)) for n, b in parts]}
            result["sig"] = signature
            st.session_state["split_result"] = result
        except ValueError as exc:
            st.error(str(exc))
        except Exception as exc:
            st.error(f"Could not split: {exc}")
    saved = st.session_state.get("split_result")
    if not (saved and saved["sig"] == signature):
        return
    if saved["kind"] == "pdf":
        pdf_result(saved["pdf"], f"{stem(upload.name)}_pages.pdf", "Pages extracted", f"{saved['pages']} page(s) in one new PDF.", "split")
    else:
        success_box(f"{len(saved['parts'])} files created", "Download them together as a .zip.")
        st.download_button("Download all (.zip)", saved["zip"], f"{stem(upload.name)}_split.zip", "application/zip",
                           type="primary", use_container_width=True, key="split_zip")
        st.dataframe([{"File": n, "Size": core.human_size(b)} for n, b in saved["parts"]], hide_index=True, use_container_width=True)


def tool_organize() -> None:
    upload = pdf_upload("org_file")
    if not upload:
        st.info("Upload a PDF to reorder, rotate or remove pages.")
        return
    data = upload.getvalue()
    count = page_count_or_error(data, upload.name)
    if count is None:
        return
    if count > 200:
        st.warning("Pages beyond 200 are not shown in the table; split the file first for very large PDFs.")
    thumbnails(data, limit=24)
    rows = [{"Page": i + 1, "Keep": True, "Rotate": "0°", "New position": i + 1} for i in range(min(count, 200))]
    st.markdown('<div class="dl-label">Set each page</div>', unsafe_allow_html=True)
    edited = st.data_editor(
        rows, hide_index=True, use_container_width=True, key=f"org_table_{upload.name}_{upload.size}",
        disabled=["Page"],
        column_config={
            "Keep": st.column_config.CheckboxColumn(help="Untick to remove the page"),
            "Rotate": st.column_config.SelectboxColumn(options=["0°", "90°", "180°", "270°"], help="Clockwise"),
            "New position": st.column_config.NumberColumn(min_value=1, max_value=count, step=1),
        },
    )
    kept = [r for r in edited if r["Keep"]]
    plan = [{"page": r["Page"] - 1, "rotate": int(str(r["Rotate"]).rstrip("°") or 0)}
            for r in sorted(kept, key=lambda r: (r["New position"] or 999, r["New position"] == r["Page"], r["Page"]))]
    st.caption(f"New file: {len(plan)} of {count} pages, in this order: " + ", ".join(str(p["page"] + 1) for p in plan[:40])
               + ("…" if len(plan) > 40 else ""))
    signature = result_signature(upload.name, upload.size, plan)
    if st.button("Save new PDF", type="primary", use_container_width=True, disabled=not plan):
        try:
            st.session_state["org_result"] = {"sig": signature, "pdf": core.reorganize(data, plan)}
        except Exception as exc:
            st.error(f"Could not save: {exc}")
    saved = st.session_state.get("org_result")
    if saved and saved["sig"] == signature:
        pdf_result(saved["pdf"], f"{stem(upload.name)}_organized.pdf", "Pages updated", f"{len(plan)} pages in the new file.", "org")


def tool_crop() -> None:
    left_col, right_col = st.columns([1, 1.2], gap="large")
    with left_col:
        upload = pdf_upload("crop_file")
    if not upload:
        with right_col:
            st.info("Upload a PDF, then set how much to trim from each edge.")
        return
    data = upload.getvalue()
    count = page_count_or_error(data, upload.name)
    if count is None:
        return
    with left_col:
        page = st.number_input("Preview page", 1, count, 1, key="crop_page") if count > 1 else 1
        c1, c2 = st.columns(2)
        left = c1.slider("Left (%)", 0, 45, 5, key="crop_l")
        right = c2.slider("Right (%)", 0, 45, 5, key="crop_r")
        top = c1.slider("Top (%)", 0, 45, 5, key="crop_t")
        bottom = c2.slider("Bottom (%)", 0, 45, 5, key="crop_b")
        scope = st.radio("Apply to", ["All pages", "Only the preview page"], horizontal=True, key="crop_scope")
        run = st.button("Crop PDF", type="primary", use_container_width=True)
    box = (left / 100, top / 100, 1 - right / 100, 1 - bottom / 100)
    with right_col:
        st.image(core.draw_box(page_png(data, int(page), 1.0), box), caption="Inside the blue box is kept", use_container_width=True)
    margins = (left / 100, top / 100, right / 100, bottom / 100)
    signature = result_signature(upload.name, upload.size, margins, scope, page)
    if run:
        try:
            pages = None if scope == "All pages" else [int(page) - 1]
            st.session_state["crop_result"] = {"sig": signature, "pdf": core.crop_pdf(data, margins, pages)}
        except Exception as exc:
            st.error(f"Could not crop: {exc}")
    saved = st.session_state.get("crop_result")
    if saved and saved["sig"] == signature:
        pdf_result(saved["pdf"], f"{stem(upload.name)}_cropped.pdf", "Cropped",
                   "Cropping hides the trimmed edges; it does not delete them from the file.", "crop")


def tool_compress() -> None:
    left_col, right_col = st.columns([1, 1.2], gap="large")
    with left_col:
        strength = st.radio("Strength", ["Light", "Balanced", "Smallest"], index=1, key="cmp_strength",
                            help="Smallest lowers image quality the most. Light keeps scans sharp for printing.")
    with right_col:
        upload = pdf_upload("cmp_file")
        run = st.button("Compress PDF", type="primary", use_container_width=True, disabled=upload is None)
    if not upload:
        return
    signature = result_signature(upload.name, upload.size, strength)
    if run:
        if page_count_or_error(upload.getvalue(), upload.name) is None:
            return
        try:
            with st.spinner("Compressing…"):
                data, method = core.compress_pdf(upload.getvalue(), strength)
            st.session_state["cmp_result"] = {"sig": signature, "pdf": data, "method": method}
        except Exception as exc:
            st.error(f"Could not compress: {exc}")
    saved = st.session_state.get("cmp_result")
    if not (saved and saved["sig"] == signature):
        return
    before, after = upload.size, len(saved["pdf"])
    saved_pct = max(0, round(100 * (before - after) / before)) if before else 0
    m1, m2, m3 = st.columns(3)
    m1.metric("Before", core.human_size(before))
    m2.metric("After", core.human_size(after))
    m3.metric("Saved", f"{saved_pct}%")
    if after >= before:
        st.info("This PDF is already well compressed, so you get the original back.")
    pdf_result(saved["pdf"], f"{stem(upload.name)}_compressed.pdf", "Compressed",
               f"{core.human_size(before)} → {core.human_size(after)} ({saved['method']}).", "cmp")


def tool_protect() -> None:
    left_col, right_col = st.columns([1, 1.2], gap="large")
    with left_col:
        password = st.text_input("Password", type="password", key="prot_pw")
        confirm = st.text_input("Type it again", type="password", key="prot_pw2")
        allow_print = st.checkbox("Allow printing", value=True, key="prot_print")
        allow_copy = st.checkbox("Allow copying text", value=False, key="prot_copy")
        st.caption("Keep the password somewhere safe. DocLane does not store it and cannot recover it.")
    with right_col:
        upload = pdf_upload("prot_file")
        run = st.button("Add password", type="primary", use_container_width=True, disabled=upload is None)
    if not upload:
        return
    signature = result_signature(upload.name, upload.size, allow_print, allow_copy, len(password))
    if run:
        if password != confirm:
            st.error("The two passwords don't match.")
        else:
            try:
                st.session_state["prot_result"] = {"sig": signature, "pdf": core.protect_pdf(upload.getvalue(), password, allow_print, allow_copy)}
            except Exception as exc:
                st.error(str(exc))
    saved = st.session_state.get("prot_result")
    if saved and saved["sig"] == signature:
        pdf_result(saved["pdf"], f"{stem(upload.name)}_protected.pdf", "Password added",
                   "The PDF now asks for the password before it opens.", "prot", preview=False)


def tool_unlock() -> None:
    left_col, right_col = st.columns([1, 1.2], gap="large")
    with left_col:
        password = st.text_input("Current password", type="password", key="unl_pw")
    with right_col:
        upload = pdf_upload("unl_file")
        run = st.button("Remove password", type="primary", use_container_width=True, disabled=upload is None)
    if not upload:
        return
    signature = result_signature(upload.name, upload.size)
    if run:
        try:
            st.session_state["unl_result"] = {"sig": signature, "pdf": core.unlock_pdf(upload.getvalue(), password)}
        except Exception as exc:
            st.error(str(exc))
    saved = st.session_state.get("unl_result")
    if saved and saved["sig"] == signature:
        pdf_result(saved["pdf"], f"{stem(upload.name)}_unlocked.pdf", "Password removed",
                   "This copy opens without a password.", "unl")


def stamp_date() -> str:
    """Today's date in US Central time (servers run on UTC)."""
    import datetime

    try:
        from zoneinfo import ZoneInfo

        return datetime.datetime.now(ZoneInfo("America/Chicago")).strftime("%m/%d/%Y")
    except Exception:
        return datetime.date.today().strftime("%m/%d/%Y")


def tool_sign() -> None:

    left_col, right_col = st.columns([1, 1.2], gap="large")
    with left_col:
        upload = pdf_upload("sign_file")
    if not upload:
        with right_col:
            st.info("Upload a PDF, then choose what to add and where.")
        return
    data = upload.getvalue()
    count = page_count_or_error(data, upload.name)
    if count is None:
        return
    with left_col:
        kind_label = st.radio("Add", ["Signature image", "Typed signature", "Text", "Stamp"], horizontal=True, key="sign_kind")
        image_bytes, text = None, ""
        color = "#1F2937"
        if kind_label == "Signature image":
            sig = st.file_uploader("Signature picture (PNG with a clear background works best)", type=["png", "jpg", "jpeg"], key="sign_img")
            image_bytes = sig.getvalue() if sig else None
        elif kind_label == "Typed signature":
            text = st.text_input("Your name", key="sign_name")
            color = "#1E3A8A"
        elif kind_label == "Text":
            text = st.text_area("Text", key="sign_text", height=90)
            color = st.color_picker("Color", "#111827", key="sign_color")
        else:
            label = st.selectbox("Stamp", ["RECEIVED", "PAID", "APPROVED", "DELIVERED", "COPY"], key="sign_stamp")
            dated = st.checkbox("Add today's date", value=True, key="sign_date")
            text = label + (("\n" + stamp_date()) if dated else "")
            color = st.color_picker("Color", "#C81E1E", key="sign_stamp_color")
        page = st.number_input("Page", 1, count, count, key="sign_page") if count > 1 else 1
        c1, c2 = st.columns(2)
        x = c1.slider("From left (%)", 0, 95, 55, key="sign_x")
        y = c2.slider("From top (%)", 0, 95, 80, key="sign_y")
        width = st.slider("Width (%)", 5, 90, 30, key="sign_w")
        all_pages = st.checkbox("Put it on every page", value=False, key="sign_all")
    kind = {"Signature image": "image", "Typed signature": "signature", "Text": "text", "Stamp": "stamp"}[kind_label]
    ready = bool(image_bytes) if kind == "image" else bool(text.strip())
    with right_col, st.container(key="sticky_sign"):
        if ready:
            try:
                single = core.extract_pages(data, [int(page) - 1])
                preview = core.add_stamp(single, 0, kind, x / 100, y / 100, width / 100, text=text,
                                         image_bytes=image_bytes, color=color)
                st.image(page_png(preview, 1, 1.0), caption=f"Preview · page {int(page)}", use_container_width=True)
            except Exception as exc:
                st.warning(f"Preview unavailable: {exc}")
        else:
            st.image(page_png(data, int(page), 1.0), caption=f"Page {int(page)}", use_container_width=True)
        run = st.button("Apply and save", type="primary", use_container_width=True, disabled=not ready)
    signature = result_signature(upload.name, upload.size, kind, text, len(image_bytes or b""), page, x, y, width, all_pages, color)
    if run:
        try:
            st.session_state["sign_result"] = {"sig": signature, "pdf": core.add_stamp(
                data, int(page) - 1, kind, x / 100, y / 100, width / 100, text=text, image_bytes=image_bytes,
                color=color, all_pages=all_pages)}
        except Exception as exc:
            st.error(str(exc))
    saved = st.session_state.get("sign_result")
    if saved and saved["sig"] == signature:
        success_box("Added", "This is a visual signature or stamp. It is not a certified digital signature.")
        st.download_button("Download PDF", saved["pdf"], f"{stem(upload.name)}_signed.pdf", "application/pdf",
                           type="primary", use_container_width=True, key="sign_dl")


# --------------------------------------------------------------------------- fill & sign
def _signature_controls(prefix: str, count: int, sig_fields: list[dict]) -> dict | None:
    """Shared signature picker. Returns stamp settings or None."""
    add = st.checkbox("Add a signature", value=bool(sig_fields), key=f"{prefix}_sig_on")
    if not add:
        return None
    how = st.radio("Signature", ["Typed", "Image"], horizontal=True, key=f"{prefix}_sig_how")
    image_bytes, text = None, ""
    if how == "Typed":
        text = st.text_input("Name to sign", key=f"{prefix}_sig_name")
    else:
        pic = st.file_uploader("Signature picture (PNG with a clear background works best)",
                               type=["png", "jpg", "jpeg"], key=f"{prefix}_sig_img")
        image_bytes = pic.getvalue() if pic else None
    place_options = [f"Signature field: {f['label']} (page {f['page'] + 1})" for f in sig_fields] + ["Choose a spot"]
    place = st.selectbox("Where", place_options, key=f"{prefix}_sig_where")
    if place != "Choose a spot":
        field = sig_fields[place_options.index(place)]
        x0, y0, x1, y1 = field["box"]
        page, x, y, width = field["page"], x0, y0, max(0.08, x1 - x0)
    else:
        page = (st.number_input("Page", 1, count, count, key=f"{prefix}_sig_page") - 1) if count > 1 else 0
        c1, c2, c3 = st.columns(3)
        x = c1.slider("From left (%)", 0, 95, 55, key=f"{prefix}_sig_x") / 100
        y = c2.slider("From top (%)", 0, 95, 82, key=f"{prefix}_sig_y") / 100
        width = c3.slider("Width (%)", 5, 60, 28, key=f"{prefix}_sig_w") / 100
    ready = bool(image_bytes) if how == "Image" else bool(text.strip())
    if not ready:
        st.caption("Type a name or upload a signature picture to add it.")
        return None
    return {"page": int(page), "x": x, "y": y, "width": width,
            "kind": "image" if how == "Image" else "signature", "text": text, "image": image_bytes}


def _apply_signature(pdf: bytes, sig: dict | None) -> bytes:
    if not sig:
        return pdf
    return core.add_stamp(pdf, sig["page"], sig["kind"], sig["x"], sig["y"], sig["width"],
                          text=sig["text"], image_bytes=sig["image"], color="#1E3A8A")


def _text_items_editor(key: str, count: int) -> list[dict]:
    st.caption("Add a row for each answer. Left and top are percentages of the page; watch the preview.")
    rows = st.data_editor(
        [{"Page": 1, "Text": "", "Left %": 10, "Top %": 20, "Size": 11}],
        num_rows="dynamic", hide_index=True, use_container_width=True, key=key,
        column_config={
            "Page": st.column_config.NumberColumn(min_value=1, max_value=count, step=1, width="small"),
            "Text": st.column_config.TextColumn(width="large"),
            "Left %": st.column_config.NumberColumn(min_value=0, max_value=98, step=0.5, width="small"),
            "Top %": st.column_config.NumberColumn(min_value=0, max_value=98, step=0.5, width="small"),
            "Size": st.column_config.NumberColumn(min_value=6, max_value=36, step=1, width="small"),
        })
    items = []
    for row in rows:
        if str(row.get("Text") or "").strip():
            items.append({"page": int(row.get("Page") or 1) - 1, "text": str(row["Text"]),
                          "x": float(row.get("Left %") or 0) / 100, "y": float(row.get("Top %") or 0) / 100,
                          "size": float(row.get("Size") or 11)})
    return items


def tool_fill() -> None:
    upload = pdf_upload("fill_file")
    if not upload:
        st.info("Upload a PDF form: a W-9, carrier packet, credit application or any other form.")
        return
    data = upload.getvalue()
    count = page_count_or_error(data, upload.name)
    if count is None:
        return
    try:
        fields = core.list_form_fields(data)
    except Exception as exc:
        st.error(f"Could not read the form: {exc}")
        return
    sig_fields = [f for f in fields if f["kind"] == "signature"]
    fillable = [f for f in fields if f["kind"] in ("text", "checkbox", "radio", "choice") and not f["read_only"]]
    left_col, right_col = st.columns([1.1, 1], gap="large")
    values: dict = {}
    items: list[dict] = []
    with left_col:
        if fillable:
            st.markdown(f'<div class="dl-label">{len(fillable)} fillable fields found</div>', unsafe_allow_html=True)
            pages = sorted({f["page"] for f in fillable})
            for page_number in pages:
                group = [f for f in fillable if f["page"] == page_number]
                with st.expander(f"Page {page_number + 1} · {len(group)} fields", expanded=page_number == pages[0]):
                    for i, field in enumerate(group):
                        k = f"fill_{upload.name}_{field['name']}"
                        label = field["label"]
                        if field["kind"] == "text":
                            current = "" if field["value"] in (None, False) else str(field["value"])
                            if field["multiline"]:
                                values[field["name"]] = st.text_area(label, current, key=k, height=80)
                            else:
                                values[field["name"]] = st.text_input(label, current, key=k)
                        elif field["kind"] == "checkbox":
                            values[field["name"]] = st.checkbox(label, bool(field["value"]), key=k)
                        elif field["kind"] in ("radio", "choice") and field["options"]:
                            opts = ["(none)"] + field["options"]
                            current = field["value"] if field["value"] in field["options"] else "(none)"
                            picked = st.selectbox(label, opts, opts.index(current), key=k)
                            values[field["name"]] = None if picked == "(none)" else picked
            with st.expander("Also type somewhere else on the page"):
                items = _text_items_editor(f"fill_items_{upload.name}", count)
        else:
            st.markdown('<div class="dl-label">No fillable fields: type on the page</div>', unsafe_allow_html=True)
            st.caption("This PDF is flat (often a scan). Add your answers where they belong.")
            items = _text_items_editor(f"fill_items_{upload.name}", count)
        st.markdown('<div class="dl-label">Signature</div>', unsafe_allow_html=True)
        sig = _signature_controls("fill", count, sig_fields)
        flatten = st.checkbox("Lock answers (flatten) so they can't be edited", value=True, key="fill_flatten",
                              disabled=not fillable)
    changed = {k: v for k, v in values.items()}
    with right_col, st.container(key="sticky_fill"):
        preview_page = (st.number_input("Preview page", 1, count, 1, key="fill_preview_page") - 1) if count > 1 else 0
        try:
            draft, _ = core.fill_form(data, changed, flatten=False) if changed else (data, False)
            draft = core.add_text_items(draft, items) if items else draft
            draft = _apply_signature(draft, sig)
            st.image(page_png(draft, preview_page + 1, 1.0), caption=f"Preview · page {preview_page + 1}",
                     use_container_width=True)
        except Exception as exc:
            st.warning(f"Preview unavailable: {exc}")
        run = st.button("Fill and save", type="primary", use_container_width=True)
    signature = result_signature(upload.name, upload.size, sorted((k, str(v)) for k, v in changed.items()), items,
                                 None if not sig else {**sig, "image": len(sig["image"] or b"")}, flatten)
    if run:
        try:
            with st.spinner("Filling…"):
                out, flattened = core.fill_form(data, changed, flatten=False) if changed else (data, False)
                out = core.add_text_items(out, items) if items else out
                out = _apply_signature(out, sig)
                if flatten and fillable:
                    out, flattened = core.fill_form(out, {}, flatten=True)
            st.session_state["fill_result"] = {"sig": signature, "pdf": out, "flat": flattened}
        except Exception as exc:
            st.error(f"Could not fill the form: {exc}")
    saved = st.session_state.get("fill_result")
    if saved and saved["sig"] == signature:
        filled = sum(1 for v in changed.values() if v not in (None, "", False))
        detail = f"{filled} fields filled" + (f", {len(items)} text items" if items else "") + (", signed" if sig else "")
        detail += ". Answers are locked." if saved["flat"] else "."
        pdf_result(saved["pdf"], f"{stem(upload.name)}_filled.pdf", "Form ready", detail, "fill")


# --------------------------------------------------------------------------- redact
def tool_redact() -> None:
    upload = pdf_upload("redact_file")
    if not upload:
        st.info("Upload a PDF. Scanned files are fine: DocLane reads them first.")
        return
    raw = upload.getvalue()
    count = page_count_or_error(raw, upload.name)
    if count is None:
        return
    cache_key = f"redact_src_{upload.name}_{upload.size}"
    if cache_key not in st.session_state:
        try:
            with st.spinner("Reading the PDF (running OCR if it is a scan)…"):
                st.session_state[cache_key] = core.ensure_text_layer(raw)
        except Exception as exc:
            st.warning(f"Could not read text from this scan ({exc}). You can still black out areas by hand.")
            st.session_state[cache_key] = (raw, False)
    data, ocr_used = st.session_state[cache_key]
    if ocr_used:
        st.caption("This was a scan, so DocLane read it with OCR to find the text. The scan's pixels under each box are removed too.")
    left_col, right_col = st.columns([1, 1.15], gap="large")
    with left_col:
        st.markdown('<div class="dl-label">1 · Find sensitive numbers</div>', unsafe_allow_html=True)
        kinds = st.multiselect("Look for", core.SENSITIVE_KINDS,
                               default=["Bank account #", "Routing #", "SSN", "EIN / Tax ID", "Card #"],
                               key="redact_kinds", label_visibility="collapsed")
        hits = core.find_sensitive(data, kinds) if kinds else []
        picked_hits = []
        if hits:
            table = st.data_editor(
                [{"Remove": True, "Type": h["kind"], "Found": h["text"], "Page": h["page"] + 1} for h in hits],
                hide_index=True, use_container_width=True, disabled=["Type", "Found", "Page"],
                key=f"redact_hits_{upload.name}_{','.join(kinds)}")
            picked_hits = [row["Found"] for row in table if row["Remove"]]
        else:
            st.caption("Nothing of those types found.")
        st.markdown('<div class="dl-label">2 · Words or numbers to remove</div>', unsafe_allow_html=True)
        typed = st.text_area("One per line", key="redact_terms", height=90,
                             placeholder="$2,450.00\nSample Broker LLC\n448812", label_visibility="collapsed")
        terms = list(dict.fromkeys(picked_hits + [t.strip() for t in typed.splitlines() if t.strip()]))
        with st.expander("3 · Black out an area (signatures, photos, logos)"):
            area_rows = st.data_editor(
                [{"Page": 1, "Left %": 0.0, "Top %": 0.0, "Right %": 0.0, "Bottom %": 0.0}],
                num_rows="dynamic", hide_index=True, use_container_width=True, key=f"redact_areas_{upload.name}",
                column_config={c: st.column_config.NumberColumn(min_value=0, max_value=100, step=0.5)
                               for c in ["Left %", "Top %", "Right %", "Bottom %"]})
            areas = [{"page": int(r.get("Page") or 1) - 1, "x0": (r.get("Left %") or 0) / 100,
                      "y0": (r.get("Top %") or 0) / 100, "x1": (r.get("Right %") or 0) / 100,
                      "y1": (r.get("Bottom %") or 0) / 100}
                     for r in area_rows if (r.get("Right %") or 0) > (r.get("Left %") or 0)
                     and (r.get("Bottom %") or 0) > (r.get("Top %") or 0)]
        label = st.text_input("Label on each box (optional)", "", key="redact_label", placeholder="REDACTED")
    with right_col, st.container(key="sticky_redact"):
        preview_page = (st.number_input("Preview page", 1, count, 1, key="redact_page") - 1) if count > 1 else 0
        try:
            png, marked = core.redaction_preview_png(data, preview_page, terms, areas)
            st.image(png, caption=f"Red boxes will be removed · {marked} on this page", use_container_width=True)
        except Exception as exc:
            st.warning(f"Preview unavailable: {exc}")
        run = st.button("Redact and save", type="primary", use_container_width=True, disabled=not (terms or areas))
        st.caption("Redaction is permanent in the new file. Your original is not changed.")
    signature = result_signature(upload.name, upload.size, terms, areas, label)
    if run:
        try:
            with st.spinner("Removing…"):
                st.session_state["redact_result"] = {"sig": signature, **core.redact_pdf(data, terms, areas, label)}
        except Exception as exc:
            st.error(f"Could not redact: {exc}")
    saved = st.session_state.get("redact_result")
    if saved and saved["sig"] == signature:
        if saved["leftover"]:
            st.warning("Still found in the text after redaction: " + ", ".join(saved["leftover"])
                       + ". It may be split across lines; add an area box over it.")
        detail = f"{saved['boxes']} boxes on {saved['pages']} page(s). The text and pixels under them are deleted, and file metadata was cleared."
        if saved["boxes"] and not saved["leftover"]:
            detail += " Checked: none of the redacted words remain in the file."
        pdf_result(saved["pdf"], f"{stem(upload.name)}_redacted.pdf", "Redacted", detail, "redact")


# --------------------------------------------------------------------------- compare
def tool_compare() -> None:
    c1, c2 = st.columns(2, gap="large")
    with c1:
        st.markdown('<div class="dl-label">Original (older version)</div>', unsafe_allow_html=True)
        old = pdf_upload("cmp_old")
    with c2:
        st.markdown('<div class="dl-label">Revised (newer version)</div>', unsafe_allow_html=True)
        new = pdf_upload("cmp_new")
    if not (old and new):
        st.info("Upload both versions, for example the first rate confirmation and the updated one.")
        return
    for f in (old, new):
        if page_count_or_error(f.getvalue(), f.name) is None:
            return
    loose = st.checkbox("Ignore capital letters and punctuation", value=False, key="cmp_loose",
                        help="Useful when a broker re-typed the document and only the wording style changed.")
    signature = result_signature(old.name, old.size, new.name, new.size, loose)
    if st.button("Compare PDFs", type="primary", use_container_width=True):
        try:
            with st.spinner("Reading both files (running OCR on scans) and comparing every word…"):
                old_data, old_ocr = core.ensure_text_layer(old.getvalue())
                new_data, new_ocr = core.ensure_text_layer(new.getvalue())
                result = core.compare_pdfs(old_data, new_data, loose=loose)
            st.session_state["cmp_result"] = {"sig": signature, "ocr": old_ocr or new_ocr, **result}
        except Exception as exc:
            st.error(f"Could not compare: {exc}")
    saved = st.session_state.get("cmp_result")
    if not saved or saved["sig"] != signature:
        return
    changes = saved["changes"]
    if saved["old_words"] == 0 or saved["new_words"] == 0:
        st.warning("One of the files has no readable text, even after OCR, so there is nothing to compare.")
        return
    if not changes:
        success_box("No differences found", "Every word matches between the two files.")
        return
    numbers = [c for c in changes if c["numbers"]]
    success_box(f"{len(changes)} difference{'s' if len(changes) != 1 else ''} found",
                "Red marks what was removed from the original. Green marks what is new in the revised file."
                + (" Scanned pages were read with OCR first, so a tiny misread (like l vs I) can show up as a change."
                   if saved["ocr"] else ""))
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Changes", len(changes))
    m2.metric("Numbers changed", len(numbers))
    m3.metric("Words added / removed", f"+{saved['added_words']} / −{saved['removed_words']}")
    m4.metric("Match", f"{saved['similarity']}%")
    if numbers:
        st.markdown('<div class="dl-label">Numbers that changed (rates, dates, weights, references)</div>',
                    unsafe_allow_html=True)
        rows = "".join(
            f'<div class="dl-numchg"><span class="dl-ctx">{html.escape(c["context"][-60:])}</span>'
            f'<span class="dl-old">{html.escape(c["before"] or "—")}</span><span class="dl-arrow">→</span>'
            f'<span class="dl-new">{html.escape(c["after"] or "—")}</span></div>'
            for c in numbers[:12])
        st.markdown(f'<div class="dl-numlist">{rows}</div>', unsafe_allow_html=True)
        if len(numbers) > 12:
            st.caption(f"Showing 12 of {len(numbers)} number changes. See the full list below.")
    d1, d2, d3 = st.columns(3)
    d1.download_button("Revised PDF with highlights", saved["new_marked"], f"{stem(new.name)}_changes.pdf",
                       "application/pdf", type="primary", use_container_width=True, key="cmp_dl_new")
    d2.download_button("Original PDF with highlights", saved["old_marked"], f"{stem(old.name)}_changes.pdf",
                       "application/pdf", use_container_width=True, key="cmp_dl_old")
    d3.download_button("Change report (.csv)", core.changes_csv(changes), f"{stem(new.name)}_change_report.csv",
                       "text/csv", use_container_width=True, key="cmp_dl_csv")
    old_pages, new_pages = core.pdf_page_count(saved["old_marked"]), core.pdf_page_count(saved["new_marked"])
    pages_with_changes = sorted({c["page_new"] for c in changes if c["page_new"]})
    start = pages_with_changes[0] if pages_with_changes else 1
    page = st.number_input("Page", 1, max(old_pages, new_pages), min(start, max(old_pages, new_pages)),
                           key="cmp_page") if max(old_pages, new_pages) > 1 else 1
    p1, p2 = st.columns(2, gap="medium")
    with p1:
        if page <= old_pages:
            st.image(page_png(saved["old_marked"], int(page), 1.2), caption=f"Original · page {int(page)}",
                     use_container_width=True)
        else:
            st.caption("The original has no page here.")
    with p2:
        if page <= new_pages:
            st.image(page_png(saved["new_marked"], int(page), 1.2), caption=f"Revised · page {int(page)}",
                     use_container_width=True)
        else:
            st.caption("The revised file has no page here.")
    with st.expander(f"All {len(changes)} changes", expanded=len(changes) <= 15):
        st.dataframe(
            [{"#": i, "Type": c["type"], "Before": c["before"], "After": c["after"],
              "Page": c["page_new"] or c["page_old"]} for i, c in enumerate(changes, start=1)],
            use_container_width=True, hide_index=True)


TOOL_VIEWS = {"ocr": tool_ocr, "batch": tool_batch, "img": tool_img, "area": tool_area,
              "rc": tool_rc, "word": tool_word, "excel": tool_excel,
              "merge": tool_merge, "split": tool_split, "organize": tool_organize, "cropp": tool_crop,
              "compress": tool_compress, "protect": tool_protect, "unlock": tool_unlock, "sign": tool_sign,
              "fill": tool_fill, "redact": tool_redact, "compare": tool_compare}

# --------------------------------------------------------------------------- page
header()
active = current_tool()
if active:
    tool_header(TOOL_BY_ID[active])
    TOOL_VIEWS[active]()
else:
    render_home()
footer()
