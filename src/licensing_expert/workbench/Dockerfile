FROM mcr.microsoft.com/playwright/python:v1.42.0-jammy

# Set up environment variables
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    DEBIAN_FRONTEND=noninteractive

# Update and install basic dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    tini \
    curl \
    vim \
    nano \
    jq \
    ghostscript \
    tesseract-ocr \
    git \
 && rm -rf /var/lib/apt/lists/*

# Install Common Python Packages for the agents
# pdfplumber, pandas, requests are typical for our sandbox
COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt

# Set up the workspace directory
WORKDIR /workspace

# Use Tini to handle signals properly for a persistent background container
ENTRYPOINT ["/usr/bin/tini", "--"]

# By default, run an infinite sleep loop so the container stays alive in the background
CMD ["sleep", "infinity"]
