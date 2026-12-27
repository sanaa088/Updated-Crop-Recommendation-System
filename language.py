import streamlit as st

LANG_OPTIONS = ["English", "ಕನ್ನಡ"]

SOIL_KN = {
    "All": "ಎಲ್ಲಾ",
    "Select soil type": "ಮಣ್ಣಿನ ಪ್ರಕಾರವನ್ನು ಆಯ್ಕೆಮಾಡಿ",
    "Alluvial": "ಮೆಕ್ಕಲು ಮಣ್ಣು",
    "Black": "ಕಪ್ಪು ಮಣ್ಣು",
    "Red": "ಕೆಂಪು ಮಣ್ಣು",
    "Laterite": "ಲ್ಯಾಟರೈಟ್ ಮಣ್ಣು",
    "Clay": "ಜೇಡಿ ಮಣ್ಣು",
    "Sandy": "ಮರಳು ಮಣ್ಣು",
    "All Soils": "ಎಲ್ಲಾ ಮಣ್ಣುಗಳು",
}

SEASON_KN = {
    "All": "ಎಲ್ಲಾ",
    "Kharif": "ಖಾರಿಫ್",
    "Rabi": "ರಬಿ",
    "Zaid": "ಜೈದ್",
    "All Seasons": "ಎಲ್ಲಾ ಋತುಗಳು",
}

CONF_KN = {
    "Low": "ಕಡಿಮೆ",
    "Medium": "ಮಧ್ಯಮ",
    "High": "ಹೆಚ್ಚು",
}

CAT_KN = {
    "All": "ಎಲ್ಲಾ",
    "Seeds & Crops": "ಬೀಜಗಳು ಮತ್ತು ಬೆಳೆಗಳು",
    "Soil & Compost": "ಮಣ್ಣು ಮತ್ತು ಗೊಬ್ಬರ",
    "Fertilizers & Care": "ರಸಗೊಬ್ಬರ ಮತ್ತು ಆರೈಕೆ",
}

MONTH_KN = {
    1: "ಜನವರಿ",
    2: "ಫೆಬ್ರವರಿ",
    3: "ಮಾರ್ಚ್",
    4: "ಏಪ್ರಿಲ್",
    5: "ಮೇ",
    6: "ಜೂನ್",
    7: "ಜುಲೈ",
    8: "ಆಗಸ್ಟ್",
    9: "ಸೆಪ್ಟೆಂಬರ್",
    10: "ಅಕ್ಟೋಬರ್",
    11: "ನವೆಂಬರ್",
    12: "ಡಿಸೆಂಬರ್",
}

def init_language():
    if "app_lang" not in st.session_state:
        st.session_state["app_lang"] = "English"

def is_kannada():
    return st.session_state.get("app_lang", "English") == "ಕನ್ನಡ"

def get_lang():
    return "Kannada" if is_kannada() else "English"

def t(english_text, kannada_text):
    return kannada_text if is_kannada() else english_text

def tr_soil(value):
    return SOIL_KN.get(value, value) if is_kannada() else value

def tr_season(value):
    return SEASON_KN.get(value, value) if is_kannada() else value

def tr_confidence(value):
    return CONF_KN.get(value, value) if is_kannada() else value

def tr_category(value):
    return CAT_KN.get(value, value) if is_kannada() else value

def tr_month(month_number, english_name):
    return MONTH_KN.get(month_number, english_name) if is_kannada() else english_name

def update_language():
    st.session_state["app_lang"] = st.session_state["lang_radio"]

def show_language_switcher():
    init_language()
    current = st.session_state["app_lang"]
    idx = LANG_OPTIONS.index(current) if current in LANG_OPTIONS else 0
    st.sidebar.radio(
        "Language / ಭಾಷೆ",
        LANG_OPTIONS,
        index=idx,
        key="lang_radio",
        on_change=update_language
    )