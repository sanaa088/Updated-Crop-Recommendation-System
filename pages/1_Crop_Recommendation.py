from __future__ import annotations

import base64
import html
import json
import os
import pickle
from pathlib import Path

import pandas as pd
import streamlit as st

from language import is_kannada, t, tr_season, tr_soil

if "TABPFN_TOKEN" in st.secrets:
    os.environ["TABPFN_TOKEN"] = str(st.secrets["TABPFN_TOKEN"]).strip()

from recommendation_logic import make_candidate_table_from_scores, prepare_reference

HERE = Path(__file__).resolve().parent.parent
OBSERVATIONS_FILE = HERE / "cleaned_crop_observations.csv"
REFERENCE_FILE = HERE / "cleaned_crop_reference.csv"
RF_MODEL_FILE = HERE / "random_forest_model.pkl"
RF_METRICS_FILE = HERE / "model_metrics.json"
TABPFN_MODEL_FILE = HERE / "tabpfn_app_model.tabpfn_fit"
TABPFN_METRICS_FILE = HERE / "tabpfn_metrics.json"
CROP_IMAGE_DIR = HERE / "assets" / "crops"
CROP_IMAGE_FILES = {
    "rice": "rice.webp",
    "coconut": "coconut.webp",
    "coffee": "coffee.webp",
    "tea": "tea.webp",
    "ginger": "ginger.webp",
    "pepper": "pepper.webp",
    "arecanut": "arecanut_fruit.webp",
    "cardamom": "cardamom.webp",
    "blackgram": "blackgram.webp",
    "groundnut": "groundnut.webp",
    "cashew": "cashew.webp",
    "cocoa": "cocoa.webp",
    "cotton": "cotton.webp",
}
FARM_HERO_FILE = CROP_IMAGE_DIR / "farm_hero.webp"
GENERIC_FIELD_IMAGE = CROP_IMAGE_DIR / "field_generic.webp"

REGION_KN = {
    "Coastal Karnataka": "ಕರಾವಳಿ ಕರ್ನಾಟಕ",
    "Malnad": "ಮಲೆನಾಡು",
    "South Interior Karnataka": "ದಕ್ಷಿಣ ಒಳನಾಡು",
    "North Interior Karnataka": "ಉತ್ತರ ಒಳನಾಡು",
    "Central Dry Karnataka": "ಮಧ್ಯ ಒಣ ಪ್ರದೇಶ",
}

