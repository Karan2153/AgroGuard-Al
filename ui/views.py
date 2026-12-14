from collections import Counter
from datetime import datetime

import cv2
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from core.config import (
    CHART_FONT,
    COL_CHLOR,
    COL_LEAF,
    COL_MILDEW,
    COL_NECRO,
    CROPS,
    GENERIC_PREVENTION,
    SAFETY_NOTE,
    ZONE_TABLE,
)
from core.diagnosis import build_plan, diagnose, severity_zone
from core.diseases import DISEASE_LIST, DISEASES
from core.reports import (
    build_batch_txt,
    build_html_report,
    build_txt_report,
    clear_history,
    composition_donut,
    health_gauge,
    log_scan,
    make_sig,
    severity_gauge,
    zone_chips,
)
from core.vision import analyze_leaf, make_demo_leaf
from ui.components import (
    render_dosage_calculator,
    render_leaf_carousel,
    render_leaf_preview,
    render_quality_gate,
    render_share_bar,
    render_voice_reader,
)
from ui.styles import (
    alert,
    call_stretch,
    esc,
    html_table,
    kpi,
    md,
    pill,
    plan_card,
    plotly_show,
    section,
    show_image,
    t,
    tr,
    tr_list,
)


def render_views(res):
    views = [
        ("1. Original leaf image", res["img_original"]),
        ("2. Isolated leaf mask (background removed)", res["img_isolated"]),
        ("3. Multi-colour lesion overlay", res["img_overlay"]),
        ("4. Contours and lesion bounding boxes", res["img_boxes"]),
    ]
    for row in range(2):
        cols = st.columns(2, gap="medium")
        for i, col in enumerate(cols):
            title, img = views[row * 2 + i]
            with col:
                md(f'<div class="panel-title">{esc(title)}</div>')
                show_image(img)
    md(
        '<div class="legend">'
        f'<span><span class="k" style="background:rgb{COL_NECRO}"></span>Red: necrosis / blight (N)</span>'
        f'<span><span class="k" style="background:rgb{COL_CHLOR}"></span>Yellow: chlorosis (C)</span>'
        f'<span><span class="k" style="background:rgb{COL_MILDEW}"></span>Cyan: powdery mildew (M)</span>'
        f'<span><span class="k" style="background:rgb{COL_LEAF}"></span>Green outline: leaf boundary</span>'
        "</div>"
    )


