# Docker Deployment Guide

This guide explains how to run the Idle Time Tracker as a containerized microservice.

## Prerequisites

- Docker installed on your system
- Docker Compose (optional, but recommended)
- X11 server running (for Linux screenshot capture)

## Quick Start

### Option 1: Using Docker Compose (Recommended)

```bash
# Build and start the service
docker-compose up -d

# View logs
docker-compose logs -f

# Stop the service
docker-compose down
```

### Option 2: Using Docker CLI

```bash
# Build the image
docker build -t idle-tracker:latest .

# Run the container
docker run -d \
  --name idle-tracker \
  --network host \
  -v /tmp/.X11-unix:/tmp/.X11-unix:ro \
  -v $(pwd)/screenshots:/app/screenshots \
  -v $(pwd)/idle_report.html:/app/idle_report.html \
  -e DISPLAY=$DISPLAY \
  -e IDLE_THRESHOLD=60 \
  -e CHECK_INTERVAL=5 \
  -e ENABLE_SCREENSHOTS=true \
  idle-tracker:latest

# View logs
docker logs -f idle-tracker

# Stop the container
docker stop idle-tracker
docker rm idle-tracker
```

## Configuration

Configure the service using environment variables:

| Variable | Default | Description |
|----------|---------|-------------|
| `IDLE_THRESHOLD` | `60` | Seconds of inactivity before considered idle |
| `CHECK_INTERVAL` | `5` | Seconds between idle checks |
| `ENABLE_SCREENSHOTS` | `true` | Enable/disable screenshot capture |
| `SCREENSHOT_FORMAT` | `png` | Screenshot format (png or jpg) |
| `MAX_SCREENSHOTS` | `100` | Maximum number of screenshots to keep |
| `DISPLAY` | `:0` | X11 display to use |

### Example with Custom Configuration

```bash
# Using docker-compose
IDLE_THRESHOLD=120 CHECK_INTERVAL=10 docker-compose up -d

# Using docker run
docker run -d \
  --name idle-tracker \
  --network host \
  -v /tmp/.X11-unix:/tmp/.X11-unix:ro \
  -v $(pwd)/screenshots:/app/screenshots \
  -e DISPLAY=$DISPLAY \
  -e IDLE_THRESHOLD=120 \
  -e CHECK_INTERVAL=10 \
  -e ENABLE_SCREENSHOTS=false \
  idle-tracker:latest
```

## Accessing the Dashboard

The HTML dashboard is automatically generated and updated every 10 seconds.

### Local Access

Open in your browser:
```
http://localhost:8080/idle_report.html
```

Or serve it with a simple HTTP server:
```bash
# In another terminal
cd /path/to/pythonic
python3 -m http.server 8080
```

Then visit: `http://localhost:8080/idle_report.html`

## X11 Access for Screenshots

### Linux

Allow Docker to access your X server:

```bash
# Temporary (current session only)
xhost +local:docker

# To revoke access later
xhost -local:docker
```

### Troubleshooting X11 Access

If screenshots fail, check:

1. **X11 socket is accessible:**
   ```bash
   ls -la /tmp/.X11-unix/
   ```

2. **DISPLAY variable is set:**
   ```bash
   echo $DISPLAY
   ```

3. **xprintidle is working:**
   ```bash
   docker exec idle-tracker xprintidle
   ```

## Volume Mounts

The container uses these volumes:

- `/tmp/.X11-unix` - X11 socket for screen access (read-only)
- `./screenshots` - Screenshot storage (persistent)
- `./idle_report.html` - Dashboard HTML file (persistent)

## Health Check

The container includes a health check that verifies the HTML report exists:

```bash
# Check container health
docker ps

# View health check logs
docker inspect idle-tracker | grep -A 10 Health
```

## Production Deployment

### Security Considerations

1. **Limit X11 access** - Only allow specific containers:
   ```bash
   xhost +local:docker
   ```

2. **Use read-only volumes** where possible
3. **Run with minimal privileges**
4. **Consider using a reverse proxy** for the dashboard

### Kubernetes Deployment

Example Kubernetes manifest:

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: idle-tracker
spec:
  replicas: 1
  selector:
    matchLabels:
      app: idle-tracker
  template:
    metadata:
      labels:
        app: idle-tracker
    spec:
      containers:
      - name: idle-tracker
        image: idle-tracker:latest
        env:
        - name: IDLE_THRESHOLD
          value: "60"
        - name: CHECK_INTERVAL
          value: "5"
        - name: ENABLE_SCREENSHOTS
          value: "true"
        volumeMounts:
        - name: x11
          mountPath: /tmp/.X11-unix
          readOnly: true
        - name: screenshots
          mountPath: /app/screenshots
      volumes:
      - name: x11
        hostPath:
          path: /tmp/.X11-unix
      - name: screenshots
        persistentVolumeClaim:
          claimName: idle-tracker-screenshots
```

## Monitoring

### View Real-time Logs

```bash
docker-compose logs -f idle-tracker
```

### Check Resource Usage

```bash
docker stats idle-tracker
```

### Access Container Shell

```bash
docker exec -it idle-tracker /bin/bash
```

## Troubleshooting

### Container Won't Start

1. Check logs:
   ```bash
   docker logs idle-tracker
   ```

2. Verify X11 access:
   ```bash
   xhost +local:docker
   ```

3. Check DISPLAY variable:
   ```bash
   echo $DISPLAY
   ```

### Screenshots Not Working

1. Verify mss and Pillow are installed:
   ```bash
   docker exec idle-tracker pip list | grep -E "(mss|Pillow)"
   ```

2. Test screenshot capture:
   ```bash
   docker exec idle-tracker python3 test_screenshots.py
   ```

3. Check X11 permissions:
   ```bash
   docker exec idle-tracker xdpyinfo
   ```

### Dashboard Not Updating

1. Check if the tracker is running:
   ```bash
   docker exec idle-tracker ps aux | grep idle_tracker
   ```

2. Verify file permissions:
   ```bash
   ls -la idle_report.html screenshots/
   ```

## Stopping and Cleanup

```bash
# Stop the service
docker-compose down

# Remove volumes (WARNING: deletes screenshots)
docker-compose down -v

# Remove images
docker rmi idle-tracker:latest
```

## Building for Different Architectures

```bash
# Build for ARM64 (e.g., Raspberry Pi)
docker buildx build --platform linux/arm64 -t idle-tracker:arm64 .

# Build multi-platform
docker buildx build --platform linux/amd64,linux/arm64 -t idle-tracker:latest .
```
