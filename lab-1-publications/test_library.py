from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from errors import DuplicateError, StorageError, ValidationError
from publications import Article, ConferencePaper
from storage import load, save, to_dict

DATA = Path(__file__).parent / 'data'


class LibraryTests(unittest.TestCase):
    def setUp(self):
        self.lib = load(DATA / 'publications.json')

    def test_examples(self):
        self.assertEqual(to_dict(self.lib), to_dict(load(DATA / 'publications.xml')))
        article, paper = self.lib.publications
        self.assertIsInstance(article, Article)
        self.assertIsInstance(paper, ConferencePaper)
        self.assertIs(article.authors[0], paper.authors[0])
        self.assertEqual(self.lib.search('НАУЧНЫХ'), (article,))

    def test_validation(self):
        author = self.lib.authors[0]
        with self.assertRaises(DuplicateError):
            self.lib.add_author(author)
        with self.assertRaises(ValidationError):
            Article(3, 'Статья', 2025, (author, author), 'Журнал', 'DOI')

    def test_round_trip(self):
        with TemporaryDirectory() as folder:
            for ext in ('.xml', '.json'):
                path = Path(folder) / ('copy' + ext)
                save(self.lib, path)
                self.assertEqual(to_dict(load(path)), to_dict(self.lib))

    def test_missing_author(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / 'bad.xml'
            xml = (DATA / 'publications.xml').read_text(encoding='utf-8')
            path.write_text(xml.replace('ref="1"', 'ref="999"'), encoding='utf-8')
            with self.assertRaises(StorageError):
                load(path)
