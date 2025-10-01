# Idle Time Tracker

A cross-platform Python program that monitors system idle time and generates a beautiful Hubstaff-style dashboard with real-time metrics.


- **Cross-Platform**: Works on both Windows and Linux using native APIs
- **Continuous Monitoring**: Runs indefinitely until stopped with Ctrl+C
- **Real-time Idle Detection**: Monitors when your system becomes idle
- **Session Tracking**: Records start time, end time, and duration of each idle session
- **Screenshot Capture**: Optional screenshot capture when idle sessions start (opt-in)
- **Hubstaff-Style Dashboard**: Modern, responsive HTML dashboard with metrics and charts
- **Auto-Refresh**: Dashboard updates every 10 seconds automatically
- **Productivity Metrics**: Shows active time, idle time, productivity percentage, and more
- **Circular Gauges**: Visual representation of productivity percentage
- **Fully Documented**: Every line of code includes detailed comments explaining its purpose

## Requirements
{{ ... }}
- **Python 3.6+**
- **Windows**: No additional dependencies (uses ctypes with Windows API)
- **Linux**: **xprintidle** - for detecting system idle time

## Installation

### Install xprintidle on Linux

```bash
# Ubuntu/Debian
sudo apt-get install xprintidle

# Fedora/RHEL
sudo dnf install xprintidle

# Arch Linux
sudo pacman -S xprintidle
```

### Install Screenshot Dependencies (Optional)

For screenshot functionality:

```bash
pip install -r requirements.txt
```

This installs:
- `mss` - Fast cross-platform screenshot library
- `Pillow` - Image processing library (fallback)

## Screenshot Feature

### Overview

The tracker can optionally capture screenshots when idle sessions begin, providing visual context of what you were doing before going idle.

**Privacy First**: Screenshots are **disabled by default** and must be explicitly enabled.

### Configuration Options

| Option | Type | Default | Description |
|--------|------|---------|-------------|
| `enable_screenshots` | Boolean | `False` | Enable/disable screenshot capture |
| `screenshot_format` | String | `'png'` | Image format (`'png'` or `'jpg'`) |
| `screenshot_quality` | Integer | `85` | JPEG quality (1-100, only for jpg) |
| `max_screenshots` | Integer | `100` | Maximum screenshots to keep (auto-cleanup) |

### Usage Examples

```python
# Enable screenshots with default settings
tracker = IdleTimeTracker(
    enable_screenshots=True
)

# Custom screenshot configuration
tracker = IdleTimeTracker(
    enable_screenshots=True,
    screenshot_format='jpg',      # Use JPEG format
    screenshot_quality=90,         # High quality
    max_screenshots=50             # Keep max 50 screenshots
)
```

### Privacy & Security

- ✅ **Disabled by default** - Must explicitly opt-in
- ✅ **Local storage only** - Screenshots saved to `screenshots/` directory
- ✅ **No automatic upload** - Complete control over your data
- ✅ **Auto-cleanup** - Old screenshots automatically removed
- ✅ **Clear notifications** - Console messages when screenshots are captured

### Screenshot Storage

- **Location**: `screenshots/` directory in project folder
- **Naming**: `idle_YYYYMMDD_HHMMSS.png` (timestamp when idle started)
- **Cleanup**: Oldest screenshots deleted when limit exceeded

## Usage

### Basic Usage

Run the program (monitors indefinitely until you press Ctrl+C):

```bash
# On Linux/Mac
python3 idle_tracker.py

# On Windows
python idle_tracker.py
```

The program will:
1. Start monitoring your system idle time
2. Generate/update `idle_report.html` every 60 seconds
3. Print console messages when idle sessions start/end
4. Continue running until you press **Ctrl+C**

### Customizing Parameters

You can modify the parameters in the `__main__` block of `idle_tracker.py`:

```python
# Create tracker with custom settings
tracker = IdleTimeTracker(
    check_interval=5,      # Check idle status every 5 seconds
    idle_threshold=60      # Consider idle after 60 seconds of inactivity
)

# Start monitoring indefinitely
tracker.monitor_idle_time()
```

### Example Output

When running, you'll see console output like:

```
=== Idle Time Tracker (Cross-Platform) ===

Monitoring idle time indefinitely (Press Ctrl+C to stop)...
Idle threshold: 60 seconds
Operating System: Linux

[13:45:23] Idle session started
[13:46:45] Idle session ended - Duration: 82.0s
[13:47:12] Dashboard updated
[14:10:15] Idle session started
[14:12:30] Idle session ended - Duration: 135.0s

^C
Shutting down gracefully...

Monitoring complete. Recorded 2 idle sessions.
Total session time: 00:27:15

Done! Check 'idle_report.html' for the final dashboard.
```

## Dashboard Features

The generated HTML dashboard includes:

### Metric Cards
- **Active Time**: Total productive time with progress bar
- **Idle Time**: Total idle time with orange progress bar
- **Productivity**: Circular gauge showing active vs total time percentage
- **Idle Sessions**: Count of idle sessions with average duration

### Session History Table
- Session number badges
- Start time (12-hour format with AM/PM)
- End time (12-hour format with AM/PM)
- Duration (HH:MM:SS format)
- Most recent sessions shown first

### Design Features
- **Modern Hubstaff-style UI**: Clean, professional design
- **Auto-refresh**: Page reloads every 60 seconds
- **Responsive**: Works on desktop and mobile
- **Visual Indicators**: Progress bars and circular gauges
- **Real-time Updates**: Dashboard updates while program runs

## Code Structure

The program is organized into a single class with the following methods:

- `__init__()`: Initialize the tracker with configurable parameters
- `get_idle_time()`: Cross-platform idle time detection (Windows API or xprintidle)
- `signal_handler()`: Handle Ctrl+C gracefully for clean shutdown
- `monitor_idle_time()`: Main monitoring loop that runs indefinitely
- `format_duration()`: Convert seconds to HH:MM:SS format
- `generate_html()`: Create the Hubstaff-style HTML dashboard

## Customization

### Adjusting Idle Threshold

Change the `idle_threshold` parameter to adjust sensitivity:

```python
# More sensitive (5 seconds of inactivity)
tracker = IdleTimeTracker(idle_threshold=5)

# Less sensitive (60 seconds of inactivity)
tracker = IdleTimeTracker(idle_threshold=60)
```

### Changing Check Interval

Modify `check_interval` to change how often the system checks for idle status:

```python
# Check every 2 seconds (more frequent)
tracker = IdleTimeTracker(check_interval=2)

# Check every 10 seconds (less frequent, lower CPU usage)
tracker = IdleTimeTracker(check_interval=10)
```

## Troubleshooting

### "xprintidle not found" Error

If you see this error, install xprintidle:

```bash
sudo apt-get install xprintidle
```

### No Idle Sessions Recorded

- Ensure you're not actively using the system during monitoring
- Lower the `idle_threshold` value to be more sensitive (e.g., 30 seconds)
- The program runs indefinitely, so just wait longer for idle periods

### Dashboard Not Updating

- The dashboard auto-refreshes every 60 seconds
- Manually refresh your browser to see immediate updates
- Check that the program is still running in the terminal

### Windows: Module Not Found Errors

- Ensure you're using Python 3.6 or higher
- The program uses built-in `ctypes` module (no installation needed)

## License

Free to use and modify for any purpose.
