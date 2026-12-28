import httpx


class NotesError(Exception):
    pass


class NotesClient:
    def __init__(self, url, token):
        self.http = httpx.AsyncClient(base_url=url, timeout=8,
                                     headers={'Authorization': 'Bearer ' + token})

    async def close(self):
        await self.http.aclose()

    async def request(self, method, path, user, data=None):
        try:
            response = await self.http.request(method, path, headers={'X-User-ID': str(user)}, json=data)
            body = response.json()
            if response.is_error:
                raise NotesError(body.get('error', 'Ошибка API заметок.'))
            return body
        except (httpx.HTTPError, ValueError, AttributeError) as exc:
            raise NotesError('API заметок недоступен. Повторите действие позже.') from exc
