import sys
import threading
import time
import warnings
import pyautogui
import pyperclip
import platform

warnings.simplefilter("ignore", category=UserWarning)
if platform.system() == "Windows":
    sys.stderr = open("nul", "w")  # Hide error output on Windows
else:
    sys.stderr = open("/dev/null", "w")  # macOS/Linux equivalent

# Global flag to track typing status
typing_active = False

# Notification handling
show_notification = False

def show_toast(msg: str):
    """Cross-platform notification fallback"""
    global show_notification
    if not show_notification:
        return

    if platform.system() == "Windows":
        try:
            from win10toast import ToastNotifier
            toaster = ToastNotifier()
            if not toaster.notification_active():
                toaster.show_toast("Phantom AI [🤖]", f"\n{msg}", duration=5)
        except Exception:
            print(f"[TOAST FAIL] {msg}")
    else:
        # macOS/Linux fallback → just print
        print(f"[TOAST] {msg}")

def toggle_notification():
    global show_notification
    show_notification = not show_notification
    print(f"Show Notification : {show_notification}")

def simulate_typing():
    global typing_active
    text = pyperclip.paste()  # Get text from clipboard

    if not text:
        print("Clipboard is empty!")
        show_toast("Clipboard is empty!")
        return

    time.sleep(2)  # Wait before typing (optional)

    typing_active = True
    print("Typing started...")
    show_toast("Typing started...")

    for char in text:
        if not typing_active:
            print("Typing stopped.")
            show_toast("Typing stopped.")
            return

        pyautogui.write(char)
        time.sleep(0.05)  # Adjust typing speed

    typing_active = False
    print("Typing completed.")
    show_toast("Typing completed.")

def start_typing():
    typing_thread = threading.Thread(target=simulate_typing)
    typing_thread.start()

def stop_typing():
    global typing_active
    typing_active = False
