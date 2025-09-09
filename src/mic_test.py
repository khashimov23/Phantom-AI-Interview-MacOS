import sounddevice as sd
import numpy as np

SAMPLE_RATE = 16000  # standard speech rate
DURATION = 5         # seconds

def test_microphone():
    print("[🎤] Listing available input devices...\n")
    devices = sd.query_devices()
    for i, dev in enumerate(devices):
        if dev["max_input_channels"] > 0:
            print(f"[{i}] {dev['name']} (Channels: {dev['max_input_channels']})")

    print("\n[🎙] Recording 5 seconds from default mic...")
    try:
        audio = sd.rec(
            int(DURATION * SAMPLE_RATE),
            samplerate=SAMPLE_RATE,
            channels=1,
            dtype=np.int16
        )
        sd.wait()

        rms = np.sqrt(np.mean(audio.astype(np.float32) ** 2))
        print(f"[✅] Mic test complete. RMS volume: {rms:.2f}")
        if rms < 50:
            print("⚠️ Very low volume — check if the right mic is selected.")
    except Exception as e:
        print(f"[❌] Failed to record audio: {e}")

if __name__ == "__main__":
    test_microphone()
