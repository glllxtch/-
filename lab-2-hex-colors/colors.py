"""Проверка синтаксиса HEX-цветов CSS: 3, 4, 6 или 8 цифр после #."""
from pathlib import Path
import re
import unicodedata

HEX_COLOR = re.compile(r'#(?:[0-9A-Fa-f]{3}|[0-9A-Fa-f]{4}|[0-9A-Fa-f]{6}|[0-9A-Fa-f]{8})')
CANDIDATE = re.compile(r'(?<![\w#-])#[\w-]+')


def is_valid_color(value):
    return isinstance(value, str) and HEX_COLOR.fullmatch(value) is not None


def find_colors(text):
    result = []
    for match in CANDIDATE.finditer(text):
        # Комбинируемый знак не должен позволять взять часть неверного токена.
        start, end = match.span()
        before = text[start - 1] if start else ''
        after = text[end] if end < len(text) else ''
        if any(c and unicodedata.category(c).startswith('M') for c in (before, after)):
            continue
        if is_valid_color(match.group()):
            result.append(match.group())
    return result


def find_colors_in_file(path):
    return find_colors(Path(path).read_text(encoding='utf-8-sig'))
