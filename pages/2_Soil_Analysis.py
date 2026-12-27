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
    height: 185px;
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
</style>
""", unsafe_allow_html=True)

MODEL_PLAN = [
    ("gemini-helium", types.ThinkingLevel.LOW),
    ("gemini-3.8-flash", types.ThinkingLevel.LOW),
    ("gemini-3.5-flash-lite", types.ThinkingLevel.LOW),
]

SOIL_TYPES = ["Alluvial", "Black", "Red", "Laterite", "Clay", "Sandy"]
MANUAL_OPTIONS = ["Select soil type"] + SOIL_TYPES

BIGHAAT_SEEDS_HOME = "https://www.bighaat.com/collections/seeds-online"

PRODUCTS = {
    "paddy": {
        "name": "Bioseed Hybrid Paddy 799",
        "tag_en": "Seeds · Rice",
        "tag_kn": "ಬೀಜಗಳು · ಭತ್ತ",
        "url": "https://www.bighaat.com/products/bioseed-hybrid-paddy-799?pf=paddySeeds",
    },
    "wheat": {
        "name": "Shriram Super 111 Wheat",
        "tag_en": "Seeds · Wheat (Rabi)",
        "tag_kn": "ಬೀಜಗಳು · ಗೋಧಿ (ರಬಿ)",
        "url": "https://www.bighaat.com/products/shriram-super-111-40-kg-wheat-seeds",
    },
    "maize": {
        "name": "Pioneer Agro Maize (Corn)",
        "tag_en": "Seeds · Maize",
        "tag_kn": "ಬೀಜಗಳು · ಮೆಕ್ಕೆಜೋಳ",
        "url": "https://www.bighaat.com/products/corn-seed-maize-seed-zea-mays",
    },
    "mustard": {
        "name": "Pioneer Mustard 45S42",
        "tag_en": "Seeds · Mustard",
        "tag_kn": "ಬೀಜಗಳು · ಸಾಸಿವೆ",
        "url": "https://www.bighaat.com/products/mustard-pioneer",
    },
    "cucumber": {
        "name": "Seminis Padmini Cucumber",
        "tag_en": "Seeds · Cucumber",
        "tag_kn": "ಬೀಜಗಳು · ಸೌತೆಕಾಯಿ",
        "url": "https://www.bighaat.com/products/cucumber",
    },
    "cotton": {
        "name": "Bioseed Pulli Cotton BG II",
        "tag_en": "Seeds · Cotton",
        "tag_kn": "ಬೀಜಗಳು · ಹತ್ತಿ",
        "url": "https://www.bighaat.com/products/pulli-cotton-seeds",
    },
    "jowar": {
        "name": "Mahyco Softee Jowar",
        "tag_en": "Seeds · Sorghum",
        "tag_kn": "ಬೀಜಗಳು · ಜೋಳ",
        "url": "https://www.bighaat.com/products/mahyco-softee-jowarsorghum-forage-seeds",
    },
    "watermelon": {
        "name": "Namdhari NS 295 Watermelon",
        "tag_en": "Seeds · Watermelon",
        "tag_kn": "ಬೀಜಗಳು · ಕಲ್ಲಂಗಡಿ",
        "url": "https://www.bighaat.com/products/ns-295-watermelon-seeds?variant=41660268609559",
    },
    "bajra": {
        "name": "Indo US 99 M 99 Bajra",
        "tag_en": "Seeds · Pearl Millet",
        "tag_kn": "ಬೀಜಗಳು · ಸಜ್ಜೆ",
        "url": "https://www.bighaat.com/products/indo-us-99-m-99-bajra-seed",
    },
    "tomato": {
        "name": "Syngenta Saaho TO-3251",
        "tag_en": "Seeds · Tomato",
        "tag_kn": "ಬೀಜಗಳು · ಟೊಮೆಟೊ",
        "url": "https://www.bighaat.com/products/saaho-tomato-to-3251",
    },
    "redgram": {
        "name": "Jakson 1008 Redgram (Tur)",
        "tag_en": "Seeds · Pigeon Pea",
        "tag_kn": "ಬೀಜಗಳು · ತೊಗರಿ",
        "url": "https://www.bighaat.com/products/jakson-1008-malamal-research-pigeon-pea-tur-redgram-seeds",
    },
    "vermicompost_amruth": {
        "name": "Amruth Vermicompost",
        "tag_en": "Soil Care · Organic Manure",
        "tag_kn": "ಮಣ್ಣಿನ ಆರೈಕೆ · ಸಾವಯವ ಗೊಬ್ಬರ",
        "url": "https://www.bighaat.com/products/amruth-vermicompost",
    },
    "vermicompost_samarth": {
        "name": "Samarth Soil2Plant Compost",
        "tag_en": "Soil Care · Vermicompost",
        "tag_kn": "ಮಣ್ಣಿನ ಆರೈಕೆ · ಎರೆಹುಳು ಗೊಬ್ಬರ",
        "url": "https://www.bighaat.com/products/samarth-soil2plant-vermi-compost-compost",
    },
    "vermicompost_katyayani": {
        "name": "Katyayani Vermicompost",
        "tag_en": "Soil Care · Organic Manure",
        "tag_kn": "ಮಣ್ಣಿನ ಆರೈಕೆ · ಸಾವಯವ ಗೊಬ್ಬರ",
        "url": "https://www.bighaat.com/products/katyayani-enriched-vermicompost-fertilizer",
    },
    "cocopeat": {
        "name": "Coir Seedling Cocopeat Disc",
        "tag_en": "Soil Care · Moisture",
        "tag_kn": "ಮಣ್ಣಿನ ಆರೈಕೆ · ತೇವಾಂಶ",
        "url": "https://www.bighaat.com/products/coir-seedling-coins-cocopeat-disc-50mm-jiffy-plugs",
    },
    "trichoderma": {
        "name": "Multiplex Nisarga (Trichoderma)",
        "tag_en": "Soil Health · Bio Fungicide",
        "tag_kn": "ಮಣ್ಣಿನ ಆರೋಗ್ಯ · ಜೈವಿಕ ಶಿಲೀಂಧ್ರನಾಶಕ",
        "url": "https://www.bighaat.com/products/multiplex-nisarga",
    },
    "coffee_grow": {
        "name": "Amruth Coffee Grow",
        "tag_en": "Nutrition · Coffee",
        "tag_kn": "ಪೋಷಣೆ · ಕಾಫಿ",
        "url": "https://www.bighaat.com/products/coffee-grow",
    },
    "manganese": {
        "name": "Multiplex Manganese",
        "tag_en": "Nutrition · Tea & Cereals",
        "tag_kn": "ಪೋಷಣೆ · ಚಹಾ ಮತ್ತು ಧಾನ್ಯಗಳು",
        "url": "https://www.bighaat.com/products/multiplex-manganese-micronutrient-fertilizer?pf=multiplexBrandRepublicDaySale",
    },
    "rhizobium": {
        "name": "Vijaya N Freelancer Rhizobium",
        "tag_en": "Bio Fertilizer · Groundnut & Pulses",
        "tag_kn": "ಜೈವಿಕ ಗೊಬ್ಬರ · ಶೇಂಗಾ ಮತ್ತು ದ್ವಿದಳ ಧಾನ್ಯ",
        "url": "https://www.bighaat.com/products/vijaya-n-freelancer-rhizobium-bio-fertilizers?pf=vijayaAgroCropNutritionProducts",
    },
    "humic": {
        "name": "Katyayani Humic & Fulvic Acid",
        "tag_en": "Soil Conditioner · 98%",
        "tag_kn": "ಮಣ್ಣು ಸುಧಾರಕ · 98%",
        "url": "https://www.bighaat.com/products/katyayani-activated-humic-fulvic-acid-fertilizer",
    },
    "npk": {
        "name": "Bhumi Fertimix 19:19:19",
        "tag_en": "Fertilizer · Balanced NPK",
        "tag_kn": "ರಸಗೊಬ್ಬರ · ಸಮತೋಲಿತ NPK",
        "url": "https://www.bighaat.com/products/bhumi-fertimix-19-19-19",
    },
}

SOIL_PRODUCTS = {
    "Alluvial": ["paddy", "wheat", "maize", "mustard", "cucumber", "npk"],
    "Black": ["cotton", "jowar", "wheat", "maize", "rhizobium", "humic"],
    "Red": ["maize", "redgram", "tomato", "rhizobium", "vermicompost_amruth", "mustard"],
    "Laterite": ["coffee_grow", "manganese", "trichoderma", "vermicompost_katyayani", "humic", "cocopeat"],
    "Clay": ["paddy", "wheat", "cucumber", "trichoderma", "vermicompost_samarth", "humic"],
    "Sandy": ["watermelon", "bajra", "cucumber", "mustard", "cocopeat", "vermicompost_amruth"],
}

RESPONSE_SCHEMA = {
    "type": "OBJECT",
    "properties": {
        "is_soil": {"type": "STRING"},
        "visible_features": {"type": "STRING"},
        "soil_type": {"type": "STRING"},
        "confidence": {"type": "STRING"},
    },
    "required": ["is_soil", "visible_features", "soil_type", "confidence"],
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
        "confidence: Low, Medium, or High."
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

def render_product_grid(soil_type):
    product_keys = SOIL_PRODUCTS.get(soil_type, [])
    soil_display = tr_soil(soil_type)
    st.subheader(t(
        f"Recommended Products on BigHaat · {soil_display} Soil",
        f"BigHaat ನಲ್ಲಿ ಶಿಫಾರಸು ಮಾಡಿದ ಉತ್ಪನ್ನಗಳು · {soil_display}"
    ))
    placeholder_text = t("🌱 View on BigHaat", "🌱 BigHaat ನಲ್ಲಿ ನೋಡಿ")
    urls = tuple(PRODUCTS[key]["url"] for key in product_keys)
    image_map = get_bighaat_images(urls)
    cols = st.columns(3)
    for idx, key in enumerate(product_keys):
        item = PRODUCTS[key]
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
                st.link_button(
                    t("Buy on BigHaat ↗", "BigHaat ನಲ್ಲಿ ಖರೀದಿಸಿ ↗"),
                    item["url"],
                    width="stretch"
                )

    st.link_button(
        t("Browse All Seeds on BigHaat ↗", "BigHaat ನಲ್ಲಿ ಎಲ್ಲಾ ಬೀಜಗಳನ್ನು ನೋಡಿ ↗"),
        BIGHAAT_SEEDS_HOME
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
                m2.metric(
                    t("Visual Confidence", "ದೃಶ್ಯ ವಿಶ್ವಾಸಾರ್ಹತೆ"),
                    tr_confidence(result.get("confidence", "Low"))
                )
                if result.get("visible_features"):
                    st.caption(result["visible_features"])
            if result.get("model_used"):
                st.caption(f"{result['model_used']} · {result.get('elapsed_s', 0)}s")

if active_soil:
    st.session_state["soil_type"] = active_soil
    st.divider()
    render_product_grid(active_soil)