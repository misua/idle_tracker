#!/usr/bin/env python3
# Shebang line to make the script executable on Unix-like systems

"""
Idle Time Tracker - Monitors system idle time and generates an HTML dashboard
This program tracks when the system is idle and creates a Hubstaff-style dashboard
Cross-platform: Works on both Windows and Linux
"""

# Add user site-packages to path (for virtual environment compatibility)
import sys
import site
if site.ENABLE_USER_SITE and site.USER_SITE not in sys.path:
    sys.path.insert(0, site.USER_SITE)

# Import the subprocess module to execute system commands (Linux)
import subprocess
# Import datetime for timestamp handling and time formatting
from datetime import datetime, timedelta
# Import time module for sleep functionality and time operations
import time
# Import os module for file path operations and system interactions
import os
# Import platform module to detect the operating system
import platform
# Import signal module for graceful shutdown handling
import signal
# Import getpass module for username detection
import getpass
# Import threading module for continuous screenshot capture
import threading
# Import json module for encoding screenshot data
import json

# Import screenshot libraries at module level
try:
    # Try to import mss for fast screenshot capture
    import mss
    import mss.tools
    HAS_MSS = True
except ImportError:
    HAS_MSS = False

try:
    # Try to import PIL for screenshot fallback
    from PIL import Image, ImageGrab
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

# Windows-specific imports (only loaded on Windows)
if platform.system() == 'Windows':
    # Import ctypes to access Windows API functions
    import ctypes
    # Import Structure class for defining C-style structures
    from ctypes import Structure, windll, c_uint, sizeof, byref
    
    # Define a C structure for Windows LASTINPUTINFO
    class LASTINPUTINFO(Structure):
        # Define the structure fields matching Windows API
        _fields_ = [
            ('cbSize', c_uint),  # Size of the structure in bytes
            ('dwTime', c_uint),  # Tick count of last input event
        ]

