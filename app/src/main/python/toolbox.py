"""Local planetary hours and user-authored, source-aware correspondences."""
import datetime as dt
import json
import math
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
import astronomy
from moon import DAY_MS, J2000_MS, _time

ORDER = ('Saturn', 'Jupiter', 'Mars', 'Sun', 'Venus', 'Mercury', 'Moon')
WEEKDAY = ('Moon', 'Mars', 'Mercury', 'Jupiter', 'Venus', 'Saturn', 'Sun')
EMPTY_BOOK = '{"version": 1, "entries": []}'
EXAMPLE_BOOK = json.dumps({'version': 1, 'entries': [{'subject': 'Your planet or element',
    'category': 'Your category (color, incense, etc.)', 'value': 'Your correspondence',
    'source': 'Book title', 'edition': 'Edition', 'page': 'Page or section',
    'notes': 'Personal notes; verify against your reference'}]}, indent=2)


def coordinates(latitude, longitude):
    lat, lon = float(latitude), float(longitude)
    if not math.isfinite(lat) or not math.isfinite(lon) or not -90 <= lat <= 90 or not -180 <= lon <= 180:
        raise ValueError('Latitude must be −90 to 90; longitude −180 to 180.')
    return lat, lon


def timezone(name):
    try:
        return ZoneInfo(name.strip())
    except (ZoneInfoNotFoundError, ValueError):
        raise ValueError('Enter an installed IANA time zone, e.g. America/New_York or UTC.') from None


def _event(observer, direction, start, days):
    found = astronomy.SearchRiseSet(astronomy.Body.Sun, observer, direction,
        astronomy.Time((start - J2000_MS) / DAY_MS), days)
    return None if found is None else round(found.ut * DAY_MS + J2000_MS)


def planetary_hours(epoch_ms, latitude, longitude, zone):
    """Sunrise-based day containing instant; intervals are [start,end), in UTC ms.

    Standard apparent sunrise/set at sea level. Civil zone determines weekday;
    DST never changes interval durations. No invented polar substitutions.
    """
    _time(epoch_ms)
    lat, lon = coordinates(latitude, longitude)
    tz = timezone(zone)
    observer = astronomy.Observer(lat, lon, 0)
    # Anchor searches to civil midnights so repeated queries produce identical
    # millisecond boundaries, independent of the requested instant.
    civil_day = dt.datetime.fromtimestamp(epoch_ms / 1000, tz).date()
    rises, sets = [], []
    for delta in range(-2, 3):
        date = civil_day + dt.timedelta(days=delta)
        begin = dt.datetime.combine(date, dt.time(), tz).timestamp()*1000
        end = dt.datetime.combine(date + dt.timedelta(days=1), dt.time(), tz).timestamp()*1000
        if end <= begin:  # A skipped civil date.
            continue
        for direction, events in ((astronomy.Direction.Rise, rises), (astronomy.Direction.Set, sets)):
            event = _event(observer, direction, begin, (end-begin)/DAY_MS)
            if event is not None and begin <= event < end:
                events.append(event)
    previous = [event for event in rises if event <= epoch_ms]
    following = [event for event in rises if event > epoch_ms]
    if not previous or not following:
        return {'available': False, 'reason': 'No daily sunrise cycle near this instant (polar day/night). Planetary hours are unavailable.'}
    rise, next_rise = max(previous), min(following)
    sunsets = [event for event in sets if rise < event < next_rise]
    if len(sunsets) != 1 or next_rise-rise > 1.1*DAY_MS:
        return {'available': False, 'reason': 'A complete daily sunrise–sunset–sunrise cycle is unavailable here. No substitute hours are used.'}
    setting = sunsets[0]
    day = dt.datetime.fromtimestamp(rise / 1000, tz)
    ruler = WEEKDAY[day.weekday()]
    offset = ORDER.index(ruler)
    hours = []
    for i in range(24):
        start, end = (rise, setting) if i < 12 else (setting, next_rise)
        n = i % 12
        a, b = start + round((end-start)*n/12), start + round((end-start)*(n+1)/12)
        hours.append({'number': i+1, 'period': 'Day' if i < 12 else 'Night',
                      'planet': ORDER[(offset+i)%7], 'start_ms': a, 'end_ms': b,
                      'current': a <= epoch_ms < b})
    return {'available': True, 'solar_date': day.date().isoformat(), 'day_ruler': ruler,
            'zone': zone, 'hours': hours}


def hours_text(epoch_ms, latitude, longitude, zone):
    result = planetary_hours(float(epoch_ms), latitude, longitude, zone)
    if not result['available']:
        return result['reason']
    tz = timezone(zone)
    def stamp(ms):
        return dt.datetime.fromtimestamp(ms/1000, tz).strftime('%m-%d %H:%M:%S %z')
    lines = [f"Solar day {result['solar_date']} · {result['day_ruler']} · {zone}",
        '12 equal daylight hours + 12 equal night hours. Before dawn belongs to the previous solar day.',
        'Apparent horizon at sea level; terrain and weather can change observed times.\n']
    for hour in result['hours']:
        lines.append(f"{'▶ ' if hour['current'] else ''}{hour['number']:02} {hour['period']} · {hour['planet']}\n{stamp(hour['start_ms'])} → {stamp(hour['end_ms'])}")
    return '\n'.join(lines)


def date_stamp(date, zone):
    day = dt.date.fromisoformat(date.strip())
    if not dt.date(2001, 1, 2) <= day <= dt.date(2100, 12, 30):
        raise ValueError('Choose a date between 2001-01-02 and 2100-12-30.')
    return dt.datetime.combine(day, dt.time(12), timezone(zone)).timestamp()*1000


def validate_book(raw):
    if len(raw) > 500000:
        raise ValueError('Correspondence notebook is limited to 500 KB.')
    try:
        book = json.loads(raw)
    except ValueError:
        raise ValueError('Enter valid JSON; use the example for the expected structure.') from None
    if not isinstance(book, dict) or book.get('version') != 1 or not isinstance(book.get('entries'), list):
        raise ValueError('Expected version 1 and an entries list.')
    fields = {'subject', 'category', 'value', 'source', 'edition', 'page', 'notes'}
    if set(book) != {'version', 'entries'} or len(book['entries']) > 1000:
        raise ValueError('Use only version and entries, with at most 1000 entries.')
    for entry in book['entries']:
        if not isinstance(entry, dict) or set(entry) - fields:
            raise ValueError('Each entry must contain only the documented text fields.')
        for key in fields:
            if not isinstance(entry.get(key, ''), str) or len(entry.get(key, '')) > 4000:
                raise ValueError('Entry fields must be text, up to 4000 characters each.')
        if any(not entry.get(key, '').strip() for key in ('subject', 'category', 'value', 'source')):
            raise ValueError('Each entry needs subject, category, value and source (use Personal notes when appropriate).')
    return json.dumps(book, ensure_ascii=False, indent=2)
