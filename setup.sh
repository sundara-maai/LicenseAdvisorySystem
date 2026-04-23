#!/bin/bash
# ============================================================
# AI Licensing Expert — First-time Setup for M4 MacBook
# ============================================================
# Run: chmod +x setup.sh && ./setup.sh

set -e

echo ""
echo "🤖 AI Licensing Expert v2.0 — Setup"
echo "   Architecture: Deep Agents (LangGraph)"
echo "   Platform: Apple Silicon (ARM64)"
echo "============================================"
echo ""

# ---- Check Python 3.11+ ----
echo "1️⃣  Checking Python version..."
if ! command -v python3 &>/dev/null; then
    echo "❌ Python 3 not found. Install from https://www.python.org/downloads/"
    exit 1
fi

PYTHON_VERSION=$(python3 --version 2>&1 | awk '{print $2}')
PYTHON_MAJOR=$(echo $PYTHON_VERSION | cut -d. -f1)
PYTHON_MINOR=$(echo $PYTHON_VERSION | cut -d. -f2)

if [ "$PYTHON_MAJOR" -lt 3 ] || ([ "$PYTHON_MAJOR" -eq 3 ] && [ "$PYTHON_MINOR" -lt 11 ]); then
    echo "❌ Python 3.11+ required. Found: $PYTHON_VERSION"
    echo "   Install: brew install python@3.11"
    exit 1
fi
echo "   ✅ Python $PYTHON_VERSION"

# ---- Check UV ----
echo ""
echo "2️⃣  Checking UV package manager..."
if ! command -v uv &>/dev/null; then
    echo "   Installing UV..."
    curl -LsSf https://astral.sh/uv/install.sh | sh
    source "$HOME/.cargo/env" 2>/dev/null || true
    export PATH="$HOME/.local/bin:$PATH"
fi
echo "   ✅ UV $(uv --version)"

# ---- Create virtual environment ----
echo ""
echo "3️⃣  Creating virtual environment..."
uv venv .venv --python python3
echo "   ✅ .venv created"

# ---- Install dependencies ----
echo ""
echo "4️⃣  Installing dependencies (this may take 2-3 minutes)..."
uv sync --all-extras
echo "   ✅ Dependencies installed"

# ---- Copy .env ----
echo ""
echo "5️⃣  Setting up environment..."
if [ ! -f .env ]; then
    cp .env.example .env
    echo "   ✅ .env created from .env.example"
    echo "   ⚠️  Edit .env and set your LLM_PROVIDER and API key"
else
    echo "   ✅ .env already exists"
fi

# ---- Generate sample PDFs ----
echo ""
echo "6️⃣  Generating sample PDF contracts..."
source .venv/bin/activate
pip install fpdf2 --quiet 2>/dev/null || true
python scripts/generate_sample_pdfs.py 2>/dev/null || echo "   ⚠️  PDF generation skipped (install fpdf2 manually: uv pip install fpdf2)"

# ---- Install frontend dependencies ----
echo ""
echo "7️⃣  Installing frontend UI dependencies..."
if command -v pnpm &>/dev/null; then
    cd frontend && pnpm install --silent && cd ..
    echo "   ✅ Frontend dependencies installed (pnpm)"
elif command -v npm &>/dev/null; then
    echo "   pnpm not found — installing via npm..."
    npm install -g pnpm --silent
    cd frontend && pnpm install --silent && cd ..
    echo "   ✅ Frontend dependencies installed"
else
    echo "   ⚠️  Node.js not found. Install from https://nodejs.org/"
    echo "   ⚠️  Then run: cd frontend && pnpm install"
fi

# ---- Run tests ----
echo ""
echo "8️⃣  Running tests..."
python -m pytest tests/ -v --tb=short -q 2>&1 | tail -20
echo ""

echo "============================================"
echo "✅ Setup complete!"
echo ""
echo "Next steps:"
echo "  1. Edit .env — set LLM_PROVIDER and your API key"
echo ""
echo "  Start backend (Terminal 1):"
echo "    source .venv/bin/activate && python run.py"
echo ""
echo "  Start frontend UI (Terminal 2):"
echo "    cd frontend && pnpm dev"
echo ""
echo "  Open the UI: http://127.0.0.1:3000  🎉"
echo ""
echo "  OR use VS Code: Cmd+Shift+P → Run Task → '🚀 Start Full Stack'"
echo ""
echo "VS Code F5: Open this folder → press F5 → 'Run Licensing Expert Server'"
echo ""
echo "For Ollama (offline, M4 native):"
echo "  brew install ollama"
echo "  ollama pull llama3.2"
echo "  ollama serve"
echo "  # Then set LLM_PROVIDER=ollama in .env"
echo ""
