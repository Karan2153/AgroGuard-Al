import html as html_lib
import textwrap

import cv2
import streamlit as st
import streamlit.components.v1 as components

from core.config import APP_VERSION


def md(markup):
    """Render an HTML snippet (dedented so Markdown never treats it as a code block)."""
    st.markdown(textwrap.dedent(markup).strip(), unsafe_allow_html=True)


def esc(value):
    return html_lib.escape(str(value))


def call_stretch(fn, *args, **kwargs):
    """Call a Streamlit element with full-width sizing across Streamlit versions."""
    last_err = None
    for extra in ({"width": "stretch"}, {"use_container_width": True}, {}):
        try:
            return fn(*args, **kwargs, **extra)
        except Exception as err:
            last_err = err
    raise last_err


def show_image(img):
    call_stretch(st.image, img, channels="RGB")


def plotly_show(fig, key):
    call_stretch(st.plotly_chart, fig, key=key, theme=None)


def section(title, subtitle=""):
    sub = f'<div class="sec-sub">{esc(subtitle)}</div>' if subtitle else ""
    md(f'<div class="sec"><div class="sec-title">{esc(title)}</div>{sub}</div>')


def alert(kind, title, body):
    icons = {"warn": "⚠️", "error": "🚫", "info": "💡", "ok": "✅"}
    md(
        f'<div class="alert {kind}"><div class="alert-ico">{icons[kind]}</div>'
        f'<div><div class="alert-title">{esc(title)}</div><div class="alert-body">{esc(body)}</div></div></div>'
    )


def kpi(icon, label, value, sub, color, small=False):
    cls = "kpi-value small" if small else "kpi-value"
    return (
        f'<div class="kpi" style="--accent:{color}"><div class="kpi-top"><span class="kpi-icon">{icon}</span>'
        f'<span class="kpi-label">{esc(label)}</span></div><div class="{cls}">{value}</div>'
        f'<div class="kpi-sub">{sub}</div></div>'
    )


def plan_card(icon, title, items, color):
    lis = "".join(f"<li>{esc(i)}</li>" for i in items)
    return (
        f'<div class="plan" style="--accent:{color}"><div class="plan-head"><span class="plan-ico">{icon}</span>'
        f'<span>{esc(title)}</span></div><ul>{lis}</ul></div>'
    )


def html_table(headers, rows):
    th = "".join(f"<th>{esc(h)}</th>" for h in headers)
    trs = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in row) + "</tr>" for row in rows)
    return f'<div class="tbl-wrap"><table class="tbl"><thead><tr>{th}</tr></thead><tbody>{trs}</tbody></table></div>'


def pill(text, color):
    return f'<span class="pill" style="--c:{color}">{esc(text)}</span>'


def tr_list(items):
    return items


def tr(text):
    return text


def t(key, fallback):
    return fallback


def inject_marathi_translator():
    is_mr = st.session_state.get("lang") == "मराठी"
    target_cookie = "/en/mr" if is_mr else "/en/en"
    components.html(
        f"""
        <script>
        (function() {{
            const parentDoc = window.parent.document;
            const parentWin = window.parent;
            document.cookie = "googtrans={target_cookie}; path=/";
            parentDoc.cookie = "googtrans={target_cookie}; path=/";

            if (!parentDoc.getElementById("google_translate_element")) {{
                const div = parentDoc.createElement("div");
                div.id = "google_translate_element";
                div.style.display = "none";
                parentDoc.body.appendChild(div);

                const style = parentDoc.createElement("style");
                style.innerHTML = ".goog-te-banner-frame, .skiptranslate {{ display: none !important; }} body {{ top: 0px !important; }}";
                parentDoc.head.appendChild(style);

                parentWin.googleTranslateElementInit = function() {{
                    new parentWin.google.translate.TranslateElement({{
                        pageLanguage: 'en',
                        includedLanguages: 'en,mr',
                        autoDisplay: false
                    }}, 'google_translate_element');
                }};

                const s = parentDoc.createElement("script");
                s.src = "https://translate.google.com/translate_a/element.js?cb=googleTranslateElementInit";
                parentDoc.body.appendChild(s);
            }} else {{
                const combo = parentDoc.querySelector(".goog-te-combo");
                if (combo) {{
                    combo.value = "{'mr' if is_mr else 'en'}";
                    combo.dispatchEvent(new Event("change"));
                }}
            }}
        }})();
        </script>
        """,
        height=0,
        width=0,
    )