def render_report(crop, source, res, diag, info):
    render_voice_reader()
    is_mr = st.session_state.get("lang") == "मराठी"
    zone, zcolor = diag["zone"], diag["zcolor"]
    zone_disp = tr(zone) if is_mr else zone
    plan = build_plan(info, zone)

    if is_mr:
        plan["immediate"] = tr_list(plan["immediate"])
        plan["organic"] = tr_list(plan["organic"])
        plan["chemical"] = tr_list(plan["chemical"])
        plan["prevention"] = tr_list(plan["prevention"])

    st.markdown('<span id="agro-report-start"></span>', unsafe_allow_html=True)

    md(
        f'<div class="diag" style="--c:{zcolor}"><div class="diag-left"><div class="diag-ico">{info["icon"]}</div>'
        f'<div><div class="diag-eyebrow">Diagnosis for {esc(crop)}</div><div class="diag-name">{esc(diag["name"])}</div>'
        f'<div class="diag-sci">{esc(info["sci"])} | {esc(info["category"])}</div></div></div>'
        f'<div class="pill big" style="--c:{zcolor}">{esc(zone_disp)}</div></div>'
    )

    k1, k2, k3, k4 = st.columns(4, gap="medium")
    with k1:
        md(kpi("🩺", t("detected_cond", "Detected Condition"), esc(diag["name"]), f"Pattern: {esc(res['lesion_pattern'])} lesions", "#0284C7", small=True))
    with k2:
        md(kpi("🔥", t("severity", "Infection Severity"), f"{res['severity']:.1f}%", f"{esc(zone_disp)} | {res['lesion_total']} lesions", zcolor))
    with k3:
        md(kpi("🌿", t("healthy_tissue", "Healthy Tissue"), f"{res['healthy']:.1f}%", "of detected leaf area", "#10B981"))
    with k4:
        md(kpi("🎯", t("confidence", "Confidence Score"), f"{diag['conf']:.0f}%", "heuristic evidence score", "#7C3AED"))

    g1, g2 = st.columns([1.2, 1], gap="medium")
    with g1:
        plotly_show(severity_gauge(res["severity"], zcolor), "gauge_scan")
        md(zone_chips(res["severity"]))
    with g2:
        plotly_show(composition_donut(res), "donut_scan")

    secondary = ""
    if diag["secondary"]:
        secondary = f'<div class="muted" style="margin-top:8px">Also detected: {esc(", ".join(diag["secondary"]))}</div>'
    md(
        '<div class="grid2">'
        f'<div class="card"><div class="h">{esc(t("what_looks", "What it looks like"))}</div><div>{esc(tr(info["symptoms"]))}</div>{secondary}</div>'
        f'<div class="card"><div class="h">{esc(t("likely_cause", "Likely cause"))}</div><div>{esc(tr(info["causes"]))}</div></div></div>'
    )

    section(t("treat_plan", "🧑‍🌾 Agronomist Treatment Plan"), f"Recommended actions for {diag['name']} at {zone.lower()} severity.")
    md(
        '<div class="grid2">'
        + plan_card("🚨", t("imm_action", "Immediate Action"), plan["immediate"], "#EF4444")
        + plan_card("🌱", t("org_treat", "Organic / Bio-Control Treatment"), plan["organic"], "#10B981")
        + plan_card("🧪", t("chem_treat", plan["chem_title"]), plan["chemical"], "#F59E0B")
        + plan_card("🛡️", t("prev_treat", "Preventive Measures for Surrounding Crops"), plan["prevention"], "#38BDF8")
        + "</div>"
    )

    render_dosage_calculator(res, is_mr)
    alert("info", t("safety_title", "Use chemicals responsibly"), t("safety_note", SAFETY_NOTE))
    st.markdown('<span id="agro-report-end"></span>', unsafe_allow_html=True)

    with st.expander("🔍 " + t("diag_views_exp", "Diagnostic Views - how AgroGuard analysed this leaf"), expanded=False):
        render_views(res)

    section("📤 " + t("share_dl", "Share & Download"), "Send the report to a family member, an agronomist or a WhatsApp group.")
    render_share_bar(crop, diag, res, plan, zone_disp, is_mr)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    d1, d2, _ = st.columns([1, 1, 1])
    with d1:
        call_stretch(
            st.download_button, "⬇️ Download Report (.html)",
            data=build_html_report(crop, source, res, diag, info, plan).encode("utf-8"),
            file_name=f"agroguard_report_{stamp}.html", mime="text/html", key="dl_report_html",
        )
    with d2:
        call_stretch(
            st.download_button, "⬇️ Download Report (.txt)",
            data=build_txt_report(crop, source, res, diag, info, plan).encode("utf-8"),
            file_name=f"agroguard_report_{stamp}.txt", mime="text/plain", key="dl_report_txt",
        )
    st.caption("Tip: open the .html report in a browser and use Print > Save as PDF for a PDF copy.")


