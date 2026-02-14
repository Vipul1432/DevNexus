"""Production-grade UI components for Developer Copilot Tool."""

import streamlit as st
from pathlib import Path

# Load and inject global CSS once
def inject_global_css():
    """Inject SaaS-grade global styles."""
    css_path = Path(__file__).resolve().parent.parent / "assets" / "styles.css"
    if css_path.exists():
        st.markdown(f"<style>{css_path.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)


def two_column_layout(left_col_ratio: float = 0.45):
    """Two-column layout: left form, right output. Ratio 0.45 = 45% left."""
    return st.columns([left_col_ratio, 1 - left_col_ratio])


def card_section(title: str, content_md: str = ""):
    """Render a card-style section with optional markdown."""
    with st.container():
        st.markdown(f"##### {title}")
        if content_md:
            st.markdown(content_md)
    st.divider()


def status_badge_html(status_code: int) -> str:
    """Return HTML for a status code pill (success/warning/error)."""
    if status_code < 300:
        cls = "success"
    elif status_code < 400:
        cls = "info"
    elif status_code < 500:
        cls = "warning"
    else:
        cls = "error"
    return f'<span class="status-pill {cls}">{status_code}</span>'


def render_output_tabs(
    content: str,
    content_type: str = "markdown",
    filename: str = "output",
    show_download: bool = True,
    download_label: str = "Download",
):
    """Tabs: Preview + Raw, with download button."""
    tab1, tab2 = st.tabs(["Preview", "Raw"])
    with tab1:
        if content_type == "markdown":
            st.markdown(content)
        elif content_type == "json":
            st.json(content if isinstance(content, dict) else {})
        else:
            st.text(content)
    with tab2:
        lang = "markdown" if content_type == "markdown" else "text"
        st.code(content if isinstance(content, str) else str(content), language=lang)
        st.caption("Select text and copy (Ctrl+C)")
    if show_download:
        st.download_button(
            label=download_label,
            data=content if isinstance(content, str) else str(content),
            file_name=f"{filename}.md" if content_type == "markdown" else f"{filename}.txt",
            mime="text/markdown" if content_type == "markdown" else "text/plain",
            key=f"download_{filename}_{id(content) % 100000}",
        )


def render_copy_and_download(
    content: str,
    filename: str = "output",
    mime: str = "text/plain",
    language: str = "text",
    download_label: str = "Download",
):
    """Code block with download button."""
    st.code(content, language=language)
    st.download_button(
        label=download_label,
        data=content,
        file_name=filename,
        mime=mime,
        key=f"dl_{filename}_{id(content) % 100000}",
    )


def page_header(
    icon: str,
    title: str,
    description: str = "",
    badge: str = "",
):
    """Professional page header with icon, title, optional description and badge."""
    inject_global_css()
    row = st.columns([8, 1])
    with row[0]:
        st.markdown(f"## {icon} {title}")
        if description:
            st.caption(description)
    with row[1]:
        if badge:
            st.markdown(f"<span class='status-pill info'>{badge}</span>", unsafe_allow_html=True)
    st.divider()


def empty_state(icon: str, title: str, subtitle: str):
    """Centered empty state with icon and CTA hint."""
    st.markdown(
        f"""
        <div class="empty-state">
            <div style="font-size: 2rem; margin-bottom: 0.5rem;">{icon}</div>
            <strong>{title}</strong>
            <p>{subtitle}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def metric_row(items: list[tuple[str, str, str]]):
    """Render a row of metrics: (label, value, delta optional)."""
    cols = st.columns(len(items))
    for col, (label, value, delta) in zip(cols, items):
        with col:
            st.metric(label, value, delta if delta else None)
