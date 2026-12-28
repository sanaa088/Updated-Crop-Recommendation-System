from concurrent.futures import ThreadPoolExecutor
import hashlib
import html
import io
import json
import re
import time
from PIL import Image, ImageOps
import requests
import streamlit as st
from google import genai
from google.genai import errors
from google.genai import types
from language import t, tr_confidence, tr_soil

st.set_page_config(
    page_title=t("Soil Analysis | Krishi Mitra", "ಮಣ್ಣಿನ ವಿಶ್ಲೇಷಣೆ | ಕೃಷಿ ಮಿತ್ರ"),
    page_icon="🌱",
    layout="wide"
)

if "GEMINI_API_KEY" not in st.secrets:
    st.error(t(
        "GEMINI_API_KEY is missing in .streamlit/secrets.toml.",
        ".streamlit/secrets.toml ನಲ್ಲಿ GEMINI_API_KEY ಇಲ್ಲ."
    ))
    st.stop()

client = genai.Client(
    api_key=st.secrets["GEMINI_API_KEY"],
    http_options=types.HttpOptions(
        timeout=15000,
        retry_options=types.HttpRetryOptions(attempts=1)
    )
)

st.markdown("""
<style>
.bh-img-wrap {
    width: 100%;
    height: 175px;
    background: #ffffff;
    border-radius: 10px;
    display: flex;
    align-items: center;
    justify-content: center;
    overflow: hidden;
    margin-bottom: 10px;
    border: 1px solid #e6ece2;
}
.bh-img-wrap img {
    max-width: 100%;
    max-height: 100%;
    object-fit: contain;
    padding: 8px;
}
.bh-placeholder {
    color: #5b7060;
    font-size: 14px;
    font-weight: 500;
}
.crop-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    margin-bottom: 6px;
}
.crop-name-link {
    font-size: 1.08rem;
    font-weight: 700;
    color: #1f5c34 !important;
    text-decoration: none !important;
    background: #edf6ee;
    border: 1px solid #c5dfc9;
    padding: 6px 12px;
    border-radius: 8px;
    display: inline-block;
}
.crop-name-link:hover {
    background: #dff0e2;
    border-color: #2f7d48;
}
.crop-score-badge {
    font-size: 0.92rem;
    font-weight: 700;
    color: #164a28;
    background: #e2f2e5;
    padding: 4px 10px;
    border-radius: 999px;
    white-space: nowrap;
}
</style>
""", unsafe_allow_html=True)

MODEL_PLAN = [
    ("gemini-helium", types.ThinkingLevel.LOW),
    ("gemini-3.8-flash", types.ThinkingLevel.LOW),
    ("gemini-3.5-flash-lite", types.ThinkingLevel.LOW),
]

SOIL_TYPES = ["Alluvial", "Black", "Red", "Laterite", "Clay", "Sandy"]
MANUAL_OPTIONS = ["Select soil type"] + SOIL_TYPES

BIGHAAT_SEEDS_URL = "https://www.bighaat.com/collections/seeds-online"
BIGHAAT_FERTILIZERS_URL = "https://www.bighaat.com/collections/fertilizers"
BIGHAAT_FUNGICIDES_URL = "https://www.bighaat.com/collections/fungicides"
BIGHAAT_BIOPESTICIDES_URL = "https://www.bighaat.com/collections/orgnaic-or-bio-crop-protection"

