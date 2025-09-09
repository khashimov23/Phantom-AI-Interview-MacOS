import configparser
import os
import threading
import platform

from src.ai_model import reanalyze, repeat_last_response, stop_playback
from src.audio_capture import (
    list_audio_devices,
    record_audio,
    switch_audio_source,
    pick_default_input_device,
)
from src.audio_transcribe import transcribe_audio
from src.clipboard_ai import process_clipboard
from src.realtime_transcriber import start_transcription, stop_transcription
from src.stealth_ocr import stealth_ocr
from src.utils import show_toast, start_typing, stop_typing, toggle_notification

HOTKEYS = configparser.ConfigParser()
HOTKEYS.read("./config/config.ini")

USE_PYNPUT = platform.system() == "Darwin"

if USE_PYNPUT:
    from pynput import keyboard
else:
    import keyboard


def on_hotkey(action):
    if action == "listen":
        print("[🎤] Starting one-shot recording...")
        show_toast("[🎤] Starting one-shot recording...")
        record_audio(); transcribe_audio()
    elif action == "real_time":
        print("[🎧] Starting real-time transcription...")
        show_toast("[🎧] Starting real-time transcription...")
        start_transcription()
    elif action == "stop_real_time":
        stop_transcription()
    elif action == "repeat_last_response":
        print("[🔄] Repeating last response...")
        show_toast("[🔄] Repeating last response...")
        repeat_last_response()
    elif action == "stop_response_playback":
        print("[🎙] Stop AI response...")
        show_toast("[🎙] Stop AI response...")
        stop_playback()
    elif action == "reanalyze":
        print("[🔁] Reanalyzing last prompt...")
        show_toast("[🔁] Reanalyzing last prompt...")
        reanalyze()
    elif action == "switch_input_source":
        switch_audio_source()
    elif action == "toggle_notification":
        toggle_notification()
    elif action == "stealth_ocr":
        stealth_ocr()
    elif action == "simulate_typing":
        start_typing()
    elif action == "stop_typing":
        stop_typing()
    elif action == "process_clipboard":
        process_clipboard()
    elif action == "test_hotkey":
        print("[TEST] Hotkey handler fired ✅")
        show_toast("[TEST] Hotkey handler fired ✅")
    elif action == "kill":
        print("[⚠] Exiting safely...")
        show_toast("[⚠] Exiting safely...")
        os._exit(0)


def make_handler(act):
    """Wrap each hotkey action in its own thread."""
    return lambda: threading.Thread(target=on_hotkey, args=(act,)).start()


def _normalize_combo_for_pynput(key_combo: str) -> str:
    """Convert config combos like 'cmd+alt+l' to pynput format '<cmd>+<alt>+l'."""
    token_map = {
        "cmd": "cmd",
        "command": "cmd",
        "win": "cmd",
        "meta": "cmd",
        "alt": "alt",
        "option": "alt",
        "ctrl": "ctrl",
        "control": "ctrl",
        "shift": "shift",
    }

    parts = []
    for tok in key_combo.lower().split("+"):
        t = tok.strip()
        if t in token_map:
            parts.append(f"<{token_map[t]}>")
        else:
            # Leave regular keys (e.g., letters) as-is
            parts.append(t)
    return "+".join(parts)


def _pretty_combo_for_display(key_combo: str) -> str:
    """Return a human-friendly key combo string for the current platform.

    Examples (macOS): 'cmd+alt+l' -> '⌘ + ⌥ + L'
              (Win/Linux): 'ctrl+alt+l' -> 'Ctrl + Alt + L'
    """
    is_macos = platform.system() == "Darwin"
    mac_map = {"cmd": "⌘", "command": "⌘", "win": "⌘", "meta": "⌘", "alt": "⌥", "option": "⌥", "ctrl": "⌃", "control": "⌃", "shift": "⇧"}
    other_map = {"cmd": "Ctrl", "command": "Ctrl", "win": "Win", "meta": "Meta", "alt": "Alt", "option": "Alt", "ctrl": "Ctrl", "control": "Ctrl", "shift": "Shift"}

    parts = []
    for tok in key_combo.split("+"):
        t = tok.strip()
        if is_macos:
            sym = mac_map.get(t.lower())
            parts.append(sym if sym else t.upper())
        else:
            sym = other_map.get(t.lower())
            # Keep letters upper-case for readability
            parts.append(sym if sym else t.upper())
    return " + ".join(parts)


