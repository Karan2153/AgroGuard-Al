
#### 3. `core/config.py`
import os

APP_VERSION = "v2.2 Pro"
MAX_DIM = 800
CROPS = ["Tomato", "Potato", "Pepper / Chilli", "Grape", "Corn / Maize", "Apple", "General Leaf"]

# Root directory & optional slides folder
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SLIDES_DIR = os.path.join(ROOT_DIR, "slides")
SLIDE_EXTS = (".jpg", ".jpeg", ".png", ".webp")
MAX_SLIDES = 6

# HSV ranges (OpenCV scale: H 0-179, S 0-255, V 0-255)
LEAF_GREEN = ((30, 35, 35), (95, 255, 255))
LEAF_YELLOW = ((18, 80, 90), (30, 255, 255))

# Overlay colours (RGB)
COL_NECRO = (230, 40, 40)
COL_CHLOR = (255, 214, 10)
COL_MILDEW = (0, 220, 255)
COL_LEAF = (16, 185, 129)

ZONE_TABLE = [
    ("0-5%", "Healthy", "#059669"),
    ("5-25%", "Mild", "#65A30D"),
    ("25-50%", "Moderate", "#F59E0B"),
    (">50%", "Critical", "#EF4444"),
]

SAFETY_NOTE = (
    "Always read the product label, wear gloves, mask and goggles, respect the pre-harvest interval "
    "and use only products registered for your crop and country. Rotate fungicide groups to prevent "
    "resistance. Doses shown are typical label ranges for foliar sprays - confirm with your local "
    "agriculture extension officer. AgroGuard AI is a screening aid, not a replacement for expert diagnosis."
)

GENERIC_PREVENTION = [
    "Inspect neighbouring plants within a 5 m radius every 3-4 days for the next 3 weeks.",
    "Disinfect tools, gloves and hands (70% alcohol) after handling infected plants; work on healthy plants first.",
]

CHART_FONT = dict(family="Inter, Segoe UI, sans-serif", color="#334155")