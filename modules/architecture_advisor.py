import streamlit as st
from services.rule_engine import get_architecture_recommendation
from utils.ui_helpers import render_glass_card

def render():
    col1, col2 = st.columns([1, 1.2])

    with col1:
        with st.container():
            st.markdown("### 📋 Project Requirements")
            project_type = st.selectbox(
                "Project Type",
                ["Web App", "Microservices", "API-only backend", "Mobile backend", "Data pipeline"]
            )
            
            users = st.selectbox(
                "Expected Users",
                ["< 100", "100–10k", "10k–1M", "Enterprise scale"]
            )
            
            tech_preference = st.selectbox(
                "Tech Preference",
                ["Python", "Node.js", ".NET", "Java", "No preference"]
            )
            
            scaling_needs = st.select_slider(
                "Scaling Needs",
                options=["Low", "Medium", "High", "Auto-scale required"]
            )

            if st.button("🚀 Generate Architecture", use_container_width=True):
                st.session_state['arch_result'] = get_architecture_recommendation(
                    project_type, users, tech_preference, scaling_needs
                )

    with col2:
        if 'arch_result' in st.session_state:
            res = st.session_state['arch_result']
            
            # Using glass card for result
            render_glass_card(f"""
                <h3 style="color: #00ADB5;">🏛 Recommended Stack: {res.get('architecture_style', 'Monolith')}</h3>
                <p>Based on your requirements, here is the optimal tech stack:</p>
            """)
            
            st.markdown("#### 🛠 Tech Stack Details")
            st.markdown(f"**Frontend:** `{res['frontend']}`")
            st.markdown(f"**Backend:** `{res['backend']}`")
            st.markdown(f"**Database:** `{res['database']}`")
            st.markdown(f"**Cache:** `{res['cache']}`")
            st.markdown(f"**Queue:** `{res['message_queue']}`")
            st.markdown(f"**Deployment:** `{res['deployment']}`")
            
            if res.get("reasoning"):
                st.markdown("#### 💡 Insights")
                for r in res["reasoning"]:
                    st.info(r)
            if res.get("reasoning"):
                st.markdown("#### 💡 Insights")
                for r in res["reasoning"]:
                    st.info(r)
        else:
            from utils.ui_helpers import render_lottie_empty_state
            render_lottie_empty_state(
                "https://assets9.lottiefiles.com/packages/lf20_w51pcehl.json",
                "Ready to Architect?",
                "Select your project parameters on the left and click <b>Generate Architecture</b> to see AI-driven recommendations."
            )