ACTION_LABELS = {
    "listen": "One-shot record + transcribe",
    "real_time": "Start real-time transcription",
    "stop_real_time": "Stop real-time transcription",
    "reanalyze": "Reanalyze last prompt",
    "switch_input_source": "Cycle input device",
    "repeat_last_response": "Repeat last response",
    "stop_response_playback": "Stop response playback",
    "toggle_notification": "Toggle notifications",
    "stealth_ocr": "Stealth OCR screenshot",
    "process_clipboard": "Process clipboard with AI",
    "simulate_typing": "Type clipboard",
    "stop_typing": "Stop typing",
    "kill": "Quit Phantom",
    "test_hotkey": "Test hotkey",
}


def print_hotkey_cheatsheet():
    """Print a clean table of actions and their hotkeys."""
    if "HOTKEYS" not in HOTKEYS:
        return

    rows = []
    for action, combo in HOTKEYS["HOTKEYS"].items():
        label = ACTION_LABELS.get(action, action.replace("_", " ").title())
        human = _pretty_combo_for_display(combo)
        rows.append((label, human))

    # Sort by label for consistency
    rows.sort(key=lambda r: r[0].lower())

    # Compute column widths
    action_w = max([len("Action")] + [len(r[0]) for r in rows])
    key_w = max([len("Hotkey")] + [len(r[1]) for r in rows])

    def line(ch: str = "-"):
        return "+" + ch * (action_w + 2) + "+" + ch * (key_w + 2) + "+"

    print("\n[⌨] Hotkey Cheat Sheet")
    print(line("="))
    print(f"| {'Action'.ljust(action_w)} | {'Hotkey'.ljust(key_w)} |")
    print(line())
    for label, human in rows:
        print(f"| {label.ljust(action_w)} | {human.ljust(key_w)} |")
    print(line("="))
    print("Tip: grant Accessibility & Input Monitoring to your terminal if hotkeys don’t trigger.\n")


def register_hotkeys():
    # Show audio devices and try to select a sensible default (mac mic if present)
    list_audio_devices()
    try:
        pick_default_input_device()
    except Exception:
        pass
    # Print cheat sheet so users see all bindings up front
    print_hotkey_cheatsheet()

    if USE_PYNPUT:
        hotkeys_map = {}
        # On macOS, Option (Alt) modifies letter characters (e.g., r→®),
        # which prevents pynput's string spec from matching. We bind both.
        alt_char_map = {
            "a": "å", "c": "ç", "h": "˙", "i": "ˆ", "l": "¬", "n": "˜",
            "o": "ø", "p": "∏", "q": "œ", "r": "®", "s": "ß", "t": "†",
            "x": "≈", "z": "Ω",
        }
        for action, key_combo in HOTKEYS["HOTKEYS"].items():
            combo = _normalize_combo_for_pynput(key_combo)
            hotkeys_map[combo] = make_handler(action)

            # If combo includes <alt> and ends with a simple character, also bind the Option-modified char.
            parts = combo.split("+")
            if any(p == "<alt>" for p in parts) and parts and not parts[-1].startswith("<"):
                key = parts[-1]
                if key in alt_char_map:
                    alt_parts = parts[:-1] + [alt_char_map[key]]
                    alt_combo = "+".join(alt_parts)
                    hotkeys_map[alt_combo] = make_handler(action)

        print("[✅] Hotkeys registered (pynput, macOS). Listening for Cmd+Alt combos...")
        print("[ℹ] If hotkeys do nothing: allow Terminal/iTerm in System Settings → Privacy & Security → Accessibility and Input Monitoring, then restart Terminal.")
        with keyboard.GlobalHotKeys(hotkeys_map) as listener:
            listener.join()   # 👈 blocks and keeps script alive

    else:
        for action, key_combo in HOTKEYS["HOTKEYS"].items():
            keyboard.add_hotkey(key_combo, lambda act=action: on_hotkey(act))
        print("[✅] Hotkeys registered (keyboard, Windows/Linux).")
        show_toast("[✅] Hotkeys registered! Listening...")
        keyboard.wait()


if __name__ == "__main__":
    register_hotkeys()
