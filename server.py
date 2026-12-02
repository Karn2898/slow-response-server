
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import threading
import time

PORT = 8000
MAX_DURATION = 360
INTERVAL = 60
MAX_CONCURRENT = threading.Semaphore(1)


class SlowHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def do_GET(self):
        if self.path == "/health":
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"Test server online")
            return

        if self.path != "/slow":
            self.send_error(404)
            return

        if not MAX_CONCURRENT.acquire(blocking=False):
            self.send_error(429, "Test already running")
            return

        try:
            self.send_response(200)
            self.send_header("Content-Type", "text/plain")
            self.send_header("Content-Length", "6")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()

            start = time.monotonic()

            # Send one byte every 60 seconds.
            for _ in range(6):
                if time.monotonic() - start >= MAX_DURATION:
                    break

                time.sleep(INTERVAL)
                self.wfile.write(b"x")
                self.wfile.flush()

        except (BrokenPipeError, ConnectionResetError, OSError):
            print("Client disconnected.")
        finally:
            MAX_CONCURRENT.release()

    def log_message(self, format, *args):
        print(f"{self.client_address[0]} - {format % args}")


server = ThreadingHTTPServer(("0.0.0.0", PORT), SlowHandler)
server.daemon_threads = True

print(f"Slow test server running on port {PORT}")
print(f"Health check: http://localhost:{PORT}/health")
print(f"Slow endpoint: http://localhost:{PORT}/slow")

try:
    server.serve_forever()
except KeyboardInterrupt:
    print("Stopping test server...")
    server.shutdown()
    server.server_close()
