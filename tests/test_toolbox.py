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


class PlanetaryHoursTests(unittest.TestCase):
    def hours(self, instant='2026-03-20T12:00:00+00:00', lat=51.4779, lon=0, zone='Europe/London'):
        return t.planetary_hours(stamp(instant), lat, lon, zone)

    def test_equinox_solar_events_and_sequence(self):
        r = self.hours(); h = r['hours']
        self.assertEqual(r['day_ruler'], 'Venus')
        self.assertEqual(len(h), 24)
        self.assertEqual(h[0]['planet'], 'Venus')
        # Greenwich equinox sunrise is approximately 06:00 UTC, sunset 18:15.
        self.assertLess(abs(h[0]['start_ms']-stamp('2026-03-20T06:00:00+00:00')), 20*60000)
        self.assertLess(abs(h[12]['start_ms']-stamp('2026-03-20T18:15:00+00:00')), 20*60000)
        for i in range(23):
            self.assertEqual(h[i]['end_ms'], h[i+1]['start_ms'])
            self.assertEqual(t.ORDER[(t.ORDER.index(h[i]['planet'])+1)%7], h[i+1]['planet'])
        for half in (h[:12], h[12:]):
            durations = [x['end_ms']-x['start_ms'] for x in half]
            self.assertLessEqual(max(durations)-min(durations), 1)
        self.assertEqual(sum(x['current'] for x in h), 1)

    def test_sunrise_sunset_and_all_hour_boundaries(self):
        r = self.hours(); h = r['hours']
        for entry in h:
            for delta in (-1, 0, 1):
                instant = entry['start_ms']+delta
                result = t.planetary_hours(instant, 51.4779, 0, 'Europe/London')
                self.assertTrue(result['available'], (entry['number'], delta, result))
                active = [x for x in result['hours'] if x['current']]
                self.assertEqual(len(active), 1)
                if entry['number'] > 1:
                    expected = entry['number']-1 if delta == -1 else entry['number']
                    self.assertEqual(active[0]['number'], expected)
        at_next = t.planetary_hours(h[-1]['end_ms'], 51.4779, 0, 'Europe/London')
        self.assertEqual(at_next['hours'][0]['planet'], 'Saturn')
        self.assertTrue(at_next['hours'][0]['current'])

    def test_before_dawn_previous_day(self):
        r = self.hours('2026-03-21T03:00:00+00:00')
        self.assertEqual(r['solar_date'], '2026-03-20')
        self.assertEqual(r['day_ruler'], 'Venus')
        self.assertGreater(next(x['number'] for x in r['hours'] if x['current']), 12)

    def test_dst_transition_uses_elapsed_time(self):
        for date, offsets in [('2026-03-07T18:00:00+00:00', ('-0500', '-0400')), ('2026-10-31T18:00:00+00:00', ('-0400', '-0500'))]:
            r = self.hours(date, 40.7128, -74.006, 'America/New_York')
            rendered = t.hours_text(stamp(date), 40.7128, -74.006, 'America/New_York')
            for offset in offsets: self.assertIn(offset, rendered)
            night = r['hours'][12:]
            durations = [x['end_ms']-x['start_ms'] for x in night]
            self.assertLessEqual(max(durations)-min(durations), 1)

    def test_non_hour_zones_and_dateline(self):
        for lat, lon, zone in [(27.7,85.3,'Asia/Kathmandu'),(-43.95,-176.55,'Pacific/Chatham'), (1.87,-157.4,'Pacific/Kiritimati')]:
            r = self.hours(lat=lat, lon=lon, zone=zone)
            self.assertTrue(r['available'])
            self.assertEqual(sum(x['current'] for x in r['hours']),1)
            self.assertEqual(r['day_ruler'], t.WEEKDAY[dt.date.fromisoformat(r['solar_date']).weekday()])
        self.assertIn('+0545', t.hours_text(stamp('2026-03-20T12:00:00+00:00'),27.7,85.3,'Asia/Kathmandu'))

    def test_polar_day_night_and_transition(self):
        for lat in (-90, 90, 78.2):
            for date in ('2026-06-21T12:00:00+00:00','2026-12-21T12:00:00+00:00'):
                self.assertFalse(self.hours(date,lat,15,'UTC')['available'])
        with patch.object(t, '_event', return_value=None):
            self.assertFalse(self.hours()['available'])

    def test_bad_input_and_supported_edges(self):
        for lat,lon in [(float('nan'),0),(0,float('inf')),(91,0),(0,-181)]:
            with self.assertRaises(ValueError): self.hours(lat=lat,lon=lon)
        with self.assertRaises(ValueError): self.hours(zone='not/a-zone')
        with self.assertRaises(ValueError): t.date_stamp('2000-12-31','UTC')
        for date in ('2001-01-02','2100-12-30'):
            self.assertTrue(t.planetary_hours(t.date_stamp(date,'UTC'),0,0,'UTC')['available'])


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


if __name__ == '__main__': unittest.main()
