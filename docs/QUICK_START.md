# 🚀 Quick Start - Idle Time Tracker

## ⚠️ IMPORTANT: Idle Detection Settings

### Main Version (`idle_tracker.py`)
```
Idle Threshold: 60 seconds
Check Interval: 5 seconds
Dashboard Update: Every 60 seconds
```

**You must be idle (no keyboard/mouse) for 60 FULL seconds!**

### Test Version (`test_idle_tracker.py`) ⭐ RECOMMENDED FOR TESTING
```
Idle Threshold: 10 seconds
Check Interval: 2 seconds
Dashboard Update: Every 30 seconds
```

**Much easier to test - only need 10 seconds of inactivity!**

---

## 🎯 Quick Test (Recommended)

### Step 1: Run the Debug Monitor
```bash
python3 debug_idle.py
```

Watch the idle counter increase when you don't move. Press Ctrl+C to stop.

### Step 2: Run the Test Version
```bash
python3 test_idle_tracker.py
```

### Step 3: Test It
1. ⏱️ **Wait 10+ seconds** without touching keyboard/mouse
2. 👀 **Watch console** - you should see: `[HH:MM:SS] Idle session started`
3. 🖱️ **Move your mouse** - you should see: `[HH:MM:SS] Idle session ended - Duration: XX.Xs`
4. 🔄 **Repeat** a few times to generate data

### Step 4: View Dashboard
```bash
firefox idle_report.html
# or
google-chrome idle_report.html
```

You should see:
- ✅ Active Time metric
- ✅ Idle Time metric  
- ✅ Productivity gauge
- ✅ Session history table

---

## 📊 What You Should See

### Console Output
```
=== Idle Time Tracker - TEST MODE ===

⚠️  TESTING CONFIGURATION:
   - Idle threshold: 10 seconds (instead of 60)
   - Dashboard updates: Every 30 seconds (instead of 60)
   - Check interval: 2 seconds (instead of 5)

Monitoring idle time indefinitely (Press Ctrl+C to stop)...
Idle threshold: 10 seconds
Operating System: Linux

[13:54:23] Idle session started
[13:54:35] Idle session ended - Duration: 12.0s
[13:55:10] Idle session started
[13:55:25] Idle session ended - Duration: 15.0s
[13:55:30] Dashboard updated
```

### Dashboard Metrics
```
┌──────────────────┬──────────────────┬──────────────────┬──────────────────┐
│   ACTIVE TIME    │    IDLE TIME     │   PRODUCTIVITY   │  IDLE SESSIONS   │
│    00:02:30      │    00:00:27      │       85%        │        2         │
└──────────────────┴──────────────────┴──────────────────┴──────────────────┘
```

---

## 🔧 Troubleshooting

### Not Seeing Idle Sessions?

**Problem:** You're not idle long enough

**Solution:** 
- Main version needs **60 seconds** of no activity
- Test version needs **10 seconds** of no activity
- Use `debug_idle.py` to watch your idle time in real-time

### Dashboard Not Updating?

**Problem:** Browser cache or file not updating

**Solution:**
1. Press **F5** to refresh browser
2. Press **Ctrl+Shift+R** to force refresh (bypass cache)
3. Check file timestamp: `ls -lh idle_report.html`

### No Console Output?

**Problem:** Program not running

**Solution:**
```bash
# Check if running
ps aux | grep idle_tracker

# Start test version
python3 test_idle_tracker.py
```

---

## 📝 Files Overview

| File | Purpose | Idle Threshold |
|------|---------|----------------|
| `idle_tracker.py` | Main program | 60 seconds |
| `test_idle_tracker.py` | **Testing version** ⭐ | **10 seconds** |
| `debug_idle.py` | Real-time idle monitor | N/A (just shows) |
| `idle_report.html` | Generated dashboard | Auto-updates |

---

## 🎓 Understanding Idle Detection

### Timeline Example (Test Version - 10 seconds)

```
Time:    0s    5s    10s   15s   20s   25s   30s
         │     │     │     │     │     │     │
Action:  Type  Stop  ───── ───── Move  Stop  ─────
         │     │           │     │     │
Status:  🟢    🟢    🟡    🔴    🟢    🟢    🟡
         ACTIVE      IDLE! IDLE  ACTIVE      IDLE

Legend:
🟢 ACTIVE (< 10s idle)
🟡 IDLE (10-60s idle) - Test threshold reached
🔴 IDLE (> 60s idle) - Main threshold reached
```

