import streamlit as st
from language import init_language, show_language_switcher, t

init_language()

st.set_page_config(
    page_title=t("Krishi Mitra", "ಕೃಷಿ ಮಿತ್ರ"),
    page_icon="🌱",
    layout="wide"
)

show_language_switcher()

def home_page():
    st.markdown("""
    <style>
    .stApp {
        background-color: #f5f8f2;
    }
    .hero {
        background: linear-gradient(120deg, #214b35, #4c8058);
        padding: 45px;
        border-radius: 18px;
        color: white;
        margin-bottom: 25px;
    }
    .hero h1 {
        color: white;
        font-size: 42px;
    }
    .hero p {
        color: #e7f0e5;
        font-size: 18px;
    }
    </style>
    """, unsafe_allow_html=True)

    hero_title = t("🌿 Welcome to Krishi Mitra", "🌿 ಕೃಷಿ ಮಿತ್ರಕ್ಕೆ ಸ್ವಾಗತ")
    hero_sub = t(
        "Your smart companion for better farming decisions.",
        "ಉತ್ತಮ ಕೃಷಿ ನಿರ್ಧಾರಗಳಿಗಾಗಿ ನಿಮ್ಮ ಸ್ಮಾರ್ಟ್ ಸಂಗಾತಿ."
    )
    hero_body = t(
        "Crop recommendations, soil insights, farming assistance and agricultural products — all in one place.",
        "ಬೆಳೆ ಶಿಫಾರಸುಗಳು, ಮಣ್ಣಿನ ಮಾಹಿತಿ, ಕೃಷಿ ಸಹಾಯ ಮತ್ತು ಕೃಷಿ ಉತ್ಪನ್ನಗಳು — ಒಂದೇ ಸ್ಥಳದಲ್ಲಿ."
    )

    st.markdown(f"""
    <div class="hero">
        <h1>{hero_title}</h1>
        <p>{hero_sub}</p>
        <p>{hero_body}</p>
    </div>
    """, unsafe_allow_html=True)

    st.subheader(t("Explore Our Services", "ನಮ್ಮ ಸೇವೆಗಳನ್ನು ನೋಡಿ"))

    col1, col2 = st.columns(2)

    with col1:
        with st.container(border=True):
            st.subheader(t("🌾 Crop Recommendation", "🌾 ಬೆಳೆ ಶಿಫಾರಸು"))
            st.write(t(
                "Find suitable crop options using your field conditions.",
                "ನಿಮ್ಮ ಹೊಲದ ಪರಿಸ್ಥಿತಿಗಳಿಗೆ ಸೂಕ್ತವಾದ ಬೆಳೆಗಳನ್ನು ಹುಡುಕಿ."
            ))
            st.page_link(
                "pages/1_Crop_Recommendation.py",
                label=t("Explore Crop Recommendation", "ಬೆಳೆ ಶಿಫಾರಸು ತೆರೆಯಿರಿ"),
                icon="🌱"
            )

        with st.container(border=True):
            st.subheader(t("🌱 Soil Analysis", "🌱 ಮಣ್ಣಿನ ವಿಶ್ಲೇಷಣೆ"))
            st.write(t(
                "Upload a soil photograph to explore its visible characteristics.",
                "ಮಣ್ಣಿನ ಚಿತ್ರವನ್ನು ಅಪ್‌ಲೋಡ್ ಮಾಡಿ ಅದರ ಲಕ್ಷಣಗಳನ್ನು ತಿಳಿಯಿರಿ."
            ))
            st.page_link(
                "pages/2_Soil_Analysis.py",
                label=t("Explore Soil Analysis", "ಮಣ್ಣಿನ ವಿಶ್ಲೇಷಣೆ ತೆರೆಯಿರಿ"),
                icon="🌱"
            )

    with col2:
        with st.container(border=True):
            st.subheader(t("🤖 AI Assistant", "🤖 AI ಕೃಷಿ ಸಹಾಯಕ"))
            st.write(t(
                "Ask farming questions in Kannada or your preferred language.",
                "ಕನ್ನಡ ಅಥವಾ ಇಂಗ್ಲಿಷ್‌ನಲ್ಲಿ ಕೃಷಿ ಪ್ರಶ್ನೆಗಳನ್ನು ಕೇಳಿ."
            ))
            st.page_link(
                "pages/3_AI_Assistant.py",
                label=t("Open AI Assistant", "AI ಸಹಾಯಕ ತೆರೆಯಿರಿ"),
                icon="🎙️"
            )

        with st.container(border=True):
            st.subheader(t("🛒 Krishi Market", "🛒 ಕೃಷಿ ಮಾರುಕಟ್ಟೆ"))
            st.write(t(
                "Explore seeds, soil, compost and farming tools.",
                "ಬೀಜಗಳು, ಮಣ್ಣು, ಗೊಬ್ಬರ ಮತ್ತು ಕೃಷಿ ಉತ್ಪನ್ನಗಳನ್ನು ನೋಡಿ."
            ))
            st.page_link(
                "pages/4_Krishi_Market.py",
                label=t("Open Krishi Market", "ಕೃಷಿ ಮಾರುಕಟ್ಟೆ ತೆರೆಯಿರಿ"),
                icon="🛒"
            )

    st.divider()
    st.caption(t("Krishi Mitra | Smart Agriculture Platform", "ಕೃಷಿ ಮಿತ್ರ | ಸ್ಮಾರ್ಟ್ ಕೃಷಿ ವೇದಿಕೆ"))

pages = [
    st.Page(home_page, title=t("Home", "ಮುಖಪುಟ"), icon="🏠", default=True),
    st.Page("pages/1_Crop_Recommendation.py", title=t("Crop Recommendation", "ಬೆಳೆ ಶಿಫಾರಸು"), icon="🌾"),
    st.Page("pages/2_Soil_Analysis.py", title=t("Soil Analysis", "ಮಣ್ಣಿನ ವಿಶ್ಲೇಷಣೆ"), icon="🌱"),
    st.Page("pages/3_AI_Assistant.py", title=t("AI Assistant", "AI ಸಹಾಯಕ"), icon="🎙️"),
    st.Page("pages/4_Krishi_Market.py", title=t("Krishi Market", "ಕೃಷಿ ಮಾರುಕಟ್ಟೆ"), icon="🛒"),
]

pg = st.navigation(pages)
pg.run()