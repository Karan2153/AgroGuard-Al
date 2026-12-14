import base64
import io
import json
import math
import os
from urllib.parse import quote

import streamlit as st
import streamlit.components.v1 as components
from PIL import Image, ImageOps

from core.config import MAX_SLIDES, SLIDE_EXTS, SLIDES_DIR
from core.vision import check_leaf_image_quality
from ui.styles import call_stretch, esc, md, section

SLIDE_CAPTIONS = [
    ("powdery_mildew", "Powdery Mildew Scan", "भुरी रोग तपासणी"),
    ("downy_mildew", "Downy Mildew Scan", "केवडा रोग तपासणी"),
    ("early_blight", "Early Blight Detection", "लवकर येणारा करपा ओळख"),
    ("late_blight", "Late Blight Detection", "उशिरा येणारा करपा ओळख"),
    ("leaf_curl", "Leaf Curl Virus", "पाने गुंडाळणे (विषाणू)"),
    ("leaf_spot", "Leaf Spot Detection", "पानावरील ठिपके ओळख"),
    ("bacterial", "Bacterial Leaf Spot", "जिवाणूजन्य ठिपके"),
    ("chlorosis", "Chlorosis Check", "पाने पिवळी पडणे तपासणी"),
    ("mildew", "Powdery Mildew Scan", "भुरी रोग तपासणी"),
    ("blight", "Blight Detection", "करपा रोग ओळख"),
    ("rust", "Rust Disease Scan", "तांबेरा रोग तपासणी"),
    ("healthy", "Healthy Foliage", "निरोगी पाने"),
]


def render_quality_gate(bgr_img, is_mr=False):
    """Silent True if the photo passes. Otherwise shows a warning card and returns checkbox state."""
    q = check_leaf_image_quality(bgr_img, is_mr)
    if q["ok"]:
        return True

    m, f = q["metrics"], q["flags"]
    title = "फोटोची गुणवत्ता तपासणी" if is_mr else "Photo quality check"
    labels = (("तीक्ष्णता", "तेजस्विता", "पानांचे प्रमाण") if is_mr
              else ("Sharpness", "Brightness", "Leaf coverage"))
    chips_data = (
        (labels[0], f"{m['sharpness']:.0f}", f["blur"]),
        (labels[1], f"{m['brightness']:.0f}", f["exposure"]),
        (labels[2], f"{m['coverage']:.1f}%", f["leaf"]),
    )

    chips = ""
    for label, value, bad in chips_data:
        bg, bd, fg = ("#FEF3C7", "#F59E0B", "#92400E") if bad else ("#ECFDF5", "#A7F3D0", "#065F46")
        chips += (f'<span style="display:inline-block;padding:4px 10px;border-radius:999px;'
                  f'font-size:.76rem;font-weight:700;background:{bg};border:1px solid {bd};color:{fg};">'
                  f'{label}: {value}</span>')

    items = "".join(f'<li style="margin-bottom:4px;">{msg}</li>' for msg in q["issues"])
    html = (
        '<div style="background:#FFFBEB;border:1px solid #FDE68A;border-left:5px solid #F59E0B;'
        'border-radius:12px;padding:14px 18px;margin:10px 0 6px 0;color:#92400E;">'
        f'<div style="font-weight:800;font-size:.98rem;margin-bottom:6px;">⚠️ {title}</div>'
        f'<ul style="margin:0 0 10px 0;padding-left:18px;font-size:.9rem;line-height:1.5;color:#92400E;">{items}</ul>'
        f'<div style="display:flex;flex-wrap:wrap;gap:8px;">{chips}</div>'
        '</div>'
    )
    st.markdown(html, unsafe_allow_html=True)

    try:
        key = f"agro_quality_proceed_{hash(bgr_img[::16, ::16].tobytes())}"
    except Exception:
        key = "agro_quality_proceed"
    return st.checkbox("तरीही विश्लेषण सुरू ठेवा" if is_mr else "Proceed with analysis anyway", key=key)


def render_dosage_calculator(res, is_mr=False):
    sev = float(res.get("severity", 0.0))
    if sev < 5.0:
        return

    if is_mr:
        T = {
            "title": "🧮 एकर / गुंठा फवारणी व डोस कॅल्क्युलेटर",
            "unit": "क्षेत्र एकक", "guntha": "गुंठा", "acre": "एकर",
            "area": "शेताचे क्षेत्र", "mode": "उपचार प्रकार",
            "organic": "🌱 सेंद्रिय", "chemical": "🧪 रासायनिक",
            "water": "एकूण पाण्याचे प्रमाण", "pumps": "१५ लि. फवारणी टाकी",
            "pump_unit": "टाक्या", "pump_one": "टाकी", "per_pump": "प्रति पूर्ण १५ लि. टाकी",
            "neem": "कडुनिंब तेल (३ मिली/लि.)", "fung": "बुरशीनाशक (२ ग्रॅम किंवा मिली/लि.)",
            "ml": "मिली", "l": "लि.", "gml": "ग्रॅम / मिली", "kgl": "किग्रॅ / लि.",
            "note": "१ एकर = ४० गुंठे. पाणी: २०० लि./एकर.",
            "boost": " तीव्रता ३५% पेक्षा जास्त असल्याने पाणी १.२५ पट धरले आहे.",
            "tip": "कडुनिंब तेलात १ मिली/लि. द्रव साबण मिसळा. लेबल वाचा व संरक्षक साहित्य वापरा.",
        }
    else:
        T = {
            "title": "🧮 Acre / Guntha Spray & Dosage Calculator",
            "unit": "Area unit", "guntha": "Guntha", "acre": "Acre",
            "area": "Farm area", "mode": "Treatment mode",
            "organic": "🌱 Organic", "chemical": "🧪 Chemical",
            "water": "Total water volume", "pumps": "15 L spray tanks",
            "pump_unit": "tanks", "pump_one": "tank", "per_pump": "per full 15 L tank",
            "neem": "Neem oil (3 ml/L)", "fung": "Fungicide (2 g or ml/L)",
            "ml": "ml", "l": "L", "gml": "g / ml", "kgl": "kg / L",
            "note": "1 Acre = 40 Guntha. Water: 200 L per acre.",
            "boost": " Severity is above 35%, so water is scaled by 1.25x.",
            "tip": "Add 1 ml/L liquid soap to neem oil. Read the product label and wear protective gear.",
        }

    section(T["title"])
    c1, c2, c3 = st.columns(3, gap="medium")
    with c1:
        unit = st.radio(T["unit"], ["guntha", "acre"], horizontal=True,
                        format_func=lambda k: T[k], key="dose_unit")
    with c2:
        area = st.number_input(T["area"], min_value=0.1, max_value=10000.0, value=1.0, step=0.5, key="dose_area")
    with c3:
        mode = st.radio(T["mode"], ["organic", "chemical"], horizontal=True,
                        format_func=lambda k: T[k], key="dose_mode")

    acres = float(area) if unit == "acre" else float(area) / 40.0
    water_l = 200.0 * acres * (1.25 if sev > 35.0 else 1.0)
    pumps = max(1, math.ceil(water_l / 15.0))

    if mode == "organic":
        label = T["neem"]
        total = 3.0 * water_l
        total_txt = f"{total / 1000:.2f} {T['l']}" if total >= 1000 else f"{total:.0f} {T['ml']}"
        pump_txt = f"{3.0 * 15:.0f} {T['ml']}"
    else:
        label = T["fung"]
        total = 2.0 * water_l
        total_txt = f"{total / 1000:.2f} {T['kgl']}" if total >= 1000 else f"{total:.0f} {T['gml']}"
        pump_txt = f"{2.0 * 15:.0f} {T['gml']}"

    boost = T["boost"] if sev > 35.0 else ""
    md(
        '<div class="dose-card"><div class="dose-grid">'
        f'<div class="dose-item"><div class="dose-lab">{esc(T["water"])}</div><div class="dose-val">{water_l:,.0f} {esc(T["l"])}</div></div>'
        f'<div class="dose-item"><div class="dose-lab">{esc(T["pumps"])}</div><div class="dose-val">{pumps} {esc(T["pump_unit"] if pumps != 1 else T["pump_one"])}</div></div>'
        f'<div class="dose-item"><div class="dose-lab">{esc(label)}</div><div class="dose-val">{esc(total_txt)}</div>'
        f'<div class="dose-lab">{esc(pump_txt)} {esc(T["per_pump"])}</div></div>'
        '</div>'
        f'<div class="dose-note">{esc(T["note"])}{esc(boost)}<br>{esc(T["tip"])}</div></div>'
    )


