#!/usr/bin/env python3
"""
Run the keeper web app. Uses port 5001 (macOS often uses 5000 for AirPlay).
If something breaks, the error will show here in the terminal.
"""
import sys

def main():
    print("Starting keeper app...")
    try:
        from app import app
    except Exception as e:
        print("Error loading app:", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)
    print("Open in your browser:  http://127.0.0.1:5001")
    print("Press Ctrl+C to stop the server.\n")
    app.run(host="127.0.0.1", port=5001, debug=True)

if __name__ == "__main__":
    main()
