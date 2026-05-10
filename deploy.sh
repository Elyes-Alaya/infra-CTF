#!/bin/bash
# ═══════════════════════════════════════════════════════
# TEK-UP CTF Platform - EC2 Ubuntu Deployment Script
# Run this script on a fresh Ubuntu EC2 instance
# Usage: chmod +x deploy.sh && sudo ./deploy.sh
# ═══════════════════════════════════════════════════════

set -e

APP_DIR="/opt/tekup-ctf"
APP_USER="tekup"
DOMAIN="tek-up.de"
ADMIN_DOMAIN="admin.tek-up.de"

echo "╔══════════════════════════════════════════╗"
echo "║  TEK-UP CTF Platform - EC2 Deployment    ║"
echo "╚══════════════════════════════════════════╝"
echo ""

# ──────────────────────────────────────────
# 1. System Update & Dependencies
# ──────────────────────────────────────────
echo "[1/7] Updating system and installing dependencies..."
apt update && apt upgrade -y
apt install -y python3 python3-pip python3-venv nginx git

# ──────────────────────────────────────────
# 2. Create App User
# ──────────────────────────────────────────
echo "[2/7] Creating application user..."
if ! id "$APP_USER" &>/dev/null; then
    useradd -m -s /bin/bash "$APP_USER"
    echo "    → User '$APP_USER' created"
else
    echo "    → User '$APP_USER' already exists"
fi

# ──────────────────────────────────────────
# 3. Deploy Application
# ──────────────────────────────────────────
echo "[3/7] Deploying application files..."
mkdir -p "$APP_DIR"
cp -r ./* "$APP_DIR/"
chown -R "$APP_USER:$APP_USER" "$APP_DIR"

# ──────────────────────────────────────────
# 4. Python Virtual Environment & Deps
# ──────────────────────────────────────────
echo "[4/7] Setting up Python environment..."
cd "$APP_DIR"
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
python init_db.py
mkdir -p static/uploads
chmod 777 static/uploads
deactivate

# ──────────────────────────────────────────
# 5. Create Systemd Service
# ──────────────────────────────────────────
echo "[5/7] Creating systemd service..."
cat > /etc/systemd/system/tekup-ctf.service << 'EOF'
[Unit]
Description=TEK-UP CTF Web Application
After=network.target

[Service]
User=tekup
Group=tekup
WorkingDirectory=/opt/tekup-ctf
ExecStart=/opt/tekup-ctf/venv/bin/gunicorn --workers 4 --bind 127.0.0.1:5000 app:app
Restart=always
RestartSec=5
Environment=FLASK_ENV=production

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable tekup-ctf
systemctl start tekup-ctf
echo "    → Service started"

# ──────────────────────────────────────────
# 6. Configure Nginx Reverse Proxy
# ──────────────────────────────────────────
echo "[6/7] Configuring Nginx..."

# Student Portal - tek-up.de
cat > /etc/nginx/sites-available/tekup-student << EOF
server {
    listen 80;
    server_name $DOMAIN www.$DOMAIN;

    client_max_body_size 50M;

    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
    }

    location /static/ {
        alias /opt/tekup-ctf/static/;
    }
}
EOF

# Admin Portal - admin.tek-up.de
cat > /etc/nginx/sites-available/tekup-admin << EOF
server {
    listen 80;
    server_name $ADMIN_DOMAIN;

    client_max_body_size 50M;

    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
    }

    location /static/ {
        alias /opt/tekup-ctf/static/;
    }
}
EOF

# Enable sites
ln -sf /etc/nginx/sites-available/tekup-student /etc/nginx/sites-enabled/
ln -sf /etc/nginx/sites-available/tekup-admin /etc/nginx/sites-enabled/
rm -f /etc/nginx/sites-enabled/default

nginx -t
systemctl restart nginx
echo "    → Nginx configured"

# ──────────────────────────────────────────
# 7. Firewall
# ──────────────────────────────────────────
echo "[7/7] Configuring firewall..."
ufw allow 22/tcp
ufw allow 80/tcp
ufw allow 443/tcp
ufw --force enable
echo "    → Firewall enabled"

echo ""
echo "╔══════════════════════════════════════════════════════╗"
echo "║            DEPLOYMENT COMPLETE!                      ║"
echo "╠══════════════════════════════════════════════════════╣"
echo "║                                                      ║"
echo "║  Student Portal:  http://$DOMAIN                     ║"
echo "║  Admin Portal:    http://$ADMIN_DOMAIN               ║"
echo "║                                                      ║"
echo "║  Service: sudo systemctl status tekup-ctf            ║"
echo "║  Logs:    sudo journalctl -u tekup-ctf -f            ║"
echo "║                                                      ║"
echo "║  Admin Login:   admin / admin123                     ║"
echo "║  Student Login: elyes / elyes123                     ║"
echo "║                                                      ║"
echo "╚══════════════════════════════════════════════════════╝"
