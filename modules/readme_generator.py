"""README Generator — advanced, production-grade README creation with templates, presets, and rich badges."""

import re
import streamlit as st
from jinja2 import Environment, FileSystemLoader
from pathlib import Path

from utils.ui_components import two_column_layout, render_output_tabs, page_header, inject_global_css
from utils.helpers import get_template_path

TEMPLATES = {
    "Minimal": "readme_minimal.md",
    "Standard": "readme_standard.md",
    "Full (Documentation)": "readme_full.md",
    "Advanced (all sections)": "readme_advanced.md",
    "API / REST": "readme_api.md",
    "CLI Tool": "readme_cli.md",
}

LICENSES = {
    "MIT": ("MIT", "https://img.shields.io/badge/License-MIT-yellow.svg", "https://opensource.org/licenses/MIT"),
    "Apache-2.0": ("Apache%202.0", "https://img.shields.io/badge/License-Apache%202.0-blue.svg", "https://opensource.org/licenses/Apache-2.0"),
    "GPL-3.0": ("GPL%20v3", "https://img.shields.io/badge/License-GPLv3-blue.svg", "https://www.gnu.org/licenses/gpl-3.0"),
    "BSD-3-Clause": ("BSD%203--Clause", "https://img.shields.io/badge/License-BSD%203--Clause-blue.svg", "https://opensource.org/licenses/BSD-3-Clause"),
    "Unlicense": ("Unlicense", "https://img.shields.io/badge/license-Unlicense-blue.svg", "http://unlicense.org/"),
    "Custom": ("", "", ""),
}

PRESETS = {
    "— None —": {},
    "Python package": {
        "tech_stack": "Python 3.10+, setuptools, pip",
        "installation": "```bash\npip install -r requirements.txt\n# or: pip install -e .\n```",
        "usage": "```python\nfrom mypackage import main\nmain()\n```",
    },
    "Node.js app": {
        "tech_stack": "Node.js 18+, npm or yarn",
        "installation": "```bash\nnpm install\n# or: yarn install\n```",
        "usage": "```bash\nnpm start\n# or: node index.js\n```",
    },
    "Docker": {
        "tech_stack": "Docker, Docker Compose",
        "installation": "```bash\ndocker build -t myapp .\ndocker run -p 8080:8080 myapp\n```",
        "usage": "```bash\ndocker-compose up -d\n```",
    },
    "REST API": {
        "tech_stack": "FastAPI / Flask / Express, OpenAPI",
        "installation": "```bash\npip install -r requirements.txt\nuvicorn app:app --reload\n```",
        "usage": "```bash\ncurl http://localhost:8000/docs\n# or: GET /api/v1/health\n```",
    },
    "CLI tool": {
        "tech_stack": "Python / Node / Go, argparse or Click",
        "installation": "```bash\npip install .\n# or: go build -o mycli\n```",
        "usage": "```bash\nmycli --help\nmycli run --option value\n```",
    },
}


def _slug(s: str) -> str:
    """Convert heading to GitHub-style anchor slug."""
    s = s.lower().strip()
    s = re.sub(r"[^\w\s-]", "", s)
    s = re.sub(r"[-\s]+", "-", s)
    return s.strip("-") or "section"


def build_table_of_contents(sections: list[str]) -> str:
    """Build markdown TOC from section titles."""
    return "\n".join(f"- [{t}](#{_slug(t)})" for t in sections)


