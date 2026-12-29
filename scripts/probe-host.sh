#!/usr/bin/env bash
# Print a local capability snapshot for MarvinOS Music exploration.
set -euo pipefail

echo "=== CPU / RAM / DISK ==="
nproc
free -h
df -h / | tail -1

echo
echo "=== GPU ==="
if command -v nvidia-smi >/dev/null; then
  nvidia-smi --query-gpu=index,name,compute_cap,memory.total,memory.used,memory.free --format=csv
else
  echo "nvidia-smi not found"
fi

echo
echo "=== PYTHON / OLLAMA ==="
python3 --version || true
command -v uv >/dev/null && uv --version || echo "uv not found"
if command -v ollama >/dev/null; then
  ollama --version || true
  ollama list || true
  ollama ps || true
else
  echo "ollama not found"
fi

echo
echo "=== MEDIA TOOLS ==="
for bin in ffmpeg ffprobe fluidsynth sox; do
  if command -v "$bin" >/dev/null; then
    echo "$bin: $(command -v "$bin")"
  else
    echo "$bin: missing"
  fi
done

echo
echo "=== GPU LEASE ==="
python3 - <<'PY'
import http.client, socket
from pathlib import Path

sock_path = Path("/run/marvinos/file-api.sock")
token_path = Path("/etc/marvinos/local-api.token")
if not sock_path.exists() or not token_path.exists():
    print("File API socket or token not available")
    raise SystemExit(0)

class UnixHTTP(http.client.HTTPConnection):
    def __init__(self, path):
        super().__init__("localhost")
        self.path = path
    def connect(self):
        self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.sock.connect(self.path)

conn = UnixHTTP(str(sock_path))
conn.request("GET", "/gpu/session", headers={"x-marvinos-token": token_path.read_text().strip()})
resp = conn.getresponse()
print(resp.status, resp.read().decode("utf-8", "replace"))
PY