# Define a class to encapsulate idle time tracking functionality
class IdleTimeTracker:
    """Tracks system idle time and generates HTML dashboard"""
    
    # Constructor method to initialize the tracker with default values
    def __init__(self, check_interval=5, idle_threshold=60, enable_screenshots=False, 
                 screenshot_format='png', screenshot_quality=85, max_screenshots=100,
                 screenshot_interval=20):
        # Store the interval (in seconds) between idle checks
        self.check_interval = check_interval
        # Store the threshold (in seconds) to consider system as idle
        self.idle_threshold = idle_threshold
        # Detect and store the current username
        self.username = self._get_username()
        # Initialize an empty list to store idle time records
        self.idle_records = []
        # Store the current idle session start time (None when not idle)
        self.current_idle_start = None
        # Flag to control the monitoring loop (set to False to stop)
        self.running = True
        # Detect the operating system once during initialization
        self.os_type = platform.system()
        # Store the start time of the monitoring session
        self.session_start = datetime.now()
        # Track total active time in seconds
        self.total_active_time = 0
        # Track total idle time in seconds
        self.total_idle_time = 0
        # Store the last update time for calculating time differences
        self.last_update = time.time()
        # Store the interval between screenshots during idle (in seconds)
        self.screenshot_interval = screenshot_interval
        # Initialize screenshot timer to None
        self.screenshot_timer = None
        # List to store all screenshots for current session
        self.current_screenshots = []
        
        # Screenshot configuration options
        # Flag to enable/disable screenshot capture (default: False for privacy)
        self.enable_screenshots = enable_screenshots
        # Screenshot file format: 'png' or 'jpg' (default: 'png')
        self.screenshot_format = screenshot_format.lower()
        # JPEG quality setting (1-100, only used for jpg format)
        self.screenshot_quality = screenshot_quality
        # Maximum number of screenshots to keep (older ones auto-deleted)
        self.max_screenshots = max_screenshots
        # Directory path for storing screenshots
        self.screenshots_dir = 'screenshots'
        
        # Create screenshots directory if screenshots are enabled
        if self.enable_screenshots:
            # Try to create the screenshots directory
            try:
                # Create directory if it doesn't exist (exist_ok=True prevents errors)
                os.makedirs(self.screenshots_dir, exist_ok=True)
                # Print confirmation message that screenshots are enabled
                print(f"📸 Screenshots enabled: Saving to '{self.screenshots_dir}/' directory")
                # Print format and quality settings
                print(f"   Format: {self.screenshot_format.upper()}, Max files: {self.max_screenshots}")
            # Handle errors during directory creation
            except Exception as e:
                # Print error message
                print(f"⚠️  Warning: Could not create screenshots directory: {e}")
                # Disable screenshots if directory creation fails
                self.enable_screenshots = False
                # Print message that screenshots are disabled
                print(f"   Screenshots disabled due to directory creation error")
    
    # Method to get the current username with environment variable override support
    def _get_username(self):
        """Get the current username, checking environment variable first"""
        # Check for USERNAME environment variable override first
        username = os.getenv('USERNAME')
        if username:
            return username
        
        # Try getpass.getuser() (most reliable cross-platform method)
        try:
            return getpass.getuser()
        except Exception:
            pass
        
        # Fall back to os.getlogin() if getpass fails
        try:
            return os.getlogin()
        except Exception:
            pass
        
        # If all methods fail, return a default value
        return "unknown_user"
    
    # Method to generate a unique session ID based on timestamp
    def _generate_session_id(self):
        """Generate a unique session ID in format session_YYYYMMDD_HHMMSS"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        return f"session_{timestamp}"
    
    # Method to get the screenshot directory path for current user and session
    def _get_screenshot_path(self):
        """Get the screenshot directory path: screenshots/{username}/session_{timestamp}/"""
        # Create base screenshots directory if it doesn't exist
        if not os.path.exists('screenshots'):
            os.makedirs('screenshots')
        
        # Create user-specific directory
        user_dir = os.path.join('screenshots', self.username)
        if not os.path.exists(user_dir):
            os.makedirs(user_dir)
        
        # Generate session ID if not already set for current idle session
        if not hasattr(self, 'current_session_id') or self.current_session_id is None:
            self.current_session_id = self._generate_session_id()
        
        # Create session-specific directory
        session_dir = os.path.join(user_dir, self.current_session_id)
        if not os.path.exists(session_dir):
            os.makedirs(session_dir)
        
        return session_dir
    
    # Method to start continuous screenshot capture timer
    def _start_screenshot_timer(self):
        """Start timer to capture screenshots every N seconds during idle"""
        if not self.enable_screenshots:
            return
        
        # Cancel any existing timer
        self._cancel_screenshot_timer()
        
        # Create new timer for next screenshot
        self.screenshot_timer = threading.Timer(
            self.screenshot_interval,
            self._screenshot_timer_callback
        )
        self.screenshot_timer.daemon = True  # Allow program to exit
        self.screenshot_timer.start()
    
    # Method called by timer to capture screenshot
    def _screenshot_timer_callback(self):
        """Callback function executed by screenshot timer"""
        # Capture screenshot
        screenshot_path = self.capture_screenshot()
        if screenshot_path:
            self.current_screenshots.append(screenshot_path)
            print(f"   📸 Screenshot saved: {os.path.basename(screenshot_path)}")
        
        # Schedule next screenshot if still idle
        if self.current_idle_start is not None:
            self._start_screenshot_timer()
    
    # Method to cancel screenshot timer
    def _cancel_screenshot_timer(self):
        """Cancel the screenshot timer if it exists"""
        if self.screenshot_timer is not None:
            self.screenshot_timer.cancel()
            self.screenshot_timer = None
    
    # Method to get the current system idle time in seconds (cross-platform)
    def get_idle_time(self):
        """Get system idle time in seconds (works on Windows and Linux)"""
        # Check if running on Windows operating system
        if self.os_type == 'Windows':
            # Create a LASTINPUTINFO structure instance
            lastInputInfo = LASTINPUTINFO()
            # Set the structure size (required by Windows API)
            lastInputInfo.cbSize = sizeof(lastInputInfo)
            # Call Windows API to get last input info
            windll.user32.GetLastInputInfo(byref(lastInputInfo))
            # Get the current tick count (milliseconds since system start)
            millis = windll.kernel32.GetTickCount()
            # Calculate idle time by subtracting last input time from current time
            idle_millis = millis - lastInputInfo.dwTime
            # Convert milliseconds to seconds and return as float
            return float(idle_millis) / 1000.0
        # Check if running on Linux operating system
        elif self.os_type == 'Linux':
            try:
                # Execute the xprintidle command to get idle time in milliseconds
                result = subprocess.run(['xprintidle'], capture_output=True, text=True, check=True)
                # Convert the output from milliseconds to seconds and return as float
                return float(result.stdout.strip()) / 1000.0
            # Handle the case where xprintidle is not installed
            except FileNotFoundError:
                # Print error message to inform user about missing dependency
                print("Error: xprintidle not found. Install it with: sudo apt-get install xprintidle")
                # Return 0 to indicate no idle time detected
                return 0
            # Handle any other errors that might occur during execution
            except Exception as e:
                # Print the error message for debugging purposes
                print(f"Error getting idle time: {e}")
                # Return 0 as a safe default value
                return 0
        # Handle unsupported operating systems
        else:
            # Print error message for unsupported OS
            print(f"Error: Unsupported operating system: {self.os_type}")
            # Return 0 as a safe default value
            return 0
    
    # Method to capture a screenshot when idle session starts
    def capture_screenshot(self):
        """Capture a screenshot using mss (primary) or pillow (fallback)"""
        # Check if screenshots are enabled
        if not self.enable_screenshots:
            # Return None if screenshots are disabled
            return None
        
        # Get the user and session-specific screenshot directory
        screenshot_dir = self._get_screenshot_path()
        
        # Generate timestamp for filename (YYYYMMDD_HHMMSS format)
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        # Create filename with timestamp and format extension (no 'idle_' prefix)
        filename = f'{timestamp}.{self.screenshot_format}'
        # Create full filepath by joining directory and filename
        filepath = os.path.join(screenshot_dir, filename)
        
        # Try using mss library first (preferred for performance)
        if HAS_MSS:
            try:
                # Create mss instance using context manager for proper cleanup
                with mss.mss() as sct:
                    # Get all monitors (index 0 is all monitors combined)
                    monitor = sct.monitors[0]
                    # Capture screenshot of the entire screen
                    screenshot = sct.grab(monitor)
                    
                    # Check if PNG format is requested
                    if self.screenshot_format == 'png':
                        # Save screenshot as PNG using mss tools
                        mss.tools.to_png(screenshot.rgb, screenshot.size, output=filepath)
                    # Handle JPEG format
                    else:
                        # Convert mss screenshot to PIL Image object
                        img = Image.frombytes('RGB', screenshot.size, screenshot.rgb)
                        # Save as JPEG with specified quality setting
                        img.save(filepath, 'JPEG', quality=self.screenshot_quality)
                    
                    # Return the filepath of the saved screenshot
                    return filepath
            
            # Handle any errors during mss screenshot capture
            except Exception as e:
                # Print error message with exception details
                print(f"⚠️  mss screenshot failed ({type(e).__name__}): {e}")
        
        # Try fallback to PIL if mss failed or not available
        if HAS_PIL:
            try:
                # Capture screenshot using PIL ImageGrab
                screenshot = ImageGrab.grab()
                
                # Check if PNG format is requested
                if self.screenshot_format == 'png':
                    # Save screenshot as PNG
                    screenshot.save(filepath, 'PNG')
                # Handle JPEG format
                else:
                    # Save as JPEG with specified quality
                    screenshot.save(filepath, 'JPEG', quality=self.screenshot_quality)
                
                # Return the filepath of the saved screenshot
                return filepath
            
            # Handle errors with pillow fallback
            except Exception as e:
                # Print error message for pillow failure
                print(f"⚠️  PIL screenshot failed ({type(e).__name__}): {e}")
        
        # If both methods failed, print error and return None
        print(f"⚠️  Screenshot capture failed: No working screenshot library available")
        if not HAS_MSS:
            print(f"   - mss: Not installed")
        if not HAS_PIL:
            print(f"   - PIL: Not installed")
        # Return None to indicate failure
        return None
    
    # Method to cleanup old screenshots when limit is exceeded
    def cleanup_screenshots(self):
        """Remove oldest screenshots when count exceeds max_screenshots"""
        # Check if screenshots are enabled
        if not self.enable_screenshots:
            # Return early if screenshots are disabled
            return
        
        # Try to perform cleanup operation
        try:
            # Check if screenshots directory exists
            if not os.path.exists(self.screenshots_dir):
                # Return if directory doesn't exist (nothing to clean)
                return
            
            # Get list of all files in screenshots directory
            screenshot_files = []
            # Iterate through all files in the directory
            for filename in os.listdir(self.screenshots_dir):
                # Create full path to the file
                filepath = os.path.join(self.screenshots_dir, filename)
                # Check if it's a file (not a directory)
                if os.path.isfile(filepath):
                    # Get file modification time (timestamp)
                    file_time = os.path.getmtime(filepath)
                    # Add tuple of (filepath, timestamp) to list
                    screenshot_files.append((filepath, file_time))
            
            # Check if number of screenshots exceeds the maximum limit
            if len(screenshot_files) > self.max_screenshots:
                # Sort files by timestamp (oldest first)
                screenshot_files.sort(key=lambda x: x[1])
                # Calculate how many files to delete
                files_to_delete = len(screenshot_files) - self.max_screenshots
                
                # Delete the oldest files
                for i in range(files_to_delete):
                    # Get filepath of file to delete
                    filepath_to_delete = screenshot_files[i][0]
                    # Try to delete the file
                    try:
                        # Remove the file from filesystem
                        os.remove(filepath_to_delete)
                        # Print debug message about deletion
                        print(f"🗑️  Cleaned up old screenshot: {os.path.basename(filepath_to_delete)}")
                    # Handle errors during file deletion
                    except Exception as e:
                        # Print error message but continue with other files
                        print(f"⚠️  Could not delete {filepath_to_delete}: {e}")
        
        # Handle any errors during cleanup process
        except Exception as e:
            # Print error message for debugging
            print(f"⚠️  Error during screenshot cleanup: {e}")
    
    # Method to handle graceful shutdown when Ctrl+C is pressed
    def signal_handler(self, signum, frame):
        """Handle shutdown signal (Ctrl+C) gracefully"""
        # Print a newline for clean output formatting
        print("\n")
        # Print shutdown message to inform user
        print("Shutting down gracefully...")
        # Set the running flag to False to stop the monitoring loop
        self.running = False
    
    # Method to continuously monitor idle time indefinitely
    def monitor_idle_time(self):
        """Monitor idle time indefinitely until stopped with Ctrl+C"""
        # Register the signal handler for SIGINT (Ctrl+C)
        signal.signal(signal.SIGINT, self.signal_handler)
        
        # Print a message to inform user that monitoring has started
        print(f"Monitoring idle time indefinitely (Press Ctrl+C to stop)...")
        # Print the idle threshold being used for detection
        print(f"Idle threshold: {self.idle_threshold} seconds")
        # Print the operating system being used
        print(f"Operating System: {self.os_type}\n")
        
        # Initialize counter for periodic HTML updates
        update_counter = 0
        # Set how often to update the HTML (every 10 seconds)
        html_update_interval = 10
        
        # Continue monitoring indefinitely until running flag is set to False
        while self.running:
            # Get the current system idle time in seconds
            current_idle = self.get_idle_time()
            # Get the current time for time tracking
            current_time = time.time()
            # Calculate time elapsed since last update
            time_elapsed = current_time - self.last_update
            
            # Check if the current idle time exceeds the threshold
            if current_idle >= self.idle_threshold:
                # Add elapsed time to total idle time
                self.total_idle_time += time_elapsed
                # Check if this is the start of a new idle session
                if self.current_idle_start is None:
                    # Record the start time of the idle session
                    self.current_idle_start = datetime.now()
                    # Generate new session ID for this idle period
                    self.current_session_id = self._generate_session_id()
                    # Print a message indicating idle session has started
                    print(f"[{self.current_idle_start.strftime('%H:%M:%S')}] Idle session started")
                    
                    # Reset screenshots list for new session
                    self.current_screenshots = []
                    
                    # Capture initial screenshot if enabled
                    if self.enable_screenshots:
                        # Call capture_screenshot method to take screenshot
                        screenshot_path = self.capture_screenshot()
                        # Store screenshot path for this idle session
                        if screenshot_path:
                            self.current_screenshots.append(screenshot_path)
                            # Print success message with filename
                            print(f"   📸 Screenshot saved: {os.path.basename(screenshot_path)}")
                        # Call cleanup to remove old screenshots if needed
                        self.cleanup_screenshots()
                        # Start continuous screenshot timer
                        self._start_screenshot_timer()
            # Handle the case when system is active
            else:
                # Add elapsed time to total active time
                self.total_active_time += time_elapsed
                # Check if there was an ongoing idle session
                if self.current_idle_start is not None:
                    # Record the end time of the idle session
                    idle_end = datetime.now()
                    # Calculate the total duration of the idle session
                    idle_duration = (idle_end - self.current_idle_start).total_seconds()
                    # Cancel screenshot timer
                    self._cancel_screenshot_timer()
                    
                    # Create a dictionary record with idle session details
                    record = {
                        'user': self.username,              # Username
                        'session_id': self.current_session_id,  # Session ID
                        'start': self.current_idle_start,  # Start timestamp
                        'end': idle_end,                    # End timestamp
                        'duration': idle_duration,          # Duration in seconds
                        'screenshots': self.current_screenshots.copy()  # List of screenshot paths
                    }
                    # Add the record to the list of idle records
                    self.idle_records.append(record)
                    # Print a message with idle session details
                    print(f"[{idle_end.strftime('%H:%M:%S')}] Idle session ended - Duration: {idle_duration:.1f}s (Screenshots: {len(self.current_screenshots)})")
                    # Reset the current idle start time to None
                    self.current_idle_start = None
                    # Reset the screenshots list
                    self.current_screenshots = []
                    # Reset the current session ID to None
                    self.current_session_id = None
            
            # Update the last update time
            self.last_update = current_time
            # Increment the update counter
            update_counter += self.check_interval
            
            # Check if it's time to update the HTML dashboard
            if update_counter >= html_update_interval:
                # Generate updated HTML dashboard
                self.generate_html('idle_report.html')
                # Reset the counter
                update_counter = 0
                # Print update message
                print(f"[{datetime.now().strftime('%H:%M:%S')}] Dashboard updated")
            
            # Pause execution for the specified check interval
            time.sleep(self.check_interval)
        
        # Handle the case where monitoring ends during an idle session
        if self.current_idle_start is not None:
            # Cancel screenshot timer
            self._cancel_screenshot_timer()
            # Record the end time as the current time
            idle_end = datetime.now()
            # Calculate the duration of the incomplete idle session
            idle_duration = (idle_end - self.current_idle_start).total_seconds()
            # Create a record for the incomplete idle session
            record = {
                'user': self.username,
                'session_id': self.current_session_id,
                'start': self.current_idle_start,
                'end': idle_end,
                'duration': idle_duration,
                'screenshots': self.current_screenshots.copy()  # List of screenshot paths
            }
            # Add the incomplete session to the records list
            self.idle_records.append(record)
            # Add remaining time to total idle time
            self.total_idle_time += idle_duration
            # Reset the current idle start time
            self.current_idle_start = None
        
        # Generate final HTML report before exiting
        self.generate_html('idle_report.html')
        # Print a summary message when monitoring is complete
        print(f"\nMonitoring complete. Recorded {len(self.idle_records)} idle sessions.")
        # Print total session duration
        total_duration = (datetime.now() - self.session_start).total_seconds()
        print(f"Total session time: {self.format_duration(total_duration)}")
    
    # Method to format seconds into a human-readable time string
    def format_duration(self, seconds):
        """Format duration in seconds to a readable string (HH:MM:SS)"""
        # Convert seconds to a timedelta object for easy formatting
        td = timedelta(seconds=int(seconds))
        # Extract hours by dividing total seconds by 3600
        hours = td.seconds // 3600
        # Extract minutes from the remaining seconds after removing hours
        minutes = (td.seconds % 3600) // 60
        # Extract the remaining seconds after removing hours and minutes
        secs = td.seconds % 60
        # Return a formatted string in HH:MM:SS format
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"
    
    # Method to generate Hubstaff-style HTML dashboard
    def generate_html(self, output_file='idle_report.html'):
        """Generate a Hubstaff-style HTML dashboard with metrics and charts"""
        # Calculate total session time since monitoring started
        total_session_time = (datetime.now() - self.session_start).total_seconds()
        # Calculate productive time percentage (active time / total time * 100)
        productive_pct = (self.total_active_time / total_session_time * 100) if total_session_time > 0 else 0
        # Calculate idle time percentage
        idle_pct = (self.total_idle_time / total_session_time * 100) if total_session_time > 0 else 0
        # Calculate average session length if there are idle records
        avg_idle_duration = (sum(r['duration'] for r in self.idle_records) / len(self.idle_records)) if self.idle_records else 0
        # Count total number of idle sessions
        total_idle_sessions = len(self.idle_records)
        
        # Start building the HTML content with modern Hubstaff-style design
        html_content = f"""<!DOCTYPE html>
