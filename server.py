#!/usr/bin/env python3
"""
Máy chủ Cục Bộ & API Proxy cho Game Tu Tiên Ký Truyện
- Tự động đọc cấu hình từ file .env (PORT, NEON_AUTH_URL, AUTH_MODE, DATABASE_URL)
- Chế độ AUTH_MODE=proxy: Chuyển tiếp request lên Neon Auth thật từ .env (hỗ trợ CORS và Same-Origin cookie)
- Chế độ AUTH_MODE=mock: Lưu tài khoản trong SQLite cục bộ (offline 100%)
- Cung cấp API Đồng bộ Lưu/Tải Game (Save/Load Game API) lưu vào SQLite cục bộ
- Phục vụ file tĩnh: HTML, CSS, JS, PNG, Audio...
- Không cần cài thêm bất kỳ thư viện ngoài nào (dùng Python standard library)
"""

import http.server
import socketserver
import json
import sqlite3
import hashlib
import uuid
import time
import os
import sys
import mimetypes
import re
import urllib.request
import urllib.error
from urllib.parse import urlparse, parse_qs

ENV_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '.env')
DB_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tutien_game.db')

def load_env():
    config = {
        'PORT': 8080,
        'NEON_AUTH_URL': 'https://ep-quiet-frost-b3acpcrp.neonauth.c-4.ap-southeast-1.aws.neon.tech/neondb/auth',
        'AUTH_MODE': 'proxy',
        'DATABASE_URL': ''
    }
    if os.path.exists(ENV_FILE):
        with open(ENV_FILE, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith('#'):
                    continue
                if '=' in line:
                    k, v = line.split('=', 1)
                    k = k.strip()
                    v = v.strip().strip('"').strip("'")
                    config[k] = v

    if len(sys.argv) > 1 and sys.argv[1].isdigit():
        config['PORT'] = int(sys.argv[1])
    else:
        try:
            config['PORT'] = int(config.get('PORT', 8080))
        except ValueError:
            config['PORT'] = 8080
    return config

CONFIG = load_env()

def init_db():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS sessions (
            token TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            expires_at REAL NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS game_saves (
            user_id TEXT PRIMARY KEY,
            save_data TEXT NOT NULL,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()

def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode('utf-8')).hexdigest()

def get_current_user_from_headers(headers):
    cookie_header = headers.get('Cookie', '')
    token = None
    if cookie_header:
        for cookie in cookie_header.split(';'):
            cookie = cookie.strip()
            if '=' in cookie:
                k, v = cookie.split('=', 1)
                if k in ('session_token', '__Secure-neon-auth.session_token', 'tutien_session'):
                    token = v
                    break

    if not token:
        auth_header = headers.get('Authorization', '')
        if auth_header.startswith('Bearer '):
            token = auth_header[7:].strip()

    if not token:
        return None

    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('''
        SELECT u.id, u.name, u.email, s.expires_at 
        FROM sessions s 
        JOIN users u ON s.user_id = u.id 
        WHERE s.token = ?
    ''', (token,))
    row = c.fetchone()
    conn.close()

    if row:
        user_id, name, email, expires_at = row
        if time.time() < expires_at:
            return {'id': user_id, 'name': name, 'email': email, 'token': token}
    return None

class TuTienHandler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        origin = self.headers.get('Origin', '*')
        self.send_header('Access-Control-Allow-Origin', origin)
        self.send_header('Access-Control-Allow-Credentials', 'true')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS, PUT, DELETE')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type, Authorization, X-Requested-With, Accept')
        super().end_headers()

    def do_OPTIONS(self):
        self.send_response(204)
        self.end_headers()

    def send_json(self, status_code, data, set_cookies=None):
        payload = json.dumps(data).encode('utf-8')
        self.send_response(status_code)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(payload)))
        if set_cookies:
            for c in set_cookies:
                self.send_header('Set-Cookie', c)
        self.end_headers()
        self.wfile.write(payload)

    def read_body(self):
        content_len = int(self.headers.get('Content-Length', 0))
        if content_len <= 0:
            return b''
        return self.rfile.read(content_len)

    def read_json_body(self):
        body_bytes = self.read_body()
        if not body_bytes:
            return {}
        try:
            return json.loads(body_bytes.decode('utf-8'))
        except Exception:
            return {}

    def proxy_to_neon(self, path, body_bytes=None):
        neon_base = CONFIG['NEON_AUTH_URL'].rstrip('/')
        subpath = path
        for prefix in ('/neondb/auth/', '/neondb/auth', '/api/neon-auth/', '/api/neon-auth'):
            if subpath.startswith(prefix):
                subpath = subpath[len(prefix):]
                break

        target_url = f"{neon_base}/{subpath.lstrip('/')}"
        parsed = urlparse(self.path)
        if parsed.query:
            target_url += f"?{parsed.query}"

        # Đảm bảo method POST có body ít nhất là b'{}'
        if self.command in ('POST', 'PUT', 'PATCH') and (body_bytes is None or len(body_bytes) == 0):
            body_bytes = b'{}'

        req = urllib.request.Request(target_url, data=body_bytes, method=self.command)

        # Lấy Origin của client hoặc fallback về http://localhost:8080
        client_origin = self.headers.get('Origin', '')
        # Neon Auth whitelist domain 'http://localhost:8080' hoặc domain Vercel.
        trusted_origin = 'http://localhost:8080'
        if 'vercel.app' in client_origin:
            trusted_origin = client_origin

        allowed = {'cookie', 'authorization', 'content-type', 'accept', 'accept-language', 'user-agent'}
        for h, v in self.headers.items():
            if h.lower() in allowed:
                req.add_header(h, v)

        req.add_header('Origin', trusted_origin)

        if self.command in ('POST', 'PUT', 'PATCH') and 'Content-Type' not in req.headers:
            req.add_header('Content-Type', 'application/json')

        try:
            with urllib.request.urlopen(req) as resp:
                resp_data = resp.read()
                self.send_response(resp.status)
                for hk, hv in resp.headers.items():
                    hl = hk.lower()
                    if hl not in ('transfer-encoding', 'content-length', 'access-control-allow-origin', 'access-control-allow-credentials', 'set-cookie'):
                        self.send_header(hk, hv)
                for cookie in resp.headers.get_all('Set-Cookie', []):
                    cookie = re.sub(r';\s*Domain=[^;]+', '', cookie, flags=re.I)
                    if re.search(r';\s*Path=', cookie, flags=re.I):
                        cookie = re.sub(r';\s*Path=[^;]+', '; Path=/', cookie, flags=re.I)
                    else:
                        cookie += '; Path=/'
                    self.send_header('Set-Cookie', cookie)
                self.end_headers()
                self.wfile.write(resp_data)
        except urllib.error.HTTPError as e:
            err_data = e.read()
            self.send_response(e.code)
            for hk, hv in e.headers.items():
                hl = hk.lower()
                if hl not in ('transfer-encoding', 'content-length', 'access-control-allow-origin', 'access-control-allow-credentials', 'set-cookie'):
                    self.send_header(hk, hv)
            for cookie in e.headers.get_all('Set-Cookie', []):
                cookie = re.sub(r';\s*Domain=[^;]+', '', cookie, flags=re.I)
                if re.search(r';\s*Path=', cookie, flags=re.I):
                    cookie = re.sub(r';\s*Path=[^;]+', '; Path=/', cookie, flags=re.I)
                else:
                    cookie += '; Path=/'
                self.send_header('Set-Cookie', cookie)
            self.end_headers()
            self.wfile.write(err_data)
        except Exception as e:
            self.send_json(502, {
                'message': f'Không thể kết nối máy chủ Neon Auth ({CONFIG["NEON_AUTH_URL"]}): {e}',
                'code': 'NEON_PROXY_ERROR'
            })

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path.rstrip('/')

        if path == '/api/game':
            from game_backend import handle_game_request
            status, payload = handle_game_request('GET', self.headers)
            self.send_json(status, payload)
            return

        if path in ('/api/load', '/api/game/load'):
            self.send_json(410, {'error': 'Client-supplied save snapshots are disabled; use the authoritative game command API.'})
            return

        # API Trả Về Cấu Hình Từ .env Cho Client
        if path == '/api/config':
            self.send_json(200, {
                'neonAuthUrl': CONFIG['NEON_AUTH_URL'],
                'authMode': CONFIG['AUTH_MODE'],
                'port': CONFIG['PORT']
            })
            return

        # API Auth: Tất cả các route /neondb/auth và /api/neon-auth
        if path.startswith('/neondb/auth') or path.startswith('/api/neon-auth') or path in ('/api/auth/get-session',):
            if CONFIG.get('AUTH_MODE') == 'proxy':
                self.proxy_to_neon(path)
                return
            user = get_current_user_from_headers(self.headers)
            if user:
                self.send_json(200, {
                    'user': {'id': user['id'], 'name': user['name'], 'email': user['email']},
                    'session': {'token': user['token'], 'userId': user['id']}
                })
            else:
                self.send_json(200, None)
            return

        # Phục vụ file tĩnh
        super().do_GET()

    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path.rstrip('/')

        if path == '/api/game':
            from game_backend import handle_game_request
            body = self.read_json_body()
            status, payload = handle_game_request('POST', self.headers, body)
            self.send_json(status, payload)
            return

        if path in ('/api/save', '/api/game/save'):
            self.send_json(410, {'error': 'Client-supplied save snapshots are disabled; use the authoritative game command API.'})
            return

        # Nếu là các endpoint của Auth và đang ở chế độ PROXY: Forward lên Neon Auth thật từ .env
        if path.startswith('/neondb/auth') or path.startswith('/api/neon-auth'):
            if CONFIG.get('AUTH_MODE') == 'proxy':
                body_bytes = self.read_body()
                self.proxy_to_neon(path, body_bytes)
                return

        # Nếu đang ở chế độ MOCK (hoặc fallback):
        body = self.read_json_body()

        # 1. API: Đăng Ký
        if path in ('/neondb/auth/sign-up/email', '/api/auth/sign-up/email'):
            email = str(body.get('email', '')).strip().lower()
            password = str(body.get('password', ''))
            name = str(body.get('name', 'Đạo hữu')).strip()

            if not email or not password:
                self.send_json(400, {'message': 'Vui lòng điền đầy đủ email và mật khẩu.', 'code': 'VALIDATION_ERROR'})
                return
            if len(password) < 8:
                self.send_json(400, {'message': 'Mật khẩu cần ít nhất 8 ký tự.', 'code': 'PASSWORD_TOO_SHORT'})
                return

            conn = sqlite3.connect(DB_FILE)
            c = conn.cursor()
            try:
                user_id = 'usr_' + uuid.uuid4().hex[:12]
                pwd_hash = hash_password(password)
                c.execute('INSERT INTO users (id, name, email, password_hash) VALUES (?, ?, ?, ?)',
                          (user_id, name, email, pwd_hash))
                token = 'tok_' + uuid.uuid4().hex
                expires_at = time.time() + 86400 * 30
                c.execute('INSERT INTO sessions (token, user_id, expires_at) VALUES (?, ?, ?)',
                          (token, user_id, expires_at))
                conn.commit()

                cookie_str = f"session_token={token}; Max-Age={86400 * 30}; Path=/; SameSite=Lax"
                self.send_json(200, {
                    'user': {'id': user_id, 'name': name, 'email': email},
                    'session': {'token': token, 'userId': user_id}
                }, set_cookies=[cookie_str])
            except sqlite3.IntegrityError:
                self.send_json(400, {'message': 'Email này đã được đăng ký.', 'code': 'USER_ALREADY_EXISTS'})
            finally:
                conn.close()
            return

        # 2. API: Đăng Nhập
        if path in ('/neondb/auth/sign-in/email', '/api/auth/sign-in/email'):
            email = str(body.get('email', '')).strip().lower()
            password = str(body.get('password', ''))

            if not email or not password:
                self.send_json(400, {'message': 'Vui lòng nhập email và mật khẩu.', 'code': 'VALIDATION_ERROR'})
                return

            conn = sqlite3.connect(DB_FILE)
            c = conn.cursor()
            pwd_hash = hash_password(password)
            c.execute('SELECT id, name, email FROM users WHERE email = ? AND password_hash = ?', (email, pwd_hash))
            row = c.fetchone()

            if not row:
                conn.close()
                self.send_json(401, {'message': 'Email hoặc mật khẩu không chính xác.', 'code': 'INVALID_EMAIL_OR_PASSWORD'})
                return

            user_id, name, email = row
            token = 'tok_' + uuid.uuid4().hex
            expires_at = time.time() + 86400 * 30
            c.execute('INSERT INTO sessions (token, user_id, expires_at) VALUES (?, ?, ?)',
                      (token, user_id, expires_at))
            conn.commit()
            conn.close()

            cookie_str = f"session_token={token}; Max-Age={86400 * 30}; Path=/; SameSite=Lax"
            self.send_json(200, {
                'user': {'id': user_id, 'name': name, 'email': email},
                'session': {'token': token, 'userId': user_id}
            }, set_cookies=[cookie_str])
            return

        # 3. API: Đăng Xuất
        if path in ('/neondb/auth/sign-out', '/api/auth/sign-out'):
            user = get_current_user_from_headers(self.headers)
            if user:
                conn = sqlite3.connect(DB_FILE)
                c = conn.cursor()
                c.execute('DELETE FROM sessions WHERE token = ?', (user['token'],))
                conn.commit()
                conn.close()

            del_cookie = "session_token=; Max-Age=0; Path=/; SameSite=Lax"
            self.send_json(200, {'success': True}, set_cookies=[del_cookie])
            return

        # 4. API: Xác minh OTP
        if path in ('/neondb/auth/email-otp/verify-email', '/api/auth/email-otp/verify-email'):
            self.send_json(200, {'success': True, 'message': 'Xác minh thành công.'})
            return

        # 5. API (Mock): Gửi OTP Quên Mật Khẩu
        if path in (
            '/neondb/auth/email-otp/request-password-reset',
            '/neondb/auth/forget-password/email-otp',
            '/api/neon-auth/email-otp/request-password-reset',
            '/api/neon-auth/forget-password/email-otp'
        ):
            email = str(body.get('email', '')).strip().lower()
            if not email or '@' not in email:
                self.send_json(400, {'message': 'Vui lòng nhập email hợp lệ.', 'code': 'VALIDATION_ERROR'})
                return
            conn = sqlite3.connect(DB_FILE)
            c = conn.cursor()
            c.execute('''
                CREATE TABLE IF NOT EXISTS password_reset_otps (
                    email TEXT PRIMARY KEY,
                    otp TEXT NOT NULL,
                    expires_at REAL NOT NULL
                )
            ''')
            c.execute('SELECT id FROM users WHERE email = ?', (email,))
            user_row = c.fetchone()
            if user_row:
                otp = f"{(uuid.uuid4().int % 900000) + 100000}"
                c.execute(
                    'INSERT OR REPLACE INTO password_reset_otps (email, otp, expires_at) VALUES (?, ?, ?)',
                    (email, otp, time.time() + 600)
                )
                print(f"[MOCK AUTH] Mã OTP đặt lại mật khẩu cho {email}: {otp}")
            conn.commit()
            conn.close()
            self.send_json(200, {'success': True})
            return

        # 6. API (Mock): Đặt lại Mật Khẩu bằng OTP
        if path in ('/neondb/auth/email-otp/reset-password', '/api/neon-auth/email-otp/reset-password'):
            email = str(body.get('email', '')).strip().lower()
            otp = str(body.get('otp', '')).strip()
            new_password = str(body.get('password', ''))
            if not email or not otp or not new_password:
                self.send_json(400, {'message': 'Vui lòng nhập đầy đủ email, mã OTP và mật khẩu mới.', 'code': 'VALIDATION_ERROR'})
                return
            if len(new_password) < 8:
                self.send_json(400, {'message': 'Mật khẩu mới cần ít nhất 8 ký tự.', 'code': 'PASSWORD_TOO_SHORT'})
                return
            conn = sqlite3.connect(DB_FILE)
            c = conn.cursor()
            c.execute('''
                CREATE TABLE IF NOT EXISTS password_reset_otps (
                    email TEXT PRIMARY KEY,
                    otp TEXT NOT NULL,
                    expires_at REAL NOT NULL
                )
            ''')
            c.execute('SELECT otp, expires_at FROM password_reset_otps WHERE email = ?', (email,))
            otp_row = c.fetchone()
            if not otp_row or otp_row[0] != otp or time.time() > otp_row[1]:
                conn.close()
                self.send_json(400, {'message': 'Mã OTP không chính xác hoặc đã hết hạn.', 'code': 'INVALID_OTP'})
                return
            c.execute('SELECT id FROM users WHERE email = ?', (email,))
            user_row = c.fetchone()
            if not user_row:
                conn.close()
                self.send_json(400, {'message': 'Không tìm thấy tài khoản.', 'code': 'USER_NOT_FOUND'})
                return
            c.execute('UPDATE users SET password_hash = ? WHERE email = ?', (hash_password(new_password), email))
            c.execute('DELETE FROM password_reset_otps WHERE email = ?', (email,))
            c.execute('DELETE FROM sessions WHERE user_id = ?', (user_row[0],))
            conn.commit()
            conn.close()
            self.send_json(200, {'success': True, 'status': True})
            return

        self.send_json(404, {'error': f'Endpoint {path} không tồn tại.'})