def render_hero():
    md(
        f"""
<div class="hero">
  <div class="hero-left">
    <div class="logo">
      <svg viewBox="0 0 48 48" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
        <defs>
          <linearGradient id="agLeaf" x1="8" y1="40" x2="40" y2="8" gradientUnits="userSpaceOnUse">
            <stop offset="0" stop-color="#BEF264"/>
            <stop offset="1" stop-color="#FFFFFF"/>
          </linearGradient>
        </defs>
        <path d="M6 14V9a3 3 0 0 1 3-3h5M34 6h5a3 3 0 0 1 3 3v5M42 34v5a3 3 0 0 1-3 3h-5M14 42H9a3 3 0 0 1-3-3v-5" stroke="#ECFCCB" stroke-width="2.4" stroke-linecap="round"/>
        <path d="M13 33C12 21 20 12 35 12c0 14-8 22-20 22-.8 0-1.5 0-2-.1z" fill="url(#agLeaf)"/>
        <path d="M14 34c6-6 11-11 17-17" stroke="#047857" stroke-width="2" stroke-linecap="round"/>
        <path d="M21 27l-1-6M26 22l-.5-5M25 27l5 .5" stroke="#047857" stroke-width="1.6" stroke-linecap="round" opacity=".75"/>
      </svg>
    </div>
    <div>
      <div class="hero-title">AgroGuard <span class="ai">AI</span><span class="badge">{APP_VERSION}</span></div>
      <div class="hero-sub">Crop disease detection, severity analysis and smart recommendations</div>
      <div class="hero-chips"><span>Offline OpenCV engine</span><span>English + मराठी</span><span>Voice report</span><span>Acre / Guntha dosage</span></div>
    </div>
  </div>
  <div class="status"><span class="dot"></span>System online | OpenCV {cv2.__version__}</div>
</div>
        """
    )


