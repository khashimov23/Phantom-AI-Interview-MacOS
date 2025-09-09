import threading
from typing import Optional

import ollama
import pyperclip
import pyttsx3
import requests

from src.utils import show_toast

# Global Variables
tts_engine = None
last_response = ""  # Stores the last AI response
last_question = ""
is_speaking = False  # Tracks if TTS is playing
stop_flag = False  # Flag to stop playback safely
speech_lock = threading.Lock()  # Ensure only one thread runs at a time

OLLAMA_URL = "http://localhost:11434/api/generate"
OLLAMA_TAGS_URL = "http://localhost:11434/api/tags"
_ollama_down_until = 0.0  # monotonic timestamp until which we suppress calls
_OLLAMA_COOLDOWN_SEC = 15.0


def _ollama_available() -> bool:
    """Check if Ollama is reachable; apply cooldown on failures."""
    global _ollama_down_until
    now = threading.get_native_id()  # dummy to ensure threading imported; real time below
    import time as _t
    now = _t.monotonic()
    if now < _ollama_down_until:
        return False
    try:
        requests.get(OLLAMA_TAGS_URL, timeout=1.0)
        return True
    except requests.exceptions.RequestException:
        _ollama_down_until = now + _OLLAMA_COOLDOWN_SEC
        print("[❌] Ollama not reachable at localhost:11434. Skipping for a bit.")
        show_toast("Ollama not running. Start with 'ollama serve'.")
        return False


def _call_ollama_generate(prompt: str, timeout_sec: float = 30.0) -> Optional[str]:
    """Call Ollama generate endpoint with timeout; return text or None on error."""
    if not _ollama_available():
        return None
    payload = {"model": "tinyllama", "prompt": prompt, "stream": False}
    try:
        resp = requests.post(OLLAMA_URL, json=payload, timeout=timeout_sec)
    except requests.exceptions.RequestException as e:
        print(f"[❌] Ollama request failed: {e}")
        show_toast("Ollama request failed. Is Ollama running?")
        return None

    if resp.status_code != 200:
        print(f"[❌] Ollama error {resp.status_code}: {resp.text}")
        show_toast(f"Ollama error {resp.status_code}")
        return None

    try:
        data = resp.json()
        return data.get("response", "").strip()
    except ValueError:
        print("[❌] Invalid JSON from Ollama")
        show_toast("Invalid response from Ollama")
        return None


def process_via_api(text):
    global last_question
    last_question = text

    generated_text = _call_ollama_generate(f"Answer briefly: {text}")
    if not generated_text:
        return

    print("Generated Text:", generated_text)
    show_toast("Generated Text ready")
    play_response(generated_text)


def process_transcription(text):
    """Sends transcribed text to Ollama's model and plays the response."""
    print(f"text : {text}")
    if text.strip() == "":
        return

    global last_response
    global last_question

    stop_playback()

    last_question = text

    print("[🤖] Generating AI response...")
    show_toast("[🤖] Generating AI response...")

    # Use HTTP API with timeout to avoid indefinite hangs
    generated = _call_ollama_generate(f"Answer briefly: {text}")
    if not generated:
        return

    last_response = generated
    print(f"[🤖] AI Response: {last_response}")
    show_toast("[🤖] AI response ready")
    play_response(last_response)
    pyperclip.copy(last_response)  # Copies text to clipboard


def play_response(text):
    """Converts AI response to speech and plays it in a separate thread."""
    global is_speaking, stop_flag, tts_engine

    tts_engine = pyttsx3.init()

    def speak():
        global is_speaking, stop_flag
        with speech_lock:  # Prevent multiple threads from running `runAndWait()`

            is_speaking = True
            stop_flag = False

            tts_engine.say(text)
            tts_engine.runAndWait()  # Ensures safe execution

            is_speaking = False

    if is_speaking:  # Avoid overlapping speech threads
        print("[⚠] Already speaking, wait...")
        show_toast("[⚠] Already speaking, wait...")
        return

    threading.Thread(target=speak, daemon=True).start()


def stop_playback():
    """Stops TTS playback."""
    global is_speaking, stop_flag, tts_engine
    if is_speaking and tts_engine is not None:
        stop_flag = True  # Set flag to stop playback
        try:
            tts_engine.stop()
        except Exception:
            pass
        # Avoid calling endLoop unless a manual loop was started
        is_speaking = False
        print("[⏹] Playback stopped!")
        show_toast("[⏹] Playback stopped!")


def repeat_last_response():
    """Replays the last AI response."""
    global last_response
    if last_response:
        print("[🔄] Repeating last response...")
        show_toast("[🔄] Repeating last response...")
        play_response(last_response)


def reanalyze():
    global last_response
    global last_question

    prompt_template = "Rethink over my question : {last_question} , -- last provided response was not acceptable : {last_response}"
    print("[🤖] Generating AI response...")
    show_toast("[🤖] Generating AI response...")

    response = ollama.chat(
        model="tinyllama", messages=[{"role": "user", "content": prompt_template}]
    )
    last_response = response["message"]["content"].strip()

    print(f"[🤖] AI Response: {last_response}")
    show_toast(f"[🤖] AI Response: {last_response}")
    play_response(last_response)
