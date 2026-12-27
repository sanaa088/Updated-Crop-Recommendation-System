from datetime import datetime
import html
import re
import requests
import streamlit as st
from language import t, tr_category, tr_month, tr_season, tr_soil

st.set_page_config(
    page_title=t("Krishi Market", "ಕೃಷಿ ಮಾರುಕಟ್ಟೆ"),
    page_icon="🛒",
    layout="wide"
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

ALL_SOILS = ["Alluvial", "Black", "Red", "Laterite", "Clay", "Sandy"]
SOIL_FILTER_OPTIONS = ["All"] + ALL_SOILS
SEASON_FILTER_OPTIONS = ["All", "Kharif", "Rabi", "Zaid"]
CATEGORY_OPTIONS = ["All", "Seeds & Crops", "Soil & Compost", "Fertilizers & Care"]

COLLECTION_LINKS = {
    "seeds": "https://www.bighaat.com/collections/seeds-online",
    "soil": "https://www.bighaat.com/collections/soil-and-manure-urban-gardening",
    "fertilizers": "https://www.bighaat.com/collections/fertilizers",
}

PRODUCTS = [
    {
        "name": "Bioseed Hybrid Paddy 799",
        "category": "Seeds & Crops",
        "soils": ["Alluvial", "Clay"],
        "seasons": ["Rabi", "Kharif"],
        "keywords": "rice paddy grain",
        "url": "https://www.bighaat.com/products/bioseed-hybrid-paddy-799",
    },
    {
        "name": "Shriram Super 111 Wheat",
        "category": "Seeds & Crops",
        "soils": ["Alluvial", "Black", "Clay"],
        "seasons": ["Rabi"],
        "keywords": "wheat grain winter",
        "url": "https://www.bighaat.com/products/shriram-super-111-40-kg-wheat-seeds",
    },
    {
        "name": "Pioneer Agro Corn (Maize)",
        "category": "Seeds & Crops",
        "soils": ["Alluvial", "Red", "Black"],
        "seasons": ["Kharif", "Rabi"],
        "keywords": "maize corn grain",
        "url": "https://www.bighaat.com/products/corn-seed-maize-seed-zea-mays",
    },
    {
        "name": "Pioneer Mustard Seed 45S42",
        "category": "Seeds & Crops",
        "soils": ["Alluvial", "Sandy", "Red"],
        "seasons": ["Rabi"],
        "keywords": "mustard sarson oilseed",
        "url": "https://www.bighaat.com/products/mustard-pioneer",
    },
    {
        "name": "Minhaaz 327 F1 Cucumber",
        "category": "Seeds & Crops",
        "soils": ["Alluvial", "Clay", "Sandy"],
        "seasons": ["Kharif", "Rabi", "Zaid"],
        "keywords": "cucumber vegetable",
        "url": "https://www.bighaat.com/products/minhaaz-f1-cucumber",
    },
    {
        "name": "Zeba Cucumber Seeds",
        "category": "Seeds & Crops",
        "soils": ["Alluvial", "Sandy", "Clay"],
        "seasons": ["Zaid"],
        "keywords": "cucumber summer vegetable",
        "url": "https://www.bighaat.com/products/zeba-cucumber",
    },
    {
        "name": "Yuva BG-II Cotton Seeds",
        "category": "Seeds & Crops",
        "soils": ["Black", "Alluvial"],
        "seasons": ["Kharif"],
        "keywords": "cotton fiber",
        "url": "https://www.bighaat.com/products/yuva-bg-ii-cotton-bioseed",
    },
    {
        "name": "Mahyco Softee Jowar (Sorghum)",
        "category": "Seeds & Crops",
        "soils": ["Black", "Clay", "Red"],
        "seasons": ["Kharif", "Rabi", "Zaid"],
        "keywords": "jowar sorghum fodder",
        "url": "https://www.bighaat.com/products/mahyco-softee-jowarsorghum-forage-seeds",
    },
    {
        "name": "Namdhari NS 295 Watermelon",
        "category": "Seeds & Crops",
        "soils": ["Sandy", "Alluvial", "Red"],
        "seasons": ["Zaid", "Kharif", "Rabi"],
        "keywords": "watermelon fruit",
        "url": "https://www.bighaat.com/products/ns-295-watermelon-seeds",
    },
    {
        "name": "Jakson 7339 Hybrid Bajra",
        "category": "Seeds & Crops",
        "soils": ["Sandy", "Red"],
        "seasons": ["Kharif", "Zaid"],
        "keywords": "bajra pearl millet",
        "url": "https://www.bighaat.com/products/jakson-7339-research-hybrid-bajra-seeds",
    },
    {
        "name": "Indo US 99 M 99 Bajra Seed",
        "category": "Seeds & Crops",
        "soils": ["Sandy", "Red"],
        "seasons": ["Kharif", "Zaid"],
        "keywords": "bajra pearl millet",
        "url": "https://www.bighaat.com/products/indo-us-99-m-99-bajra-seed",
    },
    {
        "name": "Syngenta Saaho TO-3251 Tomato",
        "category": "Seeds & Crops",
        "soils": ["Alluvial", "Red", "Black"],
        "seasons": ["Kharif", "Rabi", "Zaid"],
        "keywords": "tomato vegetable",
        "url": "https://www.bighaat.com/products/saaho-tomato-to-3251",
    },
    {
        "name": "Jakson 1008 Redgram (Tur)",
        "category": "Seeds & Crops",
        "soils": ["Red", "Black", "Alluvial"],
        "seasons": ["Kharif"],
        "keywords": "redgram tur pigeon pea pulse dal",
        "url": "https://www.bighaat.com/products/jakson-1008-malamal-research-pigeon-pea-tur-redgram-seeds",
    },
    {
        "name": "Amruth Vermicompost",
        "category": "Soil & Compost",
        "soils": ALL_SOILS,
        "seasons": ["Kharif", "Rabi", "Zaid"],
        "keywords": "soil compost manure organic vermicompost",
        "url": "https://www.bighaat.com/products/amruth-vermicompost",
    },
    {
        "name": "Samarth Soil2Plant Vermicompost",
        "category": "Soil & Compost",
        "soils": ALL_SOILS,
        "seasons": ["Kharif", "Rabi", "Zaid"],
        "keywords": "soil compost manure organic vermicompost",
        "url": "https://www.bighaat.com/products/samarth-soil2plant-vermi-compost-compost",
    },
    {
        "name": "Katyayani Enriched Vermicompost",
        "category": "Soil & Compost",
        "soils": ALL_SOILS,
        "seasons": ["Kharif", "Rabi", "Zaid"],
        "keywords": "soil compost manure organic vermicompost",
        "url": "https://www.bighaat.com/products/katyayani-enriched-vermicompost-fertilizer",
    },
    {
        "name": "Coir Seedling Cocopeat Disc",
        "category": "Soil & Compost",
        "soils": ["Sandy", "Red", "Laterite"],
        "seasons": ["Kharif", "Rabi", "Zaid"],
        "keywords": "cocopeat coir seedling moisture soil",
        "url": "https://www.bighaat.com/products/coir-seedling-coins-cocopeat-disc-50mm-jiffy-plugs",
    },
    {
        "name": "Multiplex Nisarga (Trichoderma)",
        "category": "Soil & Compost",
        "soils": ["Alluvial", "Black", "Red", "Laterite", "Clay"],
        "seasons": ["Kharif", "Rabi", "Zaid"],
        "keywords": "trichoderma soil fungus root bio fungicide",
        "url": "https://www.bighaat.com/products/multiplex-nisarga",
    },
    {
        "name": "Amruth Coffee Grow",
        "category": "Fertilizers & Care",
        "soils": ["Laterite", "Red"],
        "seasons": ["Kharif", "Rabi", "Zaid"],
        "keywords": "coffee plantation growth bio fertilizer",
        "url": "https://www.bighaat.com/products/coffee-grow",
    },
    {
        "name": "Multiplex Coconut Special",
        "category": "Fertilizers & Care",
        "soils": ["Laterite", "Sandy", "Red", "Alluvial"],
        "seasons": ["Kharif", "Rabi", "Zaid"],
        "keywords": "coconut palm micronutrient fertilizer",
        "url": "https://www.bighaat.com/products/multiplex-coconut-special-multi-micronutrient-fertilizer",
    },
    {
        "name": "Multiplex Manganese",
        "category": "Fertilizers & Care",
        "soils": ["Laterite", "Alluvial", "Red"],
        "seasons": ["Kharif", "Rabi", "Zaid"],
        "keywords": "tea cereal manganese micronutrient fertilizer",
        "url": "https://www.bighaat.com/products/multiplex-manganese-micronutrient-fertilizer?pf=multiplexBrandRepublicDaySale",
    },
    {
        "name": "Amruth Allied (Rhizobium)",
        "category": "Fertilizers & Care",
        "soils": ["Black", "Red", "Alluvial"],
        "seasons": ["Kharif", "Rabi"],
        "keywords": "rhizobium legume pulse groundnut bio fertilizer",
        "url": "https://www.bighaat.com/products/allied-liquid-nitrogen-fixing-bacteria",
    },
    {
        "name": "Katyayani Humic & Fulvic Acid 98%",
        "category": "Fertilizers & Care",
        "soils": ALL_SOILS,
        "seasons": ["Kharif", "Rabi", "Zaid"],
        "keywords": "humic fulvic soil conditioner fertilizer root",
        "url": "https://www.bighaat.com/products/katyayani-activated-humic-fulvic-acid-fertilizer",
    },
    {
        "name": "Bhumi Fertimix 19:19:19",
        "category": "Fertilizers & Care",
        "soils": ALL_SOILS,
        "seasons": ["Kharif", "Rabi", "Zaid"],
        "keywords": "npk 19:19:19 fertilizer water soluble",
        "url": "https://www.bighaat.com/products/bhumi-fertimix-19-19-19",
    },
]

def get_auto_season():
    month = datetime.now().month
    if month in (6, 7, 8, 9, 10):
        return "Kharif"
    if month in (11, 12, 1, 2):
        return "Rabi"
    return "Zaid"

def format_soil_list(soils):
    if len(soils) == len(ALL_SOILS):
        return tr_soil("All Soils")
    return ", ".join(tr_soil(s) for s in soils)

def format_season_list(seasons):
    if len(seasons) == 3:
        return tr_season("All Seasons")
    return ", ".join(tr_season(s) for s in seasons)

@st.cache_data(ttl=3600, show_spinner=False)
def get_bighaat_image(product_url):
    base_url = product_url.split("?")[0].rstrip("/")
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0.0.0 Safari/537.36"
    }
    try:
        resp = requests.get(f"{base_url}.json", headers=headers, timeout=6)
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
        resp = requests.get(product_url, headers=headers, timeout=6)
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

