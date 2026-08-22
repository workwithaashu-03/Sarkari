# 🚀 SarkariAI — Full Stack Deployment Guide

This guide explains how to deploy the entire **SarkariAI Full Stack Application** (FastAPI AI backend + Exam Blueprints + SQLite DB + Vanilla JS/CSS Mobile-First Frontend).

---

## 🏗️ Architecture Overview

The application is architected for **zero-hassle single-port deployment**:
- **FastAPI Backend:** Runs on `PORT` (default `8888`).
- **Frontend SPA:** Mounted directly at `/` by FastAPI using `StaticFiles(directory="frontend", html=True)`.
- **API Endpoints:** Mounted at `/api/...`.
- **Auto-Config:** The frontend dynamically auto-detects `window.location.origin`, meaning **no CORS issues and no hardcoded URLs in production**.

---

## 🌟 Choose Your Deployment Method

| Method | Best For | Difficulty | Cost |
|:---|:---|:---|:---|
| **Option 1: Render.com / Railway** | Quickest, zero-config cloud hosting | ⭐ Easy | Free tier available |
| **Option 2: Docker / Docker Compose** | Any VPS, AWS EC2, GCP, DigitalOcean | ⭐⭐ Moderate | $4 - $6 / mo |
| **Option 3: Ubuntu / Debian VPS** | Bare-metal performance with Nginx & SSL | ⭐⭐ Moderate | $4 - $6 / mo |
| **Option 4: Local / Office Network** | Local server accessible to LAN / Wi-Fi | ⭐ Easy | $0 (Self-hosted) |

---

## Option 1: Deploy on Render.com (Recommended for Fast Cloud Deploy)

1. Push your repository to **GitHub** or **GitLab**.
2. Go to **[Render.com](https://render.com)** and log in.
3. Click **New +** → **Web Service** → Connect your GitHub repository.
4. Render will automatically detect [`render.yaml`](file:///c:/Users/aashu.baria/backup/Aashu_Baria/R&D/Exam/render.yaml) or you can manually configure:
   - **Environment:** `Python`
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `python index.py`
5. In **Environment Variables**, add:
   - `GEMINI_API_KEY`: `your-google-gemini-api-key`
   - `DEBUG_MODE`: `false`
   - `JWT_SECRET_KEY`: *(click generate or enter random 32+ char string)*
6. Click **Deploy Web Service**!
7. Your app will be live at `https://sarkariai-exam-portal.onrender.com`.

---

## Option 2: Deploy with Docker & Docker Compose

### Prerequisites
- Install [Docker](https://docs.docker.com/get-docker/) and [Docker Compose](https://docs.docker.com/compose/).

### Step 1: Create your production `.env`
Ensure your `.env` contains your Gemini API key:
```ini
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-2.5-flash
DEBUG_MODE=false
JWT_SECRET_KEY=a_very_strong_random_secret_key_at_least_32_characters_long
ADMIN_API_KEY=gujarat_exam_admin_secret_key_2026
ALLOWED_ORIGINS=*
```

### Step 2: Run with Docker Compose
```bash
# Build and start container in detached background mode
docker compose up -d --build

# View real-time logs
docker compose logs -f

# Check container health
docker ps
```
The entire application (Frontend + Backend + DB) will be live at **`http://localhost:8888`** (or your server's public IP).

### Single Docker Container Command:
```bash
# Build Docker image
docker build -t sarkariai:latest .

# Run container
docker run -d \
  --name sarkariai \
  -p 8888:8888 \
  -e GEMINI_API_KEY="your_api_key" \
  -e JWT_SECRET_KEY="your_secret_key" \
  -v $(pwd)/exam_agent.db:/app/exam_agent.db \
  --restart unless-stopped \
  sarkariai:latest
```

---

## Option 3: Deploy on Linux VPS (Ubuntu / Debian with Nginx & SSL)

We have provided an automated deployment script [`deploy_vps.sh`](file:///c:/Users/aashu.baria/backup/Aashu_Baria/R&D/Exam/deploy_vps.sh).

### Step 1: SSH into your VPS
```bash
ssh root@your_server_ip
```

### Step 2: Clone or Copy your project to the server
```bash
git clone https://github.com/your-username/exam-agent.git /var/www/sarkariai
cd /var/www/sarkariai
```

### Step 3: Run the automated setup script
```bash
# Run deployment script (pass your domain or IP)
sudo bash deploy_vps.sh yourdomain.com
```

This script automatically:
1. Installs Python 3.11, Nginx, UFW, Git, and dependencies.
2. Sets up a virtual environment and installs `requirements.txt`.
3. Creates a **systemd service** (`sarkariai.service`) that automatically starts on boot and restarts if it crashes.
4. Configures **Nginx** reverse proxy on port 80 with WebSocket/SSE support.

### Step 4: Add Free SSL (HTTPS) with Let's Encrypt Certbot
```bash
sudo apt-get install -y certbot python3-certbot-nginx
sudo certbot --nginx -d yourdomain.com
```

### Managing the Service:
```bash
# Check service status
sudo systemctl status sarkariai

# Restart app after code updates
sudo systemctl restart sarkariai

# View live application logs
sudo journalctl -u sarkariai -f
```

---

## Option 4: Local Network / LAN Deployment (Office / Campus Wi-Fi)

To allow anyone on your local Wi-Fi or office network to access the platform:

1. Find your machine's local IP address:
   - **Windows:** Run `ipconfig` (look for `IPv4 Address`, e.g., `192.168.1.45`)
   - **Mac/Linux:** Run `ip a` or `ifconfig`
2. Start the application:
   ```bash
   python index.py
   ```
3. Any device (phone, laptop, tablet) on the same Wi-Fi can open:
   ```
   http://192.168.1.45:8888
   ```

---

## 🔒 Production Environment Variables Reference

| Variable | Required | Default | Description |
|:---|:---|:---|:---|
| `GEMINI_API_KEY` | **Yes** | `""` | Google Gemini API Key for AI question generation |
| `GEMINI_MODEL` | No | `gemini-2.5-flash` | Primary model for MCQ generation |
| `JWT_SECRET_KEY` | **Yes** | *(generated)* | 32+ character key used to sign JWT auth tokens |
| `ADMIN_API_KEY` | No | `gujarat_exam_admin_secret_key_2026` | Key to access `/api/admin/...` telemetry |
| `HOST` | No | `0.0.0.0` | Bind host address |
| `PORT` | No | `8888` | Port to listen on (automatically bound by cloud platforms) |
| `DEBUG_MODE` | No | `false` | Set to `false` in production for best performance |
| `ALLOWED_ORIGINS` | No | `*` | Comma-separated list of allowed CORS origins |

---

## 🧪 Verification & Healthcheck

After deploying, verify the deployment by checking:

1. **Health API:**
   ```bash
   curl http://your-server:8888/api/health
   ```
   Expected response: `{"status": 200, "message": "System healthy", "data": {"status": "ok", "supported_exams_count": 18, ...}}`

2. **Frontend UI:**
   Open `http://your-server:8888/` in any browser to confirm all 18 exam tracks, simulation tests, drills, and the mobile bottom navigation bar load smoothly.
