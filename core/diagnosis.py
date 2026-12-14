import numpy as np

from core.config import GENERIC_PREVENTION
from core.diseases import CROP_MAP


def severity_zone(sev):
    if sev < 5:
        return "Healthy", "#10B981"
    if sev < 25:
        return "Mild", "#65A30D"
    if sev <= 50:
        return "Moderate", "#F59E0B"
    return "Critical", "#EF4444"


def diagnose(res, crop):
    sev = res["severity"]
    zone, zcolor = severity_zone(sev)
    pcts = {"necrosis": res["necro_pct"], "chlorosis": res["chlor_pct"], "mildew": res["mildew_pct"]}
    leaf_q = min(1.0, res["leaf_ratio"] / 0.20)
    secondary = []

    if sev < 5:
        name, dominant = "Healthy Leaf", None
        conf = 70 + 16 * (1 - sev / 5.0) + 10 * leaf_q
    else:
        dominant = max(pcts, key=pcts.get)
        entry = CROP_MAP[crop][dominant]
        if isinstance(entry, tuple):
            name = entry[1] if res["lesion_pattern"] == "diffuse" else entry[0]
        else:
            name = entry
        total = sum(pcts.values())
        share = pcts[dominant] / total if total > 0 else 0
        evidence = min(1.0, sev / 15.0)
        conf = 48 + 28 * share + 12 * evidence + 8 * leaf_q
        labels = {"necrosis": "Necrosis / blight", "chlorosis": "Chlorosis", "mildew": "Powdery mildew"}
        for k, v in pcts.items():
            if k != dominant and v >= 2.0:
                secondary.append(f"{labels[k]} {v:.1f}%")
    conf = float(np.clip(conf, 40, 96))
    return {"name": name, "dominant": dominant, "zone": zone, "zcolor": zcolor, "conf": conf, "secondary": secondary}


def build_plan(info, zone):
    immediate = list(info["immediate"])
    zone_line = {
        "Mild": "Severity is mild: remove the few affected leaves, start with the organic option and re-scan in 5-7 days.",
        "Moderate": "Severity is moderate: begin treatment now, repeat the spray every 7-10 days for 3 rounds and re-scan weekly.",
        "Critical": "Severity is critical: treat the whole plant and its neighbours today, repeat sprays every 5-7 days and consider uprooting and destroying the worst plants to protect the field.",
    }.get(zone)
    if zone_line and info["name"] != "Healthy Leaf":
        immediate.insert(0, zone_line)
    return {
        "immediate": immediate,
        "organic": list(info["organic"]),
        "chemical": list(info["chemical"]),
        "prevention": list(info["prevention"]) + GENERIC_PREVENTION,
        "chem_title": info["chem_title"],
    }