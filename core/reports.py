import base64
import hashlib
from datetime import datetime

import cv2
import plotly.graph_objects as go
import streamlit as st

from core.config import APP_VERSION, CHART_FONT, SAFETY_NOTE, ZONE_TABLE
from core.diagnosis import severity_zone
from ui.styles import esc


def make_gauge(value, title, steps, bar_color, ticks, number_color="#065F46"):
    fig = go.Figure(go.Indicator(
        mode="gauge+number", value=round(value, 1),
        number={"suffix": "%", "font": {"size": 42, "color": number_color}},
        title={"text": title, "font": {"size": 15, "color": "#475569"}},
        gauge={
            "axis": {"range": [0, 100], "tickvals": ticks, "tickcolor": "#64748B", "tickfont": {"color": "#475569"}},
            "bar": {"color": bar_color, "thickness": 0.30},
            "bgcolor": "rgba(0,0,0,0)", "borderwidth": 0,
            "steps": steps,
            "threshold": {"line": {"color": "#065F46", "width": 3}, "thickness": 0.85, "value": value},
        },
    ))
    fig.update_layout(height=270, margin=dict(l=24, r=24, t=56, b=8), paper_bgcolor="rgba(0,0,0,0)", font=CHART_FONT)
    return fig


def severity_gauge(sev, color):
    steps = [
        {"range": [0, 5], "color": "rgba(16,185,129,0.38)"},
        {"range": [5, 25], "color": "rgba(163,230,53,0.32)"},
        {"range": [25, 50], "color": "rgba(245,158,11,0.34)"},
        {"range": [50, 100], "color": "rgba(239,68,68,0.38)"},
    ]
    return make_gauge(sev, "Infection Severity Zone", steps, color, [0, 5, 25, 50, 100])


def health_gauge(score):
    steps = [
        {"range": [0, 50], "color": "rgba(239,68,68,0.38)"},
        {"range": [50, 75], "color": "rgba(245,158,11,0.34)"},
        {"range": [75, 95], "color": "rgba(163,230,53,0.32)"},
        {"range": [95, 100], "color": "rgba(16,185,129,0.38)"},
    ]
    color = "#10B981" if score >= 95 else "#A3E635" if score >= 75 else "#F59E0B" if score >= 50 else "#EF4444"
    return make_gauge(score, "Field Health Score", steps, color, [0, 50, 75, 95, 100])


def composition_donut(res):
    labels = ["Healthy tissue", "Necrosis / blight", "Chlorosis", "Powdery mildew"]
    values = [res["healthy"], res["necro_pct"], res["chlor_pct"], res["mildew_pct"]]
    fig = go.Figure(go.Pie(
        labels=labels, values=values, hole=0.62, sort=False, textinfo="percent",
        marker=dict(colors=["#10B981", "#EF4444", "#FACC15", "#22D3EE"], line=dict(color="#FFFFFF", width=2)),
    ))
    fig.update_layout(
        height=270, margin=dict(l=10, r=10, t=36, b=10), paper_bgcolor="rgba(0,0,0,0)", font=CHART_FONT,
        title=dict(text="Leaf Tissue Composition", font=dict(size=15, color="#475569"), x=0.5),
        legend=dict(orientation="v", font=dict(size=11)),
    )
    return fig


def zone_chips(sev):
    current = severity_zone(sev)[0]
    chips = []
    for rng, name, color in ZONE_TABLE:
        active = " active" if name == current else ""
        chips.append(f'<span class="chip{active}" style="--c:{color}"><span class="sw"></span>{rng} {name}</span>')
    return '<div class="zones">' + "".join(chips) + "</div>"


def jpeg_b64(rgb):
    ok, buf = cv2.imencode(".jpg", cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR), [int(cv2.IMWRITE_JPEG_QUALITY), 88])
    return base64.b64encode(buf.tobytes()).decode("ascii") if ok else ""


def build_txt_report(crop, source, res, diag, info, plan):
    def bullets(items):
        return "\n".join(f"  - {i}" for i in items)

    lines = [
        "=" * 64,
        f"AGROGUARD AI {APP_VERSION} - CROP DIAGNOSIS REPORT",
        "=" * 64,
        f"Generated : {datetime.now().strftime('%Y-%m-%d %H:%M')}",
        f"Crop      : {crop}",
        f"Input     : {source}",
        "",
        "DIAGNOSIS",
        f"  Condition         : {diag['name']} ({info['sci']}; {info['category']})",
        f"  Infection severity: {res['severity']:.1f}%  ->  {diag['zone']} zone",
        f"  Healthy tissue    : {res['healthy']:.1f}%",
        f"  Confidence        : {diag['conf']:.1f}% (heuristic evidence score)",
        f"  Breakdown         : Necrosis {res['necro_pct']:.1f}% | Chlorosis {res['chlor_pct']:.1f}% | Powdery mildew {res['mildew_pct']:.1f}%",
        f"  Lesions detected  : {res['lesion_total']}",
        "",
        "WHAT IT LOOKS LIKE", f"  {info['symptoms']}",
        "",
        "LIKELY CAUSE", f"  {info['causes']}",
        "",
        "IMMEDIATE ACTION", bullets(plan["immediate"]),
        "",
        "ORGANIC / BIO-CONTROL TREATMENT", bullets(plan["organic"]),
        "",
        plan["chem_title"].upper(), bullets(plan["chemical"]),
        "",
        "PREVENTIVE MEASURES FOR SURROUNDING CROPS", bullets(plan["prevention"]),
        "",
        "SAFETY NOTE", f"  {SAFETY_NOTE}",
        "=" * 64,
    ]
    return "\n".join(lines)


