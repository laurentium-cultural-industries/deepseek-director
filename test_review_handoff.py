"""Read handoff metadata as data. Never execute JavaScript from a received file."""
import base64
import json
from pathlib import Path
import re
import unittest

from screening import message

HERE = Path(__file__).resolve().parent / 'studies'


def slot(text, name):
    values = re.findall(r'<script id="director-' + name + r'" type="application/json">(.*?)</script>', text, re.S)
    if len(values) != 1:
        raise ValueError('Expected one ' + name)
    return json.loads(values[0])


class ReviewHandoff(unittest.TestCase):
    def test_public_page_is_blank(self):
        text = (HERE/'loom/Loom.html').read_text(encoding='utf8')
        for name in ('assignment','review','stills'):
            self.assertIsNone(slot(text, name))

    def test_comparison_includes_only_reviewed_frames(self):
        page = (HERE/'unison/Unison-Review.html').read_text(encoding='utf8')
        notes = json.loads((HERE/'unison/notes.json').read_text(encoding='utf8'))
        self.assertIsNone(slot(page, 'assignment'))
        review = slot(page, 'review')
        src, rev = review['source'], review['revision']
        self.assertEqual(review['schema'], 'director.review/1')
        self.assertEqual(review['correction'], notes)
        self.assertEqual(notes['source_sha256'], src['source_sha256'])
        self.assertEqual(notes['frames'], src['frames'])
        self.assertNotEqual(src['source_sha256'], rev['source_sha256'])
        for key in ('height','width','frames','clock'):
            self.assertEqual(src[key],rev[key])
        self.assertEqual(message(src['source_sha256'],notes['notes'],src['frames']),notes['message'])
        photos = slot(page, 'stills')
        frames = [row['frame'] for row in notes['notes']]
        self.assertIn(review['selected'],frames)
        self.assertEqual([row['frame'] for row in photos], frames)
        self.assertEqual([row['frame'] for row in review['times']], frames)
        for row in photos:
            for side in ('original','after'):
                header, data = row[side].split(',', 1)
                self.assertEqual(header,'data:image/jpeg;base64')
                self.assertTrue(base64.b64decode(data,validate=True).startswith(b'\xff\xd8\xff'))
