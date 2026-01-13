#!/bin/bash
# setup_local_exclude.sh
# Run this AFTER git init to hide agent files locally without affecting .gitignore

# Ensure we're in a git repo
if [ ! -d ".git" ]; then
    echo "Error: Not in a git repository. Run 'git init' first."
    exit 1
fi

# Create the exclude file content
cat >> .git/info/exclude << 'EOF'

# Agent configuration files (local only - never committed)
AGENTS.md
CLAUDE.md
.cursorrules
agent_docs/

EOF

# Set main as default branch
git branch -M main 2>/dev/null || true

echo "✅ Local git exclude configured!"
echo "   The following files will be ignored locally but NOT appear in .gitignore:"
echo "   - AGENTS.md"
echo "   - CLAUDE.md"
echo "   - .cursorrules"
echo "   - agent_docs/"
echo ""
echo "✅ Main branch set to 'main'"
echo ""
echo "Your repo will look like a normal human-coded project!"
