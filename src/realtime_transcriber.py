import json
import queue
import threading
import time
import audioop
import sounddevice as sd
import vosk
from src.ai_model import process_transcription
from src.utils import show_toast
from src.audio_capture import DEFAULT_CONFIG, pick_default_input_device

# Vosk Model Path
VOSK_MODEL_PATH = "./vosk-model-en-in-0.5/vosk-model-small-en-us-0.15"
model = None  # don’t load immediately

def get_model():
    global model
    if model is None:
        print("[⏳] Loading Vosk model...")
        model = vosk.Model(VOSK_MODEL_PATH)
        print("[✅] Vosk model loaded.")
    return model


# Queue to store audio data
audio_queue = queue.Queue()
stop_listening = threading.Event()

# Simple end-of-speech debouncing using RMS and timing
VOICE_RMS_THRESHOLD = 100  # lower to better track quiet speech
END_OF_SPEECH_DEBOUNCE_SEC = 1.5  # short pause before considering end
LONG_SILENCE_SEC = 2.5  # stronger signal to flush even without punctuation
MAX_ACCUM_WORDS_BEFORE_FLUSH = 40  # safety cap


def callback(indata, frames, time, status):
    if status:
        print(status, flush=True)
    audio_queue.put(bytes(indata))


def transcribe_realtime():
    """Real-time transcription from mic."""
    if DEFAULT_CONFIG["input_device"] is None:
        pick_default_input_device()

    recognizer = vosk.KaldiRecognizer(get_model(), 16000)
    with sd.RawInputStream(
        samplerate=16000,
        blocksize=8000,
        dtype="int16",
        channels=1,
        device=DEFAULT_CONFIG["input_device"],
        callback=callback,
    ):
        print("[🎤] Listening... until you stop_transcription")
        show_toast("[🎤] Listening... until you stop_transcription")
        stop_listening.set()

        pending_transcript = ""
        last_final_time = 0.0
        last_voice_time = time.monotonic()

        while stop_listening.is_set():
            data = audio_queue.get()

            # Track voice activity using RMS
            now = time.monotonic()
            try:
                rms = audioop.rms(data, 2)  # width=2 for int16
            except Exception:
                rms = 0
            if rms > VOICE_RMS_THRESHOLD:
                last_voice_time = now

            # Let Vosk process audio
            if recognizer.AcceptWaveform(data):
                result = json.loads(recognizer.Result())
                transcript = result.get("text", "").strip()
                if transcript:
                    # Accumulate segments; Vosk emits frequent finals
                    pending_transcript = (pending_transcript + " " + transcript).strip()
                    last_final_time = now

            # If we have something pending, only fire after a calm period
            if pending_transcript:
                no_speech_since_final = (now - last_final_time)
                no_voice_recently = (now - last_voice_time)

                has_punct = pending_transcript.endswith((".", "?", "!"))
                word_count = len(pending_transcript.split())

                enough_pause = (
                    no_speech_since_final >= END_OF_SPEECH_DEBOUNCE_SEC
                    and no_voice_recently >= END_OF_SPEECH_DEBOUNCE_SEC
                )
                long_pause = no_voice_recently >= LONG_SILENCE_SEC

                should_flush = False
                if long_pause:
                    should_flush = True
                elif has_punct and enough_pause:
                    should_flush = True
                elif word_count >= MAX_ACCUM_WORDS_BEFORE_FLUSH and enough_pause:
                    should_flush = True

                if last_final_time and should_flush:
                    utterance = pending_transcript.strip()
                    pending_transcript = ""
                    print(f"[📝] You said: {utterance}")
                    show_toast(f"[📝] You said: {utterance}")
                    process_transcription(utterance)


def start_transcription():
    thread = threading.Thread(target=transcribe_realtime, daemon=True)
    thread.start()


def stop_transcription():
    stop_listening.clear()
    print("[⏹] Stopping transcription...")
    show_toast("[⏹] Stopping transcription...")


if __name__ == "__main__":
    transcribe_realtime()
