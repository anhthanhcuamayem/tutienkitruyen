from http.server import BaseHTTPRequestHandler
import json

from game_backend import handle_game_request


class handler(BaseHTTPRequestHandler):
    def _send_json(self, status, payload):
        data = json.dumps(payload).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        status, payload = handle_game_request('GET', self.headers)
        self._send_json(status, payload)

    def do_POST(self):
        try:
            size = int(self.headers.get('Content-Length', '0'))
            if size <= 0 or size > 65536:
                self._send_json(413, {'error': 'Command body must be between 1 and 65536 bytes.'})
                return
            body = json.loads(self.rfile.read(size).decode('utf-8'))
        except (ValueError, UnicodeDecodeError, json.JSONDecodeError):
            self._send_json(400, {'error': 'Invalid JSON command.'})
            return
        status, payload = handle_game_request('POST', self.headers, body)
        self._send_json(status, payload)
