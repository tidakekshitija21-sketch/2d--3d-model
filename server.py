#!/usr/bin/env python3
"""
FloorPlan3D — Local Server v4.0  (ML-Enhanced + AI Module)
Run: python3 server.py
Opens: http://localhost:8080

AI Backend (optional — for real PNG detection):
    cd backend && pip install -r requirements.txt
    uvicorn main:app --host 0.0.0.0 --port 8000 --reload
"""

import http.server
import socketserver
import os
import webbrowser
import threading
import sys
import socket
import json
import urllib.parse
from datetime import datetime

PORT = 8080
DIRECTORY = os.path.dirname(os.path.abspath(__file__))
ML_LOG = os.path.join(DIRECTORY, 'ml_training_log.json')


# ─── ML Training Log ─────────────────────────────────────────────────────────
def load_ml_log():
    if os.path.exists(ML_LOG):
        with open(ML_LOG, 'r') as f:
            return json.load(f)
    return {"sessions": [], "predictions": [], "total_uploads": 0}


def save_ml_log(data):
    with open(ML_LOG, 'w') as f:
        json.dump(data, f, indent=2)


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=DIRECTORY, **kwargs)

    def log_message(self, format, *args):
        path = args[0] if args else ''
        skip = ['.png', '.jpg', '.ico', '.woff', '.ttf', '.js', '.css']
        if not any(ext in str(path) for ext in skip):
            ts = datetime.now().strftime('%H:%M:%S')
            print(f"  [{ts}] {format % args}")

    def end_headers(self):
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type, *')
        self.send_header('Cache-Control', 'no-cache, no-store, must-revalidate')
        self.send_header('Pragma', 'no-cache')
        self.send_header('Expires', '0')
        super().end_headers()

    def do_OPTIONS(self):
        self.send_response(200)
        self.end_headers()

    def do_POST(self):
        """Handle POST requests for ML logging from browser."""
        parsed = urllib.parse.urlparse(self.path)

        if parsed.path == '/api/ml/log':
            length = int(self.headers.get('Content-Length', 0))
            body = self.rfile.read(length)
            try:
                payload = json.loads(body)
                log = load_ml_log()
                log['total_uploads'] = log.get('total_uploads', 0) + 1

                entry = {
                    'timestamp': datetime.now().isoformat(),
                    'type': payload.get('type', 'unknown'),
                    'walls': payload.get('walls', 0),
                    'doors': payload.get('doors', 0),
                    'windows': payload.get('windows', 0),
                    'rooms': payload.get('rooms', 0),
                    'stairs': payload.get('stairs', 0),
                    'predicted_type': payload.get('predicted_type', ''),
                    'confidence': payload.get('confidence', 0),
                    'aspect_ratio': payload.get('aspect_ratio', 1.0),
                    'density': payload.get('density', 0.0),
                }

                if payload.get('type') == 'prediction':
                    log['predictions'].append(entry)
                else:
                    log['sessions'].append(entry)

                save_ml_log(log)
                ts = datetime.now().strftime('%H:%M:%S')
                print(f"  [{ts}] ML LOG — type:{entry['type']} "
                      f"walls:{entry['walls']} doors:{entry['doors']} "
                      f"predicted:{entry['predicted_type']} "
                      f"confidence:{entry['confidence']:.0%}")

                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({'ok': True, 'total': log['total_uploads']}).encode())
            except Exception as e:
                print(f"  ML log error: {e}")
                self.send_response(400)
                self.end_headers()
                self.wfile.write(b'{"ok":false}')

        elif parsed.path == '/api/ml/stats':
            log = load_ml_log()
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({
                'total_uploads': log.get('total_uploads', 0),
                'sessions': len(log.get('sessions', [])),
                'predictions': len(log.get('predictions', [])),
                'last_5': log.get('sessions', [])[-5:],
            }).encode())
        else:
            self.send_response(404)
            self.end_headers()


