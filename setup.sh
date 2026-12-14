#!/usr/bin/env sh
set -eu
cd "$(dirname "$0")"
python3 -c 'import sys; assert sys.version_info >= (3,10); print(sys.version)'
command -v ollama >/dev/null || { echo 'Install Ollama from https://ollama.com/download'; exit 1; }
ollama pull "${OLLAMA_MODEL:-embeddinggemma}"
echo 'Setup complete. Run: sh run.sh'
