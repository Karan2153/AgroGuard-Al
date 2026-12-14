import io
import cv2
import numpy as np
import streamlit as st
from PIL import Image, ImageOps

from core.config import (
    COL_CHLOR,
    COL_LEAF,
    COL_MILDEW,
    COL_NECRO,
    LEAF_GREEN,
    LEAF_YELLOW,
    MAX_DIM,
)


def decode_image(image_bytes):
    img = Image.open(io.BytesIO(image_bytes))
    img = ImageOps.exif_transpose(img).convert("RGB")
    rgb = np.array(img)
    h, w = rgb.shape[:2]
    scale = MAX_DIM / float(max(h, w))
    if scale < 1.0:
        rgb = cv2.resize(rgb, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)
    return rgb


def isolate_leaf(rgb):
    """HSV threshold -> morphological closing -> largest contour(s) -> filled leaf mask."""
    h, w = rgb.shape[:2]
    hsv = cv2.cvtColor(cv2.GaussianBlur(rgb, (5, 5), 0), cv2.COLOR_RGB2HSV)
    green = cv2.inRange(hsv, np.array(LEAF_GREEN[0], np.uint8), np.array(LEAF_GREEN[1], np.uint8))
    yellow = cv2.inRange(hsv, np.array(LEAF_YELLOW[0], np.uint8), np.array(LEAF_YELLOW[1], np.uint8))
    base = cv2.bitwise_or(green, yellow)

    k = max(5, int(min(h, w) * 0.02))
    k += 1 - (k % 2)
    close_k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))
    closed = cv2.morphologyEx(base, cv2.MORPH_CLOSE, close_k, iterations=2)
    opened = cv2.morphologyEx(closed, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))

    contours, _ = cv2.findContours(opened, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return None, "No green or yellow-green leaf tissue was found in this image."
    areas = [cv2.contourArea(c) for c in contours]
    largest = max(areas)
    keep = [c for c, a in zip(contours, areas) if a >= 0.12 * largest]

    mask = np.zeros((h, w), np.uint8)
    cv2.drawContours(mask, keep, -1, 255, thickness=cv2.FILLED)
    mask = cv2.erode(mask, np.ones((3, 3), np.uint8), iterations=2)

    ratio = np.count_nonzero(mask) / float(h * w)
    if ratio < 0.04:
        return None, "The detected leaf area is too small. Move closer so the leaf fills more of the frame."
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    if float(np.std(gray[mask > 0])) < 7.0:
        return None, "The image looks like a flat, textureless surface (for example a wall or a blank sheet), not a leaf."
    return mask, None


def clean_mask(mask, min_area):
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    n, labels, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
    keep = np.zeros(n, dtype=bool)
    if n > 1:
        keep[1:] = stats[1:, cv2.CC_STAT_AREA] >= min_area
    return (keep[labels].astype(np.uint8)) * 255


def detect_symptoms(rgb, leaf_mask, leaf_px):
    hsv = cv2.cvtColor(cv2.GaussianBlur(rgb, (3, 3), 0), cv2.COLOR_RGB2HSV)
    H, S, V = cv2.split(hsv)
    inside = leaf_mask > 0

    necro = ((((H <= 17) | (H >= 165)) & (S >= 45) & (V >= 20) & (V <= 210)) | (V < 35)) & inside
    mildew = (S <= 45) & (V >= 175) & inside & ~necro
    chlor = (H >= 18) & (H <= 32) & (S >= 70) & (V >= 100) & inside & ~necro & ~mildew

    min_area = max(15, int(0.0003 * leaf_px))
    out = {}
    for key, m in (("necrosis", necro), ("chlorosis", chlor), ("mildew", mildew)):
        out[key] = clean_mask(m.astype(np.uint8) * 255, min_area)
    return out, min_area


def draw_boxes(rgb, leaf_mask, masks, min_area):
    out = rgb.copy()
    leaf_cnts, _ = cv2.findContours(leaf_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cv2.drawContours(out, leaf_cnts, -1, COL_LEAF, 2)
    fs = max(0.4, min(rgb.shape[:2]) / 900.0)
    spec = {"necrosis": (COL_NECRO, "N"), "chlorosis": (COL_CHLOR, "C"), "mildew": (COL_MILDEW, "M")}
    counts = {}
    for key, (color, tag) in spec.items():
        cnts, _ = cv2.findContours(masks[key], cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        cnts = [c for c in cnts if cv2.contourArea(c) >= max(min_area * 2, 40)]
        counts[key] = len(cnts)
        for c in sorted(cnts, key=cv2.contourArea, reverse=True)[:15]:
            x, y, bw, bh = cv2.boundingRect(c)
            cv2.drawContours(out, [c], -1, color, 1)
            cv2.rectangle(out, (x, y), (x + bw, y + bh), color, 2)
            cv2.putText(out, tag, (x, max(14, y - 4)), cv2.FONT_HERSHEY_SIMPLEX, fs, color, 1, cv2.LINE_AA)
    return out, counts


@st.cache_data(show_spinner=False, max_entries=12)
def analyze_leaf(image_bytes):
    try:
        rgb = decode_image(image_bytes)
    except Exception:
        return {"ok": False, "reason": "This file could not be read as an image. Please upload a JPG or PNG photo."}
    h, w = rgb.shape[:2]
    if min(h, w) < 64:
        return {"ok": False, "reason": "The image is too small to analyse. Use a photo of at least 64 x 64 pixels."}

    leaf_mask, reason = isolate_leaf(rgb)
    if leaf_mask is None:
        return {"ok": False, "reason": reason}
    leaf_px = int(np.count_nonzero(leaf_mask))

    masks, min_area = detect_symptoms(rgb, leaf_mask, leaf_px)
    pct = {k: 100.0 * np.count_nonzero(m) / leaf_px for k, m in masks.items()}
    severity = float(min(100.0, sum(pct.values())))

    cnts, _ = cv2.findContours(masks["necrosis"], cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    areas = [cv2.contourArea(c) for c in cnts if cv2.contourArea(c) >= min_area]
    pattern = "discrete"
    if areas and max(areas) / float(sum(areas)) > 0.55 and pct["necrosis"] >= 12:
        pattern = "diffuse"

    bg = np.full_like(rgb, (15, 23, 42))
    cutout = np.where(leaf_mask[..., None] > 0, rgb, bg)
    isolated = cutout.copy()
    leaf_cnts, _ = cv2.findContours(leaf_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cv2.drawContours(isolated, leaf_cnts, -1, COL_LEAF, 2)

    layer = cutout.copy()
    layer[masks["chlorosis"] > 0] = COL_CHLOR
    layer[masks["mildew"] > 0] = COL_MILDEW
    layer[masks["necrosis"] > 0] = COL_NECRO
    overlay = cv2.addWeighted(layer, 0.62, cutout, 0.38, 0)
    cv2.drawContours(overlay, leaf_cnts, -1, COL_LEAF, 2)

    boxed, counts = draw_boxes(rgb, leaf_mask, masks, min_area)

    return {
        "ok": True,
        "img_original": rgb, "img_isolated": isolated, "img_overlay": overlay, "img_boxes": boxed,
        "necro_pct": float(pct["necrosis"]), "chlor_pct": float(pct["chlorosis"]), "mildew_pct": float(pct["mildew"]),
        "severity": severity, "healthy": float(max(0.0, 100.0 - severity)),
        "leaf_ratio": leaf_px / float(h * w), "lesion_pattern": pattern, "lesion_counts": counts,
        "lesion_total": int(sum(counts.values())),
    }


@st.cache_data(show_spinner=False)
def make_demo_leaf():
    """Synthetic diseased leaf so reviewers can test the pipeline without a photo."""
    h, w = 480, 640
    rng = np.random.default_rng(11)
    soil = np.zeros((h, w, 3), np.int16)
    soil[:] = (96, 70, 48)
    soil += rng.integers(-14, 14, (h, w, 1))
    soil = np.clip(soil, 0, 255).astype(np.uint8)

    leaf_mask = np.zeros((h, w), np.uint8)
    cv2.ellipse(leaf_mask, (320, 245), (255, 175), -18, 0, 360, 255, -1)

    leaf = np.zeros((h, w, 3), np.int16)
    leaf[:] = (58, 140, 52)
    leaf += rng.integers(-8, 8, (h, w, 1))
    leaf = np.clip(leaf, 0, 255).astype(np.uint8)

    direction = np.array([np.cos(np.radians(-18)), np.sin(np.radians(-18))])
    normal = np.array([-direction[1], direction[0]])
    center = np.array([320.0, 245.0])
    p1 = (center - 250 * direction).astype(int)
    p2 = (center + 250 * direction).astype(int)
    cv2.line(leaf, tuple(int(v) for v in p1), tuple(int(v) for v in p2), (112, 186, 98), 3, cv2.LINE_AA)
    for t in np.linspace(-0.7, 0.7, 7):
        base = center + t * 250 * direction
        for sgn in (1, -1):
            end = base + sgn * 95 * normal + 40 * direction
            cv2.line(leaf, tuple(int(v) for v in base), tuple(int(v) for v in end), (96, 170, 84), 2, cv2.LINE_AA)

    for cx, cy, rx, ry, ang in [(400, 250, 48, 30, -18), (180, 300, 38, 26, 0)]:
        cv2.ellipse(leaf, (cx, cy), (rx, ry), ang, 0, 360, (205, 192, 40), -1)
    for cx, cy, rx, ry, ang in [(330, 160, 40, 24, -10), (455, 225, 28, 20, 0)]:
        cv2.ellipse(leaf, (cx, cy), (rx, ry), ang, 0, 360, (236, 236, 226), -1)
    for cx, cy, rx, ry, ang in [(250, 230, 45, 34, 20), (365, 205, 36, 28, 0), (440, 172, 24, 20, 0),
                                (300, 300, 40, 28, -30), (195, 262, 22, 18, 0), (410, 292, 30, 22, 10)]:
        cv2.ellipse(leaf, (cx, cy), (rx + 9, ry + 9), ang, 0, 360, (200, 190, 45), -1)
        cv2.ellipse(leaf, (cx, cy), (rx, ry), ang, 0, 360, (116, 66, 30), -1)
        cv2.ellipse(leaf, (cx, cy), (int(rx * 0.55), int(ry * 0.55)), ang, 0, 360, (84, 44, 22), -1)
    leaf = cv2.GaussianBlur(leaf, (3, 3), 0)

    canvas = np.where(leaf_mask[..., None] > 0, leaf, soil)
    buf = io.BytesIO()
    Image.fromarray(canvas).save(buf, format="PNG")
    return buf.getvalue()


def check_leaf_image_quality(bgr_img, is_mr=False):
    """Returns {"ok": bool, "issues": [str], "flags": {...}, "metrics": {...}}."""
    msgs = {
        "blur": ("फोटो धूसर (ब्लर) आहे. मोबाईल स्थिर धरा, पानावर टॅप करून फोकस करा आणि पुन्हा फोटो काढा."
                 if is_mr else
                 "The photo looks blurry. Hold the phone steady, tap the leaf to focus, and retake it."),
        "dark": ("फोटो खूप अंधारा आहे. दिवसाच्या उजेडात जा किंवा फ्लॅश चालू करा."
                 if is_mr else
                 "The photo is too dark. Move into daylight or turn on the flash."),
        "glare": ("फोटोमध्ये खूप चकाकी किंवा जास्त प्रकाश आहे. सावलीत फोटो काढा आणि थेट सूर्यप्रकाशाचे परावर्तन टाळा."
                  if is_mr else
                  "The photo has too much glare or bright light. Shoot in shade and avoid direct sun reflection."),
        "leaf": ("फोटोमध्ये पान खूप लहान दिसत आहे. जवळून फोटो काढा, जेणेकरून पान जास्तीत जास्त फ्रेम भरेल."
                 if is_mr else
                 "The leaf is too small in the photo. Move closer so the leaf fills most of the frame."),
        "empty": ("फोटो वाचता आला नाही. कृपया पुन्हा फोटो घ्या किंवा अपलोड करा."
                  if is_mr else
                  "The image could not be read. Please retake or re-upload the photo."),
    }

    if bgr_img is None or getattr(bgr_img, "size", 0) == 0:
        return {"ok": False, "issues": [msgs["empty"]],
                "flags": {"blur": True, "exposure": True, "leaf": True},
                "metrics": {"sharpness": 0.0, "brightness": 0.0, "coverage": 0.0}}

    img = bgr_img
    if img.ndim == 2:
        img = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
    elif img.shape[2] == 4:
        img = cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    blurred = cv2.GaussianBlur(gray, (3, 3), 0)
    sharpness = float(cv2.Laplacian(blurred, cv2.CV_64F).var())
    brightness = float(np.mean(gray))

    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    leaf_mask = cv2.inRange(hsv, (15, 25, 25), (95, 255, 255))
    coverage = float(np.count_nonzero(leaf_mask)) * 100.0 / leaf_mask.size

    is_blur = sharpness < 75.0
    is_dark = brightness < 45.0
    is_glare = brightness > 225.0
    is_leaf_low = coverage < 12.0

    issues = []
    if is_blur:
        issues.append(msgs["blur"])
    if is_dark:
        issues.append(msgs["dark"])
    if is_glare:
        issues.append(msgs["glare"])
    if is_leaf_low:
        issues.append(msgs["leaf"])

    return {
        "ok": not issues,
        "issues": issues,
        "flags": {"blur": is_blur, "exposure": is_dark or is_glare, "leaf": is_leaf_low},
        "metrics": {"sharpness": sharpness, "brightness": brightness, "coverage": coverage},
    }