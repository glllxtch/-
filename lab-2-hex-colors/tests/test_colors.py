from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from colors import is_valid_color, find_colors, find_colors_in_file

ROOT = Path(__file__).resolve().parents[1]


class ColorTests(unittest.TestCase):
    def test_short_rgb(self):
        self.assertTrue(is_valid_color('#abc'))

    def test_short_alpha(self):
        self.assertTrue(is_valid_color('#AbC8'))

    def test_long_rgb(self):
        self.assertTrue(is_valid_color('#123aEF'))

    def test_long_alpha(self):
        self.assertTrue(is_valid_color('#012345fF'))

    def test_invalid_lengths(self):
        for n in (0, 1, 2, 5, 7, 9, 20):
            with self.subTest(n=n):
                self.assertFalse(is_valid_color('#' + 'a' * n))

    def test_requires_hash(self):
        self.assertFalse(is_valid_color('aabbcc'))

    def test_no_spaces(self):
        for value in (' #abc', '#abc ', '#ab c'):
            self.assertFalse(is_valid_color(value))

    def test_rejects_non_hex(self):
        for value in ('#ggg', '#\uff11\uff12\uff13', '#аbc', '#zzz123'):
            self.assertFalse(is_valid_color(value))

    def test_rejects_other_types(self):
        for value in (None, 123, True):
            self.assertFalse(is_valid_color(value))

    def test_full_string(self):
        self.assertFalse(is_valid_color('#abc\n'))

    def test_order_and_duplicates(self):
        self.assertEqual(find_colors('#abc #ABC #abc'), ['#abc', '#ABC', '#abc'])

    def test_css_punctuation(self):
        self.assertEqual(find_colors('a{color:#abc;background:#123456;}'), ['#abc', '#123456'])

    def test_does_not_salvage_prefix(self):
        self.assertEqual(find_colors('#abcdefZZ #12345 #123456789'), [])

    def test_token_boundaries(self):
        self.assertEqual(find_colors('word#abc ##abc #abc_def #abc-def'), [])

    def test_unicode_boundary(self):
        self.assertEqual(find_colors('цвет#abc #abcя'), [])

    def test_combining_mark(self):
        self.assertEqual(find_colors('#abc\u0301'), [])

    def test_no_matches(self):
        self.assertEqual(find_colors('Обычный текст без цветов'), [])

    def test_example(self):
        self.assertEqual(find_colors_in_file(ROOT/'data/example.txt'),
                         ['#369', '#AABBCC', '#F08C', '#11223344', '#369'])

    def test_utf8_bom(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/'colors.txt'
            path.write_text('#abc', encoding='utf-8-sig')
            self.assertEqual(find_colors_in_file(path), ['#abc'])

    def test_missing_file(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(FileNotFoundError):
                find_colors_in_file(Path(d)/'missing.txt')

    def test_bad_encoding(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/'bad.bin'; path.write_bytes(b'\xff\xfe')
            with self.assertRaises(UnicodeError):
                find_colors_in_file(path)

    def test_console_survives_missing_file(self):
        with tempfile.TemporaryDirectory() as d:
            result = subprocess.run([sys.executable, str(ROOT/'main.py')],
                input=f'3\n{d}/absent.txt\n1\n#abc\n0\n', text=True, capture_output=True)
            self.assertEqual(result.returncode, 0)
            self.assertIn('Файл недоступен', result.stdout)
            self.assertIn('Корректный HEX-цвет', result.stdout)


if __name__ == '__main__':
    unittest.main()
