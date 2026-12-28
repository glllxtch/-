import logging
import os
from pathlib import Path
import re
import sqlite3
from dotenv import load_dotenv
from telegram.error import TelegramError
from api import start_api
from client import NotesClient
from bot import build_application

ROOT = Path(__file__).resolve().parent


def main():
    logging.basicConfig(level=logging.WARNING, format='%(levelname)s: %(message)s')
    logging.getLogger('httpx').setLevel(logging.WARNING)
    server = thread = None
    try:
        load_dotenv(ROOT/'.env')
        token = os.getenv('TELEGRAM_BOT_TOKEN', '').strip()
        if not re.fullmatch(r'[0-9]+:[A-Za-z0-9_-]{20,}', token):
            print('Укажите собственный токен BotFather в файле .env. См. README.md.')
            return 1
        server, thread = start_api(ROOT/'data/notes.sqlite3')
        url = f'http://127.0.0.1:{server.server_port}'
        api = NotesClient(url, server.api_token)
        app = build_application(token, api)
        print('Локальный API:', url)
        print('Подключение к Telegram… Остановка: Ctrl+C.')
        app.run_polling(allowed_updates=['message', 'callback_query'], bootstrap_retries=3)
    except (OSError, sqlite3.Error) as exc:
        print('Не удалось запустить API или открыть базу:', type(exc).__name__)
        return 1
    except TelegramError as exc:
        print('Ошибка Telegram:', type(exc).__name__)
        return 1
    finally:
        if server:
            server.shutdown(); server.server_close()
            thread.join(timeout=3)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
