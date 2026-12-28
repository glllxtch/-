"""Локальный HTTP API заметок с постоянным хранением в SQLite."""
from contextlib import contextmanager
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import secrets
import sqlite3
import threading
from urllib.parse import urlparse


class ApiError(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


def note_fields(data):
    if not isinstance(data, dict) or set(data) != {'title', 'text'}:
        raise ApiError('Нужны поля title и text.')
    for key, limit in (('title', 120), ('text', 1500)):
        value = data[key]
        if not isinstance(value, str) or not 1 <= len(value.strip()) <= limit:
            raise ApiError(f'Поле {key}: от 1 до {limit} символов.')
        if any(ord(c) < 32 and c not in '\n\t' for c in value):
            raise ApiError('Недопустимый управляющий символ.')
    return data['title'].strip(), data['text'].strip()


class NotesDatabase:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            db.executescript('''
                CREATE TABLE IF NOT EXISTS notes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL,
                    title TEXT NOT NULL, text TEXT NOT NULL,
                    created TEXT NOT NULL, updated TEXT NOT NULL);
                CREATE INDEX IF NOT EXISTS notes_owner ON notes(user_id);
                CREATE TABLE IF NOT EXISTS settings (
                    user_id INTEGER PRIMARY KEY, sort TEXT NOT NULL DEFAULT 'updated');
            ''')

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path, timeout=5)
        db.row_factory = sqlite3.Row
        try:
            with db:
                yield db
        finally:
            db.close()

    def request(self, method, route, user, data):
        with self.connect() as db:
            if route == '/settings':
                if method == 'PUT':
                    if not isinstance(data, dict) or data.get('sort') not in ('updated', 'title') or set(data) != {'sort'}:
                        raise ApiError('Сортировка: updated или title.')
                    db.execute('INSERT INTO settings(user_id, sort) VALUES (?, ?) '
                               'ON CONFLICT(user_id) DO UPDATE SET sort=excluded.sort', (user, data['sort']))
                elif method != 'GET':
                    raise ApiError('Метод не поддерживается.', 405)
                row = db.execute('SELECT sort FROM settings WHERE user_id=?', (user,)).fetchone()
                return {'sort': row['sort'] if row else 'updated'}
            now = datetime.now(timezone.utc).isoformat(timespec='microseconds')
            if route == '/notes':
                if method == 'GET':
                    setting = db.execute('SELECT sort FROM settings WHERE user_id=?', (user,)).fetchone()
                    order = 'title COLLATE NOCASE, id DESC' if setting and setting['sort'] == 'title' else 'updated DESC, id DESC'
                    # order выбирается только из двух фиксированных SQL-фрагментов.
                    rows = db.execute('SELECT * FROM notes WHERE user_id=? ORDER BY ' + order, (user,)).fetchall()
                    return [dict(row) for row in rows]
                if method == 'POST':
                    title, text = note_fields(data)
                    id = db.execute('INSERT INTO notes(user_id,title,text,created,updated) VALUES (?,?,?,?,?)',
                                    (user, title, text, now, now)).lastrowid
                    return dict(db.execute('SELECT * FROM notes WHERE id=? AND user_id=?', (id,user)).fetchone())
                raise ApiError('Метод не поддерживается.', 405)
            parts = route.strip('/').split('/')
            if len(parts) != 2 or parts[0] != 'notes' or not parts[1].isdigit():
                raise ApiError('Неизвестный адрес.', 404)
            id = int(parts[1])
            if not 1 <= id < 2**63:
                raise ApiError('Некорректный ID заметки.')
            row = db.execute('SELECT * FROM notes WHERE id=? AND user_id=?', (id, user)).fetchone()
            if row is None:
                raise ApiError('Заметка не найдена.', 404)
            if method == 'GET':
                return dict(row)
            if method == 'PUT':
                title, text = note_fields(data)
                db.execute('UPDATE notes SET title=?,text=?,updated=? WHERE id=? AND user_id=?',
                           (title, text, now, id, user))
                return dict(db.execute('SELECT * FROM notes WHERE id=? AND user_id=?', (id,user)).fetchone())
            if method == 'DELETE':
                db.execute('DELETE FROM notes WHERE id=? AND user_id=?', (id, user))
                return {'deleted': id}
            raise ApiError('Метод не поддерживается.', 405)


class NotesHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def handle_request(self):
        status = 200
        try:
            self.connection.settimeout(5)
            expected = 'Bearer ' + self.server.api_token
            if not secrets.compare_digest(self.headers.get('Authorization', ''), expected):
                raise ApiError('Нет доступа к API.', 401)
            user = int(self.headers.get('X-User-ID', '0'))
            if not 1 <= user < 2**63:
                raise ApiError('Некорректный пользователь.')
            length = int(self.headers.get('Content-Length', '0'))
            if not 0 <= length <= 16000:
                raise ApiError('Слишком большой запрос.', 413)
            body = json.loads(self.rfile.read(length).decode('utf-8')) if length else None
            route = urlparse(self.path).path
            result = self.server.database.request(self.command, route, user, body)
        except ApiError as exc:
            status, result = exc.status, {'error': str(exc)}
        except (ValueError, UnicodeError, TimeoutError):
            status, result = 400, {'error': 'Неверный JSON, ID или размер запроса.'}
        except (sqlite3.Error, OSError):
            status, result = 503, {'error': 'База заметок временно недоступна.'}
        raw = json.dumps(result, ensure_ascii=False).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(raw)))
        self.end_headers()
        try:
            self.wfile.write(raw)
        except OSError:
            pass

    do_GET = do_POST = do_PUT = do_DELETE = handle_request


def start_api(database_path, port=0):
    database = NotesDatabase(database_path)
    server = ThreadingHTTPServer(('127.0.0.1', port), NotesHandler)
    server.daemon_threads = True
    server.database = database
    server.api_token = secrets.token_urlsafe(32)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, thread
