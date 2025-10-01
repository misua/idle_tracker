# Use Python 3.10 slim image as base
FROM python:3.10-slim

# Set working directory
WORKDIR /app

# Install system dependencies for X11, screenshot capture, and idle detection
RUN apt-get update && apt-get install -y \
    xprintidle \
    x11-utils \
    libx11-dev \
    libxss-dev \
    libxext-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements file
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application files
COPY idle_tracker.py .

# Create directories for output
RUN mkdir -p screenshots

# Expose port for the HTML dashboard
EXPOSE 8080

# Set environment variables
ENV PYTHONUNBUFFERED=1
ENV DISPLAY=:0

# Health check - verify the HTML report exists
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD test -f /app/idle_report.html || exit 1

# Default command - run the idle tracker
CMD ["python3", "idle_tracker.py"]
