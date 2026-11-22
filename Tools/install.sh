#!/bin/bash
set -euo pipefail

echo "==========================================="
echo "  Melophony - Installation"
echo "==========================================="
echo ""

if [ "$EUID" -ne 0 ]; then
  echo "This script must be run as root (or via sudo)."
  exit 1
fi

# ── Dependencies ──────────────────────────────────────────────────
echo "[1/6] Installing system dependencies..."
apt-get update -qq
apt-get install -y lsof nginx npm python3 python3-venv python3-certbot-nginx gunicorn libopenjp2-7

if [ -e /etc/nginx/sites-enabled/default ]; then
  echo "  Disabling default Nginx site..."
  rm -f /etc/nginx/sites-enabled/default
fi

# ── Configuration ────────────────────────────────────────────────
script_dir=$(cd -- "$( dirname -- "${BASH_SOURCE[0]}" )" &> /dev/null && pwd)
melophony_dir=${script_dir%"/Tools"}

echo ""
echo "[2/6] Generating configuration..."
read -rp "Hostname to use [localhost]: " hostname
hostname=${hostname:-localhost}

# Use cryptographically strong random secrets
djangoSecret=$(openssl rand -hex 32)
jwtSecret=$(openssl rand -hex 16)

config="{\"hostname\": \"$hostname\", \"djangoSecretKey\": \"$djangoSecret\", \"jwtSecret\": \"$jwtSecret\", \"isInDebugMode\": false}"

mkdir -p "$melophony_dir/Server/configuration"
echo "$config" > "$melophony_dir/Server/configuration/configuration.json"
chmod 600 "$melophony_dir/Server/configuration/configuration.json"
echo "  Configuration written to Server/configuration/configuration.json"

# ── Backend ───────────────────────────────────────────────────────
echo ""
echo "[3/6] Setting up Python backend..."
cd "$melophony_dir/Server/"
rm -rf venv
python3 -m venv venv
source venv/bin/activate
pip install --quiet --upgrade pip
pip install --quiet -r requirements.txt
python manage.py migrate --run-syncdb
deactivate
echo "  Backend ready."

# ── File directories ─────────────────────────────────────────────
echo ""
echo "[4/6] Creating data directories..."
mkdir -p "$melophony_dir/Server/melophony/files/tracks"
mkdir -p "$melophony_dir/Server/melophony/files/artist_images"
mkdir -p "$melophony_dir/Server/melophony/files/playlist_images"
echo "  Data directories created."

# ── Frontend ──────────────────────────────────────────────────────
echo ""
echo "[5/6] Building frontend..."
cd "$melophony_dir/App/"
npm install --silent
npm run build

# Nginx + static files
cp "$melophony_dir/Server/nginx_melophony.conf" /etc/nginx/sites-available/melophony
sed -i "s/melophony.ddns.net/$hostname/g" /etc/nginx/sites-available/melophony
ln -sf /etc/nginx/sites-available/melophony /etc/nginx/sites-enabled/

mkdir -p "/var/www/$hostname/public/"

public_dir="$melophony_dir/App/public"
cp "$public_dir/index.html"    "/var/www/$hostname/public/"
cp "$public_dir/bundle.js"     "/var/www/$hostname/public/"
cp "$public_dir/App.min.css"   "/var/www/$hostname/public/" 2>/dev/null || true
cp "$public_dir/favicon.ico"   "/var/www/$hostname/public/" 2>/dev/null || true
cp -r "$public_dir/img/"       "/var/www/$hostname/public/" 2>/dev/null || true

nginx -t && systemctl reload nginx
echo "  Frontend deployed."

# ── SSL (optional) ────────────────────────────────────────────────
echo ""
echo "[6/6] SSL certificate..."
if [ "$hostname" != "localhost" ] && [ "$hostname" != "127.0.0.1" ]; then
  read -rp "Install/renew Let's Encrypt certificate for $hostname? [y/N] " answer
  case "$answer" in
    [Yy]*)
      echo "  Warning: port 80 must be open (NAT) for certbot domain validation."
      read -rp "  Port 80 is open and ready? [y/N] " confirm
      case "$confirm" in
        [Yy]*)
          certbot --nginx --rsa-key-size 4096 --no-redirect -d "$hostname"
          ;;
        *)
          echo "  Certificate setup skipped."
          ;;
      esac
      ;;
    *)
      echo "  Certificate setup skipped."
      ;;
  esac
else
  echo "  Skipped (localhost)."
fi

echo ""
echo "==========================================="
echo "  Installation complete!"
echo ""
echo "  Start:  $melophony_dir/Tools/start.sh"
echo "  Stop:   $melophony_dir/Tools/stop.sh"
echo "  Update: sudo $melophony_dir/Tools/update.sh $hostname"
echo "==========================================="
