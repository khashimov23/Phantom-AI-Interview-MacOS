from src.hotkeys import register_hotkeys

import sys, os
sys.path.append(os.path.join(os.path.dirname(__file__), "src"))

if __name__ == "__main__":
    register_hotkeys()
