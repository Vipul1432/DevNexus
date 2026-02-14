"""Commit Message Generator — Conventional Commits with body, footer, and examples."""

import streamlit as st
from utils.ui_components import two_column_layout, render_copy_and_download, page_header, empty_state, inject_global_css

CHANGE_TYPES = [
    ("feat", "New feature"),
    ("fix", "Bug fix"),
    ("refactor", "Refactoring"),
    ("docs", "Documentation"),
    ("style", "Formatting, no logic change"),
    ("test", "Adding tests"),
    ("chore", "Maintenance"),
]
SCOPE_EXAMPLES = {
    "feat": "auth, api, ui, db",
    "fix": "login, validation, crash",
    "docs": "readme, api",
    "refactor": "auth, utils",
}
EXAMPLES = [
    "feat(auth): add login API validation",
    "fix(api): prevent null pointer in user lookup",
    "docs(readme): add installation section",
    "refactor(db): extract query builder",
    "chore(deps): upgrade requests to 2.31",
]


def build_commit_message(
    change_type: str,
    scope: str,
    description: str,
    body: str,
    footer: str,
    breaking: bool,
    breaking_text: str,
) -> str:
    """Build full conventional commit message."""
    scope_part = f"({scope})" if scope else ""
    subject = f"{change_type}{scope_part}: {description}".strip()
    if not subject.endswith(":"):
        subject = f"{change_type}{scope_part}: {description}".strip()
    parts = [subject]
    if body:
        parts.append("")
        parts.append(body.strip())
    if breaking:
        parts.append("")
        parts.append("BREAKING CHANGE: " + (breaking_text.strip() or "describe the breaking change"))
    if footer:
        parts.append("")
        for line in footer.strip().split("\n"):
            if line.strip():
                parts.append(line.strip())
    return "\n".join(parts)


def render_commit_generator():
    """Render the Commit Message Generator UI."""
    inject_global_css()
    page_header("✏️", "Commit Message Generator", "Conventional Commits with optional body and footer.", "Conventional")

    col1, col2 = two_column_layout(0.45)

    with col1:
        # Examples first: apply before any widget using commit_desc/commit_scope/commit_type is created
        with st.expander("Examples", expanded=False):
            ex = st.selectbox("Load example", ["— Select —"] + EXAMPLES, key="commit_ex")
            if ex != "— Select —" and st.session_state.get("commit_ex_last") != ex:
                st.session_state["commit_desc"] = ex.split(":", 1)[-1].strip() if ":" in ex else ex
                st.session_state["commit_scope"] = ""
                if "(" in ex and ")" in ex:
                    st.session_state["commit_scope"] = ex[ex.index("(") + 1 : ex.index(")")]
                type_str = ex.split("(")[0] if "(" in ex else ex.split(":")[0]
                type_index = next((i for i, t in enumerate(CHANGE_TYPES) if t[0] == type_str), 0)
                st.session_state["commit_type_index"] = type_index
                st.session_state["commit_ex_last"] = ex
                st.rerun()

        with st.expander("Subject", expanded=True):
            type_options = [f"{t[0]} — {t[1]}" for t in CHANGE_TYPES]
            type_index = st.session_state.get("commit_type_index", 0)
            type_choice = st.selectbox("Type", type_options, index=type_index, key="commit_type")
            change_type = type_choice.split(" — ")[0]
            scope_hint = SCOPE_EXAMPLES.get(change_type, "scope")
            scope = st.text_input("Scope (optional)", placeholder=scope_hint, key="commit_scope")
            description = st.text_input("Description", placeholder="add login API validation", key="commit_desc")
            line_len = len(change_type) + len(scope or "") + len(description or "") + 6
            if line_len > 72:
                st.caption(f"⚠️ Subject length {line_len} chars (recommended ≤72)")
            else:
                st.caption(f"Subject: {line_len}/72 chars")

        with st.expander("Body & footer (optional)"):
            body = st.text_area("Body", placeholder="Detailed explanation of the change.", height=80, key="commit_body")
            breaking = st.checkbox("Breaking change", value=False, key="commit_breaking")
            breaking_text = st.text_input("BREAKING CHANGE description", placeholder="API response shape changed", key="commit_breaking_txt", disabled=not breaking)
            footer = st.text_area("Footer (e.g. Refs #123, Fixes #456)", placeholder="Refs #123", height=60, key="commit_footer")

        submitted = st.button("Generate commit message", type="primary", use_container_width=True)

    with col2:
        if submitted:
            desc = (description or "your change").strip()
            # Reconstruct msg since local scope variables might be lost if not passed correctly, but we have them.
            # Rerunning logic to be safe or just use the logic above.
            # Actually, `build_commit_message` is available.
            
            # Recalculating message just in case
            msg = build_commit_message(
                change_type.split(" — ")[0], # types are "feat — New feature"
                (scope or "").strip(),
                description or "your change",
                body or "",
                footer or "",
                breaking,
                breaking_text or "",
            )
            
            from utils.ui_helpers import render_glass_card
            render_glass_card(f"""
                <h3>📝 Commit Message Ready</h3>
                <p>Copy the message below or download it.</p>
            """)

            render_copy_and_download(
                msg,
                filename="commit_message.txt",
                mime="text/plain",
                language="text",
                download_label="Download .txt",
            )
            st.caption("Paste into your terminal or Git client.")
        else:
            from utils.ui_helpers import render_lottie_empty_state
            render_lottie_empty_state(
                "https://assets8.lottiefiles.com/packages/lf20_kd5mobyn.json",
                "Commit Message Generator",
                "Configure type, scope & description, then click <b>Generate commit message</b>."
            )