def render_share_bar(crop, diag, res, plan, zone_disp, is_mr):
    try:
        sev = float(res["severity"])
    except (KeyError, TypeError, ValueError):
        sev = 0.0
    try:
        action = str(plan["immediate"][0])
    except (KeyError, IndexError, TypeError):
        action = "—"
    name = str(diag["name"]) if isinstance(diag, dict) and "name" in diag else str(diag)

    if is_mr:
        title = "AgroGuard AI – पीक निदान अहवाल"
        text = (
            f"{title}\n\n"
            f"पीक: {crop}\n"
            f"आढळलेली स्थिती: {name}\n"
            f"तीव्रता: {sev:.1f}% ({zone_disp})\n"
            f"तात्काळ उपाय: {action}\n\n"
            "AgroGuard AI द्वारे शेअर केले"
        )
        labels = {"copy": "अहवाल कॉपी करा", "copied": "कॉपी झाले!",
                  "failed": "कॉपी अयशस्वी", "more": "इतर अ‍ॅप्स", "aria": "अहवाल शेअर करा"}
    else:
        title = "AgroGuard AI – Crop Diagnosis Report"
        text = (
            f"{title}\n\n"
            f"Crop: {crop}\n"
            f"Detected condition: {name}\n"
            f"Severity: {sev:.1f}% ({zone_disp})\n"
            f"Immediate action: {action}\n\n"
            "Shared via AgroGuard AI"
        )
        labels = {"copy": "Copy Report", "copied": "Copied!",
                  "failed": "Copy failed", "more": "More Apps", "aria": "Share report"}

    q = quote(text, safe="")
    data = {
        "title": title,
        "text": text,
        "wa": "https://wa.me/?text=" + q,
        "tg": "https://t.me/share/url?url=" + quote("https://agroguard.ai", safe="") + "&text=" + q,
        "sms": "sms:?&body=" + q,
        "mail": "mailto:?subject=" + quote(title, safe="") + "&body=" + q,
        "labels": labels,
    }
    payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")

    html = """
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Noto+Sans+Devanagari:wght@500;600;700&family=Plus+Jakarta+Sans:wght@500;600;700&display=swap" rel="stylesheet">
<style>
  *{box-sizing:border-box;}
  html,body{margin:0; padding:0; background:transparent; overflow:hidden;}
  body{padding:4px; font-family:'Plus Jakarta Sans','Noto Sans Devanagari','Segoe UI',system-ui,sans-serif;}
  .bar{display:flex; flex-wrap:nowrap; align-items:center; gap:8px; height:60px; padding:0 10px;
    background:#FFFFFF; border:1px solid #E2E8F0; border-radius:12px; overflow-x:auto; overflow-y:hidden; scrollbar-width:none;}
  .bar::-webkit-scrollbar{display:none;}
  .btn{flex:1 0 auto; display:inline-flex; align-items:center; justify-content:center; gap:7px; height:40px; padding:0 14px;
    font:600 13.5px/1 'Plus Jakarta Sans','Noto Sans Devanagari','Segoe UI',system-ui,sans-serif; color:#0F172A; text-decoration:none; white-space:nowrap;
    background:#FFFFFF; border:1px solid #E2E8F0; border-radius:10px; cursor:pointer; transition:background .15s ease, border-color .15s ease, color .15s ease;}
  .btn:hover{background:#ECFDF5; border-color:#047857; color:#065F46;}
  .btn:focus-visible{outline:2px solid #047857; outline-offset:2px;}
  .btn.primary{background:linear-gradient(135deg,#16A34A 0%,#65A30D 100%); border-color:#16A34A; color:#FFFFFF;}
  .btn.primary:hover{background:linear-gradient(135deg,#15803D 0%,#4D7C0F 100%); border-color:#15803D; color:#FFFFFF;}
  .btn.done{background:#065F46; border-color:#065F46; color:#FFFFFF;}
  @media (max-width:520px){.btn{padding:0 11px; font-size:12.5px;}}
  @media (prefers-reduced-motion:reduce){.btn{transition:none;}}
</style>
<div class="bar" role="group" id="bar">
  <a class="btn" id="wa" target="_blank" rel="noopener noreferrer">
    <svg viewBox="0 0 32 32" width="18" height="18" aria-hidden="true">
      <circle cx="16" cy="16" r="16" fill="#25D366"/>
      <path fill="#FFFFFF" d="M23.5 19.2c-.3-.2-1.9-.9-2.2-1-.3-.1-.5-.2-.7.2-.2.3-.8 1-.9 1.2-.2.2-.3.2-.6.1-.3-.2-1.3-.5-2.5-1.5-.9-.8-1.5-1.8-1.7-2.1-.2-.3 0-.5.1-.6.1-.1.3-.3.5-.5.2-.2.2-.3.3-.5.1-.2 0-.4 0-.5-.1-.2-.7-1.7-1-2.3-.3-.6-.5-.5-.7-.5h-.6c-.2 0-.5.1-.8.4-.3.3-1 1-1 2.4s1.1 2.8 1.2 3c.2.2 2.1 3.2 5.1 4.5.7.3 1.3.5 1.7.6.7.2 1.4.2 1.9.1.6-.1 1.9-.8 2.1-1.5.3-.7.3-1.4.2-1.5-.1-.2-.3-.2-.6-.4z"/>
    </svg>
    WhatsApp
  </a>
  <a class="btn" id="tg" target="_blank" rel="noopener noreferrer">
    <svg viewBox="0 0 32 32" width="18" height="18" aria-hidden="true">
      <circle cx="16" cy="16" r="16" fill="#229ED9"/>
      <path fill="#FFFFFF" d="M22.9 10.2c.2-.8-.6-1.4-1.3-1.1L8.4 14.3c-.7.3-.7 1.3.1 1.5l3.3 1 1.3 4.1c.2.6.9.8 1.4.4l1.9-1.6 3.7 2.7c.6.4 1.4.1 1.6-.6l2.2-11.6zm-3.2 2.3-5.9 5.3-.2 2.4-.9-2.9 7-4.8z"/>
    </svg>
    Telegram
  </a>
  <a class="btn" id="sms" target="_blank" rel="noopener noreferrer">
    <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="#475569" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>
    SMS
  </a>
  <a class="btn" id="mail" target="_blank" rel="noopener noreferrer">
    <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="#475569" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect width="20" height="16" x="2" y="4" rx="2"/><path d="m22 7-8.97 5.7a1.94 1.94 0 0 1-2.06 0L2 7"/></svg>
    Email
  </a>
  <button class="btn primary" id="copy" type="button">
    <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect width="14" height="14" x="8" y="8" rx="2" ry="2"/><path d="M4 16c-1.1 0-2-.9-2-2V4c0-1.1.9-2 2-2h10c1.1 0 2 .9 2 2"/></svg>
    <span id="copy-t"></span>
  </button>
  <button class="btn" id="more" type="button">
    <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="#047857" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/><line x1="8.59" x2="15.42" y1="13.51" y2="17.49"/><line x1="15.41" x2="8.59" y1="6.51" y2="10.49"/></svg>
    <span id="more-t"></span>
  </button>
</div>
<script>
(function(){
  var D = __PAYLOAD__;
  var $ = function(id){ return document.getElementById(id); };
  $('bar').setAttribute('aria-label', D.labels.aria);
  $('wa').href = D.wa; $('tg').href = D.tg; $('sms').href = D.sms; $('mail').href = D.mail;
  $('copy-t').textContent = D.labels.copy;
  $('more-t').textContent = D.labels.more;

  function fallbackCopy(t){
    return new Promise(function(resolve){
      var ta = document.createElement('textarea');
      ta.value = t; ta.setAttribute('readonly', '');
      ta.style.cssText = 'position:fixed;top:0;left:0;width:1px;height:1px;opacity:0;';
      document.body.appendChild(ta);
      ta.focus(); ta.select();
      try { ta.setSelectionRange(0, t.length); } catch(e) {}
      var ok = false;
      try { ok = document.execCommand('copy'); } catch(e) {}
      document.body.removeChild(ta);
      resolve(ok);
    });
  }
  async function copyText(t){
    if (navigator.clipboard && window.isSecureContext) {
      try { await navigator.clipboard.writeText(t); return true; } catch(e) {}
    }
    return fallbackCopy(t);
  }

  var timer = null;
  function flash(ok){
    var b = $('copy'), l = $('copy-t');
    l.textContent = ok ? D.labels.copied : D.labels.failed;
    if (ok) b.classList.add('done');
    clearTimeout(timer);
    timer = setTimeout(function(){ l.textContent = D.labels.copy; b.classList.remove('done'); }, 2000);
  }

  $('copy').addEventListener('click', async function(){ flash(await copyText(D.text)); });

  $('more').addEventListener('click', async function(){
    if (navigator.share) {
      try { await navigator.share({ title: D.title, text: D.text }); return; }
      catch(e) { if (e && e.name === 'AbortError') return; }
    }
    flash(await copyText(D.text));
  });
})();
</script>
"""
    components.html(html.replace("__PAYLOAD__", payload), height=68)


