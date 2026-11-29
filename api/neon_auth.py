"""Same-origin Neon Auth proxy so Vercel can authenticate game commands."""

from http.server import BaseHTTPRequestHandler
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qsl, urlencode, urlsplit
from urllib.request import Request, urlopen
import json
import re

from game_backend import DEFAULT_AUTH_URL, setting


class handler(BaseHTTPRequestHandler):
    def _proxy(self):
        query = parse_qsl(urlsplit(self.path).query, keep_blank_values=True)
        auth_path = ''
        passthrough_query = []
        for key, value in query:
            if key == 'path' and not auth_path:
                auth_path = value.strip('/')
            else:
                passthrough_query.append((key, value))

        upstream = setting('NEON_AUTH_URL', DEFAULT_AUTH_URL).rstrip('/')
        if auth_path:
            upstream += '/' + auth_path
        if passthrough_query:
            upstream += '?' + urlencode(passthrough_query)

        length = int(self.headers.get('Content-Length', '0'))
        body = self.rfile.read(length) if length else None
        if self.command in ('POST', 'PUT', 'PATCH') and not body:
            body = b'{}'
        request = Request(upstream, data=body, method=self.command)
        allowed = {'cookie', 'authorization', 'content-type', 'accept', 'accept-language', 'user-agent'}
        for key, value in self.headers.items():
            if key.lower() in allowed:
                request.add_header(key, value)
        if self.command in ('POST', 'PUT', 'PATCH') and not request.has_header('Content-Type'):
            request.add_header('Content-Type', 'application/json')

        origin = self.headers.get('Origin')
        if not origin:
            scheme = (self.headers.get('X-Forwarded-Proto', 'https') or 'https').split(',')[0].strip()
            host = (self.headers.get('X-Forwarded-Host') or self.headers.get('Host', '')).split(',')[0].strip()
            origin = f'{scheme}://{host}' if host else 'https://tutienkitruyen.vercel.app'
        request.add_header('Origin', origin)

        try:
            response = urlopen(request, timeout=12)
            status = response.status
            data = response.read()
            headers = response.headers
        except HTTPError as response:
            status = response.code
            data = response.read()
            headers = response.headers
        except (URLError, TimeoutError) as error:
            data = json.dumps({'message': f'Neon Auth upstream unavailable: {error}', 'code': 'NEON_AUTH_PROXY_ERROR'}).encode()
            self.send_response(502)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.send_header('Content-Length', str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return

        self.send_response(status)
        excluded_response = {'content-length', 'transfer-encoding', 'connection', 'content-encoding'}
        for key, value in headers.items():
            if key.lower() in excluded_response or key.lower() == 'set-cookie':
                continue
            self.send_header(key, value)
        for cookie in headers.get_all('Set-Cookie', []):
            cookie = re.sub(r';\s*Domain=[^;]+', '', cookie, flags=re.I)
            if re.search(r';\s*Path=', cookie, flags=re.I):
                cookie = re.sub(r';\s*Path=[^;]+', '; Path=/', cookie, flags=re.I)
            else:
                cookie += '; Path=/'
            self.send_header('Set-Cookie', cookie)
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        self._proxy()

    def do_POST(self):
        self._proxy()

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header('Allow', 'GET, POST, OPTIONS')
        self.end_headers()