SOIL_CROPS = {
    "Alluvial": [
        {
            "name_en": "Paddy (Rice)",
            "name_kn": "ಭತ್ತ (ಅಕ್ಕಿ)",
            "confidence": 94,
            "note_en": "Fertile silt and moisture retention suit paddy well.",
            "note_kn": "ಫಲವತ್ತಾದ ಮೆಕ್ಕಲು ಮತ್ತು ತೇವಾಂಶ ಭತ್ತಕ್ಕೆ ಸೂಕ್ತ.",
            "url": "https://www.bighaat.com/collections/paddy-seeds",
        },
        {
            "name_en": "Wheat",
            "name_kn": "ಗೋಧಿ",
            "confidence": 90,
            "note_en": "High potash and fine loamy texture support strong Rabi growth.",
            "note_kn": "ಪೊಟ್ಯಾಶ್ ಸಮೃದ್ಧ ಮಣ್ಣು ರಬಿ ಗೋಧಿ ಬೆಳವಣಿಗೆಗೆ ಉತ್ತಮ.",
            "url": "https://www.bighaat.com/products/shriram-super-111-40-kg-wheat-seeds",
        },
        {
            "name_en": "Maize (Corn)",
            "name_kn": "ಮೆಕ್ಕೆಜೋಳ",
            "confidence": 86,
            "note_en": "Well-drained alluvial plains give steady cob yields.",
            "note_kn": "ನೀರು ಬಸಿಯುವ ಮೆಕ್ಕಲು ಮಣ್ಣಿನಲ್ಲಿ ಮೆಕ್ಕೆಜೋಳ ಚೆನ್ನಾಗಿ ಬೆಳೆಯುತ್ತದೆ.",
            "url": "https://www.bighaat.com/products/corn-seed-maize-seed-zea-mays",
        },
        {
            "name_en": "Mustard",
            "name_kn": "ಸಾಸಿವೆ",
            "confidence": 82,
            "note_en": "Grows reliably in light alluvial loams during winter.",
            "note_kn": "ಚಳಿಗಾಲದಲ್ಲಿ ಹಗುರ ಮೆಕ್ಕಲು ಮಣ್ಣಿಗೆ ಸಾಸಿವೆ ಸೂಕ್ತ.",
            "url": "https://www.bighaat.com/products/mustard-pioneer",
        },
    ],
    "Black": [
        {
            "name_en": "Cotton",
            "name_kn": "ಹತ್ತಿ",
            "confidence": 95,
            "note_en": "Deep moisture-holding black cotton soil is ideal for cotton.",
            "note_kn": "ತೇವಾಂಶ ಹಿಡಿದಿಡುವ ಕಪ್ಪು ಮಣ್ಣು ಹತ್ತಿಗೆ ಅತ್ಯುತ್ತಮ.",
            "url": "https://www.bighaat.com/collections/buy-cotton-seeds-online",
        },
        {
            "name_en": "Jowar (Sorghum)",
            "name_kn": "ಜೋಳ",
            "confidence": 90,
            "note_en": "Thrives on stored soil moisture in rainfed black soil.",
            "note_kn": "ಮಳೆಯಾಶ್ರಿತ ಕಪ್ಪು ಮಣ್ಣಿನ ತೇವಾಂಶದಲ್ಲಿ ಜೋಳ ಚೆನ್ನಾಗಿ ಬೆಳೆಯುತ್ತದೆ.",
            "url": "https://www.bighaat.com/products/mahyco-softee-jowarsorghum-forage-seeds",
        },
        {
            "name_en": "Wheat",
            "name_kn": "ಗೋಧಿ",
            "confidence": 84,
            "note_en": "Performs well in Rabi when soil retains post-monsoon moisture.",
            "note_kn": "ಮಳೆಗಾಲದ ನಂತರದ ತೇವಾಂಶವಿರುವ ಕಪ್ಪು ಮಣ್ಣಿನಲ್ಲಿ ಗೋಧಿ ಉತ್ತಮ.",
            "url": "https://www.bighaat.com/products/shriram-super-111-40-kg-wheat-seeds",
        },
        {
            "name_en": "Maize (Corn)",
            "name_kn": "ಮೆಕ್ಕೆಜೋಳ",
            "confidence": 81,
            "note_en": "Responds well with proper drainage to prevent waterlogging.",
            "note_kn": "ನೀರು ನಿಲ್ಲದಂತೆ ನೋಡಿಕೊಂಡರೆ ಮೆಕ್ಕೆಜೋಳ ಒಳ್ಳೆಯ ಇಳುವರಿ ನೀಡುತ್ತದೆ.",
            "url": "https://www.bighaat.com/products/corn-seed-maize-seed-zea-mays",
        },
    ],
    "Red": [
        {
            "name_en": "Redgram (Tur / Pigeon Pea)",
            "name_kn": "ತೊಗರಿ",
            "confidence": 92,
            "note_en": "Porous, well-drained red soil matches pulse root systems.",
            "note_kn": "ನೀರು ಚೆನ್ನಾಗಿ ಬಸಿಯುವ ಕೆಂಪು ಮಣ್ಣು ತೊಗರಿಗೆ ಸೂಕ್ತ.",
            "url": "https://www.bighaat.com/products/jakson-1008-malamal-research-pigeon-pea-tur-redgram-seeds",
        },
        {
            "name_en": "Maize (Corn)",
            "name_kn": "ಮೆಕ್ಕೆಜೋಳ",
            "confidence": 88,
            "note_en": "Gives strong yields in red loam with organic manure and NPK.",
            "note_kn": "ಸಾವಯವ ಗೊಬ್ಬರ ಮತ್ತು NPK ಇದ್ದರೆ ಕೆಂಪು ಮಣ್ಣಿನಲ್ಲಿ ಮೆಕ್ಕೆಜೋಳ ಉತ್ತಮ.",
            "url": "https://www.bighaat.com/products/corn-seed-maize-seed-zea-mays",
        },
        {
            "name_en": "Tomato",
            "name_kn": "ಟೊಮೆಟೊ",
            "confidence": 85,
            "note_en": "Aerated red loamy soil supports healthy tomato fruiting.",
            "note_kn": "ಗಾಳಿಯಾಡುವ ಕೆಂಪು ಮಣ್ಣು ಟೊಮೆಟೊ ಬೆಳೆಗೆ ಅನುಕೂಲಕರ.",
            "url": "https://www.bighaat.com/products/saaho-tomato-to-3251",
        },
        {
            "name_en": "Mustard",
            "name_kn": "ಸಾಸಿವೆ",
            "confidence": 79,
            "note_en": "Suitable for light red soils with moderate irrigation.",
            "note_kn": "ಮಧ್ಯಮ ನೀರಾವರಿಯೊಂದಿಗೆ ಹಗುರ ಕೆಂಪು ಮಣ್ಣಿಗೆ ಸಾಸಿವೆ ಸೂಕ್ತ.",
            "url": "https://www.bighaat.com/products/mustard-pioneer",
        },
    ],
    "Laterite": [
        {
            "name_en": "Coffee",
            "name_kn": "ಕಾಫಿ",
            "confidence": 93,
            "note_en": "Slightly acidic, well-drained laterite slopes suit coffee best.",
            "note_kn": "ಸ್ವಲ್ಪ ಆಮ್ಲೀಯ ಮತ್ತು ನೀರು ಬಸಿಯುವ ಜಂಬಿಟ್ಟಿಗೆ ಮಣ್ಣು ಕಾಫಿಗೆ ಉತ್ತಮ.",
            "url": "https://www.bighaat.com/products/coffee-grow",
        },
        {
            "name_en": "Tea",
            "name_kn": "ಚಹಾ",
            "confidence": 89,
            "note_en": "Thrives in acidic, high-rainfall lateritic soils.",
            "note_kn": "ಹೆಚ್ಚು ಮಳೆ ಬೀಳುವ ಆಮ್ಲೀಯ ಜಂಬಿಟ್ಟಿಗೆ ಮಣ್ಣಿಗೆ ಚಹಾ ಸೂಕ್ತ.",
            "url": "https://www.bighaat.com/products/multiplex-manganese-micronutrient-fertilizer?pf=multiplexBrandRepublicDaySale",
        },
        {
            "name_en": "Redgram (Tur / Pigeon Pea)",
            "name_kn": "ತೊಗರಿ",
            "confidence": 82,
            "note_en": "Tolerates gravelly, low-fertility laterite with compost.",
            "note_kn": "ಗೊಬ್ಬರದೊಂದಿಗೆ ಕಲ್ಲುಮಿಶ್ರಿತ ಜಂಬಿಟ್ಟಿಗೆ ಮಣ್ಣಿನಲ್ಲಿ ತೊಗರಿ ಬೆಳೆಯುತ್ತದೆ.",
            "url": "https://www.bighaat.com/products/jakson-1008-malamal-research-pigeon-pea-tur-redgram-seeds",
        },
        {
            "name_en": "Tomato",
            "name_kn": "ಟೊಮೆಟೊ",
            "confidence": 78,
            "note_en": "Performs well when organic matter and moisture are supplemented.",
            "note_kn": "ಸಾವಯವ ಗೊಬ್ಬರ ಮತ್ತು ತೇವಾಂಶ ಸೇರಿಸಿದರೆ ಟೊಮೆಟೊ ಚೆನ್ನಾಗಿ ಬೆಳೆಯುತ್ತದೆ.",
            "url": "https://www.bighaat.com/products/saaho-tomato-to-3251",
        },
    ],
    "Clay": [
        {
            "name_en": "Paddy (Rice)",
            "name_kn": "ಭತ್ತ (ಅಕ್ಕಿ)",
            "confidence": 95,
            "note_en": "High water-holding capacity makes clay soil ideal for paddy.",
            "note_kn": "ಹೆಚ್ಚು ನೀರು ಹಿಡಿದಿಡುವ ಜೇಡಿಮಣ್ಣು ಭತ್ತಕ್ಕೆ ಅತ್ಯುತ್ತಮ.",
            "url": "https://www.bighaat.com/collections/paddy-seeds",
        },
        {
            "name_en": "Wheat",
            "name_kn": "ಗೋಧಿ",
            "confidence": 86,
            "note_en": "Grows well in clay loam with good tillage before sowing.",
            "note_kn": "ಬಿತ್ತನೆಗೆ ಮುನ್ನ ಚೆನ್ನಾಗಿ ಉಳುಮೆ ಮಾಡಿದ ಜೇಡಿಮಣ್ಣಿನಲ್ಲಿ ಗೋಧಿ ಉತ್ತಮ.",
            "url": "https://www.bighaat.com/products/shriram-super-111-40-kg-wheat-seeds",
        },
        {
            "name_en": "Cucumber",
            "name_kn": "ಸೌತೆಕಾಯಿ",
            "confidence": 80,
            "note_en": "Works on raised beds amended with vermicompost.",
            "note_kn": "ಎರೆಹುಳು ಗೊಬ್ಬರ ಸೇರಿಸಿದ ಎತ್ತರದ ಮಡಿಗಳಲ್ಲಿ ಸೌತೆಕಾಯಿ ಚೆನ್ನಾಗಿ ಬೆಳೆಯುತ್ತದೆ.",
            "url": "https://www.bighaat.com/products/cucumber",
        },
        {
            "name_en": "Cotton",
            "name_kn": "ಹತ್ತಿ",
            "confidence": 77,
            "note_en": "Heavy clay holds moisture well if field drainage is managed.",
            "note_kn": "ನೀರು ಬಸಿಯುವ ವ್ಯವಸ್ಥೆ ಇದ್ದರೆ ಜೇಡಿಮಣ್ಣಿನಲ್ಲಿ ಹತ್ತಿ ಬೆಳೆಯಬಹುದು.",
            "url": "https://www.bighaat.com/collections/buy-cotton-seeds-online",
        },
    ],
    "Sandy": [
        {
            "name_en": "Watermelon",
            "name_kn": "ಕಲ್ಲಂಗಡಿ",
            "confidence": 94,
            "note_en": "Loose, warm, fast-draining sandy soil is ideal for melons.",
            "note_kn": "ಸಡಿಲ ಮತ್ತು ಬೇಗ ನೀರು ಬಸಿಯುವ ಮರಳು ಮಣ್ಣು ಕಲ್ಲಂಗಡಿಗೆ ಅತ್ಯುತ್ತಮ.",
            "url": "https://www.bighaat.com/products/ns-295-watermelon-seeds?variant=41660268609559",
        },
        {
            "name_en": "Bajra (Pearl Millet)",
            "name_kn": "ಸಜ್ಜೆ",
            "confidence": 91,
            "note_en": "Drought-tolerant millet well suited to dry sandy fields.",
            "note_kn": "ಬರ ನಿರೋಧಕ ಸಜ್ಜೆ ಒಣ ಮರಳು ಮಣ್ಣಿಗೆ ಬಹಳ ಸೂಕ್ತ.",
            "url": "https://www.bighaat.com/products/indo-us-99-m-99-bajra-seed",
        },
        {
            "name_en": "Cucumber",
            "name_kn": "ಸೌತೆಕಾಯಿ",
            "confidence": 85,
            "note_en": "Quick warming sandy soil supports early vine establishment.",
            "note_kn": "ಮರಳು ಮಣ್ಣಿನಲ್ಲಿ ಸೌತೆಕಾಯಿ ಬಳ್ಳಿಗಳು ಬೇಗನೆ ಬೆಳೆಯುತ್ತವೆ.",
            "url": "https://www.bighaat.com/products/cucumber",
        },
        {
            "name_en": "Mustard",
            "name_kn": "ಸಾಸಿವೆ",
            "confidence": 80,
            "note_en": "Performs reliably in sandy loam with organic moisture support.",
            "note_kn": "ಸಾವಯವ ಗೊಬ್ಬರದೊಂದಿಗೆ ಮರಳು ಮಿಶ್ರಿತ ಮಣ್ಣಿನಲ್ಲಿ ಸಾಸಿವೆ ಉತ್ತಮ.",
            "url": "https://www.bighaat.com/products/mustard-pioneer",
        },
    ],
}

