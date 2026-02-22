"""
main.py - Entry point for the Email Client desktop application.

Usage:
    python main.py

Requirements:
    pip install -r requirements.txt
"""

import sys
import os

# Ensure project root is on the path so local modules resolve correctly
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def main():
    try:
        from ui.app import EmailApp
        app = EmailApp()
        app.run()
    except ImportError as e:
        print(f"[ERROR] Missing dependency: {e}")
        print("Run:  pip install -r requirements.txt")
        sys.exit(1)
    except Exception as e:
        print(f"[ERROR] Fatal error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
