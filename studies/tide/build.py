"""Produce a byte-stable offline page, including on Windows."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def source(name):
    return (ROOT / name).read_text(encoding='utf-8')


def build():
    page = source('shell.html')
    for token, file in [('/* FONT */', '../trace/type.css'), ('/* SCRIPT */', 'trace.js')]:
        if page.count(token) != 1:
            raise ValueError(f'Expected exactly one {token} placeholder')
        page = page.replace(token, source(file))
    (ROOT / 'Tide.html').write_bytes(page.encode('utf-8'))


if __name__ == '__main__':
    build()
