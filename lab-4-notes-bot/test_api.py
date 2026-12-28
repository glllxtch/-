import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
import httpx
from api import start_api


class NotesTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / 'notes.sqlite3'
        self.start()

    def start(self):
        server, thread = start_api(self.path)
        self.server = server
        self.addCleanup(thread.join, 3)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        self.client = httpx.Client(base_url=f'http://127.0.0.1:{server.server_port}',
                                   headers={'Authorization': 'Bearer ' + server.api_token,
                                            'X-User-ID': '1'}, trust_env=False)
        self.addCleanup(self.client.close)

    def test_ownership(self):
        data = {'title': 'A', 'text': 'B'}
        note = self.client.post('/notes', json=data).json()
        url = '/notes/' + str(note['id'])
        for method in ('GET', 'PUT', 'DELETE'):
            response = self.client.request(method, url, headers={'X-User-ID': '2'}, json=data)
            self.assertEqual(response.status_code, 404)
        self.assertEqual(self.client.get(url).json(), note)

    def test_limits_and_key(self):
        self.assertEqual(self.client.get('/notes', headers={'Authorization': ''}).status_code, 401)
        for size, expected in ((0, 400), (120, 200), (121, 400)):
            data = {'title': 'A' * size, 'text': 'B'}
            self.assertEqual(self.client.post('/notes', json=data).status_code, expected)

    def test_restart(self):
        self.client.put('/settings', json={'sort': 'title'}).raise_for_status()
        self.client.post('/notes', json={'title': 'A', 'text': 'B'}).raise_for_status()
        self.client.close()
        self.server.shutdown()
        self.server.server_close()
        self.start()
        self.assertEqual(self.client.get('/settings').json()['sort'], 'title')
        self.assertEqual(self.client.get('/notes').json()[0]['text'], 'B')
        self.assertEqual(self.client.get('/settings', headers={'X-User-ID': '2'}).json()['sort'], 'updated')
