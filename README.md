# Idle Time Tracker

A cross-platform Python application that monitors system idle time and generates a beautiful Hubstaff-style dashboard with productivity metrics and optional screenshot capture.

## ✨ Features

- 🖥️ **Cross-platform** - Works on Windows and Linux
- 📊 **Real-time Dashboard** - Beautiful HTML dashboard with auto-refresh
- 📸 **Screenshot Capture** - Optional screenshot capture when idle sessions start
- ⏱️ **Accurate Tracking** - Monitors keyboard and mouse activity
- 🐳 **Docker Ready** - Fully containerized for microservice deployment
- 🎨 **Modern UI** - Hubstaff-inspired design with metrics and charts

## 🚀 Quick Start

### Prerequisites

**Linux:**
```bash
sudo apt-get install xprintidle
```

**Python Dependencies:**
```bash
pip install -r requirements.txt
```

### Run Locally

```bash
# Activate virtual environment
source idle-test/bin/activate

# Run the tracker
python3 idle_tracker.py
```

### Run with Docker

```bash
# Allow X11 access
xhost +local:docker

# Start with Docker Compose
docker-compose up -d

# View logs
docker-compose logs -f
```

Access the dashboard at: `http://localhost:8080/idle_report.html`

## 📚 Documentation

- **[Quick Start Guide](docs/QUICK_START.md)** - Get started in minutes
- **[Docker Deployment](docs/DOCKER_DEPLOYMENT.md)** - Complete Docker guide
- **[Features](docs/FEATURES.md)** - Detailed feature list
- **[Debugging Guide](docs/DEBUGGING.md)** - Troubleshooting help
- **[Main README](docs/README_IDLE_TRACKER.md)** - Detailed documentation
- **[Changes](docs/CHANGES.md)** - Version history
- **[Screenshot Feature](docs/SCREENSHOT_FEATURE_COMPLETE.md)** - Screenshot documentation

## 🐳 Docker Deployment

### Quick Deploy

```bash
# Build and run
docker-compose up -d

# Configure with environment variables
docker run -d \
  --name idle-tracker \
  --network host \
  -v /tmp/.X11-unix:/tmp/.X11-unix:ro \
  -e IDLE_THRESHOLD=60 \
  -e CHECK_INTERVAL=5 \
  -e ENABLE_SCREENSHOTS=true \
  idle-tracker:latest
```

### Configuration

| Variable | Default | Description |
|----------|---------|-------------|
| `IDLE_THRESHOLD` | `60` | Seconds before considered idle |
| `CHECK_INTERVAL` | `5` | Seconds between checks |
| `ENABLE_SCREENSHOTS` | `true` | Enable screenshot capture |
| `SCREENSHOT_FORMAT` | `png` | Screenshot format (png/jpg) |
| `MAX_SCREENSHOTS` | `100` | Maximum screenshots to keep |

## 📊 Dashboard Preview

The dashboard includes:
- ✅ **Active Time** - Total productive time with progress bar
- ✅ **Idle Time** - Total idle time tracking
- ✅ **Productivity Gauge** - Visual productivity percentage
- ✅ **Idle Sessions** - Detailed session history table
- ✅ **Screenshots** - Optional screenshot thumbnails (when enabled)

## 🛠️ Development

### Project Structure

```
pythonic/
├── idle_tracker.py          # Main application
├── requirements.txt         # Python dependencies
├── Dockerfile              # Docker image definition
├── docker-compose.yml      # Docker Compose configuration
├── .dockerignore          # Docker build exclusions
├── .gitignore             # Git exclusions
├── docs/                  # Documentation
│   ├── QUICK_START.md
│   ├── DOCKER_DEPLOYMENT.md
│   ├── FEATURES.md
│   └── ...
└── screenshots/           # Screenshot storage (generated)
```

### Virtual Environment Setup

```bash
# Create virtual environment
python3 -m venv idle-test

# Activate
source idle-test/bin/activate

# Install dependencies
pip install -r requirements.txt
```

## 🔧 Configuration

Edit `idle_tracker.py` or use environment variables:

```python
tracker = IdleTimeTracker(
    check_interval=5,        # Check every 5 seconds
    idle_threshold=60,       # Idle after 60 seconds
    enable_screenshots=True, # Enable screenshots
    screenshot_format='png', # PNG or JPG
    max_screenshots=100      # Keep last 100 screenshots
)
```

## 📝 Requirements

- Python 3.10+
- xprintidle (Linux)
- mss >= 9.0.0
- Pillow >= 10.0.0

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## 📄 License

This project is open source and available under the MIT License.

## 🐛 Troubleshooting

See [docs/DEBUGGING.md](docs/DEBUGGING.md) for detailed troubleshooting steps.

Common issues:
- **Screenshots not working?** Install mss and Pillow in your virtual environment
- **Idle detection not working?** Install xprintidle on Linux
- **Dashboard not updating?** Check file permissions and browser cache

## 📞 Support

For issues and questions, please check the documentation in the `docs/` folder.
