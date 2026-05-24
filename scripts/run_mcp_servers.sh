#!/usr/bin/env bash
# Run all MCP servers in background. Logs go to logs/mcp-<name>.log.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p logs
# shellcheck disable=SC1091
source .venv/bin/activate

declare -a servers=(
  "news-rss:7001"
  "ircc:7002"
  "extractor:7006"
)

for entry in "${servers[@]}"; do
  name="${entry%%:*}"
  port="${entry##*:}"
  log="logs/mcp-${name}.log"
  echo "starting mcp-${name} on :${port} (log: ${log})"
  ( cd "mcp-servers/${name}" && MCP_PORT="${port}" python server.py ) >"${log}" 2>&1 &
  echo $! > "logs/mcp-${name}.pid"
done

echo "MCP servers running. Stop with: bash scripts/stop_mcp_servers.sh"
wait
