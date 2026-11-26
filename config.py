import os
from components.helpers import get_base64_image

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOGO_PATH = os.path.join(BASE_DIR, "Logo.png")
LOGO_B64 = get_base64_image(LOGO_PATH)

BG1_PATH = os.path.join(BASE_DIR, "Introduction_bg1.png") if os.path.exists(os.path.join(BASE_DIR, "Introduction_bg1.png")) else os.path.join(BASE_DIR, "Introduction_bg1")
BG1_B64 = get_base64_image(BG1_PATH)

BG2_PATH = os.path.join(BASE_DIR, "Introduction_bg2.png") if os.path.exists(os.path.join(BASE_DIR, "Introduction_bg2.png")) else os.path.join(BASE_DIR, "Introduction_bg2")
BG2_B64 = get_base64_image(BG2_PATH)

OVERVIEW_IMG_PATH = os.path.join(BASE_DIR, "Crisp_overview.png") if os.path.exists(os.path.join(BASE_DIR, "Crisp_overview.png")) else os.path.join(BASE_DIR, "crisp_overview.png")
OVERVIEW_IMG_B64 = get_base64_image(OVERVIEW_IMG_PATH)

NEERI_IMG_PATH = os.path.join(BASE_DIR, "neeri_img.png") if os.path.exists(os.path.join(BASE_DIR, "neeri_img.png")) else os.path.join(BASE_DIR, "neeri_img.png.webp")
NEERI_IMG_B64 = get_base64_image(NEERI_IMG_PATH)

NAV_ITEMS = [
    "CRISP Overview",
    "Intended Users & Applications",
    "Scientific Framework & Methodology",
    "CRISP Modules",
    "Scientific Interpretation & Limitations",
    "An Evolving Initiative",
    "Developers & Acknowledgements"
]
