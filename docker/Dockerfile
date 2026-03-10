FROM python:3.12-slim

# System dependencies (including Playwright browser deps)
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libpq-dev \
    cron \
    # Playwright Chromium dependencies
    libnss3 \
    libnspr4 \
    libatk1.0-0 \
    libatk-bridge2.0-0 \
    libcups2 \
    libdrm2 \
    libdbus-1-3 \
    libxkbcommon0 \
    libatspi2.0-0 \
    libxcomposite1 \
    libxdamage1 \
    libxfixes3 \
    libxrandr2 \
    libgbm1 \
    libpango-1.0-0 \
    libcairo2 \
    libasound2 \
    libwayland-client0 \
    wget \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Install Playwright browsers
RUN playwright install chromium

# Copy project
COPY . .

# Create crontab for automated scraping (every 12 hours)
RUN echo "0 */12 * * * cd /app && python scripts/run_scraper.py --all >> /var/log/cestaradar-cron.log 2>&1" > /etc/cron.d/cestaradar \
    && chmod 0644 /etc/cron.d/cestaradar \
    && crontab /etc/cron.d/cestaradar \
    && touch /var/log/cestaradar-cron.log

# Default command (overridden per service in docker-compose)
CMD ["python", "-m", "uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]
