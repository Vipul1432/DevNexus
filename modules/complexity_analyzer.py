import streamlit as st
import radon.complexity as radon_cc
import radon.visitors as radon_visitors
from utils.complexity_helper import analyze_complexity
from utils.ui_helpers import render_glass_card

def render_complexity_analyzer():
    col1, col2 = st.columns([1, 1])

    with col1:
        st.markdown("### 📥 Input Code")
        
        # Language Selection
        language = st.selectbox(
            "Select Language",
            ["Python", "JavaScript", "Java", "C++", "C#"],
            index=0
        )
        
        code_input = st.text_area("Paste code here...", height=400)
        
        if st.button("🔍 Analyze Code", use_container_width=True):
            if code_input:
                st.session_state['analysis_results'] = analyze_complexity(code_input, language)
                st.session_state['analysis_language'] = language
            else:
                st.warning("Please paste some code first.")

    with col2:
        if 'analysis_results' in st.session_state:
            results = st.session_state['analysis_results']
            lang = st.session_state.get('analysis_language', 'Python')
            
            if "error" in results:
                st.error(f"Error analyzing code: {results['error']}")
            else:
                mi = results.get('maintainability', 0)
                
                # Summary Card
                render_glass_card(f"""
                    <h3>📊 Analysis Summary</h3>
                    <p>Maintainability Index: <b>{mi:.2f}</b></p>
                """)
                
                # Metrics
                st.metric("Maintainability Index", f"{mi:.2f}", 
                          delta="Good" if mi > 65 else " Needs Improvement",
                          delta_color="normal" if mi > 65 else "inverse")
                
                raw = results.get('raw', {})
                st.markdown(f"""
                **LOC:** {raw.get('loc', 0)} | **LLOC:** {raw.get('lloc', 0)} | **SLOC:** {raw.get('sloc', 0)}
                """)
                
                # Complexity Details
                st.markdown("#### 🔄 Function Complexity")
                complexity_data = results.get('complexity', [])
                
                if lang == "Python":
                    # Python detail view
                    for item in complexity_data:
                        if isinstance(item, radon_visitors.Function):
                            rank_color = "🟢" if item.complexity <= 5 else "🟡" if item.complexity <= 10 else "🔴"
                            st.markdown(f"{rank_color} **{item.name}**: {item.complexity}")
                else:
                    # Generic view
                    for item in complexity_data:
                        complexity = item.get('complexity', 0)
                        rank_color = "🟢" if complexity <= 10 else "🔴"
                        st.markdown(f"{rank_color} **{item.get('name', 'Unknown')}**: {complexity}")

                # Optimization Suggestions
                st.markdown("---")
                st.markdown("### 💡 Optimization Suggestions")
                suggestions = results.get('suggestions', [])
                if suggestions:
                    for suggestion in suggestions:
                        st.info(suggestion)
                else:
                    st.success("✅ No major issues detected!")

        else:
            from utils.ui_helpers import render_lottie_empty_state
            render_lottie_empty_state(
                "https://assets3.lottiefiles.com/packages/lf20_m9zragwd.json",
                "Code Complexity Analyzer",
                "Paste your code on the left to get a detailed complexity report including Cyclomatic Complexity, Maintainability Index, and more."
            )
