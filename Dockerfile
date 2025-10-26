# Use Python 3.8 as base image
FROM python:3.8-slim

# Set timezone to Europe/Berlin as required by the application
ENV TZ=Europe/Berlin
RUN ln -snf /usr/share/zoneinfo/$TZ /etc/localtime && echo $TZ > /etc/timezone

# Set working directory
WORKDIR /app

# Install build dependencies for psutil and other packages
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    python3-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements file
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application files
COPY . .

# Create data directory for persistence
RUN mkdir -p /root/.dstimer

# Expose port 5000
EXPOSE 5000

# Run the application with host 0.0.0.0 to accept external connections
# Use --allow-root since Docker containers run as root by default
CMD ["python", "dstimer_server.py", "--host", "0.0.0.0", "--port", "5000", "--allow-root"]