KARNATAKA_DISTRICTS = {
    "Bagalkote": {
        "kn": "ಬಾಗಲಕೋಟೆ",
        "region": "North Interior Karnataka",
        "rainfall_mm": 580.0,
        "typical_soils": ("black", "red"),
        "soil_label_en": "Black, Red",
        "soil_label_kn": "ಕಪ್ಪು, ಕೆಂಪು",
    },
    "Ballari": {
        "kn": "ಬಳ್ಳಾರಿ",
        "region": "Central Dry Karnataka",
        "rainfall_mm": 610.0,
        "typical_soils": ("black", "red"),
        "soil_label_en": "Black, Red",
        "soil_label_kn": "ಕಪ್ಪು, ಕೆಂಪು",
    },
    "Belagavi": {
        "kn": "ಬೆಳಗಾವಿ",
        "region": "North Interior Karnataka",
        "rainfall_mm": 820.0,
        "typical_soils": ("black", "red", "laterite"),
        "soil_label_en": "Black, Red",
        "soil_label_kn": "ಕಪ್ಪು, ಕೆಂಪು",
    },
    "Bengaluru Rural": {
        "kn": "ಬೆಂಗಳೂರು ಗ್ರಾಮಾಂತರ",
        "region": "South Interior Karnataka",
        "rainfall_mm": 830.0,
        "typical_soils": ("red", "loam", "sandy"),
        "soil_label_en": "Red, Red Loam",
        "soil_label_kn": "ಕೆಂಪು, ಕೆಂಪು ಲೋಮ್",
    },
    "Bengaluru Urban": {
        "kn": "ಬೆಂಗಳೂರು ನಗರ",
        "region": "South Interior Karnataka",
        "rainfall_mm": 880.0,
        "typical_soils": ("red", "loam", "sandy"),
        "soil_label_en": "Red, Red Loam",
        "soil_label_kn": "ಕೆಂಪು, ಕೆಂಪು ಲೋಮ್",
    },
    "Bidar": {
        "kn": "ಬೀದರ್",
        "region": "North Interior Karnataka",
        "rainfall_mm": 860.0,
        "typical_soils": ("black", "laterite", "red"),
        "soil_label_en": "Black, Laterite, Red",
        "soil_label_kn": "ಕಪ್ಪು, ಲ್ಯಾಟರೈಟ್, ಕೆಂಪು",
    },
    "Chamarajanagar": {
        "kn": "ಚಾಮರಾಜನಗರ",
        "region": "South Interior Karnataka",
        "rainfall_mm": 750.0,
        "typical_soils": ("red", "black", "loam"),
        "soil_label_en": "Red, Black",
        "soil_label_kn": "ಕೆಂಪು, ಕಪ್ಪು",
    },
    "Chikkaballapura": {
        "kn": "ಚಿಕ್ಕಬಳ್ಳಾಪುರ",
        "region": "South Interior Karnataka",
        "rainfall_mm": 740.0,
        "typical_soils": ("red", "sandy", "loam"),
        "soil_label_en": "Red, Sandy Loam",
        "soil_label_kn": "ಕೆಂಪು, ಮರಳು ಲೋಮ್",
    },
    "Chikkamagaluru": {
        "kn": "ಚಿಕ್ಕಮಗಳೂರು",
        "region": "Malnad",
        "rainfall_mm": 1950.0,
        "typical_soils": ("laterite", "red", "forest", "loam"),
        "soil_label_en": "Laterite, Red, Forest",
        "soil_label_kn": "ಲ್ಯಾಟರೈಟ್, ಕೆಂಪು, ಅರಣ್ಯ",
    },
    "Chitradurga": {
        "kn": "ಚಿತ್ರದುರ್ಗ",
        "region": "Central Dry Karnataka",
        "rainfall_mm": 580.0,
        "typical_soils": ("red", "black", "sandy"),
        "soil_label_en": "Red, Black",
        "soil_label_kn": "ಕೆಂಪು, ಕಪ್ಪು",
    },
    "Dakshina Kannada": {
        "kn": "ದಕ್ಷಿಣ ಕನ್ನಡ",
        "region": "Coastal Karnataka",
        "rainfall_mm": 3550.0,
        "typical_soils": ("laterite", "alluvial", "sandy", "coastal", "red"),
        "soil_label_en": "Laterite, Alluvial, Coastal Sandy",
        "soil_label_kn": "ಲ್ಯಾಟರೈಟ್, ಮೆಕ್ಕಲು, ಕರಾವಳಿ ಮರಳು",
    },
    "Davanagere": {
        "kn": "ದಾವಣಗೆರೆ",
        "region": "Central Dry Karnataka",
        "rainfall_mm": 660.0,
        "typical_soils": ("red", "black", "loam"),
        "soil_label_en": "Red, Black",
        "soil_label_kn": "ಕೆಂಪು, ಕಪ್ಪು",
    },
    "Dharwad": {
        "kn": "ಧಾರವಾಡ",
        "region": "North Interior Karnataka",
        "rainfall_mm": 790.0,
        "typical_soils": ("black", "red"),
        "soil_label_en": "Black, Red",
        "soil_label_kn": "ಕಪ್ಪು, ಕೆಂಪು",
    },
    "Gadag": {
        "kn": "ಗದಗ",
        "region": "North Interior Karnataka",
        "rainfall_mm": 620.0,
        "typical_soils": ("black", "red"),
        "soil_label_en": "Black, Red",
        "soil_label_kn": "ಕಪ್ಪು, ಕೆಂಪು",
    },
    "Hassan": {
        "kn": "ಹಾಸನ",
        "region": "Malnad",
        "rainfall_mm": 1080.0,
        "typical_soils": ("red", "laterite", "loam", "clay"),
        "soil_label_en": "Red, Laterite, Loamy",
        "soil_label_kn": "ಕೆಂಪು, ಲ್ಯಾಟರೈಟ್, ಲೋಮ್",
    },
    "Haveri": {
        "kn": "ಹಾವೇರಿ",
        "region": "North Interior Karnataka",
        "rainfall_mm": 770.0,
        "typical_soils": ("red", "black"),
        "soil_label_en": "Red, Black",
        "soil_label_kn": "ಕೆಂಪು, ಕಪ್ಪು",
    },
    "Kalaburagi": {
        "kn": "ಕಲಬುರಗಿ",
        "region": "North Interior Karnataka",
        "rainfall_mm": 760.0,
        "typical_soils": ("black", "red"),
        "soil_label_en": "Black, Red",
        "soil_label_kn": "ಕಪ್ಪು, ಕೆಂಪು",
    },
    "Kodagu": {
        "kn": "ಕೊಡಗು",
        "region": "Malnad",
        "rainfall_mm": 2650.0,
        "typical_soils": ("laterite", "forest", "red", "loam"),
        "soil_label_en": "Laterite, Forest, Red",
        "soil_label_kn": "ಲ್ಯಾಟರೈಟ್, ಅರಣ್ಯ, ಕೆಂಪು",
    },
    "Kolar": {
        "kn": "ಕೋಲಾರ",
        "region": "South Interior Karnataka",
        "rainfall_mm": 730.0,
        "typical_soils": ("red", "sandy", "loam"),
        "soil_label_en": "Red, Sandy Loam",
        "soil_label_kn": "ಕೆಂಪು, ಮರಳು ಲೋಮ್",
    },
    "Koppal": {
        "kn": "ಕೊಪ್ಪಳ",
        "region": "Central Dry Karnataka",
        "rainfall_mm": 590.0,
        "typical_soils": ("black", "red"),
        "soil_label_en": "Black, Red",
        "soil_label_kn": "ಕಪ್ಪು, ಕೆಂಪು",
    },
    "Mandya": {
        "kn": "ಮಂಡ್ಯ",
        "region": "South Interior Karnataka",
        "rainfall_mm": 710.0,
        "typical_soils": ("red", "loam", "alluvial", "clay"),
        "soil_label_en": "Red Loam, Alluvial",
        "soil_label_kn": "ಕೆಂಪು ಲೋಮ್, ಮೆಕ್ಕಲು",
    },
    "Mysuru": {
        "kn": "ಮೈಸೂರು",
        "region": "South Interior Karnataka",
        "rainfall_mm": 790.0,
        "typical_soils": ("red", "loam", "black"),
        "soil_label_en": "Red, Red Loam, Black",
        "soil_label_kn": "ಕೆಂಪು, ಕೆಂಪು ಲೋಮ್, ಕಪ್ಪು",
    },
    "Raichur": {
        "kn": "ರಾಯಚೂರು",
        "region": "North Interior Karnataka",
        "rainfall_mm": 640.0,
        "typical_soils": ("black", "red"),
        "soil_label_en": "Black, Red",
        "soil_label_kn": "ಕಪ್ಪು, ಕೆಂಪು",
    },
    "Ramanagara": {
        "kn": "ರಾಮನಗರ",
        "region": "South Interior Karnataka",
        "rainfall_mm": 850.0,
        "typical_soils": ("red", "sandy", "loam"),
        "soil_label_en": "Red, Sandy Loam",
        "soil_label_kn": "ಕೆಂಪು, ಮರಳು ಲೋಮ್",
    },
    "Shivamogga": {
        "kn": "ಶಿವಮೊಗ್ಗ",
        "region": "Malnad",
        "rainfall_mm": 1850.0,
        "typical_soils": ("laterite", "red", "alluvial", "clay"),
        "soil_label_en": "Laterite, Red, Alluvial",
        "soil_label_kn": "ಲ್ಯಾಟರೈಟ್, ಕೆಂಪು, ಮೆಕ್ಕಲು",
    },
    "Tumakuru": {
        "kn": "ತುಮಕೂರು",
        "region": "South Interior Karnataka",
        "rainfall_mm": 700.0,
        "typical_soils": ("red", "sandy", "loam"),
        "soil_label_en": "Red, Sandy Loam",
        "soil_label_kn": "ಕೆಂಪು, ಮರಳು ಲೋಮ್",
    },
    "Udupi": {
        "kn": "ಉಡುಪಿ",
        "region": "Coastal Karnataka",
        "rainfall_mm": 3650.0,
        "typical_soils": ("laterite", "coastal", "sandy", "alluvial"),
        "soil_label_en": "Laterite, Coastal Sandy, Alluvial",
        "soil_label_kn": "ಲ್ಯಾಟರೈಟ್, ಕರಾವಳಿ ಮರಳು, ಮೆಕ್ಕಲು",
    },
    "Uttara Kannada": {
        "kn": "ಉತ್ತರ ಕನ್ನಡ",
        "region": "Coastal Karnataka",
        "rainfall_mm": 2850.0,
        "typical_soils": ("laterite", "forest", "alluvial", "sandy"),
        "soil_label_en": "Laterite, Forest, Alluvial",
        "soil_label_kn": "ಲ್ಯಾಟರೈಟ್, ಅರಣ್ಯ, ಮೆಕ್ಕಲು",
    },
    "Vijayanagara": {
        "kn": "ವಿಜಯನಗರ",
        "region": "Central Dry Karnataka",
        "rainfall_mm": 620.0,
        "typical_soils": ("red", "black"),
        "soil_label_en": "Red, Black",
        "soil_label_kn": "ಕೆಂಪು, ಕಪ್ಪು",
    },
    "Vijayapura": {
        "kn": "ವಿಜಯಪುರ",
        "region": "North Interior Karnataka",
        "rainfall_mm": 590.0,
        "typical_soils": ("black", "red"),
        "soil_label_en": "Black, Red",
        "soil_label_kn": "ಕಪ್ಪು, ಕೆಂಪು",
    },
    "Yadgir": {
        "kn": "ಯಾದಗಿರಿ",
        "region": "North Interior Karnataka",
        "rainfall_mm": 710.0,
        "typical_soils": ("black", "red"),
        "soil_label_en": "Black, Red",
        "soil_label_kn": "ಕಪ್ಪು, ಕೆಂಪು",
    },
}

CROP_KN = {
    "rice": "ಭತ್ತ",
    "coconut": "ತೆಂಗು",
    "coffee": "ಕಾಫಿ",
    "tea": "ಚಹಾ",
    "ginger": "ಶುಂಠಿ",
    "pepper": "ಕಾಳುಮೆಣಸು",
    "arecanut": "ಅಡಿಕೆ",
    "cardamom": "ಏಲಕ್ಕಿ",
    "blackgram": "ಉದ್ದು",
    "groundnut": "ಶೇಂಗಾ",
    "cashew": "ಗೋಡಂಬಿ",
    "cocoa": "ಕೋಕೋ",
    "cotton": "ಹತ್ತಿ",
}

EXTRA_SOIL_KN = {
    "alluvial": "ಮೆಕ್ಕಲು ಮಣ್ಣು",
    "alluvial soil": "ಮೆಕ್ಕಲು ಮಣ್ಣು",
    "black": "ಕಪ್ಪು ಮಣ್ಣು",
    "black soil": "ಕಪ್ಪು ಮಣ್ಣು",
    "black cotton": "ಕಪ್ಪು ಹತ್ತಿ ಮಣ್ಣು",
    "red": "ಕೆಂಪು ಮಣ್ಣು",
    "red soil": "ಕೆಂಪು ಮಣ್ಣು",
    "red loam": "ಕೆಂಪು ಲೋಮ್ ಮಣ್ಣು",
    "laterite": "ಲ್ಯಾಟರೈಟ್ ಮಣ್ಣು",
    "laterite soil": "ಲ್ಯಾಟರೈಟ್ ಮಣ್ಣು",
    "lateritic": "ಲ್ಯಾಟರೈಟ್ ಮಣ್ಣು",
    "clay": "ಜೇಡಿ ಮಣ್ಣು",
    "clay soil": "ಜೇಡಿ ಮಣ್ಣು",
    "clayey": "ಜೇಡಿ ಮಣ್ಣು",
    "sandy": "ಮರಳು ಮಣ್ಣು",
    "sandy soil": "ಮರಳು ಮಣ್ಣು",
    "sandy loam": "ಮರಳು ಮಿಶ್ರಿತ ಲೋಮ್ ಮಣ್ಣು",
    "coastal sandy": "ಕರಾವಳಿ ಮರಳು ಮಣ್ಣು",
    "loam": "ಲೋಮ್ ಮಣ್ಣು",
    "loamy": "ಲೋಮ್ ಮಣ್ಣು",
    "forest": "ಅರಣ್ಯ ಮಣ್ಣು",
    "mountain": "ಪರ್ವತ ಮಣ್ಣು",
}