def view_scanner():
    section("🔬 Live Leaf Scanner", "Upload or capture a single leaf. AgroGuard isolates the leaf, measures the damage and builds a treatment plan.")
    left, right = st.columns([1.35, 1], gap="large")

    with right:
        md(
            '<div class="card"><div class="h">Tips for a reliable scan</div><ul>'
            "<li>Photograph one leaf in daylight, filling at least a quarter of the frame.</li>"
            "<li>Use a plain background such as soil, paper or a hand; avoid strong glare.</li>"
            "<li>Keep the camera steady and in focus; upper surface facing the camera.</li>"
            "<li>Live camera needs HTTPS or localhost and browser permission.</li></ul></div>"
        )
        md(
            '<div class="card" style="margin-top:12px"><div class="h">What you will get</div><ul>'
            "<li>Disease name, severity score and confidence</li>"
            "<li>Organic and chemical treatment plan</li>"
            "<li>Acre / Guntha spray and dosage calculator</li>"
            "<li>Voice report and share options in English and Marathi</li></ul></div>"
        )
        use_demo = st.checkbox("🧪 Use built-in demo leaf (no photo handy)", key="use_demo")

    with left:
        md('<div class="stp"><span class="stp-n">1</span>Choose your crop</div>')
        crop = st.selectbox("🌾 Crop type", CROPS, key="scan_crop", label_visibility="collapsed")
        md('<div class="stp"><span class="stp-n">2</span>Add a leaf photo</div>')
        mode = st.radio(
            "Input method", ["📁 Upload leaf image", "📷 Live camera capture"],
            horizontal=True, key="scan_mode", label_visibility="collapsed",
        )
        if mode.startswith("📁"):
            file = st.file_uploader("Upload leaf image (JPG, PNG, JPEG)", type=["jpg", "jpeg", "png"], key="scan_upload")
            source = "Upload"
        else:
            file = st.camera_input("Capture a leaf photo", key="scan_camera")
            source = "Camera"

        _is_mr = st.session_state.get("lang") == "मराठी"
        if file is not None:
            render_leaf_preview(
                file.getvalue(),
                getattr(file, "name", None) if source == "Upload" else "Camera capture",
                _is_mr,
            )
        elif use_demo:
            render_leaf_preview(make_demo_leaf(), "Built-in demo leaf", _is_mr)
        else:
            render_leaf_carousel(_is_mr)

    if file is not None:
        data = file.getvalue()
    elif use_demo:
        data, source = make_demo_leaf(), "Demo leaf"
    else:
        md(
            '<div class="empty"><b>Ready when you are.</b><br>Upload a leaf photo, capture one with your camera, '
            "or tick the demo leaf to see a full diagnosis.</div>"
        )
        return

    with st.spinner("Isolating the leaf and analysing symptoms..."):
        res = analyze_leaf(data)

    if not res["ok"]:
        alert("warn", "No leaf detected", res["reason"] + " Try another photo with a clearly visible green leaf.")
        return
    if source != "Demo leaf":
        bgr = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
        if not render_quality_gate(bgr, is_mr=(st.session_state.get("lang") == "मराठी")):
            return
    diag = diagnose(res, crop)
    info = DISEASES[diag["name"]]
    log_scan(make_sig(data, crop, source), source, crop, diag, res)
    render_report(crop, source, res, diag, info)
    st.caption("✅ This scan was saved to the History tab.")


