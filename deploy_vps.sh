#!/usr/bin/env bash
# deploy_vps.sh — Production deployment script for Ubuntu/Debian VPS
# Run with: sudo bash deploy_vps.sh

set -e

APP_DIR="/var/www/sarkariai"
APP_USER="www-data"
APP_PORT=8888
DOMAIN_OR_IP="${1:-_}"

echo "=========================================="
echo "🚀 Deploying SarkariAI to Linux VPS"
echo "=========================================="

# 1. Update and install required packages
echo "📦 Installing system dependencies..."
apt-get update -y
apt-get install -y python3 python3-pip python3-venv nginx curl ufw git sqlite3

# 2. Setup application directory
echo "📁 Setting up application directory at $APP_DIR..."
mkdir -p "$APP_DIR"
cp -r . "$APP_DIR/"
chown -R "$APP_USER:$APP_USER" "$APP_DIR"

# 3. Create Python Virtual Environment
echo "🐍 Creating virtual environment..."
cd "$APP_DIR"
python3 -m venv venv
./venv/bin/pip install --upgrade pip
./venv/bin/pip install -r requirements.txt

# 4. Create Systemd Service
echo "⚙️ Configuring systemd service..."
cat <<EOF > /etc/systemd/system/sarkariai.service
[Unit]
Description=SarkariAI Gujarat Exam Practice Agent Service
After=network.target

[Service]
User=$APP_USER
Group=$APP_USER
WorkingDirectory=$APP_DIR
Environment="PATH=$APP_DIR/venv/bin:/usr/local/bin:/usr/bin:/bin"
Environment="HOST=127.0.0.1"
Environment="PORT=$APP_PORT"
Environment="DEBUG_MODE=false"
EnvironmentFile=-$APP_DIR/.env
ExecStart=$APP_DIR/venv/bin/python index.py
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable sarkariai
systemctl restart sarkariai

# 5. Configure Nginx Reverse Proxy
echo "🌐 Configuring Nginx reverse proxy..."
cat <<EOF > /etc/nginx/sites-available/sarkariai
server {
    listen 80;
    server_name $DOMAIN_OR_IP;

    client_max_body_size 50M;

    location / {
        proxy_pass http://127.0.0.1:$APP_PORT;
        proxy_http_version 1.1;
        proxy_set_header Upgrade \$http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host \$host;
        proxy_cache_bypass \$http_upgrade;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;

        # Timeouts for LangGraph AI question generation
        proxy_read_timeout 120s;
        proxy_connect_timeout 60s;
        proxy_send_timeout 120s;
    }
}
EOF

ln -sf /etc/nginx/sites-available/sarkariai /etc/nginx/sites-enabled/
rm -f /etc/nginx/sites-enabled/default
nginx -t
systemctl restart nginx

# 6. Configure UFW Firewall
echo "🛡️ Configuring firewall..."
ufw allow 'Nginx Full' || true
ufw allow ssh || true

echo "=========================================="
echo "✅ Deployment complete!"
echo "Server is live on http://$DOMAIN_OR_IP"
echo "Check service status: systemctl status sarkariai"
echo "View live logs: journalctl -u sarkariai -f"
echo "=========================================="