def render_voice_reader():
    """Browser-side voice reader for the AgroGuard AI diagnosis report."""
    is_mr = st.session_state.get("lang") == "मराठी"

    if is_mr:
        cfg = {
            "lang": "mr-IN",
            "prefs": ["mr-in", "mr", "mar", "hi-in", "hi"],
            "rate": 0.95,
            "pct": "टक्के",
            "degC": "अंश सेल्सिअस",
            "and": "आणि",
            "s": {
                "play": "🔊 निदान ऐका",
                "pause": "⏸️ थांबवा",
                "resume": "▶️ पुन्हा सुरू करा",
                "stop": "⏹️ बंद करा",
                "ready": "अहवाल ऐकण्यास तयार",
                "speaking": "वाचत आहे...",
                "paused": "थांबवले",
                "done": "वाचन पूर्ण झाले",
                "noReport": "अद्याप निदान अहवाल सापडला नाही. आधी तपासणी करा.",
                "unsupported": "या ब्राउझरमध्ये आवाज वाचन उपलब्ध नाही.",
                "fallback": "मराठी आवाज उपलब्ध नाही. {name} ({lang}) वापरत आहे.",
                "noVoice": "या भाषेसाठी आवाज आढळला नाही. ब्राउझरचा डिफॉल्ट आवाज वापरला जात आहे.",
            },
        }
    else:
        cfg = {
            "lang": "en-IN",
            "prefs": ["en-in", "en-gb", "en-us", "en"],
            "rate": 0.95,
            "pct": "percent",
            "degC": "degrees Celsius",
            "and": "and",
            "s": {
                "play": "🔊 Listen to Diagnosis",
                "pause": "⏸️ Pause",
                "resume": "▶️ Resume",
                "stop": "⏹️ Stop",
                "ready": "Ready to read your report",
                "speaking": "Speaking...",
                "paused": "Paused",
                "done": "Finished reading",
                "noReport": "No diagnosis report found yet. Run an analysis first.",
                "unsupported": "Voice playback isn't supported in this browser.",
                "fallback": "English (India) voice not found. Using {name} ({lang}).",
                "noVoice": "No voice installed for this language. Using the browser default.",
            },
        }

    template = r"""
<!DOCTYPE html>
<html lang="__HTML_LANG__" translate="no">
<head>
<meta charset="utf-8">
<meta name="google" content="notranslate">
<style>
@import url('https://fonts.googleapis.com/css2?family=Noto+Sans+Devanagari:wght@400;500;600;700&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

:root {
    --brand-300: #6ee7b7;
    --brand-400: #34d399;
    --brand-700: #047857;
    --brand-800: #065f46;
    --text-1: #064E3B;
    --text-2: #475569;
    --amber: #fbbf24;
    --red: #fca5a5;
    --r: 12px;
    --ease: cubic-bezier(0.22, 1, 0.36, 1);
}
* { box-sizing: border-box; }
html, body {
    margin: 0;
    background: transparent;
    color: var(--text-1);
    font-family: 'Plus Jakarta Sans', 'Noto Sans Devanagari', system-ui, -apple-system, 'Segoe UI', sans-serif;
    -webkit-font-smoothing: antialiased;
}
.panel {
    position: relative;
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 10px;
    margin: 6px 0 10px 0;
    padding: 10px 12px 13px;
    background: linear-gradient(180deg,#FFFFFF,#F8FAFC);
    border: 1px solid #E2E8F0;
    border-radius: var(--r);
    box-shadow: 0 4px 14px rgba(15,23,42,.06);
    overflow: hidden;
    transition: border-color .3s var(--ease), box-shadow .3s var(--ease);
}
.panel[data-view="speaking"] {
    border-color: rgba(22,163,74,.55);
    box-shadow: 0 4px 18px rgba(22,163,74,.18);
}
button {
    font: inherit;
    font-size: 14px;
    line-height: 1.6;
    min-height: 40px;
    padding: 6px 14px;
    border-radius: var(--r);
    cursor: pointer;
    color: var(--text-1);
    transition: transform .15s var(--ease), box-shadow .28s var(--ease),
                background .28s var(--ease), border-color .28s var(--ease), opacity .2s;
}
button:active:not(:disabled) { transform: scale(0.97); }
button:disabled { opacity: 0.42; cursor: not-allowed; }
button:focus-visible { outline: 2px solid var(--brand-400); outline-offset: 2px; }
.btn-primary {
    font-weight: 700;
    color: #fff;
    background: linear-gradient(135deg,#16A34A 0%,#65A30D 100%);
    border: 1px solid rgba(255,255,255,.3);
    box-shadow: 0 4px 14px rgba(22,163,74,.35), inset 0 1px 0 rgba(255,255,255,.35);
}
.btn-primary:hover:not(:disabled) {
    background: linear-gradient(135deg,#15803D 0%,#4D7C0F 100%);
    border-color: rgba(255,255,255,.4);
    box-shadow: 0 6px 20px rgba(22,163,74,.45), inset 0 1px 0 rgba(255,255,255,.35);
}
.btn-ghost {
    font-weight: 600;
    background: #FFFFFF;
    border: 1px solid #CBD5E1;
    color: #064E3B;
}
.btn-ghost:hover:not(:disabled) {
    background: #ECFDF5;
    border-color: #16A34A;
}
.badge {
    display: inline-flex;
    align-items: center;
    gap: 9px;
    min-height: 34px;
    padding: 4px 12px;
    border-radius: var(--r);
    font-size: 13px;
    font-weight: 600;
    line-height: 1.6;
    color: #475569;
    background: #F8FAFC;
    border: 1px solid #E2E8F0;
}
.panel[data-view="speaking"] .badge { color: #065F46; background: #ECFDF5; border-color: #86EFAC; }
.panel[data-view="paused"] .badge { color: #B45309; background: #FFFBEB; border-color: #FCD34D; }
.panel[data-view="done"] .badge { color: #065F46; background: #ECFDF5; border-color: #86EFAC; }
.panel[data-view="error"] .badge { color: #B91C1C; background: #FEF2F2; border-color: #FCA5A5; }
.count { font-size: 12px; font-weight: 500; color: #475569; font-variant-numeric: tabular-nums; }
.count:empty { display: none; }
.eq { display: none; align-items: flex-end; gap: 3px; height: 16px; }
.eq i {
    display: block; width: 3px; height: 100%;
    background: #16A34A;
    border-radius: 2px;
    transform-origin: bottom;
    transform: scaleY(0.3);
    animation: eq 0.9s ease-in-out infinite;
}
.eq i:nth-child(2) { animation-delay: .15s; }
.eq i:nth-child(3) { animation-delay: .30s; }
.eq i:nth-child(4) { animation-delay: .45s; }
.panel[data-view="speaking"] .eq,
.panel[data-view="paused"] .eq { display: inline-flex; }
.panel[data-view="paused"] .eq i { animation-play-state: paused; background: #D97706; }
@keyframes eq { 0%, 100% { transform: scaleY(0.25); } 50% { transform: scaleY(1); } }
.hint { flex-basis: 100%; margin: 0; font-size: 12px; line-height: 1.6; color: #475569; }
.hint:empty { display: none; }
.progress { position: absolute; left: 0; right: 0; bottom: 0; height: 3px; background: #E2E8F0; }
.progress > div { height: 100%; width: 0%; background: linear-gradient(90deg, var(--brand-700), var(--brand-300)); transition: width .5s var(--ease); }
@media (max-width: 520px) { .panel { gap: 8px; padding: 9px 10px 12px; } button { flex: 1 1 auto; } .badge { flex: 1 1 100%; } }
</style>
</head>
<body class="notranslate">
<div class="panel notranslate" id="panel" data-view="idle">
    <button class="btn-primary" id="play" type="button"></button>
    <button class="btn-ghost" id="pause" type="button" disabled></button>
    <button class="btn-ghost" id="stop" type="button" disabled></button>
    <span class="badge" id="badge" role="status" aria-live="polite">
        <span class="eq" aria-hidden="true"><i></i><i></i><i></i><i></i></span>
        <span id="badge-text"></span>
        <span class="count" id="count"></span>
    </span>
    <p class="hint" id="hint"></p>
    <div class="progress" aria-hidden="true"><div id="bar"></div></div>
</div>

<script>
(function () {
    "use strict";
    const CFG = __CONFIG__;
    const S = CFG.s;
    const $ = (id) => document.getElementById(id);

    const panel = $("panel"), btnPlay = $("play"), btnPause = $("pause"), btnStop = $("stop");
    const badgeText = $("badge-text"), countEl = $("count"), hintEl = $("hint"), barEl = $("bar");

    btnPlay.textContent = S.play;
    btnPause.textContent = S.pause;
    btnStop.textContent = S.stop;
    btnPlay.setAttribute("aria-label", S.play.replace(/[^\p{L}\p{N}\s]/gu, "").trim());

    let parentWin = null, parentDoc = null, synth = null;
    try {
        parentWin = window.parent;
        parentDoc = parentWin.document;
        synth = parentWin.speechSynthesis || null;
    } catch (e) { synth = null; }

    function fit() {
        try {
            const h = Math.max(56, Math.ceil(panel.getBoundingClientRect().height) + 18);
            const fe = window.frameElement;
            if (fe) { fe.style.height = h + "px"; fe.setAttribute("height", h); }
        } catch (e) {}
    }
    if ("ResizeObserver" in window) new ResizeObserver(fit).observe(panel);
    window.addEventListener("load", fit);

    let state = "idle", run = 0, chunks = [], idx = 0, voiceCache = [], chosen = null, wd = null, advanceFn = null;

    function setView(view, msg) {
        state = (view === "speaking" || view === "paused") ? view : "idle";
        panel.dataset.view = view;
        badgeText.textContent = msg;
        btnPlay.disabled = !synth;
        btnPause.disabled = !(state === "speaking" || state === "paused");
        btnStop.disabled = btnPause.disabled;
        btnPause.textContent = state === "paused" ? S.resume : S.pause;
        btnPause.setAttribute("aria-pressed", state === "paused" ? "true" : "false");
        if (state === "idle") countEl.textContent = "";
        fit();
    }
    function updateProgress() {
        if (!chunks.length) { barEl.style.width = "0%"; return; }
        barEl.style.width = Math.round((idx / chunks.length) * 100) + "%";
        if (state !== "idle") countEl.textContent = Math.min(idx + 1, chunks.length) + "/" + chunks.length;
    }

    if (!synth) { setView("error", S.unsupported); btnPlay.disabled = true; return; }
    setView("idle", S.ready);

    const normLang = (l) => (l || "").toLowerCase().replace("_", "-");
    function refreshVoices() {
        try { const v = synth.getVoices(); if (v && v.length) voiceCache = v; } catch (e) {}
        return voiceCache.length > 0;
    }
    synth.addEventListener("voiceschanged", refreshVoices);
    refreshVoices();
    let pollTries = 0;
    const poll = setInterval(() => { if (refreshVoices() || ++pollTries > 20) clearInterval(poll); }, 300);

    function waitForVoices(maxMs) {
        return new Promise((resolve) => {
            if (refreshVoices()) return resolve(true);
            const t0 = Date.now();
            const t = setInterval(() => {
                if (refreshVoices() || Date.now() - t0 > maxMs) { clearInterval(t); resolve(voiceCache.length > 0); }
            }, 100);
        });
    }

    function pickVoice() {
        const prefs = CFG.prefs;
        for (let i = 0; i < prefs.length; i++) {
            const p = prefs[i];
            const matches = voiceCache.filter((v) => {
                const l = normLang(v.lang);
                return p.length <= 3 ? (l === p || l.indexOf(p + "-") === 0) : l === p;
            });
            if (matches.length) {
                matches.sort((a, b) => (b.localService ? 1 : 0) - (a.localService ? 1 : 0));
                return { voice: matches[0], tier: i };
            }
        }
        return { voice: null, tier: -1 };
    }

    function showVoiceHint(pick) {
        if (!pick.voice) { hintEl.textContent = S.noVoice; }
        else if (pick.tier > 0) { hintEl.textContent = S.fallback.replace("{name}", pick.voice.name).replace("{lang}", pick.voice.lang); }
        else { hintEl.textContent = ""; }
        fit();
    }

    const NOISE_SEL = [
        "button", "[role='button']", "input", "textarea", "select", "label[data-baseweb]",
        "[data-baseweb='select']", "[data-baseweb='radio']", "[data-baseweb='input']",
        "[data-testid='stFileUploader']", "[data-testid='stFileUploaderDropzone']",
        "[data-testid='stCameraInput']", "[data-testid='stWidgetLabel']",
        "[data-testid='stRadio']", "[data-testid='stSelectbox']", "[data-testid='stTextInput']",
        "[data-testid='stImage']", "[data-testid='stSpinner']", "[data-testid='stProgress']",
        "[data-testid='stToolbar']", "[data-testid='stDecoration']",
        "iframe", "script", "style", "noscript", "svg", "canvas", "img", "video", "audio",
        ".skiptranslate", ".goog-te-banner-frame", "[aria-hidden='true']", "[hidden]"
    ].join(",");

    const UI_RE = /(upload|drag\s*(and|&)?\s*drop|browse\s*files?|choose\s+(a\s+)?(file|image|photo)|take\s+(a\s+)?photo|limit\s*\d+|\d+\s?(mb|kb)\b|\bjpe?g\b|\bpng\b|click\s+(to|here)|अपलोड|ड्रॅग|ब्राउझ|फाईल|फाइल|कॅमेरा|क्लिक)/i;
    const KEY_RE = /(diagnos|disease|detect|result|prediction|confidence|severity|symptom|treatment|infect|blight|rust|mildew|निदान|रोग|निकाल|आढळ|लक्षण|उपचार|तीव्रता|विश्वास|संसर्ग|करपा|तपासणी)/i;

    function isShown(el) {
        if (!el || el.hidden || el.getAttribute("aria-hidden") === "true") return false;
        const cs = parentWin.getComputedStyle(el);
        return cs.display !== "none" && cs.visibility !== "hidden";
    }
    function isNoise(el) {
        try { if (el.matches(NOISE_SEL)) return true; } catch (e) {}
        const cs = parentWin.getComputedStyle(el);
        return cs.display === "none" || cs.visibility === "hidden";
    }

    function collectBlocks(root) {
        const blocks = [];
        let buf = "", bufEl = null;
        const flush = () => {
            const t = buf.replace(/\s+/g, " ").trim();
            if (t) blocks.push({ el: bufEl, text: t });
            buf = ""; bufEl = null;
        };
        (function walk(node) {
            if (node.nodeType === 3) {
                if (node.nodeValue && node.nodeValue.trim()) {
                    if (!bufEl) bufEl = node.parentElement;
                    buf += node.nodeValue;
                } else { buf += " "; }
                return;
            }
            if (node.nodeType !== 1) return;
            if (node !== root && isNoise(node)) { flush(); return; }
            if (node.tagName === "BR") { flush(); return; }
            const d = parentWin.getComputedStyle(node).display;
            const inline = d.indexOf("inline") === 0 || d === "contents";
            if (!inline) flush();
            for (const c of node.childNodes) walk(c);
            if (!inline) flush();
        })(root);
        flush();
        return blocks;
    }

    function findAnchor(root) {
        const cards = Array.from(root.querySelectorAll(".agro-card")).filter(
            (c) => isShown(c) && !c.closest("[hidden]") && (c.textContent || "").trim()
        );
        if (cards.length) return cards.find((c) => KEY_RE.test(c.textContent)) || cards[0];
        const heads = root.querySelectorAll(
            "h1,h2,h3,h4,h5,h6,[data-testid='stHeading'],[data-testid='stMarkdownContainer'] strong"
        );
        for (const h of heads) {
            const t = h.textContent || "";
            if (KEY_RE.test(t) && !UI_RE.test(t) && isShown(h) && !h.closest(NOISE_SEL)) return h;
        }
        return null;
    }

    function clean(t) {
        t = t
            .replace(/\[([^\]]*)\]\([^)]*\)/g, "$1")
            .replace(/https?:\/\/\S+|www\.\S+/gi, " ")
            .replace(/[\p{Extended_Pictographic}\u{1F3FB}-\u{1F3FF}\u{1F1E6}-\u{1F1FF}\uFE0E\uFE0F\u20E3]/gu, " ")
            .replace(/[•●○▪▫■□◆◇★☆✔✓✗✘▶►◀◄»«]/g, " ")
            .replace(/[→←↑↓➜➤➔⇒]/g, ", ")
            .replace(/[`*_~#<>|\\^]+/g, " ")
            .replace(/(\d)\s*%/g, "$1 " + CFG.pct)
            .replace(/°\s*C\b/g, " " + CFG.degC)
            .replace(/&/g, " " + CFG.and + " ")
            .replace(/\s*[–—]+\s*/g, ", ")
            .replace(/(^|\s)-+(?=\s|$)/g, " ")
            .replace(/[()\[\]{}]/g, ",")
            .replace(/…/g, ".")
            .replace(/([.!?।,;:])(\s*\1)+/g, "$1")
            .replace(/([.!?])\s*[.!?]+/g, "$1")
            .replace(/,\s*([.!?।;:])/g, "$1")
            .replace(/([;:])\s*([.!?।])/g, "$2")
            .replace(/\s+([,.;:!?।])/g, "$1")
            .replace(/,(?=[^\s,])/g, ", ")
            .replace(/\s+/g, " ")
            .replace(/^[\s,;:.!?।]+/, "")
            .trim();
        t = t.replace(/[,\s]+$/, "");
        if (t && !/[.!?।:;]$/.test(t)) t += ".";
        return t;
    }

    function finalize(blocks) {
        const out = [];
        let prev = "";
        for (const b of blocks) {
            if (UI_RE.test(b.text)) continue;
            const t = clean(b.text);
            if (!/[\p{L}\p{N}]/u.test(t)) continue;
            if (t === prev) continue;
            prev = t;
            out.push(t);
        }
        return out;
    }

    function candidateRoots() {
        const roots = [];
        let el = window.frameElement ? window.frameElement.parentElement : null;
        while (el) {
            if (el.matches && el.matches("[data-baseweb='tab-panel']")) roots.push(el);
            el = el.parentElement;
        }
        parentDoc.querySelectorAll("[data-baseweb='tab-panel']").forEach((p) => {
            if (!roots.includes(p) && isShown(p)) roots.push(p);
        });
        const main = parentDoc.querySelector("[data-testid='stMain'], section.main, [data-testid='stAppViewContainer']");
        if (main) roots.push(main);
        return roots;
    }

    function extractReport() {
        for (const root of candidateRoots()) {
            const startMark = root.querySelector("#agro-report-start");
            if (startMark) {
                const endMark = root.querySelector("#agro-report-end");
                const allBlocks = collectBlocks(root);
                const sIdx = allBlocks.findIndex((b) => b.el && (startMark.compareDocumentPosition(b.el) & Node.DOCUMENT_POSITION_FOLLOWING));
                const eIdx = endMark ? allBlocks.findIndex((b) => b.el && (endMark.compareDocumentPosition(b.el) & Node.DOCUMENT_POSITION_FOLLOWING)) : -1;
                if (sIdx >= 0) {
                    const sliced = eIdx > sIdx ? allBlocks.slice(sIdx, eIdx) : allBlocks.slice(sIdx);
                    const resParts = finalize(sliced);
                    if (resParts.join(" ").length >= 20) return resParts;
                }
            }
            const explicit = root.querySelector("#agro-report, [data-agro-report]");
            let parts = [];
            if (explicit) {
                parts = finalize(collectBlocks(explicit));
                if (parts.join(" ").length >= 20) return parts;
                continue;
            }
            const blocks = collectBlocks(root);
            const anchor = findAnchor(root);
            if (anchor) {
                const start = blocks.findIndex((b) => b.el && (
                    anchor === b.el || anchor.contains(b.el) ||
                    (anchor.compareDocumentPosition(b.el) & Node.DOCUMENT_POSITION_FOLLOWING)
                ));
                if (start >= 0) {
                    parts = finalize(blocks.slice(start));
                    if (parts.join(" ").length >= 40) return parts;
                }
            } else {
                parts = finalize(blocks);
                if (parts.join(" ").length >= 200) return parts;
            }
        }
        return [];
    }

    const MAX = 150, MIN = 60;
    const SENT_RE = /(?:[^.!?।]|[.!?।](?!\s|$))+[.!?।]*/g;

    function packWords(str) {
        const words = str.split(/\s+/), res = [];
        let c = "";
        for (const w of words) {
            const next = c ? c + " " + w : w;
            if (next.length > MAX && c) { res.push(c); c = w; } else { c = next; }
        }
        if (c) res.push(c);
        return res;
    }
    function splitLong(s) {
        if (s.length <= MAX) return [s];
        const parts = s.match(/[^,;:]+[,;:]?\s*/g) || [s];
        const res = [];
        let cur = "";
        for (let p of parts) {
            p = p.trim();
            if (!p) continue;
            if (p.length > MAX) {
                if (cur) { res.push(cur); cur = ""; }
                packWords(p).forEach((w) => res.push(w));
            } else if (cur && (cur + " " + p).length > MAX) {
                res.push(cur); cur = p;
            } else { cur = cur ? cur + " " + p : p; }
        }
        if (cur) res.push(cur);
        return res;
    }
    function toChunks(parts) {
        const pieces = [];
        for (const block of parts) {
            const sentences = block.match(SENT_RE) || [block];
            for (const s of sentences) {
                const t = s.trim();
                if (t) splitLong(t).forEach((p) => pieces.push(p));
            }
        }
        const merged = [];
        let cur = "";
        for (const p of pieces) {
            if (!cur) { cur = p; continue; }
            if (cur.length < MIN && cur.length + 1 + p.length <= MAX) cur += " " + p;
            else { merged.push(cur); cur = p; }
        }
        if (cur) merged.push(cur);
        return merged;
    }

    function armWatchdog(len) {
        clearTimeout(wd);
        const ms = 5000 + (len * 130) / CFG.rate;
        wd = setTimeout(() => {
            if (state !== "speaking") return;
            try { synth.cancel(); } catch (e) {}
            const f = advanceFn;
            setTimeout(() => { if (f) f(); }, 120);
        }, ms);
    }

    function speakNext(myRun) {
        if (myRun !== run) return;
        if (idx >= chunks.length) { finish(); return; }

        const text = chunks[idx];
        const u = new parentWin.SpeechSynthesisUtterance(text);
        u.lang = chosen ? chosen.lang : CFG.lang;
        if (chosen) u.voice = chosen;
        u.rate = CFG.rate; u.pitch = 1; u.volume = 1;

        let done = false;
        const advance = () => {
            if (done || myRun !== run) return;
            done = true;
            clearTimeout(wd);
            idx++;
            speakNext(myRun);
        };
        advanceFn = advance;
        u.onstart = () => { if (myRun === run) { updateProgress(); } };
        u.onend = advance;
        u.onerror = (e) => {
            if (e && (e.error === "interrupted" || e.error === "canceled")) return;
            advance();
        };
        parentWin.__agroUtter = u;
        armWatchdog(text.length);
        updateProgress();
        synth.speak(u);
    }

    function finish() {
        clearTimeout(wd);
        barEl.style.width = "100%";
        setView("done", S.done);
    }

    function stopAll(view, msg) {
        run++;
        clearTimeout(wd);
        try { if (synth.paused) synth.resume(); } catch (e) {}
        try { synth.cancel(); } catch (e) {}
        barEl.style.width = "0%";
        setView(view, msg);
    }

    async function onPlay() {
        if (!synth) return;
        if (!refreshVoices()) await waitForVoices(1500);

        const parts = extractReport();
        if (!parts.length) { stopAll("error", S.noReport); return; }

        chunks = toChunks(parts);
        const pick = pickVoice();
        chosen = pick.voice;
        showVoiceHint(pick);

        run++;
        const myRun = run;
        idx = 0;
        clearTimeout(wd);
        const busy = synth.speaking || synth.pending || synth.paused;
        try { if (synth.paused) synth.resume(); } catch (e) {}
        if (busy) { try { synth.cancel(); } catch (e) {} }

        setView("speaking", S.speaking);
        updateProgress();
        if (busy) setTimeout(() => speakNext(myRun), 120);
        else speakNext(myRun);
    }

    function onPauseResume() {
        if (state === "speaking") {
            try { synth.pause(); } catch (e) {}
            clearTimeout(wd);
            setView("paused", S.paused);
            updateProgress();
        } else if (state === "paused") {
            try { synth.resume(); } catch (e) {}
            setView("speaking", S.speaking);
            updateProgress();
            armWatchdog(chunks[idx] ? chunks[idx].length : 100);
            setTimeout(() => {
                if (state === "speaking" && !synth.speaking && !synth.pending) {
                    run++;
                    const myRun = run;
                    try { synth.cancel(); } catch (e) {}
                    setTimeout(() => speakNext(myRun), 120);
                }
            }, 400);
        }
    }

    btnPlay.addEventListener("click", onPlay);
    btnPause.addEventListener("click", onPauseResume);
    btnStop.addEventListener("click", () => stopAll("idle", S.ready));

    function dispose() {
        run++;
        clearTimeout(wd);
        clearInterval(poll);
        try { synth.removeEventListener("voiceschanged", refreshVoices); } catch (e) {}
        try { synth.cancel(); } catch (e) {}
    }
    try { if (parentWin.__agroVoiceDispose) parentWin.__agroVoiceDispose(); } catch (e) {}
    try { synth.cancel(); } catch (e) {}
    parentWin.__agroVoiceDispose = dispose;
    parentWin.addEventListener("pagehide", dispose);
})();
</script>
</body>
</html>
"""

    html = template.replace("__HTML_LANG__", "mr" if is_mr else "en").replace(
        "__CONFIG__", json.dumps(cfg, ensure_ascii=False).replace("</", "<\\/")
    )
    components.html(html, height=64, scrolling=False)


