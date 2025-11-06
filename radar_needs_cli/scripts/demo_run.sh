#!/bin/bash
# Demo script for Radar CLI

set -e

echo "═══════════════════════════════════════════════"
echo "  RADAR DE NECESIDADES - DEMO"
echo "═══════════════════════════════════════════════"
echo ""

# Check if poetry is installed
if ! command -v poetry &> /dev/null; then
    echo "❌ Poetry not found. Please install Poetry first:"
    echo "   curl -sSL https://install.python-poetry.org | python3 -"
    exit 1
fi

# Install dependencies if needed
if [ ! -d ".venv" ]; then
    echo "📦 Installing dependencies..."
    poetry install
fi

# Initialize database
echo "🗄️  Initializing database..."
poetry run radar db init

# Add demo keywords
echo "🔑 Adding demo keywords..."
poetry run radar keywords add \
    --kw "habit tracker" \
    --kw "expense splitting" \
    --kw "AI productivity"

# Ingest from Google Trends (doesn't require credentials)
echo "📊 Ingesting from Google Trends..."
poetry run radar ingest \
    --source gtrends \
    --kw "habit tracking,expense splitting,AI productivity" \
    --since 30d \
    --limit 50

# If Reddit credentials are available, ingest from Reddit
if [ -n "$REDDIT_CLIENT_ID" ]; then
    echo "📱 Ingesting from Reddit..."
    poetry run radar ingest \
        --source reddit \
        --kw "habit tracker,productivity app" \
        --since 7d \
        --limit 50
else
    echo "⚠️  Reddit credentials not found, skipping Reddit ingestion"
    echo "   Add credentials to .env to enable Reddit"
fi

# Analyze
echo "🔍 Analyzing opportunities..."
poetry run radar analyze \
    --window 14d \
    --top 10 \
    --out out/demo_opportunities.csv

# Export to Markdown
echo "📄 Exporting report..."
poetry run radar export \
    --fmt md \
    --path out/demo_report

echo ""
echo "✅ Demo complete!"
echo ""
echo "📊 Check results:"
echo "   - CSV: out/demo_opportunities.csv"
echo "   - Report: out/demo_report.md"
echo ""
echo "💡 Next steps:"
echo "   1. Add API credentials to .env for more sources"
echo "   2. Run: poetry run radar run (interactive mode)"
echo "   3. Explore commands: poetry run radar --help"
echo ""
