"""
Teams Mute Tray App
- System tray icon: Green (unmuted) / Red (muted)
- AirPods play/pause button toggles mute in Microsoft Teams
- Uses Teams Local API (WebSocket) directly, no AutoHotkey needed
- Requires: pip install websocket-client pystray pillow pynput
"""

import websocket
import json
import os
import time
import threading
import logging

import pystray
from PIL import Image, ImageDraw
from pynput import keyboard

# ---------------------------------------------------------------------------
# PATHS & LOGGING
# ---------------------------------------------------------------------------
script_dir = os.path.dirname(os.path.abspath(__file__))
TOKEN_FILE  = os.path.join(script_dir, "teams_token.txt")
LOG_FILE    = os.path.join(script_dir, "teams_mute_tray.log")

logging.basicConfig(
    filename=LOG_FILE,
    level=logging.INFO,
    format="%(asctime)s  %(levelname)s  %(message)s",
)
log = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# TEAMS API
# ---------------------------------------------------------------------------
URL_TEMPLATE = (
    "ws://127.0.0.1:8124/"
    "?manufacturer=Python"
    "&device=PC"
    "&app=MuteTray"
    "&app-version=1.0"
    "&protocol-version=2.0.0"
    "&token={token}"
)

# ---------------------------------------------------------------------------
# GLOBAL STATE
# ---------------------------------------------------------------------------
muted: bool = False
tray_icon = None
ws_app: websocket.WebSocketApp | None = None
_ws_lock = threading.Lock()
_connected = False


# ---------------------------------------------------------------------------
# TOKEN HELPERS
# ---------------------------------------------------------------------------
def load_token() -> str:
    if os.path.exists(TOKEN_FILE):
        try:
            return open(TOKEN_FILE).read().strip()
        except Exception:
            pass
    return ""


def save_token(token: str) -> None:
    try:
        with open(TOKEN_FILE, "w") as f:
            f.write(token)
            f.flush()
            os.fsync(f.fileno())
        log.info("Token saved.")
    except Exception as e:
        log.error(f"Failed to save token: {e}")


# ---------------------------------------------------------------------------
# ICON DRAWING
# ---------------------------------------------------------------------------
ICON_SIZE = 64