EXTRA_SEASON_KN = {
    "kharif": "ಖಾರಿಫ್",
    "rabi": "ರಬಿ",
    "zaid": "ಜೈದ್",
    "summer": "ಬೇಸಿಗೆ",
    "monsoon": "ಮುಂಗಾರು",
    "winter": "ಚಳಿಗಾಲ",
    "whole year": "ವರ್ಷಪೂರ್ತಿ",
    "year round": "ವರ್ಷಪೂರ್ತಿ",
    "annual": "ವಾರ್ಷಿಕ",
    "perennial": "ಬಹುವಾರ್ಷಿಕ",
    "autumn": "ಶರತ್ಕಾಲ",
}

SEASON_DETAILS = {
    "kharif": (
        "Kharif (Jun–Oct · Monsoon)",
        "ಖಾರಿಫ್ (ಜೂನ್–ಅಕ್ಟೋಬರ್ · ಮುಂಗಾರು)",
    ),
    "rabi": (
        "Rabi (Nov–Feb · Winter)",
        "ರಬಿ (ನವೆಂಬರ್–ಫೆಬ್ರವರಿ · ಚಳಿಗಾಲ)",
    ),
    "zaid": (
        "Zaid (Mar–May · Summer)",
        "ಜೈದ್ (ಮಾರ್ಚ್–ಮೇ · ಬೇಸಿಗೆ)",
    ),
}

WATER_KN = {
    "low": "ಕಡಿಮೆ",
    "medium": "ಮಧ್ಯಮ",
    "high": "ಹೆಚ್ಚು",
    "very high": "ಅತಿ ಹೆಚ್ಚು",
    "low to medium": "ಕಡಿಮೆಯಿಂದ ಮಧ್ಯಮ",
    "medium to high": "ಮಧ್ಯಮದಿಂದ ಹೆಚ್ಚು",
}

WATER_OPTION_LABELS = {
    "Low": ("Low — Rainfed only", "ಕಡಿಮೆ — ಮಳೆಯಾಶ್ರಿತ ಮಾತ್ರ"),
    "Medium": ("Medium — Limited borewell / tank", "ಮಧ್ಯಮ — ಸೀಮಿತ ಬೋರ್‌ವೆಲ್ / ಕೆರೆ"),
    "High": ("High — Assured canal / drip / borewell", "ಹೆಚ್ಚು — ನಿರಂತರ ಕಾಲುವೆ / ಹನಿ ನೀರಾವರಿ"),
}


def tr_crop(value: str) -> str:
    text = str(value)
    if not is_kannada():
        return text
    return CROP_KN.get(text.strip().lower(), text)


def tr_soil_display(value: str) -> str:
    text = str(value)
    if not is_kannada():
        return text
    mapped = tr_soil(text)
    if mapped != text:
        return mapped
    return EXTRA_SOIL_KN.get(text.strip().lower(), text)


def tr_season_display(value: str) -> str:
    text = str(value)
    if not is_kannada():
        return text
    mapped = tr_season(text)
    if mapped != text:
        return mapped
    return EXTRA_SEASON_KN.get(text.strip().lower(), text)


def tr_season_option(value: str) -> str:
    key = str(value).strip().lower()
    if key in SEASON_DETAILS:
        return t(*SEASON_DETAILS[key])
    return tr_season_display(value)


def tr_water(value: str) -> str:
    text = str(value)
    if not is_kannada():
        return text
    return WATER_KN.get(text.strip().lower(), text)


def tr_water_option(value: str) -> str:
    if value in WATER_OPTION_LABELS:
        return t(*WATER_OPTION_LABELS[value])
    return tr_water(value)


def tr_district(district_key: str) -> str:
    info = KARNATAKA_DISTRICTS.get(district_key)
    if not info:
        return str(district_key)
    return t(district_key, info["kn"])


def tr_region_name(region_key: str) -> str:
    return t(region_key, REGION_KN.get(region_key, region_key))


def find_matching_soil(soil_options: list[str], preferred_keywords: tuple[str, ...]) -> str:
    lower_map = [(opt, opt.strip().lower()) for opt in soil_options]
    for kw in preferred_keywords:
        kw_low = kw.strip().lower()
        for orig, low in lower_map:
            if low == kw_low or low == f"{kw_low} soil":
                return orig
    for kw in preferred_keywords:
        kw_low = kw.strip().lower()
        for orig, low in lower_map:
            if kw_low in low:
                return orig
    return soil_options[0]


def is_soil_typical_for_district(soil_name: str, district_key: str) -> bool:
    info = KARNATAKA_DISTRICTS.get(district_key)
    if not info:
        return True
    soil_low = str(soil_name).strip().lower()
    return any(kw in soil_low for kw in info["typical_soils"])


st.set_page_config(
    page_title=t("Crop Recommendation System", "ಬೆಳೆ ಶಿಫಾರಸು ವ್ಯವಸ್ಥೆ"),
    page_icon="🌱",
    layout="wide",
)

