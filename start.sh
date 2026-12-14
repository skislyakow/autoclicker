#!/usr/bin/env bash
set -euo pipefail

export DISPLAY=:99

# pyautogui expects an X authority file to exist.
touch /root/.Xauthority
chmod 600 /root/.Xauthority

echo "Запускаю Xvfb..."
Xvfb :99 -screen 0 "${XVFB_SCREEN:-1280x720x24}" -ac &
sleep 3

echo "Запускаю fluxbox..."
fluxbox &
sleep 3

echo "Запускаю x11vnc..."
x11vnc -display :99 -forever -nopw -listen 0.0.0.0 -xkb -cursor arrow &
sleep 3

echo "Запускаю Firefox..."
firefox &
sleep 10

echo "Запускаю бота..."
# exec keeps the container alive exactly as long as the bot runs, so a crash
# is visible and can be restarted by Docker's restart policy.
exec python3 -m app.main