### What Gets Recorded?

Only periods where you're idle for **longer than the threshold**:

**Test Version (10s threshold):**
- ✅ 12 seconds idle → Recorded
- ✅ 15 seconds idle → Recorded
- ❌ 8 seconds idle → Not recorded (too short)

**Main Version (60s threshold):**
- ✅ 75 seconds idle → Recorded
- ✅ 120 seconds idle → Recorded
- ❌ 45 seconds idle → Not recorded (too short)

---

## 🚀 Production Use

Once you've tested and it works, use the main version for real tracking:

```bash
python3 idle_tracker.py
```

This uses realistic settings:
- 60-second idle threshold (1 minute)
- Better for actual productivity tracking
- Less sensitive to brief pauses

---

## 🐳 Docker Deployment

### Quick Start with Docker

#### Option 1: Using Docker Compose (Recommended)

```bash
# Allow Docker to access X11 for screenshots
xhost +local:docker

# Build and start the service
docker-compose up -d

# View logs
docker-compose logs -f

# Stop the service
docker-compose down
```

#### Option 2: Using Docker CLI

```bash
# Build the Docker image
docker build -t idle-tracker:latest .

# Run the container
docker run -d \
  --name idle-tracker \
  --network host \
  -v /tmp/.X11-unix:/tmp/.X11-unix:ro \
  -v $(pwd)/screenshots:/app/screenshots \
  -e DISPLAY=$DISPLAY \
  -e IDLE_THRESHOLD=60 \
  -e CHECK_INTERVAL=5 \
  -e ENABLE_SCREENSHOTS=true \
  idle-tracker:latest

# View logs
docker logs -f idle-tracker

# Stop and remove container
docker stop idle-tracker && docker rm idle-tracker
```

### Docker Configuration

Configure the service using environment variables:

| Variable | Default | Description |
|----------|---------|-------------|
| `IDLE_THRESHOLD` | `60` | Seconds before considered idle |
| `CHECK_INTERVAL` | `5` | Seconds between checks |
| `ENABLE_SCREENSHOTS` | `true` | Enable screenshot capture |
| `SCREENSHOT_FORMAT` | `png` | Format (png or jpg) |
| `MAX_SCREENSHOTS` | `100` | Max screenshots to keep |

### Example: Custom Configuration

```bash
# Run with 2-minute idle threshold and no screenshots
docker run -d \
  --name idle-tracker \
  --network host \
  -v /tmp/.X11-unix:/tmp/.X11-unix:ro \
  -e DISPLAY=$DISPLAY \
  -e IDLE_THRESHOLD=120 \
  -e CHECK_INTERVAL=10 \
  -e ENABLE_SCREENSHOTS=false \
  idle-tracker:latest
```

### Accessing the Dashboard

The dashboard is available at: `http://localhost:8080/idle_report.html`

Or serve it locally:
```bash
python3 -m http.server 8080
```

### Docker Troubleshooting

**Screenshots not working?**
```bash
# Grant X11 access
xhost +local:docker

# Verify X11 socket
ls -la /tmp/.X11-unix/
```

**Check container status:**
```bash
docker ps
docker logs idle-tracker
```

For detailed Docker deployment guide, see `docs/DOCKER_DEPLOYMENT.md`

---

## 💡 Pro Tips

1. **Start with test version** to verify everything works
2. **Use debug monitor** to understand your idle patterns
3. **Adjust thresholds** in the code if needed:
   ```python
   # Edit idle_tracker.py line 618
   tracker = IdleTimeTracker(
       check_interval=5,
       idle_threshold=30  # Change to 30 seconds if you want
   )
   ```

4. **Keep dashboard open** in a browser tab - it auto-refreshes!

---

## ✅ Success Checklist

- [ ] Installed xprintidle: `sudo apt-get install xprintidle`
- [ ] Tested xprintidle works: `xprintidle` returns a number
- [ ] Ran debug monitor: `python3 debug_idle.py`
- [ ] Saw idle counter increase when not moving
- [ ] Ran test version: `python3 test_idle_tracker.py`
- [ ] Waited 10+ seconds without moving
- [ ] Saw "Idle session started" message
- [ ] Moved mouse and saw "Idle session ended" message
- [ ] Opened `idle_report.html` in browser
- [ ] Saw metrics and session table with data

If all checked ✅ - **You're ready to go!** 🎉

---

**Need help?** Check `DEBUGGING.md` for detailed troubleshooting.