st.markdown(
    """
    <style>
      :root {
        color-scheme: light;
        --forest: #214b35;
        --forest-deep: #173c2a;
        --green: #3f7854;
        --green-soft: #e9f2e8;
        --sage: #f2f6ef;
        --cream: #fbfcf8;
        --ink: #26372d;
        --muted: #718076;
        --line: #dce6da;
      }
      html, body, [data-testid="stAppViewContainer"] { background: #f7f9f5 !important; }
      .stApp { color: var(--ink) !important; color-scheme: light !important; background: #f7f9f5 !important; }
      [data-testid="stHeader"] { background: rgba(247,249,245,.94) !important; }
      .block-container { max-width: 1160px; padding-top: 1.05rem; padding-bottom: 2.4rem; }
      h1, h2, h3 { color: var(--forest) !important; letter-spacing: -.02em; }
      h1 { font-weight: 780 !important; }
      h2 { font-size: 1.42rem !important; }
      p, label, .stMarkdown { color: var(--ink); }
      .brand-row { display:flex; align-items:center; justify-content:space-between; gap:1rem; padding:.2rem .1rem .75rem; border-bottom:1px solid #e1e9df; margin-bottom:1.1rem; }
      .brand-name { color:var(--forest); font-size:1.08rem; font-weight:950; letter-spacing:.01em; }
      .brand-tagline { color:#718174; font-size:.8rem; }
      .hero-panel { min-height:270px; height:100%; box-sizing:border-box; display:flex; flex-direction:column; justify-content:center; background:linear-gradient(135deg,#edf4e9 0%,#f7f8ef 100%); border:1px solid #dfe8db; border-radius:18px; padding:2rem 2.05rem; }
      .eyebrow { color:#55745e; font-size:.72rem; font-weight:800; text-transform:uppercase; letter-spacing:.14em; margin-bottom:.7rem; }
      .hero-title { color:var(--forest); font-size:2.25rem; line-height:1.12; font-weight:950; letter-spacing:-.035em; }
      .hero-copy { color:#647468; font-size:1rem; line-height:1.65; margin:.75rem 0 1.05rem; max-width:480px; }
      .hero-tags { display:flex; flex-wrap:wrap; gap:.45rem; }
      .hero-tag { font-size:.7rem; font-weight:700; letter-spacing:.015em; border:1px solid #d7e3d4; color:#49644f; background:rgba(255,255,255,.68); padding:.35rem .58rem; border-radius:999px; }
      .hero-photo { min-height:270px; height:100%; border-radius:18px; border:1px solid #d9e5d5; background-size:cover; background-position:center 53%; box-shadow:0 6px 20px rgba(35,70,48,.06); }
      .section-head { display:flex; justify-content:space-between; align-items:flex-end; gap:1rem; margin:1.65rem 0 .9rem; }
      .section-title { color:var(--forest); font-size:1.42rem; font-weight:780; letter-spacing:-.025em; }
      .section-copy { color:var(--muted); font-size:.88rem; margin-top:.18rem; }
      .model-pill { display:inline-block; white-space:nowrap; color:#315e42; background:#e9f2e8; border:1px solid #d6e5d5; border-radius:999px; padding:.43rem .75rem; font-size:.78rem; font-weight:750; }
      div[data-testid="stVerticalBlockBorderWrapper"] { background:#fff !important; border:1px solid var(--line) !important; border-radius:16px !important; box-shadow:0 5px 22px rgba(35,70,48,.04); }
      div[data-testid="stSelectbox"] div[data-baseweb="select"] > div { background:#fff !important; color:#25372d !important; border-color:#d5e0d4 !important; border-radius:9px !important; }
      div[data-testid="stSelectbox"] div[data-baseweb="select"] * { color:#25372d !important; }
      div[data-testid="stButton"] > button[kind="primary"],
      button[data-testid="stBaseButton-primary"] {
        width:100%;
        background:#39734d !important;
        color:#ffffff !important;
        border:1px solid #39734d !important;
        border-radius:10px !important;
        min-height:2.85rem;
        font-weight:750 !important;
      }
      div[data-testid="stButton"] > button[kind="primary"] *,
      button[data-testid="stBaseButton-primary"] * {
        color:#ffffff !important;
      }
      div[data-testid="stButton"] > button[kind="primary"]:hover,
      button[data-testid="stBaseButton-primary"]:hover {
        background:#2d603f !important;
        border-color:#2d603f !important;
      }
      .context-strip {
        background:#f2f7f0;
        border:1px solid #d8e6d5;
        border-left:4px solid #3f7854;
        border-radius:10px;
        padding:.65rem .9rem;
        font-size:.85rem;
        color:#2d4a36;
        margin:.35rem 0 .75rem;
        line-height:1.5;
      }
      .sync-badge {
        display:inline-block;
        background:#e5f3e6;
        color:#1f5c34;
        border:1px solid #c3dfc5;
        border-radius:999px;
        padding:.18rem .6rem;
        font-size:.73rem;
        font-weight:700;
        margin-bottom:.35rem;
      }
      .input-note { color:#78867b; font-size:.78rem; margin:.55rem 0 0; }
      .crop-strip-title { color:#42634a; font-size:.76rem; font-weight:800; letter-spacing:.1em; text-transform:uppercase; margin:1.25rem 0 .55rem; }
      .crop-tile { overflow:hidden; border-radius:12px; background:#fff; border:1px solid var(--line); box-shadow:0 3px 11px rgba(35,70,48,.035); }
      .crop-tile-photo { height:92px; background-size:cover; background-position:center; }
      .crop-tile-label { color:#355540; font-size:.79rem; font-weight:750; padding:.46rem .65rem; }
      .result-heading { color:var(--forest); font-size:1.42rem; font-weight:800; margin:.2rem 0 .5rem; }
      .input-summary { background:#f0f5ed; border:1px solid #e0e9dc; border-radius:10px; color:#586c5d; padding:.62rem .8rem; font-size:.82rem; margin:.25rem 0 .9rem; }
      .result-label { color:#63806a; font-size:.7rem; font-weight:850; letter-spacing:.12em; text-transform:uppercase; }
      .recommendation-crop { color:#214b35; font-size:1.85rem; font-weight:850; line-height:1.2; margin-top:.18rem; }
      .recommendation-hint { color:#6e7c72; font-size:.83rem; line-height:1.5; margin-top:.35rem; }
      .score-box { background:#fff; border:1px solid #dce8d9; border-radius:12px; padding:.72rem .6rem; text-align:center; }
      .score-value { color:#315d40; font-size:1.38rem; font-weight:850; }
      .score-caption { color:#768278; font-size:.65rem; line-height:1.3; }
      .candidate-card { overflow:hidden; background:#fff; border:1px solid var(--line); border-radius:13px; height:100%; box-shadow:0 3px 12px rgba(35,70,48,.045); }
      .candidate-card img { width:100%; height:150px; object-fit:cover; display:block; border:0; border-radius:0; }
      .candidate-card-body { padding:.75rem .85rem .85rem; }
      .best-result-card { display:grid; grid-template-columns: minmax(180px, 32%) 1fr auto; gap:1rem; align-items:center; background:linear-gradient(120deg,#edf5e9 0%,#fff 75%); border:1px solid #d8e5d4; border-left:5px solid #4c8058; border-radius:15px; padding:1rem; }
      .best-result-card img { width:100%; height:180px; object-fit:cover; border-radius:10px; display:block; }
      .best-result-text { min-width:0; }
      @media (max-width:700px) { .best-result-card { grid-template-columns:1fr; } .best-result-card img { height:190px; } }
      .candidate-rank { color:#829084; font-size:.68rem; font-weight:800; letter-spacing:.08em; }
      .candidate-name { color:#2d4d37; font-size:1rem; font-weight:800; margin:.22rem 0 .12rem; }
      .candidate-score { color:#718074; font-size:.78rem; }
      [data-testid="stImage"] img { border-radius:11px; border:1px solid #e1e9dd; }
      div[data-testid="stExpander"] { background:#fff !important; border:1px solid var(--line) !important; border-radius:11px !important; }
      [data-testid="stMetric"] { background:#f8faf7; border:1px solid var(--line); border-radius:10px; padding:.65rem .75rem; }
      [data-testid="stDataFrame"] { border:1px solid var(--line); border-radius:9px; }
      hr { border-color:#e2eae0; }
      .footer-note { color:#78857b; font-size:.77rem; line-height:1.55; }
      @media (max-width: 700px) {
        .block-container { padding-left:1rem; padding-right:1rem; }
        .hero-panel { min-height:230px; padding:1.3rem; }
        .hero-photo { min-height:190px; }
        .hero-title { font-size:1.75rem; }
        .section-head { align-items:flex-start; flex-direction:column; }
      }
    </style>
    """,
    unsafe_allow_html=True,
)


def image_as_data_uri(path: Path) -> str:
    suffix = path.suffix.lower()
    mime = "image/webp" if suffix == ".webp" else "image/png"
    encoded = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{encoded}"


@st.cache_resource(show_spinner=t("Loading the crop prediction model...", "ಬೆಳೆ ಊಹೆ ಮಾದರಿಯನ್ನು ಲೋಡ್ ಮಾಡಲಾಗುತ್ತಿದೆ..."))
def load_recommender():
    if TABPFN_MODEL_FILE.exists():
        try:
            from tabpfn.model_loading import load_fitted_tabpfn_model

            fitted_model = load_fitted_tabpfn_model(str(TABPFN_MODEL_FILE), device="auto")
            metrics = json.loads(TABPFN_METRICS_FILE.read_text(encoding="utf-8"))
            return fitted_model, "TabPFN", metrics, None
        except Exception as exc:
            with RF_MODEL_FILE.open("rb") as file:
                fallback_model = pickle.load(file)
            fallback_metrics = json.loads(RF_METRICS_FILE.read_text(encoding="utf-8"))
            return fallback_model, "Random Forest", fallback_metrics, str(exc)

    with RF_MODEL_FILE.open("rb") as file:
        fallback_model = pickle.load(file)
    fallback_metrics = json.loads(RF_METRICS_FILE.read_text(encoding="utf-8"))
    return fallback_model, "Random Forest", fallback_metrics, None


@st.cache_data(show_spinner=False)
def load_tables():
    observations = pd.read_csv(OBSERVATIONS_FILE)
    reference = prepare_reference(pd.read_csv(REFERENCE_FILE))
    return observations, reference


def show_technical_error(message: str) -> None:
    st.error(t("The recommendation could not be generated.", "ಬೆಳೆ ಶಿಫಾರಸನ್ನು ರಚಿಸಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ."))
    with st.expander(t("View technical details", "ತಾಂತ್ರಿಕ ವಿವರಗಳನ್ನು ನೋಡಿ")):
        st.code(message)


def crop_image_path(crop: str) -> Path:
    key = str(crop).strip().lower()
    filename = CROP_IMAGE_FILES.get(key)
    if filename:
        candidate = CROP_IMAGE_DIR / filename
        if candidate.exists():
            return candidate
    return GENERIC_FIELD_IMAGE


