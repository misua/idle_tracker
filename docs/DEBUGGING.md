# Debugging Guide

## Issue: Dashboard Not Updating / No Idle Sessions Detected

### Current Settings

The main `idle_tracker.py` has these settings:

```python
tracker = IdleTimeTracker(
    check_interval=5,      # Checks every 5 seconds
    idle_threshold=60      # Needs 60 seconds of inactivity to detect idle
)
```

**This means:**
- ⏱️ You must be idle (no keyboard/mouse) for **60 full seconds** before it detects an idle session
- 📊 Dashboard updates every **60 seconds** (1 minute)
- 🔄 Page auto-refreshes every **60 seconds**

### Why You Might Not See Activity

1. **Not Idle Long Enough**: If you move your mouse or type within 60 seconds, it resets the idle timer
2. **Dashboard Update Delay**: The HTML file only updates every 60 seconds
3. **Browser Cache**: Your browser might be showing a cached version

## Quick Test Solutions

### Option 1: Use the Test Version (Recommended)

Run the test version with a 10-second threshold:

```bash
python3 test_idle_tracker.py
```

**Test settings:**
- ✅ Idle threshold: **10 seconds** (much easier to test)
- ✅ Check interval: **2 seconds** (faster detection)
- ✅ You'll see results much quicker!

**How to test:**
1. Run `python3 test_idle_tracker.py`
2. Wait and watch the console
3. Don't touch keyboard/mouse for 10+ seconds
4. You should see: `[HH:MM:SS] Idle session started`
5. Move your mouse
6. You should see: `[HH:MM:SS] Idle session ended - Duration: XX.Xs`

### Option 2: Use the Debug Monitor

See your idle time in real-time:

```bash
python3 debug_idle.py
```

This shows:
- 🟢 ACTIVE (< 10 seconds idle)
- 🟡 IDLE (10-60 seconds idle)
- 🔴 IDLE (> 60 seconds idle)

Watch the counter increase when you don't touch anything!

### Option 3: Modify Main Script

Edit `idle_tracker.py` line 618:

```python
# Change from:
tracker = IdleTimeTracker(check_interval=5, idle_threshold=60)

# To:
tracker = IdleTimeTracker(check_interval=2, idle_threshold=10)
```

## Dashboard Refresh Issues

### Problem: Page Not Updating

**Cause:** The HTML has auto-refresh set to 60 seconds

**Solutions:**

1. **Manual Refresh**: Press F5 or Ctrl+R in your browser
2. **Check File Timestamp**: 
   ```bash
   ls -lh idle_report.html
   ```
   The timestamp should update every 60 seconds while program runs

3. **Force Refresh**: Ctrl+Shift+R (bypasses cache)

### Problem: No Data Showing

**Cause:** No idle sessions recorded yet

**Solutions:**

1. Check console output - do you see "Idle session started/ended" messages?
2. Use test version with 10-second threshold
3. Make sure you're actually idle for the full threshold duration

## Verification Steps

### Step 1: Check xprintidle Works

```bash
xprintidle
```

Should output a number (milliseconds of idle time). Run it multiple times:
- Number should increase if you don't move
- Number should reset to low value after you move mouse

### Step 2: Run Debug Monitor

```bash
python3 debug_idle.py
```

Watch the idle counter:
- Should increase when you don't touch anything
- Should reset when you move mouse/keyboard

### Step 3: Run Test Version

```bash
python3 test_idle_tracker.py
```

Wait 10+ seconds without moving. You should see:
```
[13:54:23] Idle session started
```

Then move your mouse:
```
[13:54:35] Idle session ended - Duration: 12.0s
```

### Step 4: Check Dashboard

Open `idle_report.html` in browser. You should see:
- Active Time metric
- Idle Time metric
- Productivity percentage
- Session table with your idle sessions

## Common Issues

### Issue: "xprintidle not found"

**Solution:**
```bash
sudo apt-get install xprintidle
```

### Issue: No console output

**Problem:** Program might not be running

**Solution:**
```bash
# Check if running
ps aux | grep idle_tracker

# If not running, start it
python3 test_idle_tracker.py
```

### Issue: Dashboard shows 0% productivity

**Cause:** You've been idle the entire time!

**Solution:** This is actually working correctly. Move your mouse/keyboard to generate active time.

### Issue: Dashboard shows 100% productivity

**Cause:** You haven't been idle long enough (need 60 seconds for main version)

**Solution:** Use test version with 10-second threshold

## Understanding the Thresholds

### Main Version (60 seconds)
```
Time:     0s -------- 30s -------- 60s -------- 90s
Status:   [  ACTIVE  ][  ACTIVE  ][ IDLE DETECTED! ]
Action:   typing...   stopped     still idle...
```

You need to be idle for the **full 60 seconds** before it counts.

### Test Version (10 seconds)
```
Time:     0s --- 5s --- 10s --- 15s
Status:   [ACTIVE][ IDLE! ]
Action:   typing  stopped  still idle
```

Much easier to test!

## Recommended Testing Workflow

1. **Start with debug monitor** to understand your idle patterns:
   ```bash
   python3 debug_idle.py
   # Watch the counter for 30 seconds
   ```

2. **Run test version** to see it working:
   ```bash
   python3 test_idle_tracker.py
   # Wait 10+ seconds without moving
   # Move mouse to end session
   # Wait another 10+ seconds
   # Repeat a few times
   ```

3. **Check dashboard**:
   ```bash
   firefox idle_report.html
   # or
   google-chrome idle_report.html
   ```

4. **Once satisfied, use main version** for real tracking:
   ```bash
   python3 idle_tracker.py
   # This uses 60-second threshold (more realistic)
   ```

## Still Having Issues?

Run this diagnostic:

```bash
# 1. Check xprintidle
echo "Testing xprintidle..."
xprintidle

# 2. Check Python version
echo "Python version:"
python3 --version

# 3. Run debug monitor for 30 seconds
echo "Running debug monitor..."
timeout 30 python3 debug_idle.py

# 4. Check if HTML file exists and is recent
echo "Dashboard file:"
ls -lh idle_report.html
```

## Summary

**The main issue is likely:** The 60-second idle threshold is too long for quick testing.

**Quick fix:** Use `test_idle_tracker.py` with 10-second threshold!

```bash
python3 test_idle_tracker.py
```

Then wait 10+ seconds without touching anything. You'll see it work! 🎉