FERTILIZER_PRODUCTS = {
    "npk_bhumi": {
        "name": "Bhumi Fertimix 19:19:19",
        "tag_en": "Water-Soluble Fertilizer · Balanced NPK",
        "tag_kn": "ನೀರಿನಲ್ಲಿ ಕರಗುವ ಗೊಬ್ಬರ · ಸಮತೋಲಿತ NPK",
        "url": "https://www.bighaat.com/products/bhumi-fertimix-19-19-19",
    },
    "npk_pramukh": {
        "name": "Multiplex Pramukh 19:19:19",
        "tag_en": "Complex NPK Fertilizer · Vegetative Growth",
        "tag_kn": "ಸಂಕೀರ್ಣ NPK ಗೊಬ್ಬರ · ಬೆಳೆ ಬೆಳವಣಿಗೆಗೆ",
        "url": "https://www.bighaat.com/products/multiplex-pramukh-19-19-19-fertilizer",
    },
    "npk_pk": {
        "name": "Multiplex Multi PK 0:52:34",
        "tag_en": "Fertilizer · Flowering & Root Strength",
        "tag_kn": "ರಸಗೊಬ್ಬರ · ಹೂಬಿಡುವಿಕೆ ಮತ್ತು ಬೇರು ಬಲಕ್ಕೆ",
        "url": "https://www.bighaat.com/products/multiplex-multi-pk-0-52-34-fertilizer?pf=pushRedChilliCropKarnataka",
    },
    "zinc_talwar": {
        "name": "Crystal Talwar Zinc EDTA 12%",
        "tag_en": "Micronutrient · Chelated Zinc",
        "tag_kn": "ಸೂಕ್ಷ್ಮ ಪೋಷಕಾಂಶ · ಜಿಂಕ್ EDTA 12%",
        "url": "https://www.bighaat.com/collections/agricultural-products-ab/products/talwar-zinc-super-14",
    },
    "rhizobium": {
        "name": "Vijaya N Freelancer Rhizobium",
        "tag_en": "Bio-Fertilizer · Nitrogen Fixation",
        "tag_kn": "ಜೈವಿಕ ಗೊಬ್ಬರ · ಸಾರಜನಕ ಸ್ಥಿರೀಕರಣ",
        "url": "https://www.bighaat.com/products/vijaya-n-freelancer-rhizobium-bio-fertilizers?pf=vijayaAgroCropNutritionProducts",
    },
    "humic": {
        "name": "Katyayani Humic & Fulvic Acid 98%",
        "tag_en": "Soil Conditioner · Root & Soil Health",
        "tag_kn": "ಮಣ್ಣು ಸುಧಾರಕ · ಬೇರು ಮತ್ತು ಮಣ್ಣಿನ ಆರೋಗ್ಯ",
        "url": "https://www.bighaat.com/products/katyayani-activated-humic-fulvic-acid-fertilizer",
    },
    "vermicompost_amruth": {
        "name": "Amruth Vermicompost",
        "tag_en": "Organic Manure · Soil Fertility",
        "tag_kn": "ಸಾವಯವ ಗೊಬ್ಬರ · ಮಣ್ಣಿನ ಫಲವತ್ತತೆ",
        "url": "https://www.bighaat.com/products/amruth-vermicompost",
    },
    "vermicompost_samarth": {
        "name": "Samarth Soil2Plant Vermicompost",
        "tag_en": "Organic Manure · Soil Aeration",
        "tag_kn": "ಎರೆಹುಳು ಗೊಬ್ಬರ · ಮಣ್ಣು ಸಡಿಲಗೊಳಿಸಲು",
        "url": "https://www.bighaat.com/products/samarth-soil2plant-vermi-compost-compost",
    },
    "vermicompost_katyayani": {
        "name": "Katyayani Enriched Vermicompost",
        "tag_en": "Organic Manure · Nutrient Boost",
        "tag_kn": "ಸಾವಯವ ಗೊಬ್ಬರ · ಪೋಷಕಾಂಶ ವೃದ್ಧಿ",
        "url": "https://www.bighaat.com/products/katyayani-enriched-vermicompost-fertilizer",
    },
    "cocopeat": {
        "name": "Coir Seedling Cocopeat Disc",
        "tag_en": "Soil Care · Moisture Retention",
        "tag_kn": "ಮಣ್ಣಿನ ಆರೈಕೆ · ತೇವಾಂಶ ಹಿಡಿದಿಡಲು",
        "url": "https://www.bighaat.com/products/coir-seedling-coins-cocopeat-disc-50mm-jiffy-plugs",
    },
}

