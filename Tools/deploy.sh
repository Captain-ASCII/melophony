#!/bin/bash
set -euo pipefail

# ──────────────────────────────────────────────────────────────────
#  deploy.sh — Deploy Melophony to a remote server via SSH
#
#  Usage:
#    ./deploy.sh <user@host> [--install]
#
#  Examples:
#    ./deploy.sh pi@192.168.1.50              # Update only
#    ./deploy.sh pi@myserver.com --install    # Full first-time install
# ──────────────────────────────────────────────────────────────────

if [ $# -lt 1 ]; then
  echo "Usage: $0 <user@host> [--install]"
  echo ""
  echo "Options:"
  echo "  --install   Run full installation (first-time setup)"
  echo ""
  echo "Without --install, syncs code and restarts the service."
  exit 1
fi

SSH_TARGET="$1"
INSTALL_MODE=false
if [ "${2:-}" = "--install" ]; then
  INSTALL_MODE=true
fi

script_dir=$(cd -- "$( dirname -- "${BASH_SOURCE[0]}" )" &> /dev/null && pwd)
melophony_dir=${script_dir%"/Tools"}
REMOTE_DIR="/opt/melophony"

echo "==========================================="
echo "  Melophony — Remote Deploy"
echo "  Target: $SSH_TARGET"
echo "  Mode:   $([ "$INSTALL_MODE" = true ] && echo 'Full install' || echo 'Update')"
echo "==========================================="
echo ""

# ── Sync files ────────────────────────────────────────────────────
echo "[1/3] Syncing project files to $SSH_TARGET:$REMOTE_DIR ..."
rsync -avz --delete \
  --exclude 'node_modules/' \
  --exclude 'venv/' \
  --exclude '__pycache__/' \
  --exclude '*.pyc' \
  --exclude 'db.sqlite3' \
  --exclude 'configuration/' \
  --exclude 'nohup.out' \
  --exclude '.git/' \
  "$melophony_dir/" "$SSH_TARGET:$REMOTE_DIR/"

echo "  Files synced."

# ── Install or Update ─────────────────────────────────────────────
if [ "$INSTALL_MODE" = true ]; then
  echo ""
  echo "[2/3] Running full installation on remote server..."
  ssh -t "$SSH_TARGET" "sudo bash $REMOTE_DIR/Tools/install.sh"
else
  echo ""
  echo "[2/3] Updating backend and frontend on remote..."
  ssh "$SSH_TARGET" "
    cd $REMOTE_DIR/Server && \
    source venv/bin/activate && \
    pip install --quiet -r requirements.txt && \
    python manage.py migrate --run-syncdb && \
    deactivate
  "

  # Determine hostname from remote config
  HOSTNAME=$(ssh "$SSH_TARGET" "python3 -c \"
import json
with open('$REMOTE_DIR/Server/configuration/configuration.json') as f:
    print(json.load(f).get('hostname', 'localhost'))
\"")

  ssh -t "$SSH_TARGET" "sudo bash $REMOTE_DIR/Tools/update.sh $HOSTNAME"
fi

# ── Restart services ──────────────────────────────────────────────
echo ""
echo "[3/3] Restarting Melophony..."
ssh "$SSH_TARGET" "bash $REMOTE_DIR/Tools/stop.sh 2>/dev/null || true"
ssh "$SSH_TARGET" "bash $REMOTE_DIR/Tools/start.sh"

echo ""
echo "==========================================="
echo "  Deploy complete!"
echo "==========================================="