def view_batch():
    section("📊 Multi-Image Field Batch Analysis", "Compare up to 4 leaves sampled from different plants to estimate overall field health.")
    crop = st.selectbox("🌾 Crop type", CROPS, key="batch_crop")
    files = st.file_uploader(
        "Upload up to 4 leaf images (JPG, PNG, JPEG)", type=["jpg", "jpeg", "png"],
        accept_multiple_files=True, key="batch_upload",
    )
    if not files:
        md(
            '<div class="empty"><b>Add 2 to 4 leaf photos.</b><br>Sample leaves from different spots in the field '
            "(for example a zig-zag walk) for a more representative score.</div>"
        )
        return
    if len(files) > 4:
        alert("warn", "Only the first 4 images are analysed", f"You uploaded {len(files)} images; the extra ones were ignored.")
        files = files[:4]

    rows, skipped = [], []
    with st.spinner("Analysing field sample..."):
        for f in files:
            data = f.getvalue()
            res = analyze_leaf(data)
            if not res["ok"]:
                skipped.append(f"{f.name}: {res['reason']}")
                continue
            diag = diagnose(res, crop)
            log_scan(make_sig(data, crop, "Batch"), "Batch", crop, diag, res)
            rows.append({"file": f.name, "res": res, "diag": diag, "name": diag["name"], "zone": diag["zone"],
                         "severity": res["severity"], "healthy": res["healthy"], "conf": diag["conf"]})

    for msg in skipped:
        alert("warn", "Image skipped - no leaf detected", msg)
    if not rows:
        return

    n = len(rows)
    field_health = float(np.mean([r["healthy"] for r in rows]))
    avg_sev = 100.0 - field_health
    infected = [r for r in rows if r["severity"] >= 5]
    frac = len(infected) / n
    worst = max(rows, key=lambda r: r["severity"])
    zone, zcolor = severity_zone(avg_sev)
    dom_counter = Counter(r["name"] for r in infected)
    dominant = dom_counter.most_common(1)[0][0] if dom_counter else "Healthy Leaf"

    if not infected:
        level, advisory = "Healthy field", "All sampled leaves look healthy. Continue weekly scouting and keep preventive neem sprays on a 14-day cycle."
    elif avg_sev > 50 or frac >= 0.75:
        level, advisory = "Field-wide outbreak", "Most sampled leaves are infected. Treat the whole block immediately, repeat sprays every 5-7 days and isolate or remove the worst plants."
    elif frac >= 0.5:
        level, advisory = "Widespread infection", "At least half of the sampled leaves are infected. Spray the affected block now, scout neighbouring rows and re-sample in 7 days."
    else:
        level, advisory = "Localised infection", "Infection is limited to part of the sample. Spot-treat the affected plants and their neighbours, remove infected leaves and re-sample in 7 days."

    k1, k2, k3, k4 = st.columns(4, gap="medium")
    with k1:
        md(kpi("🌾", "Field Health Score", f"{field_health:.1f}%", esc(level), zcolor))
    with k2:
        md(kpi("🍃", "Leaves Infected", f"{len(infected)} / {n}", "severity of 5% or more", "#F59E0B"))
    with k3:
        md(kpi("📉", "Average Severity", f"{avg_sev:.1f}%", f"{esc(zone)} zone", zcolor))
    with k4:
        md(kpi("🩺", "Dominant Condition", esc(dominant), f"Worst leaf: {esc(worst['file'])}", "#0284C7", small=True))

    c1, c2 = st.columns([1, 1.3], gap="medium")
    with c1:
        plotly_show(health_gauge(field_health), "gauge_batch")
    with c2:
        labels = [f"Leaf {i + 1}" for i in range(n)]
        fig = go.Figure()
        for title, key, color in [("Healthy", "healthy", "#10B981"), ("Necrosis", "necro_pct", "#EF4444"),
                                  ("Chlorosis", "chlor_pct", "#FACC15"), ("Powdery mildew", "mildew_pct", "#22D3EE")]:
            fig.add_bar(x=labels, y=[r["res"][key] for r in rows], name=title, marker_color=color)
        fig.update_layout(
            barmode="stack", height=270, margin=dict(l=10, r=10, t=36, b=10), paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)", font=CHART_FONT,
            title=dict(text="Leaf Area Breakdown (%)", font=dict(size=15, color="#475569"), x=0.5),
            yaxis=dict(range=[0, 100], gridcolor="rgba(148,163,184,.15)"), legend=dict(orientation="h", y=-0.2),
        )
        plotly_show(fig, "bar_batch")

    section("🍃 Leaf-by-Leaf Results")
    cols = st.columns(n, gap="medium")
    for i, (col, r) in enumerate(zip(cols, rows)):
        with col:
            md(f'<div class="panel-title">Leaf {i + 1}: {esc(r["file"])}</div>')
            show_image(r["res"]["img_overlay"])
            md(
                f'<div>{pill(r["zone"], severity_zone(r["severity"])[1])} '
                f'<span class="muted" style="font-size:.85rem">{r["severity"]:.1f}% severity</span></div>'
                f'<div style="font-weight:700;margin-top:6px">{esc(r["name"])}</div>'
            )

    section("🧑‍🌾 Field Advisory")
    info = DISEASES[dominant]
    items = [advisory]
    if infected:
        items.append(f"Most common condition: {dominant}. Organic first choice: {info['organic'][0]}")
        items.append(f"Chemical option if needed: {info['chemical'][0]}")
    items.append("Four leaves is a small sample - collect leaves from several plants and re-scan to confirm before treating a whole field.")
    md('<div class="grid2">' + plan_card("📋", level, items, zcolor) + plan_card("🛡️", "Preventive Measures", info["prevention"] + GENERIC_PREVENTION, "#38BDF8") + "</div>")

    call_stretch(
        st.download_button, "⬇️ Download Field Report (.txt)",
        data=build_batch_txt(crop, rows, field_health, advisory).encode("utf-8"),
        file_name=f"agroguard_field_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt",
        mime="text/plain", key="dl_batch_txt",
    )