st.title(t("🛒 Krishi Market", "🛒 ಕೃಷಿ ಮಾರುಕಟ್ಟೆ"))

now = datetime.now()
current_season = get_auto_season()
month_display = tr_month(now.month, now.strftime("%B"))
season_display = tr_season(current_season)

st.caption(t(
    f"Current season ({month_display} {now.year}): {season_display} · Prices, stock, and orders are handled directly on BigHaat.",
    f"ಪ್ರಸ್ತುತ ಋತು ({month_display} {now.year}): {season_display} · ಬೆಲೆ, ಲಭ್ಯತೆ ಮತ್ತು ಆರ್ಡರ್‌ಗಳನ್ನು ನೇರವಾಗಿ BigHaat ನಲ್ಲಿ ನಿರ್ವಹಿಸಲಾಗುತ್ತದೆ."
))

saved_soil = st.session_state.get("soil_type", "All")
soil_index = SOIL_FILTER_OPTIONS.index(saved_soil) if saved_soil in SOIL_FILTER_OPTIONS else 0

f1, f2, f3, f4 = st.columns([1.2, 1.2, 1.3, 1.5])
with f1:
    selected_soil = st.selectbox(
        t("Soil Type", "ಮಣ್ಣಿನ ಪ್ರಕಾರ"),
        SOIL_FILTER_OPTIONS,
        index=soil_index,
        format_func=tr_soil
    )