def inject_css():
    md(
        """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
:root{
  --em:#047857; --em-dark:#065F46; --em-soft:#ECFDF5; --em-ring:rgba(4,120,87,.18);
  --mint:#10B981;
  --bg:#F6F8F7; --card:#FFFFFF; --card2:#F8FAFC;
  --text:#0F172A; --body:#334155; --muted:#64748B; --line:#E2E8F0;
  --shadow:0 1px 2px rgba(15,23,42,.04), 0 8px 24px rgba(15,23,42,.06);
}
.stApp{
  font-family:'Inter','Segoe UI',system-ui,-apple-system,sans-serif;
  background:
    radial-gradient(900px 480px at 0% -10%, rgba(4,120,87,.07), transparent 60%),
    var(--bg);
  color:var(--text);
  accent-color:var(--em);
}
#MainMenu, footer, header[data-testid="stHeader"], [data-testid="stToolbar"],
[data-testid="stDecoration"], [data-testid="stStatusWidget"], .stDeployButton{visibility:hidden !important; display:none !important;}
.block-container{padding-top:1rem !important; padding-bottom:3rem; max-width:1180px;}
.stApp p, .stApp li, .stApp label, [data-testid="stWidgetLabel"] p, [data-testid="stMarkdownContainer"] p{color:var(--body);}
h1,h2,h3,h4{color:var(--text) !important; letter-spacing:-.01em;}
.stApp a{color:var(--em);}
.stApp a:hover{color:var(--em-dark);}
:focus-visible{outline:2px solid var(--em) !important; outline-offset:2px;}
::selection{background:rgba(4,120,87,.18);}
.hero{display:flex; align-items:center; justify-content:space-between; gap:16px; flex-wrap:wrap;
  padding:22px 26px; border-radius:22px; margin-bottom:16px; border:1px solid rgba(4,120,87,.55);
  background:linear-gradient(120deg, #064E3B 0%, #047857 100%); box-shadow:0 10px 30px rgba(4,120,87,.22);}
.hero-left{display:flex; align-items:center; gap:16px;}
.logo{width:58px; height:58px; border-radius:16px; display:flex; align-items:center; justify-content:center; font-size:30px;
  background:rgba(255,255,255,.16); border:1px solid rgba(255,255,255,.30);}
.hero-title{font-size:1.85rem; font-weight:800; color:#fff; letter-spacing:-.02em; display:flex; align-items:center; gap:10px; flex-wrap:wrap;}
.hero-title .ai{color:#A7F3D0;}
.badge{font-size:.72rem; font-weight:700; padding:4px 10px; border-radius:999px; background:rgba(255,255,255,.16); color:#ECFDF5; border:1px solid rgba(255,255,255,.35);}
.hero-sub{color:#D1FAE5; font-size:.93rem; margin-top:2px;}
.status{display:flex; align-items:center; gap:9px; padding:8px 14px; border-radius:999px; font-size:.82rem; font-weight:600;
  color:#ECFDF5; background:rgba(255,255,255,.12); border:1px solid rgba(255,255,255,.30);}
.dot{width:9px; height:9px; border-radius:50%; background:#6EE7B7; box-shadow:0 0 0 0 rgba(110,231,183,.7); animation:pulse 2s infinite;}
@keyframes pulse{0%{box-shadow:0 0 0 0 rgba(110,231,183,.65);}70%{box-shadow:0 0 0 10px rgba(110,231,183,0);}100%{box-shadow:0 0 0 0 rgba(110,231,183,0);}}
@media (prefers-reduced-motion: reduce){.dot{animation:none;} .stButton > button, .stDownloadButton > button{transition:none !important;}}
.stTabs [data-baseweb="tab-list"]{gap:6px; background:var(--card); padding:6px; border-radius:16px; border:1px solid var(--line); box-shadow:var(--shadow); overflow-x:auto;}
.stTabs [data-baseweb="tab"]{height:46px; border-radius:12px; padding:0 18px; background:transparent; white-space:nowrap;}
.stTabs [data-baseweb="tab"] p{color:var(--muted) !important; font-weight:600; font-size:.92rem;}
.stTabs [data-baseweb="tab"]:hover{background:var(--em-soft);}
.stTabs [data-baseweb="tab"]:hover p{color:var(--em-dark) !important;}
.stTabs [aria-selected="true"]{background:var(--em) !important; box-shadow:0 4px 12px rgba(4,120,87,.28);}
.stTabs [aria-selected="true"] p{color:#fff !important;}
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"]{display:none !important;}
.sec{margin:20px 0 12px 0;}
.sec-title{font-size:1.28rem; font-weight:800; color:var(--text); letter-spacing:-.01em;}
.sec-sub{color:var(--muted); font-size:.9rem; margin-top:3px;}
.card{background:var(--card); border:1px solid var(--line); border-radius:18px; padding:18px 20px; box-shadow:var(--shadow); color:var(--body);}
.card .h{font-weight:700; color:var(--text); margin-bottom:8px; font-size:1rem;}
.card ul{margin:0; padding-left:18px;}
.card li{color:var(--body); margin-bottom:5px; font-size:.9rem; line-height:1.45;}
.muted{color:var(--muted) !important;}
.grid2{display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:14px; margin:10px 0 14px 0;}
@media (max-width:760px){.grid2{grid-template-columns:1fr;}}
.diag{display:flex; align-items:center; justify-content:space-between; gap:14px; flex-wrap:wrap; padding:20px 24px; border-radius:20px; margin:10px 0 14px 0;
  background:var(--card); border:1px solid var(--line); border-left:6px solid var(--c); box-shadow:var(--shadow);}
.diag-left{display:flex; align-items:center; gap:16px;}
.diag-ico{font-size:34px; width:60px; height:60px; border-radius:16px; display:flex; align-items:center; justify-content:center; background:color-mix(in srgb, var(--c) 10%, white);}
.diag-eyebrow{font-size:.74rem; color:var(--muted); font-weight:600;}
.diag-name{font-size:1.6rem; font-weight:800; color:var(--text); line-height:1.15;}
.diag-sci{font-size:.85rem; color:var(--muted); margin-top:2px;}
.pill{display:inline-block; padding:4px 12px; border-radius:999px; font-size:.78rem; font-weight:700; color:var(--c); background:color-mix(in srgb, var(--c) 10%, white); border:1px solid color-mix(in srgb, var(--c) 45%, white);}
.pill.big{font-size:.95rem; padding:7px 18px;}
.kpi{position:relative; background:var(--card); border:1px solid var(--line); border-radius:18px; padding:16px 18px 14px 22px; box-shadow:var(--shadow); overflow:hidden; min-height:128px;}
.kpi::before{content:""; position:absolute; left:0; top:0; bottom:0; width:5px; background:var(--accent);}
.kpi-top{display:flex; align-items:center; gap:8px;}
.kpi-icon{font-size:1.1rem;}
.kpi-label{color:var(--muted); font-size:.82rem; font-weight:600;}
.kpi-value{font-size:2rem; font-weight:800; color:var(--accent); margin-top:6px; letter-spacing:-.02em; line-height:1.1;}
.kpi-value.small{font-size:1.2rem; line-height:1.25; margin-top:10px;}
.kpi-sub{color:var(--muted); font-size:.78rem; margin-top:6px;}
.zones{display:flex; flex-wrap:wrap; gap:8px; margin-top:4px;}
.chip{padding:5px 12px; border-radius:999px; font-size:.78rem; font-weight:600; color:var(--muted); border:1px solid var(--line); background:var(--card);}
.chip.active{color:var(--text); background:color-mix(in srgb, var(--c) 14%, white); border-color:var(--c);}
.chip .sw{display:inline-block; width:8px; height:8px; border-radius:50%; background:var(--c); margin-right:6px;}
.chip.active .sw{background:var(--c);}
.panel-title{font-size:.9rem; font-weight:700; color:var(--text); margin:10px 0 6px 2px;}
[data-testid="stImage"] img{border-radius:14px; border:1px solid var(--line);}
.legend{display:flex; flex-wrap:wrap; gap:14px; margin:6px 0 4px 2px; font-size:.82rem; color:var(--muted);}
.legend span.k{display:inline-block; width:11px; height:11px; border-radius:3px; margin-right:6px; vertical-align:-1px;}
.plan{background:var(--card); border:1px solid var(--line); border-top:4px solid var(--accent); border-radius:18px; padding:16px 20px; box-shadow:var(--shadow);}
.plan-head{display:flex; align-items:center; gap:10px; font-weight:800; color:var(--text); font-size:1rem; margin-bottom:10px;}
.plan-ico{font-size:1.25rem;}
.plan ul{margin:0; padding-left:18px;}
.plan li{color:var(--body); font-size:.9rem; line-height:1.5; margin-bottom:7px;}
.alert{display:flex; gap:12px; padding:14px 18px; border-radius:16px; margin:10px 0; border:1px solid; align-items:flex-start;}
.alert.warn{background:#FFFBEB; border-color:#FCD34D;}
.alert.error{background:#FEF2F2; border-color:#FCA5A5;}
.alert.info{background:#F0F9FF; border-color:#7DD3FC;}
.alert.ok{background:var(--em-soft); border-color:#6EE7B7;}
.alert-ico{font-size:1.3rem;}
.alert-title{font-weight:700; color:var(--text);}
.alert-body{color:var(--body); font-size:.9rem; margin-top:2px; line-height:1.45;}
.empty{border:2px dashed rgba(4,120,87,.35); border-radius:18px; padding:26px; text-align:center; color:var(--muted); background:var(--em-soft);}
.empty b{color:var(--text);}
.tbl-wrap{overflow-x:auto; border:1px solid var(--line); border-radius:16px; background:var(--card); box-shadow:var(--shadow);}
.tbl{width:100%; border-collapse:collapse; font-size:.86rem;}
.tbl th{background:var(--em-soft); color:var(--em-dark); text-align:left; padding:11px 14px; font-weight:700; white-space:nowrap;}
.tbl td{padding:10px 14px; color:var(--body); border-top:1px solid var(--line); white-space:nowrap;}
.tbl tr:hover td{background:var(--card2);}
.pipe{display:grid; grid-template-columns:repeat(auto-fit,minmax(250px,1fr)); gap:14px; margin:10px 0;}
.step{background:var(--card); border:1px solid var(--line); border-radius:18px; padding:16px 18px; box-shadow:var(--shadow);}
.step .n{width:30px; height:30px; border-radius:10px; display:flex; align-items:center; justify-content:center; font-weight:800; color:#fff; background:var(--em); margin-bottom:8px;}
.step .t{font-weight:800; color:var(--text); margin-bottom:4px;}
.step .d{color:var(--body); font-size:.86rem; line-height:1.5;}
.tech{display:flex; flex-wrap:wrap; gap:8px; margin:6px 0 10px;}
.tech span{padding:6px 12px; border-radius:999px; background:var(--em-soft); border:1px solid #A7F3D0; color:var(--em-dark); font-size:.82rem; font-weight:600;}
.enc-head{display:flex; flex-wrap:wrap; gap:8px; align-items:center; margin-bottom:10px;}
.foot{margin-top:30px; text-align:center; color:var(--muted); font-size:.8rem; padding:16px; border-top:1px solid var(--line);}
div[data-baseweb="select"] > div, .stTextInput input, .stTextInput > div > div{
  background:var(--card) !important; border-color:var(--line) !important; color:var(--text) !important; border-radius:12px !important;}
div[data-baseweb="select"] *{color:var(--text) !important;}
div[data-baseweb="select"] svg{fill:var(--muted) !important;}
.stTextInput input::placeholder{color:var(--muted) !important;}
div[data-baseweb="select"] > div:hover, .stTextInput > div > div:hover{border-color:#CBD5E1 !important;}
div[data-baseweb="select"] > div:focus-within, .stTextInput > div > div:focus-within{
  border-color:var(--em) !important; box-shadow:0 0 0 3px var(--em-ring) !important;}
.stTextInput input:focus{box-shadow:none !important;}
div[data-baseweb="popover"] > div, div[data-baseweb="popover"] ul, ul[role="listbox"]{
  background:var(--card) !important; border:1px solid var(--line); border-radius:12px !important; box-shadow:var(--shadow) !important;}
li[role="option"]{color:var(--text) !important; background:transparent !important;}
li[role="option"]:hover, li[role="option"][aria-selected="true"]{background:var(--em-soft) !important; color:var(--em-dark) !important;}
div[role="radiogroup"]{gap:8px;}
div[role="radiogroup"] > label{background:var(--card); border:1px solid var(--line); padding:7px 14px; border-radius:999px; transition:border-color .15s ease, background .15s ease;}
div[role="radiogroup"] > label:hover{border-color:var(--em); background:var(--em-soft);}
div[role="radiogroup"] > label:has(input:checked){background:var(--em-soft); border-color:var(--em); box-shadow:0 0 0 3px var(--em-ring);}
div[role="radiogroup"] > label:has(input:checked) p{color:var(--em-dark) !important; font-weight:700;}
div[role="radiogroup"] input{accent-color:var(--em);}
div[role="radiogroup"] label > div:first-child{border-color:#94A3B8 !important;}
div[role="radiogroup"] label:has(input:checked) > div:first-child{background-color:var(--em) !important; border-color:var(--em) !important;}
[data-testid="stFileUploaderDropzone"]{background:var(--card) !important; border:2px dashed rgba(4,120,87,.45) !important; border-radius:18px !important; transition:background .15s ease, border-color .15s ease;}
[data-testid="stFileUploaderDropzone"]:hover{background:var(--em-soft) !important; border-color:var(--em) !important;}
[data-testid="stFileUploaderDropzone"] *{color:var(--muted) !important;}
[data-testid="stFileUploaderDropzone"] button{background:var(--em) !important; border:0 !important; border-radius:10px !important;}
[data-testid="stFileUploaderDropzone"] button:hover{background:var(--em-dark) !important;}
[data-testid="stFileUploaderDropzone"] button *{color:#fff !important; font-weight:700;}
[data-testid="stFileUploaderFile"]{background:var(--card2); border-radius:12px;}
[data-testid="stCameraInput"]{border-radius:18px; overflow:hidden; border:1px solid var(--line);}
.stButton > button, .stDownloadButton > button{background:var(--em) !important; border:0 !important; border-radius:12px !important; padding:.6rem 1.1rem; font-weight:700; box-shadow:0 4px 12px rgba(4,120,87,.22); transition:transform .15s ease, background .15s ease;}
.stButton > button:hover, .stDownloadButton > button:hover{background:var(--em-dark) !important; transform:translateY(-1px);}
.stButton > button:active, .stDownloadButton > button:active{transform:translateY(0);}
.stButton > button *, .stDownloadButton > button *{color:#fff !important;}
[data-testid="stExpander"]{background:var(--card); border:1px solid var(--line) !important; border-radius:16px !important; margin-bottom:10px; box-shadow:var(--shadow);}
[data-testid="stExpander"] summary p{color:var(--text) !important; font-weight:700;}
[data-testid="stExpander"] summary:hover p{color:var(--em) !important;}
[data-testid="stCheckbox"] label p{color:var(--text) !important;}
[data-testid="stCheckbox"] input{accent-color:var(--em);}
[data-testid="stCheckbox"] label[data-baseweb="checkbox"] > span:first-child{border-color:#94A3B8 !important;}
[data-testid="stCheckbox"] label:has(input:checked) > span:first-child{background-color:var(--em) !important; border-color:var(--em) !important;}
[data-testid="stSlider"] [role="slider"]{background-color:var(--em) !important; box-shadow:0 0 0 4px var(--em-ring) !important;}
[data-testid="stSlider"] [data-testid="stThumbValue"]{color:var(--em-dark) !important;}
[data-testid="stProgress"] > div > div > div > div{background-color:var(--em) !important;}
[data-testid="stSpinner"] i, .stSpinner > div{border-top-color:var(--em) !important;}
[data-testid="stAlert"]{border-radius:14px !important; border:1px solid var(--line);}
[data-testid="stMetric"]{background:var(--card); border:1px solid var(--line); border-radius:16px; padding:12px 16px; box-shadow:var(--shadow);}
[data-testid="stMetricValue"]{color:var(--em) !important;}
[data-testid="stMetricLabel"] p{color:var(--muted) !important;}
#MainMenu, footer, [data-testid="stStatusWidget"]{visibility:hidden !important; display:none !important;}
.hero{position:relative; overflow:hidden;
  background:linear-gradient(135deg, #065F46 0%, #059669 52%, #65A30D 100%);
  border:1px solid rgba(255,255,255,.28);
  box-shadow:0 10px 32px rgba(5,150,105,.32), 0 0 28px rgba(101,163,13,.25), inset 0 1px 0 rgba(255,255,255,.35);}
.hero::before{content:""; position:absolute; left:0; right:0; top:0; height:50%;
  background:linear-gradient(180deg, rgba(255,255,255,.20), rgba(255,255,255,0));
  pointer-events:none;}
.hero > *{position:relative; z-index:1;}
.hero-sub{color:#ECFCCB;}
.hero-title .ai{color:#D9F99D;}
.stTabs [aria-selected="true"]{
  background:linear-gradient(135deg, #16A34A 0%, #65A30D 100%) !important;
  box-shadow:0 4px 14px rgba(22,163,74,.40), 0 0 14px rgba(101,163,13,.28), inset 0 1px 0 rgba(255,255,255,.35) !important;}
.stButton > button, .stDownloadButton > button,
[data-testid="stFileUploaderDropzone"] button{
  background:linear-gradient(135deg, #16A34A 0%, #65A30D 100%) !important;
  border:1px solid rgba(255,255,255,.22) !important;
  box-shadow:0 4px 14px rgba(22,163,74,.35), 0 0 12px rgba(101,163,13,.22), inset 0 1px 0 rgba(255,255,255,.35) !important;}
.stButton > button:hover, .stDownloadButton > button:hover,
[data-testid="stFileUploaderDropzone"] button:hover{
  background:linear-gradient(135deg, #15803D 0%, #4D7C0F 100%) !important;
  box-shadow:0 6px 20px rgba(22,163,74,.45), 0 0 18px rgba(101,163,13,.35), inset 0 1px 0 rgba(255,255,255,.35) !important;}
[data-testid="stFileUploaderFile"]{background:#ECFDF5 !important; border:1px solid #A7F3D0; border-radius:12px;}
[data-testid="stFileUploaderFile"] *{color:#065F46 !important;}
.dose-card{background:linear-gradient(135deg,#ECFDF5 0%,#F7FEE7 100%); border:1px solid #A7F3D0; border-left:6px solid #16A34A;
  border-radius:18px; padding:18px 20px; margin:12px 0; box-shadow:0 6px 20px rgba(22,163,74,.12);}
.dose-grid{display:grid; grid-template-columns:repeat(auto-fit,minmax(170px,1fr)); gap:12px;}
.dose-item{background:#fff; border:1px solid #D1FAE5; border-radius:14px; padding:12px 14px;}
.dose-lab{color:#64748B; font-size:.78rem; font-weight:600;}
.dose-val{color:#065F46; font-size:1.45rem; font-weight:800; line-height:1.2; margin-top:4px;}
.dose-note{color:#334155; font-size:.82rem; margin-top:10px; line-height:1.5;}
.hero{padding:26px 30px; border-radius:24px;}
.hero::after{content:""; position:absolute; inset:0; pointer-events:none; z-index:0;
  background-image:radial-gradient(rgba(255,255,255,.22) 1.2px, transparent 1.8px); background-size:20px 20px;
  -webkit-mask-image:linear-gradient(90deg, transparent 45%, #000 100%); mask-image:linear-gradient(90deg, transparent 45%, #000 100%);}
.logo{width:68px; height:68px; border-radius:20px; flex-shrink:0;
  background:linear-gradient(145deg, rgba(255,255,255,.30), rgba(255,255,255,.08));
  border:1px solid rgba(255,255,255,.45);
  box-shadow:inset 0 1px 0 rgba(255,255,255,.55), 0 10px 22px rgba(0,0,0,.20);}
.logo svg{width:42px; height:42px; display:block;}
.hero-title{font-size:2.05rem; line-height:1.1; text-shadow:0 2px 10px rgba(0,0,0,.18);}
.hero-sub{font-size:.95rem; margin-top:6px; color:#ECFCCB;}
.hero-chips{display:flex; flex-wrap:wrap; gap:8px; margin-top:12px;}
.hero-chips span{font-size:.74rem; font-weight:600; color:#F7FEE7; padding:3px 11px; border-radius:999px;
  background:rgba(255,255,255,.14); border:1px solid rgba(255,255,255,.30);}
.status{background:rgba(255,255,255,.16); border:1px solid rgba(255,255,255,.38); box-shadow:inset 0 1px 0 rgba(255,255,255,.3);}
.badge{background:rgba(255,255,255,.22); border:1px solid rgba(255,255,255,.45);}
@media (max-width:640px){.hero{padding:20px 18px;} .hero-title{font-size:1.6rem;} .hero-chips{display:none;}}
[data-testid="stRadio"] label[data-baseweb="radio"] > div:first-child{
  background-color:#FFFFFF !important; border:2px solid #94A3B8 !important;}
[data-testid="stRadio"] label[data-baseweb="radio"]:has(input:checked) > div:first-child{
  background-color:#16A34A !important; border-color:#16A34A !important;}
[data-testid="stRadio"] label[data-baseweb="radio"]:has(input:checked) > div:first-child > div{
  background-color:#FFFFFF !important;}
[data-testid="stRadio"] label[data-baseweb="radio"] p{color:var(--text) !important; font-weight:600;}
.lc{position:relative; height:195px; margin:12px 0 6px; border-radius:14px; overflow:hidden; isolation:isolate;
  border:1px solid #A7F3D0; background:#ECFDF5;
  box-shadow:0 6px 18px rgba(22,163,74,.14), inset 0 1px 0 rgba(255,255,255,.7);}
.lc::after{content:""; position:absolute; inset:0; z-index:3; pointer-events:none;
  background:linear-gradient(180deg, rgba(255,255,255,.30), rgba(255,255,255,0) 42%);}
.lc-slide{position:absolute; inset:0; opacity:0; animation:lc-fade 16s infinite both; will-change:opacity, transform;}
.lc-slide:nth-child(1){animation-delay:0s;}
.lc-slide:nth-child(2){animation-delay:4s;}
.lc-slide:nth-child(3){animation-delay:8s;}
.lc-slide:nth-child(4){animation-delay:12s;}
.lc-slide svg{width:100%; height:100%; display:block;}
.lc-img{width:100%; height:100%; object-fit:cover; display:block;}
@keyframes lc-fade{
  0%{opacity:0; transform:scale(1.04);}
  4%{opacity:1;}
  25%{opacity:1; transform:scale(1);}
  30%{opacity:0;}
  100%{opacity:0; transform:scale(1);}}
.lc-cap{position:absolute; left:14px; top:50%; transform:translateY(-50%); z-index:2; max-width:44%;
  padding:12px 14px; border-radius:12px; background:rgba(255,255,255,.74);
  -webkit-backdrop-filter:blur(6px); backdrop-filter:blur(6px);
  border:1px solid rgba(255,255,255,.85); box-shadow:0 6px 16px rgba(6,95,70,.14);}
.lc-tag{display:inline-block; font-size:.68rem; font-weight:700; color:#065F46; background:#D1FAE5; padding:2px 9px; border-radius:999px;}
.lc-t{font-weight:800; color:#065F46; font-size:1.02rem; line-height:1.2; margin-top:7px;}
.lc-m{font-weight:600; color:#4D7C0F; font-size:.86rem; margin-top:3px;}
.lc-foot{position:absolute; right:12px; bottom:10px; z-index:4; display:flex; align-items:center; gap:6px;
  font-size:.72rem; font-weight:600; color:#065F46; background:rgba(255,255,255,.78); padding:4px 10px; border-radius:999px;}
.lc-dot{display:inline-block; width:7px; height:7px; border-radius:50%; background:#A7F3D0; animation:lc-dot 16s infinite both;}
@keyframes lc-dot{
  0%{background:#16A34A; transform:scale(1.35);}
  25%{background:#16A34A; transform:scale(1.35);}
  25.1%{background:#A7F3D0; transform:scale(1);}
  100%{background:#A7F3D0; transform:scale(1);}}
@media (max-width:640px){.lc-cap{max-width:64%; padding:9px 11px;} .lc-m{display:none;}}
@media (prefers-reduced-motion: reduce){
  .lc-slide{animation:none !important; opacity:0;} .lc-slide:nth-child(1){opacity:1 !important;} .lc-dot{animation:none !important;}}
.st-key-leaf_preview_card{background:#F0FDF4; border:1px solid #BBF7D0; border-radius:16px; padding:12px 14px;
  box-shadow:0 6px 18px rgba(22,163,74,.10); margin-top:10px;}
.lp-cap{font-size:.8rem; font-weight:600; color:#065F46; margin-top:6px; text-align:center; word-break:break-all;}
.stp{display:flex; align-items:center; gap:10px; font-weight:800; color:var(--text); font-size:.98rem; margin:6px 0 6px;}
.stp-n{display:inline-flex; align-items:center; justify-content:center; width:26px; height:26px; border-radius:50%;
  font-size:.82rem; font-weight:800; color:#fff; background:linear-gradient(135deg,#16A34A 0%,#65A30D 100%);
  box-shadow:0 3px 8px rgba(22,163,74,.32);}
.topbar-note{padding-top:8px; font-size:.86rem; font-weight:600; color:var(--muted);}
.st-key-lang div[role="radiogroup"]{justify-content:flex-end;}
[data-testid="stHorizontalBlock"]:has(.topbar-note) div[role="radiogroup"]{width:100%; justify-content:flex-end;}
.stTabs [data-baseweb="tab-list"]{gap:6px !important; background:#FFFFFF !important; padding:6px !important;
  border-radius:16px !important; border:1px solid var(--line) !important; box-shadow:var(--shadow) !important;}
.stTabs [data-baseweb="tab"]{height:46px !important; padding:0 18px !important; border-radius:12px !important; background:transparent;}
.stTabs [data-baseweb="tab"]:hover{background:var(--em-soft) !important;}
.stTabs [aria-selected="true"]:hover{background:linear-gradient(135deg,#16A34A 0%,#65A30D 100%) !important;}
</style>
        """
    )