PESTICIDE_PRODUCTS = {
    "saaf": {
        "name": "UPL Saaf Fungicide",
        "tag_en": "Fungicide · Leaf Spot, Blast & Blight",
        "tag_kn": "ಶಿಲೀಂಧ್ರನಾಶಕ · ಎಲೆ ಚುಕ್ಕೆ ಮತ್ತು ಬ್ಲೈಟ್ ನಿಯಂತ್ರಣ",
        "url": "https://www.bighaat.com/products/upl-saaf-fungicide",
    },
    "bavistin": {
        "name": "Crystal Bavistin Fungicide",
        "tag_en": "Systemic Fungicide · Broad Disease Control",
        "tag_kn": "ಶಿಲೀಂಧ್ರನಾಶಕ · ಶಿಲೀಂಧ್ರ ರೋಗ ನಿಯಂತ್ರಣ",
        "url": "https://www.bighaat.com/products/biostadt-bavistin-fungicide",
    },
    "amistar_top": {
        "name": "Syngenta Amistar Top Fungicide",
        "tag_en": "Fungicide · Powdery Mildew & Blight",
        "tag_kn": "ಶಿಲೀಂಧ್ರನಾಶಕ · ಬೂದು ರೋಗ ಮತ್ತು ಬ್ಲೈಟ್",
        "url": "https://www.bighaat.com/products/amistar-top-fungicide",
    },
    "trichoderma": {
        "name": "Multiplex Nisarga (Trichoderma)",
        "tag_en": "Bio-Fungicide · Soil-Borne Root Rot",
        "tag_kn": "ಜೈವಿಕ ಶಿಲೀಂಧ್ರನಾಶಕ · ಬೇರು ಕೊಳೆ ರೋಗ ನಿಯಂತ್ರಣ",
        "url": "https://www.bighaat.com/products/multiplex-nisarga",
    },
    "neem_oil": {
        "name": "Katyayani Activated Neem Oil",
        "tag_en": "Bio-Pesticide · Sucking Pests & Larvae",
        "tag_kn": "ಜೈವಿಕ ಕೀಟನಾಶಕ · ರಸ ಹೀರುವ ಕೀಟಗಳ ನಿಯಂತ್ರಣ",
        "url": "https://www.bighaat.com/products/katyayani-activated-neem-oil-bio-pesticide",
    },
    "coragen": {
        "name": "FMC Coragen Insecticide",
        "tag_en": "Insecticide · Stem Borer & Caterpillars",
        "tag_kn": "ಕೀಟನಾಶಕ · ಕಾಂಡ ಕೊರಕ ಮತ್ತು ಹುಳು ನಿಯಂತ್ರಣ",
        "url": "https://www.bighaat.com/products/coragen-dupont",
    },
    "confidor": {
        "name": "Bayer Confidor Insecticide",
        "tag_en": "Systemic Insecticide · Aphids, Jassids & Thrips",
        "tag_kn": "ಕೀಟನಾಶಕ · ಹೇನು, ಜಿಗಿಹುಳು ಮತ್ತು ಥ್ರಿಪ್ಸ್ ನಿಯಂತ್ರಣ",
        "url": "https://www.bighaat.com/products/confidor",
    },
}