def is_port_free(port):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        try:
            s.bind(('', port))
            return True
        except OSError:
            return False


def find_free_port(start=8080, end=8099):
    for p in range(start, end):
        if is_port_free(p):
            return p
    return None


def open_browser(port):
    import time
    time.sleep(1.0)
    url = f"http://localhost:{port}"
    print(f"\n  Opening browser -> {url}\n")
    webbrowser.open(url)


def check_ai_backend():
    """Check if the AI FastAPI backend is running."""
    try:
        import urllib.request
        urllib.request.urlopen('http://localhost:8000/health', timeout=2)
        return True
    except Exception:
        return False


def print_banner(port):
    w = 62
    log = load_ml_log()
    ai_status = "✓ RUNNING" if check_ai_backend() else "✗ OFFLINE (optional)"
    print("\n" + "=" * w)
    print("  FloorPlan3D + ML + AI Module  v4.0")
    print("=" * w)
    print(f"\n  Static Server :  http://localhost:{port}")
    print(f"  AI Backend    :  http://localhost:8000  [{ai_status}]")
    print(f"  Directory     :  {DIRECTORY}")
    print(f"  ML Log        :  {ML_LOG}")
    print(f"  Total uploads processed: {log.get('total_uploads', 0)}")
    print()
    print("  ARCHITECTURE:")
    print("    PNG Floor Plan")
    print("         ↓")
    print("    AI Module (index.html — Section: AI — PNG → JSON)")
    print("         ↓ POST /upload-floorplan")
    print("    FastAPI Backend (backend/main.py :8000)")
    print("         ↓ OpenCV Detection Pipeline")
    print("    JSON Output")
    print("         ↓ Apply AI JSON → Generate 3D Model")
    print("    Existing 3D System (unchanged)")
    print("         ↓")
    print("    3D House Model")
    print()
    print("  TO START AI BACKEND:")
    print("    cd backend")
    print("    pip install -r requirements.txt")
    print("    python main.py")
    print()
    print("  NOTE: If AI backend is offline, the AI module uses a")
    print("        browser-based fallback analysis automatically.")
    print()
    print("  PRELOADED PLANS:")
    print("    Plan 1  -- 52' x 26'  | Ground: Kitchen, Bed, Bath, Hall")
    print("    Plan 2  -- 53' x 32'  | Upper:  2 BHK, Kitchen, Utility")
    print("    Plan 3  -- 26' x 36'  | Compact 1BHK")
    print()
    print("  MOUSE CONTROLS:")
    print("    Left-drag    -- Orbit   |   Shift+drag -- Pan")
    print("    Scroll       -- Zoom    |   Click mesh -- Inspect")
    print()
    print("  Press Ctrl+C to stop.")
    print("=" * w + "\n")


if __name__ == '__main__':
    os.chdir(DIRECTORY)

    index_path = os.path.join(DIRECTORY, 'index.html')
    if not os.path.exists(index_path):
        print(f"\n  ERROR: index.html not found in {DIRECTORY}")
        print("  Place index.html in the same folder as server.py\n")
        sys.exit(1)

    port = PORT
    if not is_port_free(PORT):
        alt = find_free_port(PORT + 1)
        if alt:
            print(f"\n  Port {PORT} busy -- using port {alt}")
            port = alt
        else:
            print(f"\n  ERROR: No free ports {PORT}-8099. Open index.html directly.\n")
            sys.exit(1)

    print_banner(port)
    threading.Thread(target=open_browser, args=(port,), daemon=True).start()

    try:
        socketserver.TCPServer.allow_reuse_address = True
        with socketserver.TCPServer(("", port), Handler) as httpd:
            httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n\n  Server stopped. Goodbye!\n")
        sys.exit(0)
    except OSError as e:
        print(f"\n  ERROR: {e}\n  Try opening index.html directly.\n")
        sys.exit(1)
