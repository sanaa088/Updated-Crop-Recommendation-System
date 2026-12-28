from concurrent.futures import ThreadPoolExecutor
import html
import re
import requests
import streamlit as st
from language import t, tr_soil

st.set_page_config(
    page_title=t("Krishi Market | Krishi Mitra", "ಕೃಷಿ ಮಾರುಕಟ್ಟೆ | ಕೃಷಿ ಮಿತ್ರ"),
    page_icon="🛒",
    layout="wide"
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
</style>
""", unsafe_allow_html=True)

SOIL_TYPES = ["Alluvial", "Black", "Red", "Laterite", "Clay", "Sandy"]
FILTER_OPTIONS = ["All"] + SOIL_TYPES

BIGHAAT_SEEDS_URL = "https://www.bighaat.com/collections/seeds-online"
BIGHAAT_FERTILIZERS_URL = "https://www.bighaat.com/collections/fertilizers"
BIGHAAT_FUNGICIDES_URL = "https://www.bighaat.com/collections/fungicides"
BIGHAAT_BIOPESTICIDES_URL = "https://www.bighaat.com/collections/orgnaic-or-bio-crop-protection"

SEED_PRODUCTS = {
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

SOIL_SEEDS = {
    "Alluvial": ["paddy", "wheat", "maize", "mustard"],
    "Black": ["cotton", "jowar", "wheat", "maize"],
    "Red": ["redgram", "maize", "tomato", "mustard"],
    "Laterite": ["redgram", "tomato", "maize"],
    "Clay": ["paddy", "wheat", "cucumber", "cotton"],
    "Sandy": ["watermelon", "bajra", "cucumber", "mustard"],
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


st.title(t("🛒 Krishi Market", "🛒 ಕೃಷಿ ಮಾರುಕಟ್ಟೆ"))
st.caption(t(
    "Explore crop seeds, fertilizers, and pesticides separately on BigHaat based on your soil type.",
    "ನಿಮ್ಮ ಮಣ್ಣಿನ ಪ್ರಕಾರದ ಆಧಾರದ ಮೇಲೆ BigHaat ನಲ್ಲಿ ಬೀಜಗಳು, ರಸಗೊಬ್ಬರಗಳು ಮತ್ತು ಕೀಟನಾಶಕಗಳನ್ನು ಪ್ರತ್ಯೇಕವಾಗಿ ನೋಡಿ."
))

detected_soil = st.session_state.get("soil_type")
default_index = FILTER_OPTIONS.index(detected_soil) if detected_soil in SOIL_TYPES else 0

selected_soil = st.selectbox(
    t("Filter by Soil Type", "ಮಣ್ಣಿನ ಪ್ರಕಾರದ ಮೂಲಕ ಫಿಲ್ಟರ್ ಮಾಡಿ"),
    FILTER_OPTIONS,
    index=default_index,
    format_func=lambda s: t("All Soil Types", "ಎಲ್ಲಾ ಮಣ್ಣಿನ ಪ್ರಕಾರಗಳು") if s == "All" else tr_soil(s)
)

if detected_soil in SOIL_TYPES and selected_soil == detected_soil:
    st.success(t(
        f"Showing products matched to your detected soil: {tr_soil(detected_soil)}",
        f"ಪತ್ತೆಯಾದ ಮಣ್ಣಿಗೆ ಹೊಂದಿಕೆಯಾಗುವ ಉತ್ಪನ್ನಗಳನ್ನು ತೋರಿಸಲಾಗುತ್ತಿದೆ: {tr_soil(detected_soil)}"
    ))

seed_keys = list(SEED_PRODUCTS.keys()) if selected_soil == "All" else SOIL_SEEDS[selected_soil]
fert_keys = list(FERTILIZER_PRODUCTS.keys()) if selected_soil == "All" else SOIL_FERTILIZERS[selected_soil]
pest_keys = list(PESTICIDE_PRODUCTS.keys()) if selected_soil == "All" else SOIL_PESTICIDES[selected_soil]

seed_tab, fert_tab, pest_tab = st.tabs([
    t("🌾 Crop Seeds", "🌾 ಬೆಳೆ ಬೀಜಗಳು"),
    t("🧪 Fertilizers & Soil Care", "🧪 ರಸಗೊಬ್ಬರಗಳು ಮತ್ತು ಮಣ್ಣಿನ ಆರೈಕೆ"),
    t("🛡️ Pesticides & Crop Protection", "🛡️ ಕೀಟನಾಶಕಗಳು ಮತ್ತು ಬೆಳೆ ರಕ್ಷಣೆ"),
])

with seed_tab:
    render_product_cards(
        seed_keys,
        SEED_PRODUCTS,
        t("Buy Seeds on BigHaat ↗", "BigHaat ನಲ್ಲಿ ಬೀಜ ಖರೀದಿಸಿ ↗")
    )
    st.link_button(
        t("Browse All Seeds on BigHaat ↗", "BigHaat ನಲ್ಲಿ ಎಲ್ಲಾ ಬೀಜಗಳನ್ನು ನೋಡಿ ↗"),
        BIGHAAT_SEEDS_URL
    )

with fert_tab:
    render_product_cards(
        fert_keys,
        FERTILIZER_PRODUCTS,
        t("Buy Fertilizer on BigHaat ↗", "BigHaat ನಲ್ಲಿ ಗೊಬ್ಬರ ಖರೀದಿಸಿ ↗")
    )
    st.link_button(
        t("Browse All Fertilizers on BigHaat ↗", "BigHaat ನಲ್ಲಿ ಎಲ್ಲಾ ರಸಗೊಬ್ಬರಗಳನ್ನು ನೋಡಿ ↗"),
        BIGHAAT_FERTILIZERS_URL
    )

with pest_tab:
    render_product_cards(
        pest_keys,
        PESTICIDE_PRODUCTS,
        t("Buy Pesticide on BigHaat ↗", "BigHaat ನಲ್ಲಿ ಕೀಟನಾಶಕ ಖರೀದಿಸಿ ↗")
    )
    c1, c2 = st.columns(2)
    with c1:
        st.link_button(
            t("Browse Fungicides on BigHaat ↗", "BigHaat ನಲ್ಲಿ ಶಿಲೀಂಧ್ರನಾಶಕಗಳನ್ನು ನೋಡಿ ↗"),
            BIGHAAT_FUNGICIDES_URL,
            width="stretch"
        )
    with c2:
        st.link_button(
            t("Browse Bio-Pesticides on BigHaat ↗", "BigHaat ನಲ್ಲಿ ಜೈವಿಕ ಕೀಟನಾಶಕಗಳನ್ನು ನೋಡಿ ↗"),
            BIGHAAT_BIOPESTICIDES_URL,
            width="stretch"
        )