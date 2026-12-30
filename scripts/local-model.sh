#!/usr/bin/env bash
# Linux x86_64. Keeps inference on loopback and credentials outside Git.
set -euo pipefail
cd "$(dirname "$0")/.."
umask 077
mkdir -p .runtime
fetch_verified() {
    if [[ ! -s "$2" ]]; then
        curl -fLsS --retry 3 "$1" -o "$2.partial"
        mv "$2.partial" "$2"
    fi
    echo "$3  $2" | sha256sum -c -
}
fetch_verified https://huggingface.co/unsloth/Qwen3-1.7B-GGUF/resolve/d7f544eead698dbd1f15126ef60b45a1e1933222/Qwen3-1.7B-Q4_K_M.gguf .runtime/model.gguf b139949c5bd74937ad8ed8c8cf3d9ffb1e99c866c823204dc42c0d91fa181897
fetch_verified https://github.com/ggml-org/llama.cpp/releases/download/b13816/llama-b13816-bin-ubuntu-x64.tar.gz .runtime/llama.tar.gz 62055a9a9e32a113010d2de49c3aaf21cc50be28ce66e39d6f45ecf0955ccfb3
tar xzf .runtime/llama.tar.gz -C .runtime --strip-components 1
if [[ ! -s .runtime/key ]]; then
    python3 -c 'import secrets; print(secrets.token_urlsafe(40))' > .runtime/key
fi
if [[ ! -f .env ]]; then
    printf 'MODEL=Qwen3-1.7B\nLLM_BASE_URL=http://127.0.0.1:9020/v1\nLLM_API_KEY=%s\n' "$(cat .runtime/key)" > .env
fi
exec .runtime/llama-server --host 127.0.0.1 --port 9020 --api-key-file .runtime/key --no-webui --reasoning off -np 1 -t 2 -c 4096 -m .runtime/model.gguf -a Qwen3-1.7B
