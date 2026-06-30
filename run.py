import os
import sys

from app import create_app

app = create_app()

if __name__ == "__main__":
    # Windows'ta debug reloader soket hatasına (WinError 10038) yol açabiliyor
    use_reloader = debug = True
    if sys.platform == "win32":
        use_reloader = False
    app.run(host="127.0.0.1", port=5000, debug=debug, use_reloader=use_reloader)