def _lc_slide_svg(n, kind):
    bg = {"healthy": ("#ECFDF5", "#BBF7D0"), "blight": ("#FFF7ED", "#D9F99D"),
          "mildew": ("#F0FDFA", "#BBF7D0"), "chlorosis": ("#FEFCE8", "#D9F99D")}[kind]
    leaf_stops = ('<stop offset="0" stop-color="#4ADE80"/><stop offset="0.55" stop-color="#FDE047"/><stop offset="1" stop-color="#FACC15"/>'
                  if kind == "chlorosis" else
                  '<stop offset="0" stop-color="#86EFAC"/><stop offset="1" stop-color="#15803D"/>')
    leaf = "M-140 20 C-120 -60 0 -80 140 -50 C120 30 30 80 -60 70 C-100 66 -135 50 -140 20 Z"
    veins = "M-90 27 L-72 -22 M-45 21 L-20 -42 M5 8 L40 -40 M-75 33 L-58 62 M-25 25 L2 62 M30 -2 L66 30"
    extra = ""
    if kind == "blight":
        for cx, cy, r in [(-40, 0, 17), (32, -24, 13), (74, -6, 10), (-2, 36, 11)]:
            extra += (f'<circle cx="{cx}" cy="{cy}" r="{r + 8}" fill="#FACC15" opacity=".65"/>'
                      f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="#92400E"/>'
                      f'<circle cx="{cx}" cy="{cy}" r="{r * 0.66:.1f}" fill="none" stroke="#451A03" stroke-width="1.6"/>'
                      f'<circle cx="{cx}" cy="{cy}" r="{r * 0.28:.1f}" fill="#451A03"/>')
        extra += ('<rect x="-66" y="-28" width="52" height="56" rx="4" fill="none" stroke="#EF4444" stroke-width="2.5" stroke-dasharray="7 4"/>'
                  '<text x="-66" y="-33" font-size="13" font-weight="800" fill="#EF4444" font-family="Arial,sans-serif">N</text>')
    elif kind == "mildew":
        for cx, cy, rx, ry in [(-30, -8, 30, 18), (45, -22, 22, 14), (20, 30, 24, 14), (80, 4, 14, 10)]:
            extra += f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="#F8FAFC" opacity=".92"/>'
        extra += ('<rect x="-64" y="-30" width="68" height="46" rx="4" fill="none" stroke="#06B6D4" stroke-width="2.5" stroke-dasharray="7 4"/>'
                  '<text x="-64" y="-35" font-size="13" font-weight="800" fill="#0891B2" font-family="Arial,sans-serif">M</text>')
    elif kind == "chlorosis":
        extra += ('<ellipse cx="70" cy="-14" rx="42" ry="26" fill="#FDE047" opacity=".75"/>'
                  '<rect x="28" y="-44" width="94" height="58" rx="4" fill="none" stroke="#EAB308" stroke-width="2.5" stroke-dasharray="7 4"/>'
                  '<text x="28" y="-49" font-size="13" font-weight="800" fill="#CA8A04" font-family="Arial,sans-serif">C</text>')
    return (
        f'<svg viewBox="0 0 800 190" preserveAspectRatio="xMidYMid slice" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">'
        f'<defs><linearGradient id="lcBg{n}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{bg[0]}"/><stop offset="1" stop-color="{bg[1]}"/></linearGradient>'
        f'<linearGradient id="lcLf{n}" x1="0" y1="1" x2="1" y2="0">{leaf_stops}</linearGradient></defs>'
        f'<rect width="800" height="190" fill="url(#lcBg{n})"/>'
        f'<circle cx="690" cy="40" r="62" fill="#FFFFFF" opacity=".35"/><circle cx="120" cy="170" r="70" fill="#FFFFFF" opacity=".28"/>'
        f'<g transform="translate(700 150) rotate(-35)" opacity=".55"><path d="M0 0C10-30 40-40 70-30C60 0 30 12 0 0Z" fill="#4ADE80"/></g>'
        f'<g transform="translate(610 28) rotate(25) scale(.6)" opacity=".5"><path d="{leaf}" fill="#86EFAC"/></g>'
        f'<g transform="translate(470 98) rotate(-8)">'
        f'<path d="{leaf}" fill="#000" opacity=".10" transform="translate(5 9)"/>'
        f'<path d="{leaf}" fill="url(#lcLf{n})"/>'
        f'<path d="{veins}" stroke="#FFFFFF" stroke-width="2" stroke-linecap="round" opacity=".45"/>'
        f'<path d="M-135 30C-60 20 40 -10 130 -45" stroke="#FFFFFF" stroke-width="3.5" stroke-linecap="round" opacity=".7" fill="none"/>'
        f'{extra}</g></svg>'
    )