def build_badges(
    version: str,
    license_key: str,
    python_version: str,
    node_version: str,
    include_build: bool,
    include_coverage: bool,
    github_url: str,
    custom_badges: str,
) -> str:
    """Generate badges: version, license, language, build, coverage, GitHub, custom."""
    badges = []
    if version:
        v = version.replace(" ", "%20")
        badges.append(f'[![Version](https://img.shields.io/badge/version-{v}-blue)](https://github.com)')
    if license_key and license_key in LICENSES:
        label, badge_url, link = LICENSES[license_key]
        if badge_url and link:
            badges.append(f'[![License]({badge_url})]({link})')
    if python_version:
        pv = python_version.replace(" ", "%20")
        badges.append(f'[![Python](https://img.shields.io/badge/python-{pv}-3776ab)](https://python.org)')
    if node_version:
        nv = node_version.replace(" ", "%20")
        badges.append(f'[![Node](https://img.shields.io/badge/node-{nv}-339933)](https://nodejs.org)')
    if include_build:
        badges.append("[![Build](https://img.shields.io/badge/build-passing-brightgreen)](https://github.com)")
    if include_coverage:
        badges.append("[![Coverage](https://img.shields.io/badge/coverage-90%25-green)](https://github.com)")
    if github_url and github_url.strip():
        url = github_url.strip().rstrip("/")
        user_repo = url.replace("https://github.com/", "").replace("http://github.com/", "") if "github.com" in url else ""
        if user_repo:
            badges.append(f'[![GitHub](https://img.shields.io/badge/GitHub-{user_repo.replace("/", "%2F")}-181717?logo=github)]({url})')
    if custom_badges and custom_badges.strip():
        for line in custom_badges.strip().split("\n"):
            line = line.strip()
            if line and (line.startswith("[!") or "img.shields.io" in line):
                badges.append(line)
    return "\n".join(badges) if badges else ""


def _wrap_code_blocks(text: str, language: str = "bash") -> str:
    """Wrap content in fenced code block if it looks like code and isn't already wrapped."""
    if not text or "```" in text:
        return text
    stripped = text.strip()
    if stripped.startswith("```"):
        return text
    return f"```{language}\n{stripped}\n```"


def _get_template_context(
    template_name: str,
    project_name: str,
    description: str,
    tech_stack: str,
    features: list,
    installation: str,
    usage: str,
    contribution: str,
    license_name: str,
    badges: str,
    table_of_contents: str,
    wrap_installation_code: bool,
    wrap_usage_code: bool,
    **extra,
) -> dict:
    """Build context dict for Jinja2."""
    install = _wrap_code_blocks(installation, "bash") if wrap_installation_code else (installation or "Add installation steps here.")
    use = _wrap_code_blocks(usage, "bash") if wrap_usage_code else (usage or "Add usage instructions here.")
    base = {
        "project_name": project_name or "Project",
        "description": description or "Add your project description here.",
        "tech_stack": tech_stack or "",
        "features": features if features else ["Add your features here."],
        "installation": install,
        "usage": use,
        "contribution": contribution or "",
        "license": license_name or "See LICENSE file.",
        "badges": badges,
    }
    base.update(extra)
    if template_name == "Full (Documentation)":
        base.setdefault("table_of_contents", table_of_contents or "")
    return base