def view_encyclopedia():
    section("📚 Crop Disease Encyclopedia", "Searchable reference for symptoms, causes and treatments.")
    c1, c2, c3 = st.columns([2, 1, 1], gap="medium")
    with c1:
        query = st.text_input("Search", placeholder="Search by disease, symptom, pathogen or treatment (e.g. blight, sulfur)", key="enc_query")
    with c2:
        crop_f = st.selectbox("Crop", ["All crops"] + CROPS, key="enc_crop")
    with c3:
        cats = ["All types"] + sorted({d["category"] for d in DISEASE_LIST})
        cat_f = st.selectbox("Type", cats, key="enc_cat")

    q = query.strip().lower()
    results = []
    for d in DISEASE_LIST:
        if crop_f != "All crops" and crop_f not in d["crops"]:
            continue
        if cat_f != "All types" and d["category"] != cat_f:
            continue
        haystack = " ".join([
            d["name"], d["sci"], d["category"], d["symptoms"], d["causes"],
            " ".join(d["organic"]), " ".join(d["chemical"]), " ".join(d["crops"]),
        ]).lower()
        if q and q not in haystack:
            continue
        results.append(d)

    st.caption(f"{len(results)} of {len(DISEASE_LIST)} entries shown")
    if not results:
        md('<div class="empty"><b>No matching entries.</b><br>Try a shorter keyword or reset the crop and type filters.</div>')
        return

    for d in results:
        with st.expander(f"{d['icon']}  {d['name']}  |  {d['category']}"):
            crops_html = "".join(pill(c, "#10B981") for c in d["crops"])
            md(
                f'<div class="enc-head"><span class="muted"><i>{esc(d["sci"])}</i></span>{crops_html}</div>'
                '<div class="grid2">'
                f'<div class="card"><div class="h">🔎 Symptoms</div><div>{esc(d["symptoms"])}</div></div>'
                f'<div class="card"><div class="h">🧬 Causes and conditions</div><div>{esc(d["causes"])}</div></div>'
                + plan_card("🌱", "Organic / Bio-Control", d["organic"], "#10B981")
                + plan_card("🧪", d["chem_title"], d["chemical"], "#F59E0B")
                + plan_card("🚨", "Immediate Action", d["immediate"], "#EF4444")
                + plan_card("🛡️", "Prevention", d["prevention"], "#38BDF8")
                + "</div>"
            )
    alert("info", "Dosage note", SAFETY_NOTE)


def render_history():
    section("🗂️ Scan History", "Every leaf analysed in this session (scanner and batch).")
    hist = st.session_state.history
    if not hist:
        md('<div class="empty"><b>No scans yet.</b><br>Your analysed leaves will appear here for quick comparison.</div>')
        return
    zone_color = {z[1]: z[2] for z in ZONE_TABLE}
    rows = []
    for i, h in enumerate(reversed(hist), 1):
        rows.append([
            str(len(hist) - i + 1), esc(h["Time"]), esc(h["Source"]), esc(h["Crop"]), esc(h["Condition"]),
            f"{h['Severity (%)']:.1f}%", f"{h['Healthy (%)']:.1f}%", f"{h['Confidence (%)']:.1f}%",
            pill(h["Zone"], zone_color.get(h["Zone"], "#10B981")),
        ])
    md(html_table(["#", "Time", "Source", "Crop", "Condition", "Severity", "Healthy", "Confidence", "Zone"], rows))
    c1, c2, _ = st.columns([1, 1, 3])
    with c1:
        st.button("🗑️ Clear history", key="clear_hist", on_click=clear_history)
    with c2:
        st.download_button(
            "⬇️ Export CSV", data=pd.DataFrame(hist).to_csv(index=False).encode("utf-8"),
            file_name="agroguard_scan_history.csv", mime="text/csv", key="dl_hist_csv",
        )