SOIL_FERTILIZERS = {
    "Alluvial": ["npk_bhumi", "npk_pramukh", "zinc_talwar"],
    "Black": ["humic", "rhizobium", "npk_pk"],
    "Red": ["vermicompost_amruth", "rhizobium", "npk_pramukh"],
    "Laterite": ["vermicompost_katyayani", "humic", "cocopeat"],
    "Clay": ["vermicompost_samarth", "humic", "zinc_talwar"],
    "Sandy": ["cocopeat", "vermicompost_amruth", "npk_bhumi"],
}

SOIL_PESTICIDES = {
    "Alluvial": ["saaf", "coragen", "neem_oil"],
    "Black": ["confidor", "coragen", "bavistin"],
    "Red": ["neem_oil", "saaf", "amistar_top"],
    "Laterite": ["trichoderma", "bavistin", "neem_oil"],
    "Clay": ["trichoderma", "saaf", "coragen"],
    "Sandy": ["neem_oil", "amistar_top", "confidor"],
}

RESPONSE_SCHEMA = {
    "type": "OBJECT",
    "properties": {
        "is_soil": {"type": "STRING"},
        "visible_features": {"type": "STRING"},
        "soil_type": {"type": "STRING"},
        "confidence": {"type": "STRING"},
        "confidence_percent": {"type": "INTEGER"},
    },
    "required": ["is_soil", "visible_features", "soil_type", "confidence", "confidence_percent"],
}


def shrink_image_for_api(image_bytes):
    img = Image.open(io.BytesIO(image_bytes))
    img = ImageOps.exif_transpose(img).convert("RGB")
    img.thumbnail((768, 768))
    buffer = io.BytesIO()
    img.save(buffer, format="JPEG", quality=85)
    return buffer.getvalue()