def candidate_card(rank: int, crop: str, score: float) -> str:
    display_crop = html.escape(tr_crop(str(crop)))
    photo = crop_image_path(crop)
    if photo is not None:
        photo_uri = image_as_data_uri(photo)
        image_html = f'<img src="{photo_uri}" alt="{display_crop}">'
    else:
        image_html = '<div style="height:150px;display:flex;align-items:center;justify-content:center;background:#eef5eb;font-size:2rem">🌱</div>'
    rank_label = t(f"OPTION {rank:02d}", f"ಆಯ್ಕೆ {rank:02d}")
    score_label = t("Historical model score:", "ಹಿಂದಿನ ಡೇಟಾ ಮಾದರಿ ಸ್ಕೋರ್:")
    return f"""
      <div class="candidate-card">
        {image_html}
        <div class="candidate-card-body">
          <div class="candidate-rank">{rank_label}</div>
          <div class="candidate-name">{display_crop}</div>
          <div class="candidate-score">{score_label} <b>{score:.1%}</b></div>
        </div>
      </div>
    """


required = [OBSERVATIONS_FILE, REFERENCE_FILE, RF_MODEL_FILE, RF_METRICS_FILE]
missing = [path.name for path in required if not path.exists()]
if missing:
    st.error(
        t("Required project files are missing: ", "ಅಗತ್ಯವಿರುವ ಪ್ರಾಜೆಕ್ಟ್ ಫೈಲ್‌ಗಳು ಕಂಡುಬಂದಿಲ್ಲ: ")
        + ", ".join(missing)
    )
    st.info(t(
        "Keep app.py, the datasets and model files together in the project folder.",
        "app.py, ಡೇಟಾಸೆಟ್‌ಗಳು ಮತ್ತು ಮಾದರಿ ಫೈಲ್‌ಗಳನ್ನು ಒಂದೇ ಪ್ರಾಜೆಕ್ಟ್ ಫೋಲ್ಡರ್‌ನಲ್ಲಿ ಇಡಿ."
    ))
    st.stop()

try:
    model, model_name, metrics, model_warning = load_recommender()
    observations, reference = load_tables()
except Exception as exc:
    st.error(t(
        "The application could not load its model or datasets.",
        "ಅಪ್ಲಿಕೇಶನ್ ಮಾದರಿ ಅಥವಾ ಡೇಟಾಸೆಟ್‌ಗಳನ್ನು ಲೋಡ್ ಮಾಡಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ."
    ))
    with st.expander(t("View technical details", "ತಾಂತ್ರಿಕ ವಿವರಗಳನ್ನು ನೋಡಿ")):
        st.exception(exc)
    st.stop()

soil_values = sorted(observations["Soil_Type"].dropna().astype(str).unique().tolist())
season_values = sorted(observations["Season"].dropna().astype(str).unique().tolist())
district_list = list(KARNATAKA_DISTRICTS.keys())

if "crop_district_select" not in st.session_state:
    st.session_state["crop_district_select"] = "Bengaluru Urban"

if "crop_soil_select" not in st.session_state:
    init_district = st.session_state["crop_district_select"]
    st.session_state["crop_soil_select"] = find_matching_soil(
        soil_values, KARNATAKA_DISTRICTS[init_district]["typical_soils"]
    )

# Auto-sync soil once whenever a new soil is detected on the Soil Analysis page
detected_soil = str(st.session_state.get("soil_type", "")).strip()
if detected_soil and detected_soil != st.session_state.get("last_synced_soil_type"):
    matched_from_analysis = find_matching_soil(soil_values, (detected_soil,))
    st.session_state["crop_soil_select"] = matched_from_analysis
    st.session_state["last_synced_soil_type"] = detected_soil
    st.session_state["soil_auto_source"] = "analysis"

if st.session_state["crop_soil_select"] not in soil_values:
    st.session_state["crop_soil_select"] = soil_values[0]


def on_district_change() -> None:
    chosen_dist = st.session_state["crop_district_select"]
    st.session_state["crop_soil_select"] = find_matching_soil(
        soil_values, KARNATAKA_DISTRICTS[chosen_dist]["typical_soils"]
    )
    st.session_state["soil_auto_source"] = "district"


def on_soil_manual_change() -> None:
    st.session_state["soil_auto_source"] = "manual"


brand_name = t("Crop Recommendation System", "ಬೆಳೆ ಶಿಫಾರಸು ವ್ಯವಸ್ಥೆ")
brand_tagline = t("Smarter farming · Better decisions", "ಸ್ಮಾರ್ಟ್ ಕೃಷಿ · ಉತ್ತಮ ನಿರ್ಧಾರಗಳು")
st.markdown(
    f"""
    <div class="brand-row">
      <div class="brand-name">🌿 &nbsp; {brand_name}</div>
      <div class="brand-tagline">{brand_tagline}</div>
    </div>
    """,
    unsafe_allow_html=True,
)

hero_text, hero_visual = st.columns([1.04, 1.16], gap="medium")
with hero_text:
    eyebrow_text = t("SMART AGRICULTURE · CROP GUIDANCE", "ಸ್ಮಾರ್ಟ್ ಕೃಷಿ · ಬೆಳೆ ಮಾರ್ಗದರ್ಶನ")
    hero_title = t("Find the right crop for your field.", "ನಿಮ್ಮ ಹೊಲಕ್ಕೆ ಸೂಕ್ತವಾದ ಬೆಳೆಯನ್ನು ಹುಡುಕಿ.")
    hero_copy = t(
        "Select your Karnataka district, soil type, growing season and irrigation availability to view ranked crop options.",
        "ಶ್ರೇಣೀಕೃತ ಬೆಳೆ ಆಯ್ಕೆಗಳನ್ನು ನೋಡಲು ನಿಮ್ಮ ಕರ್ನಾಟಕದ ಜಿಲ್ಲೆ, ಮಣ್ಣಿನ ಪ್ರಕಾರ, ಬೆಳೆಯುವ ಋತು ಮತ್ತು ನೀರಾವರಿ ಲಭ್ಯತೆಯನ್ನು ಆಯ್ಕೆಮಾಡಿ."
    )
    tag_district = t("KARNATAKA DISTRICT", "ಕರ್ನಾಟಕದ ಜಿಲ್ಲೆ")
    tag_soil = t("SOIL TYPE", "ಮಣ್ಣಿನ ಪ್ರಕಾರ")
    tag_season = t("SEASON", "ಋತು")
    tag_water = t("IRRIGATION", "ನೀರಾವರಿ")
    st.markdown(
        f"""
        <div class="hero-panel">
          <div class="eyebrow">{eyebrow_text}</div>
          <div class="hero-title">{hero_title}</div>
          <p class="hero-copy">{hero_copy}</p>
          <div class="hero-tags"><span class="hero-tag">{tag_district}</span><span class="hero-tag">{tag_soil}</span><span class="hero-tag">{tag_season}</span><span class="hero-tag">{tag_water}</span></div>
        </div>
        """,
        unsafe_allow_html=True,
    )
with hero_visual:
    if FARM_HERO_FILE.exists():
        farm_data = image_as_data_uri(FARM_HERO_FILE)
        hero_alt = t("Green agricultural field at sunrise", "ಸೂರ್ಯೋದಯದ ಸಮಯದಲ್ಲಿ ಹಸಿರು ಕೃಷಿ ಭೂಮಿ")
        st.markdown(
            f'<div class="hero-photo" role="img" aria-label="{hero_alt}" style="background-image:linear-gradient(0deg,rgba(20,55,34,.12),rgba(20,55,34,.02)),url(\'{farm_data}\');"></div>',
            unsafe_allow_html=True,
        )
    elif (CROP_IMAGE_DIR / "crop_banner.webp").exists():
        st.image(str(CROP_IMAGE_DIR / "crop_banner.webp"), use_container_width=True)

strip_title = t("Crops represented in the dataset", "ಡೇಟಾಸೆಟ್‌ನಲ್ಲಿರುವ ಬೆಳೆಗಳು")
st.markdown(f'<div class="crop-strip-title">{strip_title}</div>', unsafe_allow_html=True)
showcase = ["Rice", "Coconut", "Coffee", "Tea"]
show_cols = st.columns(4, gap="small")
for col, crop_name in zip(show_cols, showcase):
    photo_path = crop_image_path(crop_name)
    with col:
        if photo_path.exists():
            photo_data = image_as_data_uri(photo_path)
            st.markdown(
                f'<div class="crop-tile"><div class="crop-tile-photo" style="background-image:url(\'{photo_data}\');"></div><div class="crop-tile-label">{html.escape(tr_crop(crop_name))}</div></div>',
                unsafe_allow_html=True,
            )

