"""SQL Optimizer — expert-level, database-aware optimization with point-wise impact."""

import streamlit as st
from utils.ui_components import two_column_layout, page_header, inject_global_css, metric_row
from utils.sql_expert import (
    DATABASES,
    _analyze_and_rewrite,
    IMPACT_HIGH,
    IMPACT_MEDIUM,
    IMPACT_LOW,
)


def _impact_class(impact: str) -> str:
    m = impact.lower()
    if m == "high":
        return "impact-high"
    if m == "medium":
        return "impact-medium"
    return "impact-low"


def _impact_emoji(impact: str) -> str:
    if impact == IMPACT_HIGH:
        return "🔴"
    if impact == IMPACT_MEDIUM:
        return "🟡"
    return "🔵"


def render_sql_optimizer():
    """Render the SQL Optimizer UI with database selector and expert impact list."""
    inject_global_css()
    page_header(
        "🧮",
        "SQL Optimizer",
        "Expert-level optimization for your database. Get optimized queries and point-wise impact.",
        "SQL Expert",
    )

    col1, col2 = two_column_layout(0.42)

    with col1:
        database = st.selectbox(
            "Target database",
            DATABASES,
            index=0,
            help="Optimization and syntax suggestions are tailored to the selected database.",
            key="sql_db",
        )
        raw_sql = st.text_area(
            "SQL query",
            height=220,
            placeholder="SELECT * FROM users WHERE id = 1\n-- or: SELECT * FROM orders WHERE YEAR(created_at) = 2026",
            key="sql_input",
        )
        analyze_clicked = st.button("Optimize SQL", type="primary", use_container_width=True)

    with col2:
        if analyze_clicked:
            if not raw_sql or not raw_sql.strip():
                st.warning("Enter a SQL query.")
            else:
                with st.spinner("Analyzing with SQL Expert..."):
                    result = _analyze_and_rewrite(raw_sql.strip(), database)

                optimized = result["optimized_sql"]
                optimizations = result["optimizations"]
                suggestions = result["suggestions"]

                # Metrics
                metric_row([
                    ("Optimizations", str(len(optimizations)), None),
                    ("Warnings", str(len(suggestions)), None),
                    ("Database", database, None),
                ])

                # Original vs Optimized
                st.subheader("Original vs optimized query")
                tab_side, tab_stack = st.tabs(["Side by side", "Stacked"])
                with tab_side:
                    before_col, after_col = st.columns(2)
                    with before_col:
                        st.caption("Original")
                        st.code(raw_sql.strip(), language="sql")
                    with after_col:
                        st.caption("Optimized")
                        st.code(optimized, language="sql")
                with tab_stack:
                    st.caption("Original")
                    st.code(raw_sql.strip(), language="sql")
                    st.caption("Optimized")
                    st.code(optimized, language="sql")

                st.download_button(
                    "Download optimized SQL",
                    data=optimized,
                    file_name="query_optimized.sql",
                    mime="text/plain",
                    key="sql_dl",
                )

                # Point-wise: What we optimized & impact
                st.subheader("What we optimized (point-wise impact)")
                if optimizations:
                    for i, opt in enumerate(optimizations):
                        impact = opt.get("impact", IMPACT_LOW)
                        cls = _impact_class(impact)
                        emoji = _impact_emoji(impact)
                        with st.container():
                            st.markdown(
                                f"""
                                <div class="optimization-card">
                                    <h6>{emoji} {opt.get('title', 'Optimization')} <span class="{cls}">{impact} impact</span></h6>
                                    <p style="margin: 0.4rem 0; font-size: 0.9rem;">{opt.get('what_changed', '')}</p>
                                    <p style="margin: 0.4rem 0; color: rgba(250,250,250,0.75); font-size: 0.85rem;">{opt.get('explanation', '')}</p>
                                    <div class="snippet">Before: {opt.get('before_snippet', '')}</div>
                                    <div class="snippet">After:  {opt.get('after_snippet', '')}</div>
                                </div>
                                """,
                                unsafe_allow_html=True,
                            )
                else:
                    st.success("No automatic optimizations applied. Query is already in good shape for this database.")

                # Critical/warning suggestions (security, style)
                if suggestions:
                    st.subheader("Additional checks")
                    for s in suggestions:
                        sev = s.get("severity", "info")
                        icon = "🔴" if sev == "critical" else "🟡"
                        st.markdown(f"{icon} **{s.get('title', '')}** — {s.get('message', '')}")
        else:
            from utils.ui_helpers import render_lottie_empty_state
            render_lottie_empty_state(
                "https://assets4.lottiefiles.com/private_files/lf30_wwm6yrvi.json",
                "SQL Optimizer",
                "Select your <b>database</b>, paste SQL, and click <b>Optimize SQL</b> for expert-level optimized query and point-wise impact."
            )
