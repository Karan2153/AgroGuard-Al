"""
AgroGuard AI v2.2 Pro (Version 2)
Crop Disease Detection, Severity Analysis & Smart Recommendation System
First-Year B.Tech - Engineering Design and Innovation project

Run with:  python -m streamlit run app.py
"""
import streamlit as st

st.set_page_config(
    page_title="AgroGuard AI v2 - Crop Disease Detection",
    page_icon="🌿",
    layout="wide",
    initial_sidebar_state="collapsed",
)

from core.reports import init_state
from ui.styles import inject_css, inject_marathi_translator, md, render_hero, t
from ui.views import render_history, view_about, view_batch, view_encyclopedia, view_scanner


def main():
    init_state()
    inject_css()
    top_l, lang_col = st.columns([3, 2])
    with top_l:
        md('<div class="topbar-note">🌾 Smart crop-health assistant for farmers</div>')
    with lang_col:
        st.radio("🌐 Language", ["English", "मराठी"], horizontal=True, key="lang", label_visibility="collapsed")
        inject_marathi_translator()
    render_hero()

    tabs = st.tabs([
        t("tab1", "🔬 Leaf Scanner"),
        t("tab2", "📊 Field Batch"),
        t("tab3", "📚 Encyclopedia"),
        t("tab4", "🗂️ History"),
        t("tab5", "ℹ️ About"),
    ])
    with tabs[0]:
        view_scanner()
    with tabs[1]:
        view_batch()
    with tabs[2]:
        view_encyclopedia()
    with tabs[4]:
        view_about()
    with tabs[3]:
        render_history()

    md('<div class="foot">AgroGuard AI | Engineering Design and Innovation project | For educational & decision-support use only</div>')


if __name__ == "__main__":
    main()