section_left, section_right = st.columns([2.8, 1])
with section_left:
    sec_title = t("Find a crop for your field", "ನಿಮ್ಮ ಹೊಲಕ್ಕೆ ಬೆಳೆಯನ್ನು ಹುಡುಕಿ")
    sec_copy = t(
        "Start by choosing your district—we automatically map its regional rainfall and suggest its common soil type.",
        "ಮೊದಲು ನಿಮ್ಮ ಜಿಲ್ಲೆಯನ್ನು ಆಯ್ಕೆಮಾಡಿ—ನಾವು ಅದರ ಪ್ರದೇಶದ ಸರಾಸರಿ ಮಳೆ ಮತ್ತು ಸಾಮಾನ್ಯ ಮಣ್ಣಿನ ಪ್ರಕಾರವನ್ನು ಸ್ವಯಂಚಾಲಿತವಾಗಿ ಹೊಂದಿಸುತ್ತೇವೆ."
    )
    st.markdown(f'<div class="section-head"><div><div class="section-title">{sec_title}</div><div class="section-copy">{sec_copy}</div></div></div>', unsafe_allow_html=True)
with section_right:
    model_label = t("Prediction model", "ಊಹೆ ಮಾದರಿ")
    st.markdown(f'<div style="text-align:right"><span class="model-pill">{model_label} · {html.escape(model_name)}</span></div>', unsafe_allow_html=True)

if model_warning:
    st.warning(t(
        "The saved TabPFN model could not be loaded. The application is using the Random Forest fallback.",
        "ಉಳಿಸಿದ TabPFN ಮಾದರಿಯನ್ನು ಲೋಡ್ ಮಾಡಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ. ಅಪ್ಲಿಕೇಶನ್ Random Forest ಪರ್ಯಾಯ ಮಾದರಿಯನ್ನು ಬಳಸುತ್ತಿದೆ."
    ))
    with st.expander(t("View TabPFN loading details", "TabPFN ಲೋಡಿಂಗ್ ವಿವರಗಳನ್ನು ನೋಡಿ")):
        st.code(model_warning)

with st.container(border=True):
    st.markdown(f"**{t('Field details', 'ಹೊಲದ ವಿವರಗಳು')}**")
    st.caption(t(
        "Step 1: Location & Soil · Step 2: Season & Irrigation Access",
        "ಹಂತ 1: ಸ್ಥಳ ಮತ್ತು ಮಣ್ಣು · ಹಂತ 2: ಋತು ಮತ್ತು ನೀರಾವರಿ ಲಭ್ಯತೆ"
    ))

    row1_col1, row1_col2 = st.columns(2, gap="large")
    with row1_col1:
        selected_district = st.selectbox(
            t("1. District (Karnataka)", "1. ಜಿಲ್ಲೆ (ಕರ್ನಾಟಕ)"),
            district_list,
            key="crop_district_select",
            on_change=on_district_change,
            format_func=tr_district,
            help=t(
                "Your district maps to its Karnataka agro-climatic region and typical annual rainfall.",
                "ನಿಮ್ಮ ಜಿಲ್ಲೆಯನ್ನು ಕರ್ನಾಟಕದ ಕೃಷಿ-ಹವಾಮಾನ ಪ್ರದೇಶ ಮತ್ತು ಸರಾಸರಿ ವಾರ್ಷಿಕ ಮಳೆಗೆ ಹೊಂದಿಸಲಾಗುತ್ತದೆ."
            ),
        )
    with row1_col2:
        soil = st.selectbox(
            t("2. Soil type", "2. ಮಣ್ಣಿನ ಪ್ರಕಾರ"),
            soil_values,
            key="crop_soil_select",
            on_change=on_soil_manual_change,
            format_func=tr_soil_display,
            help=t(
                "Pre-selected from your district or Soil Analysis result. Change it if your farm has a different soil.",
                "ನಿಮ್ಮ ಜಿಲ್ಲೆ ಅಥವಾ ಮಣ್ಣಿನ ವಿಶ್ಲೇಷಣೆಯ ಆಧಾರದ ಮೇಲೆ ಆಯ್ಕೆ ಮಾಡಲಾಗಿದೆ. ನಿಮ್ಮ ಹೊಲದಲ್ಲಿ ಬೇರೆ ಮಣ್ಣಿದ್ದರೆ ಬದಲಾಯಿಸಿ."
            ),
        )
        if st.session_state.get("soil_auto_source") == "analysis":
            st.markdown(
                f'<span class="sync-badge">✓ {t("Pre-filled from Soil Analysis", "ಮಣ್ಣಿನ ವಿಶ್ಲೇಷಣೆಯಿಂದ ಸ್ವಯಂ ಭರ್ತಿ")}</span>',
                unsafe_allow_html=True,
            )

    row2_col1, row2_col2 = st.columns(2, gap="large")
    with row2_col1:
        season = st.selectbox(
            t("3. Growing season", "3. ಬೆಳೆಯುವ ಋತು"),
            season_values,
            key="crop_season_select",
            format_func=tr_season_option,
            help=t(
                "Choose the cropping season when you plan to sow.",
                "ನೀವು ಬಿತ್ತನೆ ಮಾಡಲು ಯೋಜಿಸಿರುವ ಕೃಷಿ ಋತುವನ್ನು ಆಯ್ಕೆಮಾಡಿ."
            ),
        )
    with row2_col2:
        availability = st.selectbox(
            t("4. Irrigation / Water availability", "4. ನೀರಾವರಿ / ನೀರಿನ ಲಭ್ಯತೆ"),
            ["Low", "Medium", "High"],
            index=1,
            key="crop_water_select",
            format_func=tr_water_option,
            help=t(
                "Irrigation access is checked separately against crop water-demand profiles (independent of rainfall).",
                "ನೀರಾವರಿ ಲಭ್ಯತೆಯನ್ನು ಬೆಳೆಗಳ ನೀರಿನ ಬೇಡಿಕೆ ಉಲ್ಲೇಖಗಳೊಂದಿಗೆ ಪ್ರತ್ಯೇಕವಾಗಿ ಪರಿಶೀಲಿಸಲಾಗುತ್ತದೆ."
            ),
        )

    dist_info = KARNATAKA_DISTRICTS[selected_district]
    selected_region = dist_info["region"]
    rainfall = dist_info["rainfall_mm"]
    typical_soils_text = t(dist_info["soil_label_en"], dist_info["soil_label_kn"])

    st.markdown(
        f'<div class="context-strip">'
        f'<b>📍 {html.escape(tr_district(selected_district))}</b> · '
        f'{html.escape(tr_region_name(selected_region))} &nbsp;|&nbsp; '
        f'<b>{t("Typical soils:", "ಸಾಮಾನ್ಯ ಮಣ್ಣು:")}</b> {html.escape(typical_soils_text)} &nbsp;|&nbsp; '
        f'<b>{t("Mapped avg. rainfall:", "ಸರಾಸರಿ ಮಳೆ:")}</b> ~{int(rainfall):,} {t("mm/yr", "ಮಿ.ಮೀ/ವರ್ಷ")}'
        f'</div>',
        unsafe_allow_html=True,
    )

    # Soft domain sanity checks (informational only; never blocks submission)
    if not is_soil_typical_for_district(soil, selected_district):
        st.warning(t(
            f"{soil} soil is uncommon in {selected_district} (typical soils: {dist_info['soil_label_en']}). Keep it if you confirmed it on your field.",
            f"{tr_district(selected_district)} ಜಿಲ್ಲೆಯಲ್ಲಿ {tr_soil_display(soil)} ವಿರಳ (ಸಾಮಾನ್ಯ ಮಣ್ಣು: {dist_info['soil_label_kn']}). ನಿಮ್ಮ ಹೊಲದಲ್ಲಿ ಇದೇ ಮಣ್ಣಿದ್ದರೆ ಮುಂದುವರೆಯಿರಿ."
        ))

    if season.strip().lower() in ("zaid", "summer") and availability == "Low":
        st.warning(t(
            "Zaid (summer) planting with rainfed-only (Low) water availability carries high drought risk. Consider drought-tolerant crops or supplemental irrigation.",
            "ಬೇಸಿಗೆ (ಜೈದ್) ಋತುವಿನಲ್ಲಿ ಮಳೆಯಾಶ್ರಿತ (ಕಡಿಮೆ) ನೀರಿನ ಲಭ್ಯತೆಯೊಂದಿಗೆ ಬಿತ್ತನೆ ಮಾಡುವುದು ಬರದ ಅಪಾಯವನ್ನು ಹೆಚ್ಚಿಸುತ್ತದೆ. ಬರ ನಿರೋಧಕ ಬೆಳೆಗಳು ಅಥವಾ ನೀರಾವರಿಯನ್ನು ಪರಿಗಣಿಸಿ."
        ))
    elif season.strip().lower() in ("rabi", "winter") and availability == "Low" and rainfall < 750:
        st.info(t(
            f"Rabi in {selected_district} with rainfed-only water relies mainly on post-monsoon soil moisture.",
            f"{tr_district(selected_district)} ಜಿಲ್ಲೆಯಲ್ಲಿ ರಬಿ ಋತುವಿನಲ್ಲಿ ಮಳೆಯಾಶ್ರಿತ ಕೃಷಿ ಮುಖ್ಯವಾಗಿ ಮಣ್ಣಿನ ಉಳಿಕೆ ತೇವಾಂಶದ ಮೇಲೆ ಅವಲಂಬಿತವಾಗಿರುತ್ತದೆ."
        ))

    submitted = st.button(
        t("🌱  Recommend crops", "🌱  ಬೆಳೆಗಳನ್ನು ಶಿಫಾರಸು ಮಾಡಿ"),
        type="primary",
        use_container_width=True,
    )