def fetch_bighaat_image_raw(product_url):
    base_url = product_url.split("?")[0].rstrip("/")
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0.0.0 Safari/537.36"
    }
    try:
        resp = requests.get(f"{base_url}.json", headers=headers, timeout=3)
        if resp.status_code == 200:
            product = resp.json().get("product", {})
            image = product.get("image") or {}
            src = image.get("src")
            if not src and product.get("images"):
                src = product["images"][0].get("src")
            if src:
                src = html.unescape(src)
                return f"https:{src}" if src.startswith("//") else src
    except Exception:
        pass
    try:
        resp = requests.get(product_url, headers=headers, timeout=3)
        if resp.status_code == 200:
            match = re.search(
                r'property=["\']og:image(?::secure_url)?["\']\s+content=["\']([^"\']+)["\']',
                resp.text
            )
            if not match:
                match = re.search(
                    r'content=["\']([^"\']+)["\']\s+property=["\']og:image(?::secure_url)?["\']',
                    resp.text
                )
            if match:
                src = html.unescape(match.group(1))
                return f"https:{src}" if src.startswith("//") else src
    except Exception:
        pass
    return None


@st.cache_data(ttl=3600, show_spinner=False)
def get_bighaat_images(urls):
    with ThreadPoolExecutor(max_workers=6) as executor:
        results = list(executor.map(fetch_bighaat_image_raw, urls))
    return dict(zip(urls, results))


def analyze_soil_image(image_bytes):
    compact_bytes = shrink_image_for_api(image_bytes)
    prompt = (
        "Classify this Indian soil photo. "
        "is_soil: 'yes' only if it shows soil, dirt, sand, or farm ground; else 'no'. "
        "visible_features: one short sentence on color, wetness, texture, gravel, or cracks (do not call wet brown soil Black). "
        "soil_type: pick one strictly from Alluvial, Black, Red, Laterite, Clay, Sandy, or 'Not sure'. "
        "Cues: Alluvial=light grey/pale brown fine smooth silt; "
        "Black=dark charcoal, dense or deeply cracked; "
        "Red=brick-red/terracotta crumbly porous soil; "
        "Laterite=rusty orange-red coarse with gravel/iron nodules; "
        "Clay=smooth dense sticky mud-like clods, no visible grains; "
        "Sandy=loose gritty pale tan/beige visible coarse grains. "
        "confidence: Low, Medium, or High. "
        "confidence_percent: integer between 0 and 100 reflecting visual certainty."
    )
    image_part = types.Part.from_bytes(data=compact_bytes, mime_type="image/jpeg")
    start_time = time.perf_counter()
    for model_name, thinking_level in MODEL_PLAN:
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=[prompt, image_part],
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=RESPONSE_SCHEMA,
                    thinking_config=types.ThinkingConfig(thinking_level=thinking_level)
                )
            )
            if response.text:
                data = json.loads(response.text)
                raw_type = str(data.get("soil_type", "")).strip()
                matched = "Not sure"
                for valid_type in SOIL_TYPES:
                    if raw_type.lower() == valid_type.lower() or valid_type.lower() in raw_type.lower():
                        matched = valid_type
                        break
                data["soil_type"] = matched
                raw_conf = str(data.get("confidence", "Low")).strip().title()
                data["confidence"] = raw_conf if raw_conf in ("Low", "Medium", "High") else "Low"
                try:
                    pct = int(data.get("confidence_percent", 0))
                    data["confidence_percent"] = max(0, min(100, pct))
                except Exception:
                    data["confidence_percent"] = 0
                data["model_used"] = model_name
                data["elapsed_s"] = round(time.perf_counter() - start_time, 1)
                return data
        except errors.APIError as e:
            if e.code in (404, 408, 429, 500, 502, 503, 504):
                continue
            raise
        except Exception:
            continue
    return None


def render_crop_recommendations(soil_type):
    crops = SOIL_CROPS.get(soil_type, [])
    st.caption(t(
        "Click any crop name tab below to open matching seeds and crop products directly on BigHaat.",
        "BigHaat ನಲ್ಲಿ ಸಂಬಂಧಿತ ಬೀಜಗಳು ಮತ್ತು ಉತ್ಪನ್ನಗಳನ್ನು ತೆರೆಯಲು ಕೆಳಗಿನ ಯಾವುದೇ ಬೆಳೆ ಹೆಸರಿನ ಮೇಲೆ ಕ್ಲಿಕ್ ಮಾಡಿ."
    ))
    cols = st.columns(2)
    for idx, crop in enumerate(crops):
        crop_name = t(crop["name_en"], crop["name_kn"])
        crop_note = t(crop["note_en"], crop["note_kn"])
        score = crop["confidence"]
        safe_url = html.escape(crop["url"], quote=True)
        safe_name = html.escape(crop_name)
        badge_label = t(f"{score}% Match", f"{score}% ಹೊಂದಾಣಿಕೆ")
        with cols[idx % 2]:
            with st.container(border=True):
                st.markdown(
                    f'<div class="crop-header">'
                    f'<a class="crop-name-link" href="{safe_url}" target="_blank" rel="noopener noreferrer">{safe_name} ↗</a>'
                    f'<span class="crop-score-badge">{badge_label}</span>'
                    f'</div>',
                    unsafe_allow_html=True
                )
                st.progress(score / 100)
                st.caption(crop_note)

    st.link_button(
        t("Browse All Crop Seeds on BigHaat ↗", "BigHaat ನಲ್ಲಿ ಎಲ್ಲಾ ಬೀಜಗಳನ್ನು ನೋಡಿ ↗"),
        BIGHAAT_SEEDS_URL
    )


