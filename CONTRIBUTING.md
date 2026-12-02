# Contributing to CareerOS

Thank you for your interest in contributing to CareerOS!

## Development Workflow

1. **Fork the repository** on GitHub.
2. **Clone your fork**:
   ```bash
   git clone https://github.com/<your-username>/CareerOS.git
   cd CareerOS
   ```
3. **Create a topic branch**:
   ```bash
   git checkout -b feature/my-new-feature
   ```
4. **Set up backend**:
   ```bash
   cd backend
   python -m venv .venv
   source .venv/bin/activate  # Or .venv\Scripts\activate on Windows
   pip install -r requirements.txt
   ```
5. **Run tests before pushing**:
   ```bash
   python -m unittest discover -s tests -p "test_*.py"
   ```
6. **Commit & Push**:
   ```bash
   git commit -m "feat: add support for XYZ ATS"
   git push origin feature/my-new-feature
   ```
7. **Open a Pull Request** against the `main` branch.