input_note = t(
    "The first prediction for a new set of field conditions may take longer on a CPU. Matching inputs are cached for faster repeat recommendations.",
    "ಹೊಸ ಹೊಲದ ಪರಿಸ್ಥಿತಿಗಳಿಗೆ CPU ನಲ್ಲಿ ಮೊದಲ ಫಲಿತಾಂಶ ಬರಲು ಸ್ವಲ್ಪ ಹೆಚ್ಚು ಸಮಯ ತೆಗೆದುಕೊಳ್ಳಬಹುದು. ವೇಗವಾದ ಮರು-ಶಿಫಾರಸುಗಳಿಗಾಗಿ ಹಿಂದಿನ ಇನ್‌ಪುಟ್‌ಗಳನ್ನು ಸಂಗ್ರಹಿಸಲಾಗುತ್ತದೆ."
)
st.markdown(f'<p class="input-note">{input_note}</p>', unsafe_allow_html=True)


@st.cache_data(show_spinner=False, max_entries=128, persist="disk")
def cached_model_scores(
    _model,
    soil_value: str,
    season_value: str,
    rainfall_value: float,
    soil_categories: tuple[str, ...],
    season_categories: tuple[str, ...],
    model_signature: str,
):
    input_row = pd.DataFrame([{
        "Soil_Type": soil_value,
        "Season": season_value,
        "Rainfall_mm": float(rainfall_value),
    }])
    if _model.__class__.__name__ == "TabPFNClassifier":
        input_row["Soil_Type"] = pd.Categorical(input_row["Soil_Type"].astype(str), categories=list(soil_categories))
        input_row["Season"] = pd.Categorical(input_row["Season"].astype(str), categories=list(season_categories))
    scores = _model.predict_proba(input_row)[0]
    classes = [str(value) for value in _model.classes_]
    return classes, [float(value) for value in scores]


if submitted:
    try:
        active_model_path = TABPFN_MODEL_FILE if model_name == "TabPFN" else RF_MODEL_FILE
        model_stat = active_model_path.stat()
        model_signature = f"{model_name}:{model_stat.st_size}:{model_stat.st_mtime_ns}"
        with st.spinner(t(
            "Analysing your field details and ranking crop options...",
            "ನಿಮ್ಮ ಹೊಲದ ವಿವರಗಳನ್ನು ವಿಶ್ಲೇಷಿಸಿ ಬೆಳೆ ಆಯ್ಕೆಗಳನ್ನು ಶ್ರೇಣೀಕರಿಸಲಾಗುತ್ತಿದೆ..."
        )):
            classes, probabilities = cached_model_scores(
                model, soil, season, rainfall, tuple(soil_values), tuple(season_values), model_signature
            )
            ranked, low_cut, high_cut = make_candidate_table_from_scores(
                classes, probabilities, reference, availability
            )
        if ranked.empty:
            raise RuntimeError(t(
                "The model returned no crop candidates.",
                "ಮಾದರಿಯಿಂದ ಯಾವುದೇ ಬೆಳೆ ಆಯ್ಕೆಗಳು ಲಭ್ಯವಾಗಲಿಲ್ಲ."
            ))
        st.session_state["crop_result"] = {
            "ranked": ranked,
            "low_cut": low_cut,
            "high_cut": high_cut,
            "district": selected_district,
            "region": selected_region,
            "soil": soil,
            "season": season,
            "rainfall": rainfall,
            "availability": availability,
        }
        st.session_state.pop("crop_error", None)
    except Exception as exc:
        st.session_state["crop_error"] = f"{type(exc).__name__}: {exc}"
        st.session_state.pop("crop_result", None)

if st.session_state.get("crop_error"):
    st.markdown("---")
    show_technical_error(st.session_state["crop_error"])
