# 🤖 DevNexus

**DevNexus** is a comprehensive, production-grade Streamlit application designed to assist developers and architects with common tasks. It features a modern, glassmorphism-inspired UI and a suite of powerful tools.

![Python](https://img.shields.io/badge/Python-3.10%2B-3776ab)
![Streamlit](https://img.shields.io/badge/Streamlit-1.31%2B-FF4B4B)
![License](https://img.shields.io/badge/License-MIT-blue.svg)

## 🚀 Features

Access all tools via the sleek sidebar navigation:

1.  **🏛 Architecture Advisor**: Get AI-driven recommendations for system architecture based on your project requirements.
2.  **⚙️ DevOps Generator**: Auto-generate Dockerfiles, Kubernetes deployment YAMLs, and GitHub Actions workflows.
3.  **⚡ Complexity Analyzer**: Analyze Python code complexity (Cyclomatic Complexity, Maintainability Index) with `radon`.
4.  **🌐 API Tester**: A full-featured HTTP client (Postman alternative) within Streamlit. Support for headers, auth, and cURL export.
5.  **📊 SQL Optimizer**: Analyze and optimize SQL queries with rule-based suggestions.
6.  **📄 README Generator**: Create professional `README.md` files using templates and presets.
7.  **📝 Commit Generator**: Generate Conventional Commits messages with proper formatting.

## 🛠 Tech Stack

-   **Frontend**: Streamlit, Custom CSS (Glassmorphism), Lottie Animations
-   **Core Libraries**:
    -   `streamlit-option-menu` (Navigation)
    -   `streamlit-lottie` (Animations)
    -   `radon` (Code Analysis)
    -   `requests` (API Testing)
    -   `sqlparse` (SQL Formatting)
    -   `jinja2` (Templating)

## 📦 Installation

1.  **Clone the repository**:
    ```bash
    git clone https://github.com/yourusername/developer-copilot.git
    cd developer-copilot
    ```

2.  **Create a virtual environment** (recommended):
    ```bash
    python -m venv venv
    # Windows
    .\venv\Scripts\activate
    # macOS/Linux
    source venv/bin/activate
    ```

3.  **Install dependencies**:
    ```bash
    pip install -r requirements.txt
    ```

## 🏃 Usage

Run the application locally:

```bash
streamlit run app.py
```

Open your browser at `http://localhost:8501`.

## 📂 Project Structure

```text
developer-copilot/
├── app.py                  # Main application entry point
├── requirements.txt        # Python dependencies
├── .gitignore             # Git options
├── assets/
│   └── style.css          # Global custom CSS
├── modules/               # Tool modules (Architecture, DevOps, etc.)
├── utils/                 # Helper functions and UI components
├── services/              # Business logic (e.g., Rule Engine)
└── templates/             # Jinja2 templates for generators
```

## 🤝 Contributing

Contributions are welcome! Please follow these steps:
1.  Fork the repository.
2.  Create a new branch (`git checkout -b feature/AmazingFeature`).
3.  Commit your changes (`git commit -m 'feat: Add some AmazingFeature'`).
4.  Push to the branch (`git push origin feature/AmazingFeature`).
5.  Open a Pull Request.

## 📄 License

Distributed under the MIT License. See `LICENSE` for more information.