def _render_svg_carousel(is_mr=False):
    slides = [
        ("healthy", "Healthy Foliage", "निरोगी पाने", "Healthy · 0-5%"),
        ("blight", "Early Blight Detection", "लवकर येणारा करपा ओळख", "Necrosis · red box"),
        ("mildew", "Powdery Mildew Scan", "भुरी रोग तपासणी", "Mildew · cyan box"),
        ("chlorosis", "Chlorosis Check", "पाने पिवळी पडणे तपासणी", "Chlorosis · yellow box"),
    ]
    parts = []
    for i, (kind, en, mr, tag) in enumerate(slides, 1):
        parts.append(
            f'<div class="lc-slide">{_lc_slide_svg(i, kind)}'
            f'<div class="lc-cap"><span class="lc-tag">{esc(tag)}</span>'
            f'<div class="lc-t">{esc(en)}</div><div class="lc-m">{esc(mr)}</div></div></div>'
        )
    dots = "".join(f'<span class="lc-dot" style="animation-delay:{d}s"></span>' for d in (0, 4, 8, 12))
    hint = "पानाचा फोटो अपलोड करा" if is_mr else "Upload a leaf photo to begin"
    md(
        '<div class="lc notranslate" translate="no">' + "".join(parts)
        + f'<div class="lc-foot">{esc(hint)} {dots}</div></div>'
    )