<!-- HTML5 document type declaration -->
<html lang="en">
<!-- Root HTML element with English language attribute -->
<head>
    <!-- Meta tag for character encoding (UTF-8 for international characters) -->
    <meta charset="UTF-8">
    <!-- Meta tag for responsive design on mobile devices -->
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <!-- Page title that appears in browser tab -->
    <title>Performance Dashboard</title>
    <!-- Meta refresh tag to auto-reload page every 10 seconds -->
    <meta http-equiv="refresh" content="10">
    <!-- Internal CSS styles for the dashboard -->
    <style>
        /* Reset default margin and padding, set modern font */
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        /* Body styling with modern color scheme */
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, sans-serif;
            background-color: #f7f8fa;
            color: #2d3748;
            padding: 20px;
        }}
        /* Header section styling */
        .header {{
            background: white;
            padding: 20px 30px;
            border-radius: 8px;
            margin-bottom: 20px;
            box-shadow: 0 1px 3px rgba(0,0,0,0.1);
        }}
        /* Main title styling */
        .header h1 {{
            font-size: 24px;
            color: #1a202c;
            margin-bottom: 8px;
        }}
        /* Subtitle with timestamp styling */
        .header .subtitle {{
            color: #718096;
            font-size: 14px;
        }}
        /* Grid container for metric cards */
        .metrics-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
            gap: 20px;
            margin-bottom: 20px;
        }}
        /* Individual metric card styling */
        .metric-card {{
            background: white;
            padding: 24px;
            border-radius: 8px;
            box-shadow: 0 1px 3px rgba(0,0,0,0.1);
        }}
        /* Metric card title styling */
        .metric-card h3 {{
            font-size: 13px;
            color: #718096;
            text-transform: uppercase;
            letter-spacing: 0.5px;
            margin-bottom: 12px;
            font-weight: 600;
        }}
        /* Large metric value styling */
        .metric-value {{
            font-size: 36px;
            font-weight: 700;
            color: #1a202c;
            margin-bottom: 8px;
        }}
        /* Metric label/subtitle styling */
        .metric-label {{
            font-size: 14px;
            color: #718096;
        }}
        /* Progress bar container */
        .progress-bar {{
            width: 100%;
            height: 8px;
            background-color: #e2e8f0;
            border-radius: 4px;
            overflow: hidden;
            margin-top: 12px;
        }}
        /* Progress bar fill styling */
        .progress-fill {{
            height: 100%;
            background: linear-gradient(90deg, #48bb78 0%, #38a169 100%);
            transition: width 0.3s ease;
        }}
        /* Idle progress bar fill (orange color) */
        .progress-fill.idle {{
            background: linear-gradient(90deg, #ed8936 0%, #dd6b20 100%);
        }}
        /* Circular gauge container */
        .gauge {{
            position: relative;
            width: 120px;
            height: 120px;
            margin: 20px auto;
        }}
        /* SVG circle styling for gauge background */
        .gauge-circle {{
            transform: rotate(-90deg);
        }}
        /* Gauge background circle */
        .gauge-bg {{
            fill: none;
            stroke: #e2e8f0;
            stroke-width: 8;
        }}
        /* Gauge progress circle */
        .gauge-progress {{
            fill: none;
            stroke: #4299e1;
            stroke-width: 8;
            stroke-linecap: round;
            transition: stroke-dashoffset 0.3s ease;
        }}
        /* Gauge center text styling */
        .gauge-text {{
            position: absolute;
            top: 50%;
            left: 50%;
            transform: translate(-50%, -50%);
            font-size: 24px;
            font-weight: 700;
            color: #1a202c;
        }}
        /* Table container styling */
        .table-container {{
            background: white;
            padding: 24px;
            border-radius: 8px;
            box-shadow: 0 1px 3px rgba(0,0,0,0.1);
            overflow-x: auto;
        }}
        /* Table title styling */
        .table-container h2 {{
            font-size: 18px;
            color: #1a202c;
            margin-bottom: 16px;
        }}
        /* Table styling */
        table {{
            width: 100%;
            border-collapse: collapse;
        }}
        /* Table header styling */
        th {{
            text-align: left;
            padding: 12px;
            background-color: #f7fafc;
            color: #4a5568;
            font-weight: 600;
            font-size: 13px;
            text-transform: uppercase;
            letter-spacing: 0.5px;
            border-bottom: 2px solid #e2e8f0;
        }}
        /* Table cell styling */
        td {{
            padding: 12px;
            border-bottom: 1px solid #e2e8f0;
            color: #2d3748;
        }}
        /* Table row hover effect */
        tr:hover {{
            background-color: #f7fafc;
        }}
        /* Badge styling for session numbers */
        .badge {{
            display: inline-block;
            padding: 4px 8px;
            background-color: #edf2f7;
            color: #4a5568;
            border-radius: 4px;
            font-size: 12px;
            font-weight: 600;
        }}
        /* Screenshot thumbnail styling */
        td img {{
            transition: transform 0.2s ease, box-shadow 0.2s ease;
        }}
        /* Screenshot hover effect */
        td img:hover {{
            transform: scale(1.05);
            box-shadow: 0 4px 12px rgba(0,0,0,0.15);
        }}
        /* Empty state message styling */
        .empty-state {{
            text-align: center;
            padding: 60px 20px;
            color: #a0aec0;
        }}
        /* Empty state icon styling */
        .empty-state-icon {{
            font-size: 48px;
            margin-bottom: 16px;
        }}
    </style>
</head>
<body>
    <!-- Header section with title and timestamp -->
    <div class="header">
        <!-- Main dashboard title -->
        <h1>Performance Dashboard</h1>
        <!-- Subtitle showing current date and time -->
        <div class="subtitle">Updated: {datetime.now().strftime('%B %d, %Y at %I:%M:%S %p')}</div>
    </div>
    
    <!-- Grid of metric cards -->
    <div class="metrics-grid">
        <!-- Active time metric card -->
        <div class="metric-card">
            <!-- Card title -->
            <h3>Active Time</h3>
            <!-- Large metric value showing total active time -->
            <div class="metric-value">{self.format_duration(self.total_active_time)}</div>
            <!-- Metric label -->
            <div class="metric-label">Total productive time</div>
            <!-- Progress bar showing active time percentage -->
            <div class="progress-bar">
                <!-- Progress fill element with dynamic width -->
                <div class="progress-fill" style="width: {productive_pct:.1f}%"></div>
            </div>
        </div>
        
        <!-- Idle time metric card -->
        <div class="metric-card">
            <!-- Card title -->
            <h3>Idle Time</h3>
            <!-- Large metric value showing total idle time -->
            <div class="metric-value">{self.format_duration(self.total_idle_time)}</div>
            <!-- Metric label -->
            <div class="metric-label">Total idle time</div>
            <!-- Progress bar showing idle time percentage (orange) -->
            <div class="progress-bar">
                <!-- Progress fill element with dynamic width and idle styling -->
                <div class="progress-fill idle" style="width: {idle_pct:.1f}%"></div>
            </div>
        </div>
        
        <!-- Productivity percentage metric card with circular gauge -->
        <div class="metric-card">
            <!-- Card title -->
            <h3>Productivity</h3>
            <!-- Circular gauge visualization -->
            <div class="gauge">
                <!-- SVG element for drawing the circular gauge -->
                <svg width="120" height="120" class="gauge-circle">
                    <!-- Background circle (gray) -->
                    <circle class="gauge-bg" cx="60" cy="60" r="52"></circle>
                    <!-- Progress circle (blue) with dynamic stroke-dashoffset -->
                    <circle class="gauge-progress" cx="60" cy="60" r="52" 
                            stroke-dasharray="326.73" 
                            stroke-dashoffset="{326.73 * (1 - productive_pct / 100):.2f}"></circle>
                </svg>
                <!-- Center text showing percentage value -->
                <div class="gauge-text">{productive_pct:.0f}%</div>
            </div>
            <!-- Metric label -->
            <div class="metric-label" style="text-align: center;">Active vs Total Time</div>
        </div>
        
        <!-- Idle sessions count metric card -->
        <div class="metric-card">
            <!-- Card title -->
            <h3>Idle Sessions</h3>
            <!-- Large metric value showing total number of idle sessions -->
            <div class="metric-value">{total_idle_sessions}</div>
            <!-- Metric label showing average session duration -->
            <div class="metric-label">Avg: {self.format_duration(avg_idle_duration)}</div>
        </div>
    </div>
    
    <!-- Table container for idle session details -->
    <div class="table-container">
        <!-- Table title -->
        <h2>Idle Session History</h2>
"""
        
        # Check if there are idle records to display
        if self.idle_records:
            # Add table with idle session data
            html_content += """        <!-- Table element -->
        <table>
            <!-- Table header -->
            <thead>
                <tr>
                    <!-- Column header for session number -->
                    <th>Session</th>
                    <!-- Column header for user -->
                    <th>User</th>
                    <!-- Column header for start time -->
                    <th>Start Time</th>
                    <!-- Column header for end time -->
                    <th>End Time</th>
                    <!-- Column header for duration -->
                    <th>Duration</th>
                    <!-- Column header for screenshot count -->
                    <th>Screenshots</th>
                    <!-- Column header for preview -->
                    <th>Preview</th>
                </tr>
            </thead>
            <!-- Table body -->
            <tbody>
"""
            # Iterate through idle records in reverse order (most recent first)
            for idx, record in enumerate(reversed(self.idle_records)):
                # Get user from record
                user = record.get('user', 'unknown')
                # Format start time as HH:MM:SS
                start_time = record['start'].strftime('%I:%M:%S %p')
                # Format end time as HH:MM:SS
                end_time = record['end'].strftime('%I:%M:%S %p')
                # Format duration as HH:MM:SS
                duration = self.format_duration(record['duration'])
                # Calculate actual session number from original list (stable ID)
                actual_idx = len(self.idle_records) - idx - 1
                session_num = actual_idx + 1
                
                # Get screenshots list (handle both old and new format)
                screenshots = record.get('screenshots', [])
                if not screenshots and 'screenshot' in record:
                    # Old format - single screenshot
                    screenshots = [record['screenshot']] if record['screenshot'] else []
                
                # Count screenshots
                screenshot_count = len(screenshots)
                
                # Create screenshot preview HTML (first screenshot thumbnail)
                if screenshot_count > 0 and os.path.exists(screenshots[0]):
                    first_screenshot = screenshots[0]
                    # Screenshot exists - show thumbnail with click to open gallery
                    screenshot_html = f'''<img src="{first_screenshot}" style="max-width: 120px; max-height: 80px; border-radius: 4px; cursor: pointer; border: 1px solid #e2e8f0;" alt="Screenshot" onclick="openGallery({session_num})" title="Click to view all {screenshot_count} screenshots">'''
                else:
                    # No screenshot - show placeholder
                    screenshot_html = '<span style="color: #a0aec0; font-size: 12px;">No screenshot</span>'
                
                # Create view gallery button if screenshots exist
                gallery_button = ''
                if screenshot_count > 0:
                    gallery_button = f'<button onclick="openGallery({session_num})" style="background: #4CAF50; color: white; border: none; padding: 5px 10px; border-radius: 4px; cursor: pointer; font-size: 12px;">View All ({screenshot_count})</button>'
                
                # Add table row with session data (no data attribute needed - using embedded JS object)
                html_content += f"""                <tr id="session-{session_num}">
                    <!-- Session number badge -->
                    <td><span class="badge">#{session_num}</span></td>
                    <!-- User -->
                    <td>{user}</td>
                    <!-- Start time -->
                    <td>{start_time}</td>
                    <!-- End time -->
                    <td>{end_time}</td>
                    <!-- Duration -->
                    <td>{duration}</td>
                    <!-- Screenshot count with button -->
                    <td style="text-align: center;">{screenshot_count} {gallery_button}</td>
                    <!-- Screenshot preview thumbnail -->
                    <td style="text-align: center;">{screenshot_html}</td>
                </tr>
"""
            
            # Close table body and table
            html_content += """            </tbody>
        </table>
"""
        # Handle case when no idle records exist
        else:
            # Add empty state message
            html_content += """        <!-- Empty state when no data -->
        <div class="empty-state">
            <!-- Icon placeholder -->
            <div class="empty-state-icon">📊</div>
            <!-- Empty state message -->
            <p>No idle sessions recorded yet. Keep working!</p>
        </div>
"""
        
        # Close table container
        html_content += """    </div>
    
    <!-- Modal for screenshot gallery -->
    <div id="galleryModal" style="display: none; position: fixed; top: 0; left: 0; width: 100%; height: 100%; background: rgba(0,0,0,0.9); z-index: 1000; overflow: auto;">
        <div style="position: relative; max-width: 1200px; margin: 20px auto; padding: 20px;">
            <span onclick="closeGallery()" style="position: absolute; top: 10px; right: 30px; color: white; font-size: 40px; font-weight: bold; cursor: pointer; z-index: 1001;">&times;</span>
            <h2 id="galleryTitle" style="color: white; margin-bottom: 20px;">Screenshot Gallery</h2>
            <div id="galleryContent" style="display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 20px;">
                <!-- Screenshots will be loaded here -->
            </div>
        </div>
    </div>
    
    <script>
        // Session screenshot data embedded directly in JavaScript
        const sessionScreenshots = {
"""
        
        # Build JavaScript object with screenshot data for each session
        for idx, record in enumerate(self.idle_records):
            session_num = idx + 1
            screenshots = record.get('screenshots', [])
            if not screenshots and 'screenshot' in record:
                screenshots = [record['screenshot']] if record['screenshot'] else []
            
            # Convert to JSON and add to JavaScript object
            screenshots_json = json.dumps(screenshots)
            html_content += f"            {session_num}: {screenshots_json},\n"
        
        html_content += """        };
        
        function openGallery(sessionNum) {
            const modal = document.getElementById('galleryModal');
            const content = document.getElementById('galleryContent');
            const title = document.getElementById('galleryTitle');
            
            // Get screenshots from embedded data
            const screenshots = sessionScreenshots[sessionNum] || [];
            
            // Clear previous content
            content.innerHTML = '';
            
            // Set title
            title.textContent = 'Session #' + sessionNum + ' - ' + (screenshots ? screenshots.length : 0) + ' Screenshots';
            
            // Add screenshots
            if (screenshots && screenshots.length > 0) {
                screenshots.forEach((screenshot, index) => {
                    const imgContainer = document.createElement('div');
                    imgContainer.style.cssText = 'background: white; padding: 10px; border-radius: 8px; text-align: center;';
                    
                    const img = document.createElement('img');
                    img.src = screenshot;
                    img.style.cssText = 'max-width: 100%; height: auto; border-radius: 4px; cursor: pointer;';
                    img.onclick = function() { window.open(screenshot, '_blank'); };
                    img.title = 'Click to open full size in new tab';
                    
                    const filename = screenshot.split('/').pop();
                    const caption = document.createElement('p');
                    caption.textContent = filename;
                    caption.style.cssText = 'margin-top: 8px; font-size: 12px; color: #666;';
                    
                    imgContainer.appendChild(img);
                    imgContainer.appendChild(caption);
                    content.appendChild(imgContainer);
                });
            } else {
                content.innerHTML = '<p style="color: white; text-align: center;">No screenshots available</p>';
            }
            
            // Show modal
            modal.style.display = 'block';
        }
        
        function closeGallery() {
            document.getElementById('galleryModal').style.display = 'none';
        }
        
        // Close modal when clicking outside
        window.onclick = function(event) {
            const modal = document.getElementById('galleryModal');
            if (event.target == modal) {
                closeGallery();
            }
        }
        
        // Close modal with ESC key
        document.addEventListener('keydown', function(event) {
            if (event.key === 'Escape') {
                closeGallery();
            }
        });
    </script>
</body>
</html>"""
        
        # Open output file in write mode with UTF-8 encoding
        with open(output_file, 'w', encoding='utf-8') as f:
            # Write the complete HTML content to file
            f.write(html_content)
        
        # Get absolute path of the generated file
        abs_path = os.path.abspath(output_file)
        # Return the absolute path
        return abs_path


# Main execution block - only runs when script is executed directly
if __name__ == "__main__":
    # Print welcome message
    print("=== Idle Time Tracker (Cross-Platform) ===\n")
    
    # Read configuration from environment variables (for Docker/microservice deployment)
    check_interval = int(os.getenv('CHECK_INTERVAL', '5'))
    idle_threshold = int(os.getenv('IDLE_THRESHOLD', '60'))
    enable_screenshots = os.getenv('ENABLE_SCREENSHOTS', 'true').lower() in ('true', '1', 'yes')
    screenshot_format = os.getenv('SCREENSHOT_FORMAT', 'png')
    max_screenshots = int(os.getenv('MAX_SCREENSHOTS', '100'))
    screenshot_interval = int(os.getenv('SCREENSHOT_INTERVAL', '20'))
    
    # Create tracker instance with custom parameters
    # check_interval: Check idle status every N seconds
    # idle_threshold: Consider system idle after N seconds of inactivity
    # enable_screenshots: Enable screenshot capture when idle
    # screenshot_interval: Seconds between screenshots during idle
    tracker = IdleTimeTracker(
        check_interval=check_interval, 
        idle_threshold=idle_threshold,
        enable_screenshots=enable_screenshots,
        screenshot_format=screenshot_format,
        max_screenshots=max_screenshots,
        screenshot_interval=screenshot_interval
    )
    
    # Start monitoring indefinitely (until Ctrl+C)
    tracker.monitor_idle_time()
    
    # Print final completion message
    print("\nDone! Check 'idle_report.html' for the final dashboard.")
