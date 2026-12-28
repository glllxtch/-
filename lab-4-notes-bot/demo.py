"""Настоящие HTTP-запросы к временному API без Telegram и без токена."""
import asyncio
from pathlib import Path
import tempfile
from api import start_api
from client import NotesClient, NotesError


async def demo(url, token):
    api = NotesClient(url, token)
    try:
        note = await api.request('POST', '/notes', 1, {'title': 'Лабораторная', 'text': 'Подготовить отчёт'})
        id = note['id']
        print('Создана:', note['title'])
        print('Список:', len(await api.request('GET', '/notes', 1)))
        updated = await api.request('PUT', f'/notes/{id}', 1, {'title': 'ЛР №4', 'text': 'Отчёт подготовлен'})
        print('Изменена:', updated['title'])
        await api.request('PUT', '/settings', 1, {'sort': 'title'})
        print('Настройки:', await api.request('GET', '/settings', 1))
        try:
            await api.request('GET', f'/notes/{id}', 2)
        except NotesError:
            print('Чужому пользователю заметка недоступна.')
        await api.request('DELETE', f'/notes/{id}', 1)
        print('После удаления:', len(await api.request('GET', '/notes', 1)))
    finally:
        await api.close()


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as directory:
        server, thread = start_api(Path(directory)/'demo.sqlite3')
        try:
            asyncio.run(demo(f'http://127.0.0.1:{server.server_port}', server.api_token))
        finally:
            server.shutdown(); server.server_close(); thread.join(timeout=3)
