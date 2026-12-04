import datetime as dt
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'app/src/main/python'))
import toolbox as t


def stamp(value):
    return dt.datetime.fromisoformat(value).timestamp()*1000


class CorrespondenceTests(unittest.TestCase):
    def test_round_trip_source_metadata_and_unicode(self):
        book = json.loads(t.EXAMPLE_BOOK)
        book['entries'][0]['value'] = '☉ custom notes'
        self.assertEqual(json.loads(t.validate_book(json.dumps(book))), book)
        self.assertEqual(json.loads(t.validate_book(t.EMPTY_BOOK))['entries'], [])

    def test_reject_invalid_entries(self):
        for raw in ['[]','{}','null','broken', '{"version":1,"entries":[{}]}']:
            with self.assertRaises(ValueError): t.validate_book(raw)
        book = json.loads(t.EXAMPLE_BOOK)
        book['entries'][0]['source'] = ''
        with self.assertRaises(ValueError): t.validate_book(json.dumps(book))


class WorkingBriefTests(unittest.TestCase):
    def brief(self, **kwargs):
        return t.ritual_brief(stamp('2026-03-20T12:00:00+00:00'),
                              **kwargs)

    def test_source_context_and_exact_planet_filter(self):
        base = dict(subject='Venus', category='Planetary sephirah', value='User example',
                    source='Personal notes', tradition='Personal practice', context='Sephirah context')
        path = dict(base, category='Planetary letter path', context='Letter-path context', status='Personal practice')
        other = dict(base, subject='Sun', value='Unrelated value')
        result = self.brief(raw_book=json.dumps(dict(version=1, entries=[base,path,other])),
                            intention='A chosen intention', focus_planet='Venus')
        for text in ('A chosen intention', 'Sephirah context', 'Letter-path context',
                     'Unverified note', 'Personal practice', 'Source: Personal notes',
                     'Moon at the selected instant', 'PREPARATION PROMPTS'):
            self.assertIn(text, result)
        self.assertNotIn('Unrelated value', result)
        self.assertNotIn('None. Choose another date', result)

    def test_no_invented_correspondences_or_location_inputs(self):
        import inspect
        self.assertEqual(list(inspect.signature(t.ritual_brief).parameters),
                         ['epoch_ms', 'raw_book', 'intention', 'focus_planet'])
        result = self.brief(focus_planet='Sun')
        self.assertIn('No entries for this focus', result)
        self.assertNotIn('FULL SOLAR-DAY SCHEDULE', result)

    def test_app_requests_no_permissions(self):
        import xml.etree.ElementTree as ET
        root = ET.parse(Path(__file__).resolve().parents[1] / 'app/src/main/AndroidManifest.xml').getroot()
        self.assertEqual(root.findall('uses-permission'), [])

    def test_invalid_notebook_does_not_disable_astronomy(self):
        raw = '{"version":1,"entries":[{"source":"incomplete record"}]}'
        result = self.brief(raw_book=raw, focus_planet='Venus')
        self.assertIn('Notebook unavailable; saved data has not been changed.', result)
        self.assertIn('Moon at the selected instant', result)
        self.assertNotIn('No entries for this focus', result)
        # Editing/saving still refuses invalid data: only the read-only brief degrades.
        with self.assertRaises(ValueError): t.validate_book(raw)

    def test_status_and_focus_validation(self):
        book = json.loads(t.EXAMPLE_BOOK)
        book['entries'][0]['status'] = 'Verified by Kraig'
        with self.assertRaises(ValueError): t.validate_book(json.dumps(book))
        with self.assertRaises(ValueError): self.brief(focus_planet='Pluto')
        with self.assertRaises(ValueError): self.brief(intention='x'*4001)


if __name__ == '__main__': unittest.main()