def build_html_report(crop, source, res, diag, info, plan):
    def ul(items):
        return "<ul>" + "".join(f"<li>{esc(i)}</li>" for i in items) + "</ul>"

    imgs = (
        f'<div class="imgs"><figure><img src="data:image/jpeg;base64,{jpeg_b64(res["img_original"])}"><figcaption>Original leaf</figcaption></figure>'
        f'<figure><img src="data:image/jpeg;base64,{jpeg_b64(res["img_overlay"])}"><figcaption>Lesion overlay (red = necrosis, yellow = chlorosis, cyan = mildew)</figcaption></figure></div>'
    )
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<title>AgroGuard AI Diagnosis Report</title>
<style>
body{{font-family:Segoe UI,Arial,sans-serif;color:#0f172a;max-width:860px;margin:24px auto;padding:0 18px;line-height:1.5}}
h1{{color:#0F5132;margin-bottom:0}} h2{{color:#0F5132;border-bottom:2px solid #10B981;padding-bottom:4px;margin-top:26px}}
.meta{{color:#64748b;font-size:.9rem}} .grid{{display:flex;gap:12px;flex-wrap:wrap;margin:14px 0}}
.k{{flex:1;min-width:150px;border:1px solid #cbd5e1;border-radius:12px;padding:10px 14px}}
.k b{{display:block;font-size:1.4rem;color:{diag['zcolor']}}} .imgs{{display:flex;gap:12px;flex-wrap:wrap}}
figure{{margin:0;flex:1;min-width:260px}} img{{width:100%;border-radius:10px;border:1px solid #cbd5e1}}
figcaption{{font-size:.8rem;color:#64748b}} .note{{background:#fffbeb;border:1px solid #fcd34d;border-radius:10px;padding:10px 14px;font-size:.85rem}}
</style></head><body>
<h1>AgroGuard AI - Crop Diagnosis Report</h1>
<div class="meta">{esc(APP_VERSION)} | Generated {esc(datetime.now().strftime('%Y-%m-%d %H:%M'))} | Crop: {esc(crop)} | Input: {esc(source)}</div>
<h2>Diagnosis: {esc(diag['name'])}</h2>
<div class="meta">{esc(info['sci'])} | {esc(info['category'])}</div>
<div class="grid">
<div class="k">Infection severity<b>{res['severity']:.1f}%</b>{esc(diag['zone'])} zone</div>
<div class="k">Healthy tissue<b>{res['healthy']:.1f}%</b></div>
<div class="k">Confidence<b>{diag['conf']:.1f}%</b>heuristic score</div>
<div class="k">Lesions detected<b>{res['lesion_total']}</b></div></div>
<p>Breakdown: Necrosis {res['necro_pct']:.1f}% | Chlorosis {res['chlor_pct']:.1f}% | Powdery mildew {res['mildew_pct']:.1f}%</p>
{imgs}
<h2>What it looks like</h2><p>{esc(info['symptoms'])}</p>
<h2>Likely cause</h2><p>{esc(info['causes'])}</p>
<h2>Immediate action</h2>{ul(plan['immediate'])}
<h2>Organic / bio-control treatment</h2>{ul(plan['organic'])}
<h2>{esc(plan['chem_title'])}</h2>{ul(plan['chemical'])}
<h2>Preventive measures for surrounding crops</h2>{ul(plan['prevention'])}
<div class="note"><b>Safety note.</b> {esc(SAFETY_NOTE)}</div>
</body></html>"""


def build_batch_txt(crop, rows, field_health, advisory):
    lines = [
        "=" * 64, f"AGROGUARD AI {APP_VERSION} - FIELD BATCH REPORT", "=" * 64,
        f"Generated : {datetime.now().strftime('%Y-%m-%d %H:%M')}", f"Crop      : {crop}",
        f"Field health score: {field_health:.1f}%", f"Advisory  : {advisory}", "",
        "LEAF-BY-LEAF RESULTS",
    ]
    for r in rows:
        lines.append(f"  - {r['file']}: {r['name']} | severity {r['severity']:.1f}% ({r['zone']}) | healthy {r['healthy']:.1f}% | confidence {r['conf']:.0f}%")
    lines += ["", "SAFETY NOTE", f"  {SAFETY_NOTE}", "=" * 64]
    return "\n".join(lines)


def init_state():
    st.session_state.setdefault("history", [])
    st.session_state.setdefault("scan_sigs", set())


def log_scan(sig, source, crop, diag, res):
    if sig in st.session_state.scan_sigs:
        return
    st.session_state.scan_sigs.add(sig)
    st.session_state.history.append({
        "Time": datetime.now().strftime("%H:%M:%S"),
        "Source": source,
        "Crop": crop,
        "Condition": diag["name"],
        "Severity (%)": round(res["severity"], 1),
        "Healthy (%)": round(res["healthy"], 1),
        "Confidence (%)": round(diag["conf"], 1),
        "Zone": diag["zone"],
    })


def clear_history():
    st.session_state.history = []


def make_sig(data, crop, source):
    return hashlib.md5(data).hexdigest() + "|" + crop + "|" + source