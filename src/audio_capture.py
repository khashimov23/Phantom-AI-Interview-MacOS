import wave
import numpy as np
import sounddevice as sd
from src.utils import show_toast

# Audio settings
SAMPLE_RATE = 44100  # CD quality
DURATION = 10  # Seconds to record
OUTPUT_FILE = "temp_audio.wav"

# Default Config
DEFAULT_CONFIG = {
    "input_device": None,
    "channels": 1,
    "last_index": -1,
}


def pick_default_input_device():
    """Auto-select MacBook Pro Microphone if available, else first input device."""
    devices = sd.query_devices()
    input_devices = [
        (i, dev) for i, dev in enumerate(devices) if dev["max_input_channels"] > 0
    ]

    if not input_devices:
        print("❌ No input devices found!")
        return None

    # Prefer built-in Mac mic if available
    for i, dev in input_devices:
        if "MacBook Pro Microphone" in dev["name"]:
            DEFAULT_CONFIG["input_device"] = i
            DEFAULT_CONFIG["channels"] = dev["max_input_channels"]
            print(f"[🎤] Default input: {dev['name']} (Channels: {DEFAULT_CONFIG['channels']})")
            show_toast(f"[🎤] Default input: {dev['name']}")
            return i

    # Otherwise pick the first available input
    i, dev = input_devices[0]
    DEFAULT_CONFIG["input_device"] = i
    DEFAULT_CONFIG["channels"] = dev["max_input_channels"]
    print(f"[🎤] Default input: {dev['name']} (Channels: {DEFAULT_CONFIG['channels']})")
    show_toast(f"[🎤] Default input: {dev['name']}")
    return i


def list_audio_devices():
    """Lists available input devices."""
    devices = sd.query_devices()
    print("\n[🎤] Available Recording Devices:\n")
    for i, dev in enumerate(devices):
        if dev["max_input_channels"] > 0:
            print(f"[{i}] {dev['name']} (Channels: {dev['max_input_channels']})")
    print("\n")


def switch_audio_source():
    """Switch between different recording sources dynamically."""
    devices = sd.query_devices()
    input_devices = [
        (i, dev) for i, dev in enumerate(devices) if dev["max_input_channels"] >= 1
    ]

    if not input_devices:
        print("❌ No input devices found!")
        return

    last_index = DEFAULT_CONFIG.get("last_index", -1)
    next_index = (last_index + 1) % len(input_devices)
    device_index, device_info = input_devices[next_index]

    DEFAULT_CONFIG["input_device"] = device_index
    DEFAULT_CONFIG["channels"] = device_info["max_input_channels"]
    DEFAULT_CONFIG["last_index"] = next_index

    print(f"\n🔄 Switched to: {device_info['name']} (Channels: {DEFAULT_CONFIG['channels']})")
    show_toast(f"\n🔄 Switched to: {device_info['name']} (Channels: {DEFAULT_CONFIG['channels']})")


def record_audio(duration=DURATION, filename=OUTPUT_FILE):
    """Records audio from the selected source and saves it."""
    if DEFAULT_CONFIG["input_device"] is None:
        pick_default_input_device()

    input_device = DEFAULT_CONFIG["input_device"]
    channels = DEFAULT_CONFIG["channels"]

    print(f"[🎙] Recording from: {sd.query_devices(input_device)['name']}")
    show_toast(f"[🎙] Recording from: {sd.query_devices(input_device)['name']}")

    audio_data = sd.rec(
        int(duration * SAMPLE_RATE),
        samplerate=SAMPLE_RATE,
        channels=channels,
        dtype=np.int16,
        device=input_device,
    )
    sd.wait()

    with wave.open(filename, "wb") as wf:
        wf.setnchannels(channels)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(audio_data.tobytes())

    print(f"[✅] Audio saved: {filename}")
    show_toast(f"[✅] Audio saved: {filename}")


if __name__ == "__main__":
    list_audio_devices()
    pick_default_input_device()
    record_audio()