def render_product_cards(product_keys, catalog, button_label):
    placeholder_text = t("🌱 View on BigHaat", "🌱 BigHaat ನಲ್ಲಿ ನೋಡಿ")
    urls = tuple(catalog[key]["url"] for key in product_keys)
    image_map = get_bighaat_images(urls)
    cols = st.columns(3)
    for idx, key in enumerate(product_keys):
        item = catalog[key]
        img_url = image_map.get(item["url"])
        safe_url = html.escape(item["url"], quote=True)
        safe_name = html.escape(item["name"], quote=True)
        with cols[idx % 3]:
            with st.container(border=True):
                if img_url:
                    safe_img = html.escape(img_url, quote=True)
                    st.markdown(
                        f'<a href="{safe_url}" target="_blank" rel="noopener noreferrer">'
                        f'<div class="bh-img-wrap"><img src="{safe_img}" alt="{safe_name}"></div>'
                        f'</a>',
                        unsafe_allow_html=True
                    )
                else:
                    st.markdown(
                        f'<a href="{safe_url}" target="_blank" rel="noopener noreferrer" style="text-decoration:none;">'
                        f'<div class="bh-img-wrap"><span class="bh-placeholder">{placeholder_text}</span></div>'
                        f'</a>',
                        unsafe_allow_html=True
                    )
                st.markdown(f"**{item['name']}**")
                st.caption(t(item["tag_en"], item["tag_kn"]))
                st.link_button(button_label, item["url"], width="stretch")


def render_recommendations_section(soil_type):
    soil_display = tr_soil(soil_type)
    st.subheader(t(
        f"Recommendations for {soil_display} Soil",
        f"{soil_display} ಮಣ್ಣಿಗೆ ಶಿಫಾರಸುಗಳು"
    ))

    crop_tab, fert_tab, pest_tab = st.tabs([
        t("🌾 Recommended Crops (BigHaat Links)", "🌾 ಶಿಫಾರಸು ಮಾಡಿದ ಬೆಳೆಗಳು (BigHaat ಲಿಂಕ್)"),
        t("🧪 Fertilizers & Soil Care", "🧪 ರಸಗೊಬ್ಬರಗಳು ಮತ್ತು ಮಣ್ಣಿನ ಆರೈಕೆ"),
        t("🛡️ Pesticides & Crop Protection", "🛡️ ಕೀಟನಾಶಕಗಳು ಮತ್ತು ಬೆಳೆ ರಕ್ಷಣೆ"),
    ])

    with crop_tab:
        render_crop_recommendations(soil_type)

    with fert_tab:
        st.caption(t(
            "Recommended fertilizers and soil conditioners suited for this soil type.",
            "ಈ ಮಣ್ಣಿನ ಪ್ರಕಾರಕ್ಕೆ ಸೂಕ್ತವಾದ ರಸಗೊಬ್ಬರಗಳು ಮತ್ತು ಮಣ್ಣು ಸುಧಾರಕಗಳು."
        ))
        render_product_cards(
            SOIL_FERTILIZERS.get(soil_type, []),
            FERTILIZER_PRODUCTS,
            t("Buy Fertilizer on BigHaat ↗", "BigHaat ನಲ್ಲಿ ಗೊಬ್ಬರ ಖರೀದಿಸಿ ↗")
        )
        st.link_button(
            t("Browse All Fertilizers on BigHaat ↗", "BigHaat ನಲ್ಲಿ ಎಲ್ಲಾ ರಸಗೊಬ್ಬರಗಳನ್ನು ನೋಡಿ ↗"),
            BIGHAAT_FERTILIZERS_URL
        )

    with pest_tab:
        st.caption(t(
            "Recommended pesticides, bio-insecticides, and fungicides for crops commonly grown in this soil.",
            "ಈ ಮಣ್ಣಿನಲ್ಲಿ ಬೆಳೆಯುವ ಬೆಳೆಗಳಿಗೆ ಶಿಫಾರಸು ಮಾಡಿದ ಕೀಟನಾಶಕಗಳು ಮತ್ತು ಶಿಲೀಂಧ್ರನಾಶಕಗಳು."
        ))
        render_product_cards(
            SOIL_PESTICIDES.get(soil_type, []),
            PESTICIDE_PRODUCTS,
            t("Buy Pesticide on BigHaat ↗", "BigHaat ನಲ್ಲಿ ಕೀಟನಾಶಕ ಖರೀದಿಸಿ ↗")
        )
        link_col1, link_col2 = st.columns(2)
        with link_col1:
            st.link_button(
                t("Browse Fungicides on BigHaat ↗", "BigHaat ನಲ್ಲಿ ಶಿಲೀಂಧ್ರನಾಶಕಗಳನ್ನು ನೋಡಿ ↗"),
                BIGHAAT_FUNGICIDES_URL,
                width="stretch"
            )
        with link_col2:
            st.link_button(
                t("Browse Bio-Pesticides on BigHaat ↗", "BigHaat ನಲ್ಲಿ ಜೈವಿಕ ಕೀಟನಾಶಕಗಳನ್ನು ನೋಡಿ ↗"),
                BIGHAAT_BIOPESTICIDES_URL,
                width="stretch"
            )


if "soil_result" not in st.session_state:
    st.session_state.soil_result = None

if "soil_image_hash" not in st.session_state:
    st.session_state.soil_image_hash = None