def run():
    init_db()
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    port = CONFIG['PORT']
    try:
        with socketserver.ThreadingTCPServer(('0.0.0.0', port), TuTienHandler) as httpd:
            print("=" * 70)
            print("☯️  MÁY CHỦ CỤC BỘ & API PROXY (TU TIÊN KÝ TRUYỆN)")
            print(f"📄 Đang đọc file:      {ENV_FILE}")
            print(f"🌐 Giao diện web:      http://localhost:{port}")
            print(f"🔗 NEON_AUTH_URL:      {CONFIG['NEON_AUTH_URL']}")
            print(f"⚙️  Chế độ AUTH_MODE:   {CONFIG['AUTH_MODE'].upper()} (chuyển tiếp API từ .env)")
            print(f"💾 Cơ sở dữ liệu lưu:  {DB_FILE}")
            print("=" * 70)
            print("Nhấn Ctrl + C để dừng máy chủ.")
            httpd.serve_forever()
    except OSError as e:
        if e.errno == 98:
            print(f"\n⚠️  CỔNG {port} ĐANG BỊ CHIẾM (Có thể do lệnh cũ đang chạy).")
            print(f"👉 Hãy bấm Ctrl + C ở cửa sổ Terminal cũ để tắt lệnh đang chạy.")
            print(f"👉 Sau đó chạy lại: python3 server.py")
            print(f"👉 Hoặc chạy cổng khác: python3 server.py 3000\n")
        else:
            raise e
    except KeyboardInterrupt:
        print("\nĐang tắt máy chủ...")

if __name__ == '__main__':
    run()
