import streamlit as st
import jinja2
import os
from utils.ui_helpers import render_glass_card

def render_devops_generator():
    col1, col2 = st.columns([1, 2])

    with col1:
        with st.container():
            st.markdown("### ⚙️ Configuration")
            language = st.selectbox("Programming Language", ["Python", "Node.js"])
            framework = st.text_input("Framework", value="Flask" if language == "Python" else "Express")
            cloud_provider = st.selectbox("Cloud Provider", ["AWS", "GCP", "Azure", "Self-hosted"])
            app_name = st.text_input("App Name", value="my-app")
            port = st.number_input("Port", value=5000 if language == "Python" else 3000)

            if st.button("Generate Configs", use_container_width=True):
                st.session_state['devops_generated'] = True
                st.session_state['devops_config'] = {
                    "language": language,
                    "framework": framework,
                    "cloud_provider": cloud_provider,
                    "app_name": app_name,
                    "port": port
                }

    with col2:
        if st.session_state.get('devops_generated'):
            config = st.session_state['devops_config']
            
            # Load templates
            template_loader = jinja2.FileSystemLoader(searchpath="./templates")
            template_env = jinja2.Environment(loader=template_loader)

            # Dockerfile
            docker_template = template_env.get_template("dockerfile.j2")
            docker_context = {
                "image_base": "python:3.9-slim" if config["language"] == "Python" else "node:18-alpine",
                "language": config["language"],
                "port": config["port"],
                "run_command": "python app.py" if config["language"] == "Python" else "node index.js"
            }
            dockerfile_content = docker_template.render(docker_context)

            # Kubernetes
            k8s_template = template_env.get_template("k8s_deployment.j2")
            k8s_context = {
                "app_name": config["app_name"],
                "replicas": 3,
                "container_image": f"myregistry/{config['app_name']}:latest",
                "port": config["port"]
            }
            k8s_content = k8s_template.render(k8s_context)

            # GitHub Actions
            gh_template = template_env.get_template("github_actions.j2")
            gh_context = {
                "workflow_name": "CI Pipeline",
                "language": config["language"],
                "version": "3.9" if config["language"] == "Python" else "18.x"
            }
            gh_content = gh_template.render(gh_context)

            render_glass_card(f"""
                <h3>Generated Configuration for {config['app_name']}</h3>
                <p>Below are your production-ready configuration files.</p>
            """)

            tab1, tab2, tab3 = st.tabs(["🐳 Dockerfile", "☸️ Kubernetes", "🐙 GitHub Actions"])

            with tab1:
                st.code(dockerfile_content, language="dockerfile")
                st.download_button("Download Dockerfile", dockerfile_content, "Dockerfile")

            with tab2:
                st.code(k8s_content, language="yaml")
                st.download_button("Download k8s.yaml", k8s_content, "deployment.yaml")

            with tab3:
                st.code(gh_content, language="yaml")
                st.download_button("Download main.yml", gh_content, "main.yml")
        else:
            from utils.ui_helpers import render_lottie_empty_state
            render_lottie_empty_state(
                "https://assets2.lottiefiles.com/packages/lf20_qpwbvdyw.json",
                "DevOps Config Generator",
                "Configure your app details on the left and click <b>Generate</b> to get Docker, K8s, and CI/CD files."
            )