elif "crop_result" in st.session_state:
    result = st.session_state["crop_result"]
    ranked = result["ranked"].copy()
    best = ranked.iloc[0]
    st.markdown("---")
    st.markdown(
        f'<div class="result-heading">{t("Your crop recommendations", "ನಿಮ್ಮ ಬೆಳೆ ಶಿಫಾರಸುಗಳು")}</div>',
        unsafe_allow_html=True,
    )
    district_key = result.get("district")
    region_key = result.get("region")
    if district_key:
        location_summary = html.escape(t(
            f'{tr_district(district_key)} · {tr_region_name(region_key)} (~{int(result["rainfall"]):,} mm avg.)',
            f'{tr_district(district_key)} · {tr_region_name(region_key)} (~{int(result["rainfall"]):,} ಮಿ.ಮೀ ಸರಾಸರಿ)'
        ))
    elif region_key:
        location_summary = html.escape(t(
            f'{tr_region_name(region_key)} (~{int(result["rainfall"]):,} mm avg.)',
            f'{tr_region_name(region_key)} (~{int(result["rainfall"]):,} ಮಿ.ಮೀ ಸರಾಸರಿ)'
        ))
    else:
        location_summary = t(
            f'{result["rainfall"]:,.1f} mm rainfall',
            f'{result["rainfall"]:,.1f} ಮಿ.ಮೀ ಮಳೆ'
        )
    soil_en = result["soil"] if "soil" in result["soil"].lower() else f'{result["soil"]} soil'
    soil_summary = html.escape(t(soil_en, tr_soil_display(result["soil"])))
    season_summary = html.escape(t(
        f'{result["season"]} season',
        f'{tr_season_display(result["season"])} ಋತು'
    ))
    water_summary = html.escape(t(
        f'{result["availability"]} irrigation',
        f'{tr_water(result["availability"])} ನೀರಾವರಿ'
    ))
    profile_label = t("Field profile", "ಹೊಲದ ವಿವರ")
    st.markdown(
        f'<div class="input-summary"><b>{profile_label}</b> &nbsp; {location_summary} &nbsp;·&nbsp; '
        f'{soil_summary} &nbsp;·&nbsp; {season_summary} &nbsp;·&nbsp; {water_summary}</div>',
        unsafe_allow_html=True,
    )

    best_score = float(best["Historical model score"])
    best_crop_display = html.escape(tr_crop(str(best["Crop"])))
    best_photo_path = crop_image_path(best["Crop"])
    if best_photo_path is not None:
        best_image_html = f'<img src="{image_as_data_uri(best_photo_path)}" alt="{best_crop_display}">'
    else:
        best_image_html = '<div style="height:180px;display:flex;align-items:center;justify-content:center;background:#eef5eb;border-radius:10px;font-size:2.4rem">🌱</div>'
    top_label = t("TOP PREDICTED CROP", "ಪ್ರಮುಖ ಶಿಫಾರಸು ಮಾಡಿದ ಬೆಳೆ")
    top_hint = t(
        "Highest-ranked historical crop label for the selected field conditions.",
        "ಆಯ್ಕೆ ಮಾಡಿದ ಹೊಲದ ಪರಿಸ್ಥಿತಿಗಳಿಗೆ ಹಿಂದಿನ ಡೇಟಾದಲ್ಲಿ ಅತಿ ಹೆಚ್ಚು ಶ್ರೇಣಿ ಪಡೆದ ಬೆಳೆ."
    )
    score_caption = t("HISTORICAL MODEL SCORE", "ಹಿಂದಿನ ಡೇಟಾ ಮಾದರಿ ಸ್ಕೋರ್")
    st.markdown(
        f'<div class="best-result-card">{best_image_html}'
        f'<div class="best-result-text"><div class="result-label">{top_label}</div>'
        f'<div class="recommendation-crop">{best_crop_display}</div>'
        f'<div class="recommendation-hint">{top_hint}</div></div>'
        f'<div class="score-box"><div class="score-value">{best_score:.1%}</div><div class="score-caption">{score_caption}</div></div></div>',
        unsafe_allow_html=True,
    )

    st.markdown(f"### {t('Other crop options', 'ಇತರ ಬೆಳೆ ಆಯ್ಕೆಗಳು')}")
    other_copy = t(
        "Ranked by the model from highest to lower historical-label score.",
        "ಹಿಂದಿನ ಡೇಟಾ ಸ್ಕೋರ್ ಆಧಾರದ ಮೇಲೆ ಹೆಚ್ಚಿನದರಿಂದ ಕಡಿಮೆಗೆ ಶ್ರೇಣೀಕರಿಸಲಾಗಿದೆ."
    )
    st.markdown(f'<p class="section-copy">{other_copy}</p>', unsafe_allow_html=True)
    other_candidates = ranked.iloc[1:4]
    if not other_candidates.empty:
        card_cols = st.columns(len(other_candidates), gap="medium")
        for idx, (_, row) in enumerate(other_candidates.iterrows(), start=2):
            with card_cols[idx - 2]:
                st.markdown(candidate_card(idx, row["Crop"], float(row["Historical model score"])), unsafe_allow_html=True)

    with st.expander(t("Water availability reference check", "ನೀರಿನ ಲಭ್ಯತೆ ಉಲ್ಲೇಖ ಪರಿಶೀಲನೆ")):
        st.write(t(
            f"Selected irrigation / water availability: **{result['availability']}**. "
            "This is a separate, rule-based comparison using the supplied crop-reference table. "
            "It is not an input feature used to train TabPFN or Random Forest.",
            f"ಆಯ್ಕೆ ಮಾಡಿದ ನೀರಾವರಿ / ನೀರಿನ ಲಭ್ಯತೆ: **{tr_water(result['availability'])}**. "
            "ಇದು ನೀಡಲಾದ ಬೆಳೆ-ಉಲ್ಲೇಖ ಕೋಷ್ಟಕವನ್ನು ಬಳಸುವ ಪ್ರತ್ಯೇಕ ನಿಯಮ-ಆಧಾರಿತ ಹೋಲಿಕೆಯಾಗಿದೆ. "
            "ಇದು TabPFN ಅಥವಾ Random Forest ತರಬೇತಿಗೆ ಬಳಸಿದ ಇನ್‌ಪುಟ್ ಅಲ್ಲ."
        ))
        screened = ranked[ranked["Has water profile"]].copy()
        not_assessed = ranked.loc[~ranked["Has water profile"], "Crop"].tolist()
        if not screened.empty:
            water_display = screened[[
                "Crop",
                "Water demand group",
                "Water availability screen",
                "Water source in reference",
            ]].copy()
            if is_kannada():
                water_display["Crop"] = water_display["Crop"].map(tr_crop)
                water_display["Water demand group"] = water_display["Water demand group"].map(tr_water)
                water_display = water_display.rename(columns={
                    "Crop": "ಬೆಳೆ",
                    "Water demand group": "ನೀರಿನ ಬೇಡಿಕೆ ವರ್ಗ",
                    "Water availability screen": "ನೀರಿನ ಲಭ್ಯತೆ ಪರಿಶೀಲನೆ",
                    "Water source in reference": "ಉಲ್ಲೇಖದಲ್ಲಿನ ನೀರಿನ ಮೂಲ",
                })
            st.dataframe(water_display, use_container_width=True, hide_index=True)
        else:
            st.info(t(
                "No ranked crop has a matching water-reference profile.",
                "ಶ್ರೇಣೀಕೃತ ಬೆಳೆಗಳಲ್ಲಿ ಯಾವುದಕ್ಕೂ ಹೊಂದಿಕೆಯಾಗುವ ನೀರಿನ ಉಲ್ಲೇಖ ವಿವರಗಳಿಲ್ಲ."
            ))
        if not_assessed:
            missing_crops = ", ".join(tr_crop(c) for c in not_assessed)
            st.caption(
                t("No matching water profile: ", "ಹೊಂದಿಕೆಯಾಗುವ ನೀರಿನ ವಿವರ ಇಲ್ಲದ ಬೆಳೆಗಳು: ")
                + missing_crops
            )
        st.caption(t(
            "Only crops with matching entries in the supplied reference file can be screened. The comparison is heuristic and has not been agronomically validated.",
            "ನೀಡಲಾದ ಉಲ್ಲೇಖ ಫೈಲ್‌ನಲ್ಲಿ ಹೊಂದಿಕೆಯಾಗುವ ಮಾಹಿತಿ ಇರುವ ಬೆಳೆಗಳನ್ನು ಮಾತ್ರ ಪರಿಶೀಲಿಸಬಹುದು. ಈ ಹೋಲಿಕೆ ಅಂದಾಜು ಆಧಾರಿತವಾಗಿದ್ದು ಕೃಷಿ ವಿಜ್ಞಾನದ ಪ್ರಕಾರ ದೃಢೀಕರಿಸಲಾಗಿಲ್ಲ."
        ))

    with st.expander(t("Model performance", "ಮಾದರಿ ಕಾರ್ಯಕ್ಷಮತೆ")):
        metric_cols = st.columns(3)
        metric_cols[0].metric(t("Holdout accuracy", "ಹೋಲ್ಡ್‌ಔಟ್ ನಿಖರತೆ"), f"{metrics['accuracy']:.1%}")
        metric_cols[1].metric(t("Macro F1", "ಮ್ಯಾಕ್ರೋ F1"), f"{metrics['macro_f1']:.3f}")
        metric_cols[2].metric(t("Weighted F1", "ವೇಟೆಡ್ F1"), f"{metrics['weighted_f1']:.3f}")
        train_rows = metrics.get("train_rows", "—")
        test_rows = metrics.get("test_rows", "—")
        train_text = f"{train_rows:,}" if isinstance(train_rows, (int, float)) else str(train_rows)
        test_text = f"{test_rows:,}" if isinstance(test_rows, (int, float)) else str(test_rows)
        class_count = metrics.get("class_count", 13)
        st.caption(t(
            f"Model: {model_name} · Training rows: {train_text} · Test rows: {test_text} · Crop classes: {class_count}",
            f"ಮಾದರಿ: {model_name} · ತರಬೇತಿ ಸಾಲುಗಳು: {train_text} · ಪರೀಕ್ಷಾ ಸಾಲುಗಳು: {test_text} · ಬೆಳೆ ವರ್ಗಗಳು: {class_count}"
        ))
        st.caption(t(
            "These results measure historical crop-label prediction from soil type, season and district-mapped rainfall. They are not validated four-input crop-suitability or yield estimates.",
            "ಈ ಫಲಿತಾಂಶಗಳು ಮಣ್ಣಿನ ಪ್ರಕಾರ, ಋತು ಮತ್ತು ಜಿಲ್ಲೆಯ ಸರಾಸರಿ ಮಳೆಯ ಆಧಾರದ ಮೇಲೆ ಹಿಂದಿನ ಬೆಳೆ-ಲೇಬಲ್ ಊಹೆಯನ್ನು ಅಳೆಯುತ್ತವೆ. ಇವು ದೃಢೀಕರಿಸಿದ ನಾಲ್ಕು-ಇನ್‌ಪುಟ್ ಬೆಳೆ-ಸೂಕ್ತತೆ ಅಥವಾ ಇಳುವರಿ ಅಂದಾಜುಗಳಲ್ಲ."
        ))