st.title(t("🌱 Soil Analysis", "🌱 ಮಣ್ಣಿನ ವಿಶ್ಲೇಷಣೆ"))
st.info(t(
    "Note: A photograph alone cannot reliably identify soil composition, pH or nutrient levels. For accurate measurements, a soil laboratory test is required.",
    "ಗಮನಿಸಿ: ಕೇವಲ ಫೋಟೋದಿಂದ ಮಣ್ಣಿನ ರಚನೆ, pH ಅಥವಾ ಪೋಷಕಾಂಶಗಳ ಮಟ್ಟವನ್ನು ನಿಖರವಾಗಿ ತಿಳಿಯಲು ಸಾಧ್ಯವಿಲ್ಲ. ನಿಖರವಾದ ಮಾಹಿತಿಗೆ ಮಣ್ಣಿನ ಪ್ರಯೋಗಾಲಯ ಪರೀಕ್ಷೆ ಅಗತ್ಯ."
))

input_mode = st.radio(
    t("Choose how to add your soil photo", "ಮಣ್ಣಿನ ಫೋಟೋ ನೀಡುವ ವಿಧಾನವನ್ನು ಆಯ್ಕೆಮಾಡಿ"),
    ["upload", "camera"],
    horizontal=True,
    key="soil_input_mode",
    format_func=lambda mode: t("Upload photo", "ಫೋಟೋ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ") if mode == "upload" else t("Take photo with camera", "ಕ್ಯಾಮೆರಾದಿಂದ ಫೋಟೋ ತೆಗೆಯಿರಿ")
)

if input_mode == "upload":
    uploaded_file = st.file_uploader(
        t("Upload your soil photograph", "ನಿಮ್ಮ ಮಣ್ಣಿನ ಫೋಟೋ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ"),
        type=["jpg", "jpeg", "png"],
        key="soil_file_uploader"
    )
else:
    uploaded_file = st.camera_input(
        t("Take a photo of your soil", "ನಿಮ್ಮ ಮಣ್ಣಿನ ಫೋಟೋ ತೆಗೆಯಿರಿ"),
        key="soil_camera_input"
    )

active_soil = None

if uploaded_file is None:
    st.session_state.soil_image_hash = None
    st.session_state.soil_result = None
    manual_soil = st.selectbox(
        t("Or choose your soil type", "ಅಥವಾ ನಿಮ್ಮ ಮಣ್ಣಿನ ಪ್ರಕಾರವನ್ನು ಆಯ್ಕೆಮಾಡಿ"),
        MANUAL_OPTIONS,
        format_func=tr_soil
    )
    if manual_soil in SOIL_TYPES:
        active_soil = manual_soil
else:
    image_bytes = uploaded_file.getvalue()
    image_hash = hashlib.md5(image_bytes).hexdigest()

    if image_hash != st.session_state.soil_image_hash:
        st.session_state.soil_image_hash = image_hash
        st.session_state.soil_result = None

    img_col, action_col = st.columns([1.2, 2])
    with img_col:
        st.image(image_bytes, caption=uploaded_file.name, width=320)
    with action_col:
        if st.button(t("Analyze Soil Photo", "ಮಣ್ಣಿನ ಫೋಟೋ ವಿಶ್ಲೇಷಿಸಿ"), type="primary"):
            with st.spinner(t("Detecting soil type...", "ಮಣ್ಣಿನ ಪ್ರಕಾರವನ್ನು ಪತ್ತೆಮಾಡಲಾಗುತ್ತಿದೆ...")):
                result = analyze_soil_image(image_bytes)
            if result is None:
                st.warning(t(
                    "AI models are busy right now. Please try again.",
                    "AI ಮಾದರಿಗಳು ಈಗ ಕಾರ್ಯನಿರತವಾಗಿವೆ. ದಯವಿಟ್ಟು ಸ್ವಲ್ಪ ಸಮಯದ ನಂತರ ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ."
                ))
            else:
                st.session_state.soil_result = result
                st.rerun()

        result = st.session_state.soil_result
        if result:
            is_soil = str(result.get("is_soil", "")).strip().lower() == "yes"
            if not is_soil or result.get("soil_type") not in SOIL_TYPES:
                st.warning(t(
                    "Could not detect soil clearly. Please upload a closer, well-lit photo.",
                    "ಮಣ್ಣನ್ನು ಸ್ಪಷ್ಟವಾಗಿ ಗುರುತಿಸಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ. ದಯವಿಟ್ಟು ಹತ್ತಿರದ, ಬೆಳಕಿರುವ ಫೋಟೋವನ್ನು ಅಪ್‌ಲೋಡ್ ಮಾಡಿ."
                ))
                if result.get("visible_features"):
                    st.caption(result["visible_features"])
            else:
                active_soil = result["soil_type"]
                m1, m2 = st.columns(2)
                m1.metric(
                    t("Detected Soil Type", "ಪತ್ತೆಯಾದ ಮಣ್ಣಿನ ಪ್ರಕಾರ"),
                    tr_soil(active_soil)
                )
                conf_label = tr_confidence(result.get("confidence", "Low"))
                conf_pct = result.get("confidence_percent", 0)
                conf_display = f"{conf_label} ({conf_pct}%)" if conf_pct else conf_label
                m2.metric(
                    t("Visual Confidence", "ದೃಶ್ಯ ವಿಶ್ವಾಸಾರ್ಹತೆ"),
                    conf_display
                )
                if result.get("visible_features"):
                    st.caption(result["visible_features"])
            if result.get("model_used"):
                st.caption(f"{result['model_used']} · {result.get('elapsed_s', 0)}s")

if active_soil:
    st.session_state["soil_type"] = active_soil
    st.divider()
    render_recommendations_section(active_soil)