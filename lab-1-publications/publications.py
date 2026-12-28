from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from errors import ValidationError, DuplicateError, NotFoundError


def positive(value):
    if type(value) is not int or value <= 0:
        raise ValidationError('Идентификатор должен быть положительным целым числом.')


def clean(value):
    if not isinstance(value, str) or not value.strip() or not value.isprintable():
        raise ValidationError('Текстовое поле должно быть непустым и без управляющих символов.')
    return value.strip()


@dataclass(frozen=True)
class Author:
    id: int
    name: str
    affiliation: str

    def __post_init__(self):
        positive(self.id)
        for field in ('name', 'affiliation'):
            object.__setattr__(self, field, clean(getattr(self, field)))


@dataclass(frozen=True)
class Publication(ABC):
    id: int
    title: str
    year: int
    authors: tuple

    def __post_init__(self):
        positive(self.id)
        object.__setattr__(self, 'title', clean(self.title))
        if type(self.year) is not int or not 1 <= self.year <= datetime.now().year + 1:
            raise ValidationError('Недопустимый год публикации.')
        if not isinstance(self.authors, tuple) or not self.authors:
            raise ValidationError('Нужен хотя бы один автор, переданный кортежем.')
        if any(not isinstance(a, Author) for a in self.authors):
            raise ValidationError('В списке авторов должны быть объекты Author.')
        if len({a.id for a in self.authors}) != len(self.authors):
            raise ValidationError('Автор не должен повторяться в одной публикации.')

    @abstractmethod
    def citation(self):
        """Библиографическое описание выбранного вида публикации."""

    def names(self):
        return ', '.join(a.name for a in self.authors)


@dataclass(frozen=True)
class Article(Publication):
    journal: str
    doi: str

    def __post_init__(self):
        super().__post_init__()
        for field in ('journal', 'doi'):
            object.__setattr__(self, field, clean(getattr(self, field)))

    def citation(self):
        return f'{self.names()}. {self.title} // {self.journal}. {self.year}. DOI: {self.doi}'


@dataclass(frozen=True)
class ConferencePaper(Publication):
    conference: str

    def __post_init__(self):
        super().__post_init__()
        object.__setattr__(self, 'conference', clean(self.conference))

    def citation(self):
        return f'{self.names()}. {self.title} // Материалы {self.conference}. {self.year}.'


class PublicationLibrary:
    def __init__(self):
        self._authors = {}
        self._publications = {}

    @property
    def authors(self):
        return tuple(self._authors.values())

    @property
    def publications(self):
        return tuple(self._publications.values())

    def add_author(self, author):
        if not isinstance(author, Author):
            raise ValidationError('Ожидался объект Author.')
        if author.id in self._authors:
            raise DuplicateError('Автор с таким ID уже существует.')
        self._authors[author.id] = author

    def get_author(self, id):
        positive(id)
        try:
            return self._authors[id]
        except KeyError as exc:
            raise NotFoundError('Автор не найден.') from exc

    def add_publication(self, publication):
        if not isinstance(publication, Publication):
            raise ValidationError('Ожидалась научная публикация.')
        if publication.id in self._publications:
            raise DuplicateError('Публикация с таким ID уже существует.')
        for author in publication.authors:
            if self.get_author(author.id) != author:
                raise ValidationError('Данные автора не совпадают с библиотекой.')
        self._publications[publication.id] = publication

    def search(self, query):
        query = clean(query).casefold()
        return tuple(p for p in self.publications if query in p.title.casefold())