def view_about():
    section("ℹ️ System Architecture & About", "How AgroGuard AI turns a leaf photo into a severity score and a treatment plan.")
    md(
        '<div class="card"><div class="h">Project summary</div>'
        "<div>AgroGuard AI is a lightweight decision-support tool for farmers and agronomy students. It uses classical computer vision "
        "(OpenCV HSV colour segmentation and contour analysis) to isolate a leaf, measure how much of its area is diseased, and map the "
        "dominant symptom plus the selected crop to a rule-based knowledge base of diseases and treatments. It runs fully offline on a normal laptop - "
        "no GPU, no cloud service and no training data are required.</div></div>"
    )

    section("⚙️ Processing pipeline")
    steps = [
        ("Image acquisition", "Photo is uploaded or captured, EXIF rotation is fixed, the image is down-scaled to at most 800 px and smoothed with a Gaussian blur."),
        ("HSV conversion", "RGB is converted to Hue-Saturation-Value so colour (hue) is separated from lighting (value), which makes thresholds far more stable than raw RGB."),
        ("Leaf isolation", "Green and yellow-green pixels are thresholded, joined with morphological closing, cleaned with opening, and the largest contours (cv2.findContours) are filled. Soil and background are discarded."),
        ("Symptom segmentation", "Inside the leaf mask only, three symptom masks are built: necrotic / brown blight, chlorotic yellowing and white powdery mildew. Tiny noise blobs are removed with connected-component filtering."),
        ("Severity quantification", "Diseased pixels are divided by leaf pixels to give infection severity and healthy tissue percentages, then mapped to a severity zone."),
        ("Diagnosis and advice", "Crop + dominant symptom + lesion pattern select a disease. The knowledge base returns immediate actions, organic and chemical treatment with doses per litre, and preventive steps."),
    ]
    cards = "".join(
        f'<div class="step"><div class="n">{i}</div><div class="t">{esc(t_title)}</div><div class="d">{esc(d_desc)}</div></div>'
        for i, (t_title, d_desc) in enumerate(steps, 1)
    )
    md(f'<div class="pipe">{cards}</div>')

    section("🎛️ HSV thresholds used (OpenCV scale: H 0-179, S and V 0-255)")
    md(html_table(
        ["Region", "Hue (H)", "Saturation (S)", "Value (V)", "Purpose"],
        [
            ["Leaf - green", "30 - 95", "35 - 255", "35 - 255", "Healthy leaf tissue for leaf isolation"],
            ["Leaf - yellow-green", "18 - 30", "80 - 255", "90 - 255", "Chlorotic leaf edges kept inside the leaf mask"],
            ["Necrosis / blight", "0 - 17 or 165 - 179", "45 - 255", "20 - 210 (or V below 35)", "Brown, reddish-brown and dark dead tissue"],
            ["Chlorosis", "18 - 32", "70 - 255", "100 - 255", "Yellowing tissue"],
            ["Powdery mildew", "any", "0 - 45", "175 - 255", "White, low-saturation fungal patches"],
        ],
    ))

    section("📐 Severity formula and zones")
    st.code(
        "Severity (%)       = (Necrotic px + Chlorotic px + Mildew px) / Leaf-mask px x 100\n"
        "Healthy tissue (%) = 100 - Severity\n"
        "Confidence (%)     = heuristic of symptom dominance + evidence strength + leaf size in frame",
        language="text",
    )
    md(html_table(
        ["Severity", "Zone", "Meaning"],
        [
            ["0 - 5%", pill("Healthy", "#059669"), "No treatment needed; keep scouting"],
            ["5 - 25%", pill("Mild", "#65A30D"), "Remove affected leaves, start organic control"],
            ["25 - 50%", pill("Moderate", "#F59E0B"), "Start full treatment programme and repeat sprays"],
            ["Above 50%", pill("Critical", "#EF4444"), "Urgent treatment; consider removing worst plants"],
        ],
    ))

    section("🧰 Technology stack")
    md('<div class="tech"><span>Python 3</span><span>Streamlit</span><span>OpenCV</span><span>NumPy</span><span>Pillow</span><span>Pandas</span><span>Plotly</span></div>')

    section("⚠️ Limitations and future scope")
    md(
        '<div class="grid2">'
        '<div class="card"><div class="h">Known limitations</div><ul>'
        "<li>Colour-based analysis, not a trained deep-learning classifier; diseases with similar colours can be confused.</li>"
        "<li>Strong glare, shadows, bare sandy soil or coloured backgrounds can affect segmentation.</li>"
        "<li>The disease name comes from the crop you select plus the dominant symptom, so choose the crop correctly.</li>"
        "<li>The confidence score is a heuristic, not a statistical probability.</li></ul></div>"
        '<div class="card"><div class="h">Future scope</div><ul>'
        "<li>Train a MobileNetV2 or EfficientNet model on the PlantVillage dataset for disease classification.</li>"
        "<li>Add weather-based disease risk alerts and spray scheduling.</li>"
        "<li>Mark infected zones on a field map using GPS.</li>"
        "<li>Multi-language support and offline mobile packaging.</li></ul></div></div>"
    )
    alert("info", "Decision support only", SAFETY_NOTE)