def _make_circle_icon(color: str) -> Image.Image:
    img = Image.new("RGBA", (ICON_SIZE, ICON_SIZE), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    margin = 6
    draw.ellipse(
        [margin, margin, ICON_SIZE - margin, ICON_SIZE - margin],
        fill=color,
    )
    cx = ICON_SIZE // 2
    draw.rectangle([cx - 6, 16, cx + 6, 36], fill="white")
    draw.ellipse([cx - 6, 28, cx + 6, 42], fill="white")
    draw.rectangle([cx - 1, 40, cx + 1, 50], fill="white")
    draw.rectangle([cx - 7, 49, cx + 7, 51], fill="white")

    if color == "#cc0000":
        draw.line([14, 14, ICON_SIZE - 14, ICON_SIZE - 14], fill="white", width=5)

    return img


GREEN_ICON = _make_circle_icon("#22aa44")
RED_ICON   = _make_circle_icon("#cc0000")


def _refresh_tray_icon() -> None:
    if tray_icon is None:
        return
    tray_icon.icon  = RED_ICON if muted else GREEN_ICON
    tray_icon.title = "Teams: MUTED" if muted else "Teams: Unmuted"


# ---------------------------------------------------------------------------
# WEBSOCKET HANDLERS
# ---------------------------------------------------------------------------
def _on_open(ws) -> None:
    global _connected
    _connected = True
    log.info("WebSocket connected to Teams.")
    if tray_icon:
        tray_icon.title = "Teams: Connected"


def _on_message(ws, message: str) -> None:
    global muted
    try:
        data = json.loads(message)
        log.debug(f"Message: {data}")

        if "tokenRefresh" in data:
            save_token(data["tokenRefresh"])

        if "meetingUpdate" in data:
            meeting = data["meetingUpdate"]
            if "meetingState" in meeting:
                muted = meeting["meetingState"].get("isMuted", muted)
                log.info(f"Mute state updated → muted={muted}")
                _refresh_tray_icon()

    except Exception as e:
        log.error(f"Error parsing message: {e}")


def _on_error(ws, error) -> None:
    global _connected
    _connected = False
    err_str = str(error)
    if err_str and "NoneType" not in err_str:
        log.error(f"WebSocket error: {error}")
    if tray_icon:
        tray_icon.title = "Teams: Disconnected ⚠️"


def _on_close(ws, code, msg) -> None:
    global _connected
    _connected = False
    log.info(f"WebSocket closed: {code} {msg}")
    if tray_icon:
        tray_icon.title = "Teams: Disconnected — retrying…"
    threading.Thread(target=_reconnect_loop, daemon=True).start()


# ---------------------------------------------------------------------------
# CONNECTION MANAGEMENT
# ---------------------------------------------------------------------------
def _start_ws() -> None:
    global ws_app
    token  = load_token()
    url    = URL_TEMPLATE.format(token=token)
    ws_app = websocket.WebSocketApp(
        url,
        on_open=_on_open,
        on_message=_on_message,
        on_error=_on_error,
        on_close=_on_close,
    )
    log.info(f"Connecting to Teams…")
    ws_app.run_forever()


def _reconnect_loop() -> None:
    time.sleep(5)
    log.info("Attempting reconnect…")
    _start_ws()


def start_ws_thread() -> None:
    threading.Thread(target=_start_ws, daemon=True, name="ws-thread").start()


# ---------------------------------------------------------------------------
# MUTE TOGGLE
# ---------------------------------------------------------------------------
def toggle_mute() -> None:
    if not _connected or ws_app is None:
        log.warning("Toggle requested but not connected to Teams.")
        return

    with _ws_lock:
        payload = {
            "action": "toggle-mute",
            "parameters": {},
            "requestId": int(time.time()),
        }
        try:
            ws_app.send(json.dumps(payload))
            log.info("toggle-mute sent")
        except Exception as e:
            log.error(f"Failed to send toggle: {e}")


# ---------------------------------------------------------------------------
# MEDIA KEY LISTENER (pynput)
# ---------------------------------------------------------------------------
def _setup_hotkey() -> None:
    """
    Listen globally for the media play/pause key using pynput.
    pynput handles special/media keys much more reliably than keyboard lib.
    """
    def on_press(key):
        try:
            if key == keyboard.Key.media_play_pause:
                log.info("Play/pause media key detected → toggling mute")
                toggle_mute()
        except Exception as e:
            log.error(f"Hotkey handler error: {e}")

    listener = keyboard.Listener(on_press=on_press)
    listener.daemon = True
    listener.start()
    log.info("pynput media key listener started (media_play_pause)")


# ---------------------------------------------------------------------------
# TRAY MENU
# ---------------------------------------------------------------------------
def _build_menu() -> pystray.Menu:
    return pystray.Menu(
        pystray.MenuItem("Toggle Mute", lambda icon, item: toggle_mute(), default=True),
        pystray.MenuItem(
            "Reconnect to Teams",
            lambda icon, item: threading.Thread(target=_start_ws, daemon=True).start(),
        ),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("Quit", _quit),
    )


def _quit(icon: pystray.Icon, item) -> None:
    log.info("Quit requested.")
    icon.stop()
    os._exit(0)


# ---------------------------------------------------------------------------
# ENTRY POINT
# ---------------------------------------------------------------------------
def main() -> None:
    global tray_icon

    log.info("=== Teams Mute Tray starting ===")

    start_ws_thread()
    _setup_hotkey()

    tray_icon = pystray.Icon(
        name="teams_mute",
        icon=GREEN_ICON,
        title="Teams: Connecting…",
        menu=_build_menu(),
    )
    tray_icon.run()


if __name__ == "__main__":
    main()