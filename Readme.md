# Teams Mute Anywhere

A lightweight Windows system tray app that shows your Microsoft Teams mute status at a glance and lets you toggle mute with your AirPods (or any headset) play/pause button — no AutoHotkey required.

---

## Features

- 🟢 **Green icon** — microphone is live
- 🔴 **Red icon** — microphone is muted
- 🎧 **Play/pause media key** toggles your Teams mute from anywhere
- 🔄 **Auto-reconnects** if Teams restarts or the connection drops
- 🪶 Tiny footprint — runs silently in the background with no console window

---

## Requirements

- Windows 10/11
- Microsoft Teams (classic or new) with the **Local API / third-party device control** enabled
- Python 3.10+ (only needed if not using the `.bat` launcher)

---

## Setup

### 1. Enable the Teams Local API

In Teams, go to **Settings → Privacy** and turn on **"Allow API access for third-party apps"** (exact wording may vary by Teams version). Teams will begin listening on `ws://127.0.0.1:8124`.

### 2. Clone or download this repo

```
git clone https://github.com/yourname/teams-mute-tray.git
cd teams-mute-tray
```

### 3. Run the app

Double-click **`run.bat`**.

On first launch it will:

1. Create a Python virtual environment (`.venv`)
2. Install the required dependencies
3. Start the tray app (no console window)

On subsequent launches it starts instantly.

---

## Usage

| Action                  | Result                                |
| ----------------------- | ------------------------------------- |
| Play/pause media key    | Toggle Teams mute                     |
| Left-click tray icon    | Toggle Teams mute                     |
| Right-click → Reconnect | Manually reconnect to Teams WebSocket |
| Right-click → Quit      | Exit the app                          |

### First connection

The first time you connect, Teams will show a pairing prompt. Accept it. A token will be saved to `teams_token.txt` in the app directory and reused on future launches.

---

## Files

| File                  | Description                                      |
| --------------------- | ------------------------------------------------ |
| `teams_mute_tray.py`  | Main application                                 |
| `run.bat`             | One-click launcher (sets up venv, installs deps) |
| `teams_token.txt`     | Auto-generated Teams API token (do not share)    |
| `teams_mute_tray.log` | Auto-generated log file for debugging            |

---

## Dependencies

Installed automatically by `run.bat`:

- [`websocket-client`](https://pypi.org/project/websocket-client/) — Teams WebSocket communication
- [`pystray`](https://pypi.org/project/pystray/) — system tray icon
- [`Pillow`](https://pypi.org/project/Pillow/) — icon rendering
- [`pynput`](https://pypi.org/project/pynput/) — global media key listener

---

## Troubleshooting

**Icon stays grey / "Connecting…"**

- Make sure Teams is running and the Local API is enabled in settings.
- Try right-clicking the tray icon and selecting **Reconnect to Teams**.

**Play/pause key not working**

- Some keyboards or Bluetooth devices send media keys differently. Check `teams_mute_tray.log` to see if keypresses are being detected.
- The key must be a true media key (`media_play_pause`), not a remapped shortcut.

**Teams shows a pairing prompt every launch**

- Delete `teams_token.txt` and reconnect to re-pair cleanly.

Check `teams_mute_tray.log` for detailed connection and error information.

---

Thanks to [Russell-KV4S](https://github.com/Russell-KV4S/teams-local-mute) for showing the websocket implementation.
