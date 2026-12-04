"""Offline, location-independent source-aware ritual correspondences."""
import json

ORDER = ('Saturn', 'Jupiter', 'Mars', 'Sun', 'Venus', 'Mercury', 'Moon')
EMPTY_BOOK = '{"version": 1, "entries": []}'
EXAMPLE_BOOK = json.dumps({'version': 1, 'entries': [{'subject': 'Your planet or element',
    'category': 'Your category (color, incense, etc.)', 'value': 'Your correspondence',
    'source': 'Book title', 'edition': 'Edition', 'page': 'Page or section',
    'notes': 'Personal notes; verify against your reference'}]}, indent=2)


def validate_book(raw):
    if len(raw) > 500000:
        raise ValueError('Correspondence notebook is limited to 500 KB.')
    try:
        book = json.loads(raw)
    except ValueError:
        raise ValueError('Enter valid JSON; use the example for the expected structure.') from None
    if not isinstance(book, dict) or book.get('version') != 1 or not isinstance(book.get('entries'), list):
        raise ValueError('Expected version 1 and an entries list.')
    fields = {'subject', 'category', 'value', 'source', 'edition', 'page', 'notes', 'tradition', 'context', 'status'}
    if set(book) != {'version', 'entries'} or len(book['entries']) > 1000:
        raise ValueError('Use only version and entries, with at most 1000 entries.')
    for entry in book['entries']:
        if not isinstance(entry, dict) or set(entry) - fields:
            raise ValueError('Each entry must contain only the documented text fields.')
        for key in fields:
            if not isinstance(entry.get(key, ''), str) or len(entry.get(key, '')) > 4000:
                raise ValueError('Entry fields must be text, up to 4000 characters each.')
        if entry.get('status', 'Unverified note') not in ENTRY_STATUSES:
            raise ValueError('Choose Unverified note, Checked against source, or Personal practice.')
        if any(not entry.get(key, '').strip() for key in ('subject', 'category', 'value', 'source')):
            raise ValueError('Each entry needs subject, category, value and source (use Personal notes when appropriate).')
    return json.dumps(book, ensure_ascii=False, indent=2)


ENTRY_STATUSES = ('Unverified note', 'Checked against source', 'Personal practice')
CATEGORIES = ('Intention', 'Color', 'Incense', 'Symbol or sigil', 'Ritual tool',
              'Divine name', 'Material', 'Planetary sephirah', 'Planetary letter path',
              'Element', 'Other')


def ritual_brief(epoch_ms, raw_book=EMPTY_BOOK, intention='', focus_planet=''):
    """Build a working brief from astronomy and explicitly user-authored records.

    Does not infer a tradition, generate correspondences, or certify ritual results.
    Source checks are the user's own assertions, not independent verification.
    """
    from moon import _snapshot
    stamp = float(epoch_ms)
    moon = _snapshot(stamp)
    notebook_error = None
    try:
        book = json.loads(validate_book(raw_book))
    except ValueError as exc:
        # A damaged notebook must not disable independent astronomical tools.
        # Do not repair, overwrite or silently treat it as an empty saved notebook.
        book = {'version': 1, 'entries': []}
        notebook_error = str(exc)
    planet = focus_planet.strip()
    if planet and planet not in ORDER:
        raise ValueError('Choose one of the seven planetary rulers, or Any planet.')
    if not isinstance(intention, str) or len(intention) > 4000:
        raise ValueError('Keep the working intention under 4000 characters.')
    lines = ['WORKING BRIEF', 'Intention: ' + (intention.strip() or 'Not yet recorded'),
             'Focus: ' + (planet or 'No planet selected'),
             f"Moon at the selected instant: {moon['phase_name']} · {moon['illumination']*100:.1f}% illuminated",
             'Planetary focus selects notebook entries; no planetary hours or local sky calculations are used.\n']
    entries = [e for e in book['entries'] if not planet or e['subject'].strip().casefold() == planet.casefold()]
    lines.extend(['\nCORRESPONDENCES FROM YOUR NOTEBOOK',
        'Source status is recorded by you. Conflicting traditions and scales are kept separate.'])
    if notebook_error:
        lines.append('Notebook unavailable; saved data has not been changed. ' + notebook_error)
    elif not entries:
        lines.append('No entries for this focus. Add source-based correspondences in the notebook; no automatic table is substituted.')
    for e in entries:
        context = ' / '.join(x for x in (e.get('tradition',''), e.get('context','')) if x.strip()) or 'Context not recorded'
        source = ' · '.join(x for x in (e['source'], e.get('edition',''), e.get('page','')) if x.strip())
        lines.extend([f"{e['subject']} · {e['category']}: {e['value']}", f"  {context}",
                      f"  Source: {source}", f"  Status: {e.get('status', 'Unverified note')}"])
        if e.get('notes','').strip(): lines.append('  Notes: '+e['notes'])
    lines.extend(['\nPREPARATION PROMPTS',
        'Choose correspondences that support your intention within the framework you are using.',
        'Record color scale, sephirah or letter-path context where relevant; these are not interchangeable.',
        'Review colors, incense, symbols, tools, divine names and materials in your source; record personal substitutions as such.',
        'The app organizes lunar information and notes. It does not determine which ritual choices are right for your practice.'])
    return '\n'.join(lines)