def _slide_caption(stem):
    key = stem.lower().replace("-", "_").replace(" ", "_").lstrip("0123456789_")
    for word, en, mr in SLIDE_CAPTIONS:
        if word in key:
            return en, mr
    nice = key.replace("_", " ").strip().title() or "Leaf sample"
    return nice, "नमुना पान"


def _slides_signature():
    try:
        names = sorted(n for n in os.listdir(SLIDES_DIR) if n.lower().endswith(SLIDE_EXTS))[:MAX_SLIDES]
    except OSError:
        return ()
    sig = []
    for n in names:
        try:
            info = os.stat(os.path.join(SLIDES_DIR, n))
            sig.append((n, int(info.st_mtime), info.st_size))
        except OSError:
            continue
    return tuple(sig)


@st.cache_data(show_spinner=False)
def _load_slides(signature):
    out = []
    for name, _mtime, _size in signature:
        try:
            img = Image.open(os.path.join(SLIDES_DIR, name))
            img = ImageOps.exif_transpose(img).convert("RGB")
            w, h = img.size
            if w > 900:
                img = img.resize((900, max(1, int(h * 900.0 / w))))
            buf = io.BytesIO()
            img.save(buf, format="JPEG", quality=82, optimize=True)
            out.append((os.path.splitext(name)[0], base64.b64encode(buf.getvalue()).decode("ascii")))
        except Exception:
            continue
    return out


