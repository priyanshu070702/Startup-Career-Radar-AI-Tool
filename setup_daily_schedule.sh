#!/bin/bash
set -e

APP_DIR="$(cd "$(dirname "$0")" && pwd)"
PLIST_NAME="com.priyanshu.startupcareerradar.plist"
PLIST_PATH="$HOME/Library/LaunchAgents/$PLIST_NAME"
PYTHON_BIN="$(command -v python3)"

mkdir -p "$HOME/Library/LaunchAgents" "$APP_DIR/data"

cat > "$PLIST_PATH" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.priyanshu.startupcareerradar</string>
    <key>ProgramArguments</key>
    <array>
        <string>$PYTHON_BIN</string>
        <string>$APP_DIR/run_daily.py</string>
        <string>--send-email</string>
        <string>--sync-imap</string>
    </array>
    <key>WorkingDirectory</key>
    <string>$APP_DIR</string>
    <key>StartCalendarInterval</key>
    <dict>
        <key>Hour</key>
        <integer>8</integer>
        <key>Minute</key>
        <integer>30</integer>
    </dict>
    <key>StandardOutPath</key>
    <string>$APP_DIR/data/daily_radar.log</string>
    <key>StandardErrorPath</key>
    <string>$APP_DIR/data/daily_radar_err.log</string>
</dict>
</plist>
EOF

launchctl unload "$PLIST_PATH" 2>/dev/null || true
launchctl load "$PLIST_PATH"
echo "✅ Installed & loaded daily 8:30 AM LaunchAgent: $PLIST_PATH"
echo "📧 Sends daily morning email digest + syncs new Gmail drafts automatically."