def render_readme_generator():
    """Render the advanced README Generator UI."""
    inject_global_css()
    page_header(
        "📘",
        "README Generator",
        "Templates, presets, badges, TOC, and optional sections. Export production-ready READMEs.",
        "Advanced",
    )

    col1, col2 = two_column_layout(0.5)

    with col1:
        template_name = st.selectbox(
            "Template",
            list(TEMPLATES.keys()),
            index=3,
            help="Advanced = all sections. API/CLI = tailored for APIs and CLI tools.",
            key="readme_template",
        )

        # Preset: apply before widgets that use these keys (map preset keys to form keys)
        preset_names = list(PRESETS.keys())
        preset_choice = st.selectbox("Apply preset (optional)", preset_names, key="readme_preset")
        PRESET_TO_KEY = {"tech_stack": "readme_tech", "installation": "readme_installation", "usage": "readme_usage"}
        if preset_choice != "— None —" and st.session_state.get("readme_preset_last") != preset_choice:
            p = PRESETS[preset_choice]
            for preset_k, v in p.items():
                form_key = PRESET_TO_KEY.get(preset_k, f"readme_{preset_k}")
                st.session_state[form_key] = v
            st.session_state["readme_preset_last"] = preset_choice
            st.rerun()

        tab_essentials, tab_sections, tab_badges = st.tabs(["Essentials", "Sections", "Badges"])

        with tab_essentials:
            project_name = st.text_input("Project name", placeholder="My Awesome Project", key="readme_name")
            description = st.text_area("Description", placeholder="A short description of your project.", height=100, key="readme_desc")
            tech_stack = st.text_area("Tech stack", placeholder="Python 3.11, Streamlit, PostgreSQL", height=80, key="readme_tech")
            features_text = st.text_area(
                "Features (one per line)",
                placeholder="Fast setup\nType-safe\nOpen source",
                height=100,
                key="readme_features",
            )
            installation = st.text_area("Installation", placeholder="pip install -r requirements.txt", height=90, key="readme_installation")
            usage = st.text_area("Usage", placeholder="streamlit run app.py", height=80, key="readme_usage")
            wrap_code = st.checkbox("Wrap installation/usage in code blocks (```bash)", value=True, key="readme_wrap_code")
            contribution = st.text_area(
                "Contribution guidelines",
                placeholder="PRs welcome. Please open an issue first.",
                height=60,
                key="readme_contrib",
            )
            license_dropdown = st.selectbox("License", list(LICENSES.keys()), key="readme_license_type")
            license_custom = st.text_input("License text (if Custom)", placeholder="Proprietary. All rights reserved.", key="readme_license_custom", disabled=(license_dropdown != "Custom"))
            license_name = license_custom if license_dropdown == "Custom" else (license_dropdown if license_dropdown != "Custom" else "MIT")

        with tab_sections:
            prerequisites = st.text_area("Prerequisites", placeholder="Docker 20+, 4GB RAM", height=60, key="readme_prereq")
            quick_start = st.text_area("Quick start (optional)", placeholder="One-command run instructions.", height=60, key="readme_quickstart")
            configuration = st.text_area("Configuration / Environment variables", placeholder="`ENV_VAR` — description", height=70, key="readme_config")
            project_structure = st.text_area(
                "Project structure",
                placeholder="project/\n├── src/\n├── tests/\n└── README.md",
                height=100,
                key="readme_structure",
            )
            screenshots = st.text_area("Screenshots (markdown)", placeholder="![App](docs/screenshot.png)", height=50, key="readme_ss")
            deployment = st.text_area("Deployment", placeholder="Heroku, Docker, K8s steps", height=70, key="readme_deploy")
            roadmap = st.text_area("Roadmap", placeholder="- [ ] v1.0\n- [ ] API v2", height=60, key="readme_roadmap")
            changelog = st.text_area("Changelog", placeholder="## [1.0.0] - 2026-01-01\n### Added\n- Initial release", height=80, key="readme_changelog")
            troubleshooting = st.text_area("Troubleshooting", placeholder="Common errors and fixes", height=70, key="readme_trouble")
            faq = st.text_area("FAQ", placeholder="**Q:** ...\n**A:** ...", height=70, key="readme_faq")
            acknowledgments = st.text_area("Acknowledgments", placeholder="Thanks to ...", height=50, key="readme_ack")
            code_of_conduct = st.text_area("Code of conduct", placeholder="We follow the Contributor Covenant.", height=50, key="readme_coc")
            security = st.text_area("Security", placeholder="Report vulnerabilities to security@example.com", height=50, key="readme_sec")
            # API/CLI specific
            api_endpoints = st.text_area("API endpoints (API template)", placeholder="| Method | Path | Description |", height=60, key="readme_api_ep")
            authentication = st.text_area("Authentication (API template)", placeholder="Bearer token, API key", height=50, key="readme_auth")
            examples = st.text_area("Examples (API/CLI)", placeholder="Code or curl examples", height=70, key="readme_examples")
            cli_options = st.text_area("CLI options (CLI template)", placeholder="| Flag | Description |", height=60, key="readme_cli_opts")
            cli_purpose = st.text_input("CLI purpose (one line)", placeholder="managing config files", key="readme_cli_purpose")

        with tab_badges:
            version = st.text_input("Version badge", placeholder="1.0.0", key="readme_ver")
            python_version = st.text_input("Python version badge", placeholder="3.11", key="readme_py")
            node_version = st.text_input("Node version badge", placeholder="18", key="readme_node")
            include_build = st.checkbox("Include build badge", value=False, key="readme_build")
            include_coverage = st.checkbox("Include coverage badge", value=False, key="readme_cov")
            github_url = st.text_input("GitHub repo URL (for badge)", placeholder="https://github.com/user/repo", key="readme_github")
            custom_badges = st.text_area(
                "Custom badges (one per line, markdown or shields.io URL)",
                placeholder="[![CI](https://img.shields.io/badge/CI-passing-green)]()",
                height=80,
                key="readme_custom_badges",
            )
            badges = build_badges(
                version, license_dropdown, python_version, node_version,
                include_build, include_coverage, github_url, custom_badges,
            )
            if badges:
                st.caption("Preview:")
                st.markdown(badges)

        submitted = st.button("Generate README", type="primary", use_container_width=True)

    with col2:
        if submitted:
            features = [f.strip() for f in features_text.strip().split("\n") if f.strip()]
            license_display = license_custom if license_dropdown == "Custom" else license_dropdown

            # TOC for Advanced / Full
            if template_name in ("Full (Documentation)", "Advanced (all sections)"):
                toc_sections = [
                    "Description", "Tech Stack", "Features", "Prerequisites", "Installation",
                    "Quick Start", "Usage", "Configuration", "Project Structure", "Screenshots",
                    "Deployment", "Roadmap", "Changelog", "Troubleshooting", "FAQ",
                    "Contributing", "Code of Conduct", "Security", "Acknowledgments", "License",
                ]
                table_of_contents = build_table_of_contents(toc_sections)
            elif template_name == "API / REST":
                toc_sections = ["Overview", "Tech Stack", "Features", "Installation", "Quick Start", "API Endpoints", "Authentication", "Configuration", "Examples", "Contributing", "License"]
                table_of_contents = build_table_of_contents(toc_sections)
            elif template_name == "CLI Tool":
                toc_sections = ["Description", "Tech Stack", "Features", "Installation", "Usage", "Options", "Examples", "Contributing", "License"]
                table_of_contents = build_table_of_contents(toc_sections)
            else:
                table_of_contents = ""

            extra = {
                "table_of_contents": table_of_contents,
                "screenshots": screenshots or "",
                "roadmap": roadmap or "",
                "changelog": changelog or "",
                "code_of_conduct": code_of_conduct or "",
                "security": security or "",
                "prerequisites": prerequisites or "",
                "quick_start": quick_start or "",
                "configuration": configuration or "",
                "project_structure": project_structure or "",
                "deployment": deployment or "",
                "troubleshooting": troubleshooting or "",
                "faq": faq or "",
                "acknowledgments": acknowledgments or "",
                "api_endpoints": api_endpoints or "",
                "authentication": authentication or "",
                "examples": examples or "",
                "cli_options": cli_options or "",
                "cli_purpose": cli_purpose.strip() if cli_purpose else "your workflow",
            }

            ctx = _get_template_context(
                template_name,
                project_name,
                description,
                tech_stack,
                features,
                installation,
                usage,
                contribution,
                license_display,
                badges,
                table_of_contents,
                wrap_code,
                wrap_code,
                **extra,
            )

            template_dir = get_template_path("readme_standard.md").parent
            env = Environment(loader=FileSystemLoader(str(template_dir)))
            template_file = TEMPLATES[template_name]
            template = env.get_template(template_file)
            readme_content = template.render(**ctx)

            st.subheader("Preview & export")
            render_output_tabs(readme_content, content_type="markdown", filename="README", download_label="Download README.md")
        else:
            from utils.ui_helpers import render_lottie_empty_state
            render_lottie_empty_state(
                "https://assets1.lottiefiles.com/packages/lf20_s5dhjbui.json",
                "README Generator",
                "Use <b>Essentials</b>, <b>Sections</b>, and <b>Badges</b> tabs to configure your project,<br>then click <b>Generate README</b> to get a professional markdown file."
            )
