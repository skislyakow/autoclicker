FROM python:3.12-slim-bookworm

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    DISPLAY=:99

# Virtual display, window manager, VNC and a browser for pyautogui automation.
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        xvfb \
        fluxbox \
        x11vnc \
        xterm \
        firefox-esr \
        tesseract-ocr \
        xauth \
        libgl1 \
        libglib2.0-0 \
        libxext6 \
        libxrender1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
RUN chmod +x start.sh

# VNC for observing/debugging the automated desktop.
EXPOSE 5900

CMD ["./start.sh"]
