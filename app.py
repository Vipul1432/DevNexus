import streamlit as st
from streamlit_option_menu import option_menu
from streamlit_lottie import st_lottie
import requests

from utils.ui_helpers import setup_page, apply_custom_css, render_header
from modules import (
    architecture_advisor,
    devops_generator,
    complexity_analyzer,
    api_tester,
    sql_optimizer,
    readme_generator,
    commit_generator
)

# 1. Page Configuration
setup_page()
apply_custom_css()

def load_lottieurl(url: str):
    r = requests.get(url)
    if r.status_code != 200:
        return None
    return r.json()

# Load assets
lottie_coding = load_lottieurl("https://assets5.lottiefiles.com/packages/lf20_fcfjwiyb.json")

# 2. Sidebar Navigation
with st.sidebar:
    st.markdown("## DevNexus")
    if lottie_coding:
        st_lottie(lottie_coding, height=150, key="coding")
    
    selection = option_menu(
        "Menu",
        ["Architecture Advisor", "DevOps Generator", "Complexity Analyzer", "API Tester", "SQL Optimizer", "README Generator", "Commit Generator"],
        icons=['bank', 'tools', 'lightning', 'globe', 'database', 'book', 'pen'],
        menu_icon="cast",
        default_index=0,
        styles={
            "container": {"padding": "0!important", "background-color": "#222831"},
            "icon": {"font-size": "14px"}, 
            "nav-link": {"font-size": "14px", "text-align": "left", "margin":"0px", "--hover-color": "#393E46", "color": "#00ADB5"},
            "nav-link-selected": {"background-color": "#00ADB5", "color": "white"},
        }
    )
    
    st.markdown("---")
    st.info("Designed for professional developers & architects.")

# 3. Main Content
if selection == "Architecture Advisor":
    render_header("System Architecture Advisor", "Design scalable, production-ready systems.")
    architecture_advisor.render()

elif selection == "DevOps Generator":
    devops_generator.render_devops_generator()

elif selection == "Complexity Analyzer":
    complexity_analyzer.render_complexity_analyzer()

elif selection == "API Tester":
    api_tester.render_api_tester()

elif selection == "SQL Optimizer":
    sql_optimizer.render_sql_optimizer()

elif selection == "README Generator":
    readme_generator.render_readme_generator()

elif selection == "Commit Generator":
    commit_generator.render_commit_generator()

# Footer
st.markdown("---")
st.markdown(
    """
    <div style="text-align: center; color: #6c757d; padding: 20px;">
        <small>DevNexus © 2026 | Made with ❤️ by Mr.Vipul</small>
    </div>
    """, 
    unsafe_allow_html=True
)
