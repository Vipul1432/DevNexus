import streamlit as st
import os
import requests
from streamlit_extras.colored_header import colored_header
from streamlit_lottie import st_lottie

def setup_page(page_title="DevNexus", layout="wide"):
    st.set_page_config(
        page_title=page_title,
        page_icon="🤖",
        layout=layout,
        initial_sidebar_state="expanded"
    )

def apply_custom_css():
    """Reads the local style.css file and applies it."""
    css_file = os.path.join("assets", "style.css")
    if os.path.exists(css_file):
        with open(css_file, "r") as f:
            st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)
    else:
        st.warning("Custom CSS file not found at assets/style.css")

def render_header(title, subtitle):
    colored_header(
        label=title,
        description=subtitle,
        color_name="blue-70",
    )

import textwrap

def render_glass_card(content):
    # Dedent the content to prevent markdown code block detection
    dedented_content = textwrap.dedent(content).strip()
    st.markdown(f"""
        <div class="glass-card animate-fade-in">
            {dedented_content}
        </div>
    """, unsafe_allow_html=True)

def load_lottie_url(url: str):
    r = requests.get(url)
    if r.status_code != 200:
        return None
    return r.json()

def render_lottie_empty_state(lottie_url, title, description):
    col1, col2 = st.columns([0.3, 0.7])
    with col1:
        lottie_json = load_lottie_url(lottie_url)
        if lottie_json:
            st_lottie(lottie_json, height=150, key=f"lottie_{title}")
    with col2:
        render_glass_card(f"""
            <h3>{title}</h3>
            <p>{description}</p>
        """)

def render_feature_card(title, description, icon):
    st.markdown(f"""
        <div class="glass-card">
            <h3>{icon} {title}</h3>
            <p>{description}</p>
        </div>
    """, unsafe_allow_html=True)
