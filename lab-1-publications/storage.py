from dataclasses import asdict
import json
import os
from pathlib import Path
import tempfile
import xml.etree.ElementTree as ET

from errors import LibraryError, StorageError
from publications import Author, Article, ConferencePaper, PublicationLibrary


def to_dict(library):
    rows = []
    for publication in library.publications:
        row = asdict(publication)
        row['authors'] = [a.id for a in publication.authors]
        row['kind'] = 'article' if isinstance(publication, Article) else 'conference'
        rows.append(row)
    return {'authors': [asdict(a) for a in library.authors], 'publications': rows}


def from_dict(data):
    if set(data) != {'authors', 'publications'}:
        raise ValueError('Неверные поля библиотеки.')
    library = PublicationLibrary()
    if not isinstance(data['authors'], list) or not isinstance(data['publications'], list):
        raise ValueError('Ожидались массивы авторов и публикаций.')
    for row in data['authors']:
        library.add_author(Author(**row))
    for source in data['publications']:
        row = dict(source)
        kind = row.pop('kind')
        if not isinstance(row['authors'], list):
            raise ValueError('Авторы должны быть массивом ID.')
        row['authors'] = tuple(library.get_author(id) for id in row['authors'])
        cls = {'article': Article, 'conference': ConferencePaper}[kind]
        library.add_publication(cls(**row))
    return library


def to_xml(data):
    root = ET.Element('library')
    authors = ET.SubElement(root, 'authors')
    for row in data['authors']:
        ET.SubElement(authors, 'author', {k: str(v) for k, v in row.items()})
    publications = ET.SubElement(root, 'publications')
    for row in data['publications']:
        node = ET.SubElement(publications, 'publication',
                             {k: str(v) for k, v in row.items() if k != 'authors'})
        for id in row['authors']:
            ET.SubElement(node, 'author', ref=str(id))
    ET.indent(root)
    return ET.tostring(root, encoding='unicode', xml_declaration=True)


def from_xml(text):
    root = ET.fromstring(text)
    if root.tag != 'library' or root.attrib or [n.tag for n in root] != ['authors', 'publications']:
        raise ValueError('Неверная структура XML.')
    data = {'authors': [], 'publications': []}
    for container in root:
        if container.attrib:
            raise ValueError('Лишние атрибуты контейнера.')
        for node in container:
            row = dict(node.attrib)
            row['id'] = int(row['id'])
            if container.tag == 'authors':
                if node.tag != 'author' or len(node):
                    raise ValueError('Неверная структура автора.')
            else:
                if node.tag != 'publication':
                    raise ValueError('Неверный элемент публикации.')
                row['year'] = int(row['year'])
                row['authors'] = []
                for author in node:
                    if author.tag != 'author' or set(author.attrib) != {'ref'} or len(author):
                        raise ValueError('Неверная ссылка на автора.')
                    row['authors'].append(int(author.attrib['ref']))
            data[container.tag].append(row)
    return data


def load(path):
    try:
        path = Path(path)
        text = path.read_text(encoding='utf-8-sig')
        if path.suffix.lower() == '.json':
            data = json.loads(text)
        elif path.suffix.lower() == '.xml':
            data = from_xml(text)
        else:
            raise ValueError('Нужен файл .json или .xml.')
        return from_dict(data)
    except (OSError, UnicodeError, ValueError, TypeError, KeyError, ET.ParseError, LibraryError) as exc:
        raise StorageError(f'Не удалось загрузить данные: {exc}') from exc


def save(library, path):
    temporary = None
    try:
        path = Path(path)
        data = to_dict(library)
        if path.suffix.lower() == '.json':
            text = json.dumps(data, ensure_ascii=False, indent=2)
        elif path.suffix.lower() == '.xml':
            text = to_xml(data)
        else:
            raise ValueError('Нужен файл .json или .xml.')
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent, delete=False) as file:
            temporary = file.name
            file.write(text)
        os.replace(temporary, path)
    except (OSError, ValueError, TypeError, LibraryError) as exc:
        raise StorageError(f'Не удалось сохранить данные: {exc}') from exc
    finally:
        if temporary and os.path.exists(temporary):
            os.unlink(temporary)