def render_leaf_carousel(is_mr=False):
    slides = _load_slides(_slides_signature())
    if not slides:
        _render_svg_carousel(is_mr)
        return
    n = len(slides)
    per = 4.0
    total = per * n
    p = 100.0 / n
    hint = "पानाचा फोटो अपलोड करा" if is_mr else "Upload a leaf photo to begin"
    parts, dots, css = [], "", ""
    if n > 1:
        css = (
            f"@keyframes lc-fade-{n}{{0%{{opacity:0;transform:scale(1.04)}}{p * 0.16:.2f}%{{opacity:1}}"
            f"{p:.2f}%{{opacity:1;transform:scale(1)}}{p * 1.2:.2f}%{{opacity:0}}100%{{opacity:0;transform:scale(1)}}}}"
            f"@keyframes lc-dot-{n}{{0%{{background:#16A34A;transform:scale(1.35)}}{p:.2f}%{{background:#16A34A;transform:scale(1.35)}}"
            f"{p + 0.1:.2f}%{{background:#A7F3D0;transform:scale(1)}}100%{{background:#A7F3D0;transform:scale(1)}}}}"
        )
    for i, (stem, b64) in enumerate(slides):
        en, mr = _slide_caption(stem)
        anim = (f"animation:lc-fade-{n} {total:.0f}s infinite both;animation-delay:{i * per:.0f}s"
                if n > 1 else "animation:none;opacity:1")
        parts.append(
            f'<div class="lc-slide" style="{anim}"><img class="lc-img" alt="" src="data:image/jpeg;base64,{b64}">'
            f'<div class="lc-cap"><span class="lc-tag">Sample {i + 1}/{n}</span>'
            f'<div class="lc-t">{esc(en)}</div><div class="lc-m">{esc(mr)}</div></div></div>'
        )
        if n > 1:
            dots += f'<span class="lc-dot" style="animation:lc-dot-{n} {total:.0f}s infinite both;animation-delay:{i * per:.0f}s"></span>'
    md(
        (f"<style>{css}</style>" if css else "")
        + '<div class="lc notranslate" translate="no">' + "".join(parts)
        + f'<div class="lc-foot">{esc(hint)} {dots}</div></div>'
    )


def render_leaf_preview(img_bytes, name, is_mr=False):
    try:
        card = st.container(key="leaf_preview_card")
    except TypeError:
        card = st.container()
    with card:
        md(f'<div class="panel-title" style="margin-top:0">{"🖼️ निवडलेले पान" if is_mr else "🖼️ Leaf preview"}</div>')
        _a, _b, _c = st.columns([1, 2.2, 1])
        with _b:
            call_stretch(st.image, img_bytes)
        label = "फाईल / स्रोत" if is_mr else "File / source"
        md(f'<div class="lp-cap">📎 {label}: {esc(name or "Leaf image")}</div>')