with f2:
    selected_season = st.selectbox(
        t("Season", "ಋತು"),
        SEASON_FILTER_OPTIONS,
        format_func=tr_season
    )
with f3:
    selected_category = st.selectbox(
        t("Category", "ವರ್ಗ"),
        CATEGORY_OPTIONS,
        format_func=tr_category
    )
with f4:
    search_text = st.text_input(
        t("Search", "ಹುಡುಕಿ"),
        placeholder=t("paddy, cotton, compost...", "ಭತ್ತ, ಹತ್ತಿ, ಗೊಬ್ಬರ...")
    )

filtered = []
query = search_text.strip().lower()
for item in PRODUCTS:
    match_soil = selected_soil == "All" or selected_soil in item["soils"]
    match_season = selected_season == "All" or selected_season in item["seasons"]
    match_cat = selected_category == "All" or item["category"] == selected_category
    soil_text = format_soil_list(item["soils"]).lower()
    match_query = (
        not query
        or query in item["name"].lower()
        or query in item["keywords"]
        or query in soil_text
    )
    if match_soil and match_season and match_cat and match_query:
        filtered.append(item)

st.divider()

if not filtered:
    st.info(t(
        "No matching products for those filters.",
        "ಈ ಫಿಲ್ಟರ್‌ಗಳಿಗೆ ಹೊಂದಿಕೆಯಾಗುವ ಉತ್ಪನ್ನಗಳಿಲ್ಲ."
    ))
else:
    placeholder_text = t("🌱 View on BigHaat", "🌱 BigHaat ನಲ್ಲಿ ನೋಡಿ")
    cols = st.columns(3)
    for idx, item in enumerate(filtered):
        img_url = get_bighaat_image(item["url"])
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
                st.caption(f"{t('Soil', 'ಮಣ್ಣು')}: {format_soil_list(item['soils'])}")
                st.caption(f"{t('Season', 'ಋತು')}: {format_season_list(item['seasons'])}")
                st.link_button(
                    t("Buy on BigHaat ↗", "BigHaat ನಲ್ಲಿ ಖರೀದಿಸಿ ↗"),
                    item["url"],
                    width="stretch"
                )

st.divider()
b1, b2, b3 = st.columns(3)
with b1:
    st.link_button(
        t("All Seeds on BigHaat ↗", "BigHaat ನಲ್ಲಿ ಎಲ್ಲಾ ಬೀಜಗಳು ↗"),
        COLLECTION_LINKS["seeds"],
        width="stretch"
    )
with b2:
    st.link_button(
        t("Soil & Manure on BigHaat ↗", "BigHaat ನಲ್ಲಿ ಮಣ್ಣು ಮತ್ತು ಗೊಬ್ಬರ ↗"),
        COLLECTION_LINKS["soil"],
        width="stretch"
    )
with b3:
    st.link_button(
        t("Fertilizers on BigHaat ↗", "BigHaat ನಲ್ಲಿ ರಸಗೊಬ್ಬರಗಳು ↗"),
        COLLECTION_LINKS["fertilizers"],
        width="stretch"
    )