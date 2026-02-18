#!/usr/bin/env python3
"""Basic sanity checking of the generated bibliography via multiple bibliographic APIs."""
from __future__ import annotations

import argparse
import json
import time
from difflib import SequenceMatcher
from pathlib import Path

import requests

SOURCE = Path('rough.md')
REPORT = Path('bibliography_sanity_report.json')
CROSSREF_URL = 'https://api.crossref.org/works'
OPENALEX_URL = 'https://api.openalex.org/works'
SEMANTIC_URL = 'https://api.semanticscholar.org/graph/v1/paper/search'
HEADERS = {'User-Agent': 'bib-checker/1.0 (mailto:youremail@example.com)'}


def parse_entries(limit: int | None = None) -> list[dict]:
    lines = SOURCE.read_text(encoding='utf-8').splitlines()
    entries = []
    idx = 0
    while idx < len(lines):
        while idx < len(lines) and not lines[idx].strip():
            idx += 1
        if idx >= len(lines):
            break
        title = lines[idx].strip()
        idx += 1
        while idx < len(lines) and not lines[idx].strip():
            idx += 1
        if idx >= len(lines):
            break
        authors = lines[idx].strip()
        idx += 1
        while idx < len(lines) and not lines[idx].strip():
            idx += 1
        if idx >= len(lines):
            break
        venue = lines[idx].strip()
        idx += 1
        while idx < len(lines) and not lines[idx].strip():
            idx += 1
        if idx < len(lines) and lines[idx].strip().lower() in {'full text', 'abstract only'}:
            idx += 1
        while idx < len(lines) and not lines[idx].strip():
            idx += 1
        year = ''
        for token in venue.split():
            if token.isdigit() and len(token) == 4:
                year = token
                break
        entries.append({'title': title, 'authors': authors, 'venue': venue, 'year': year})
        if limit and len(entries) >= limit:
            break
    return entries


def query_crossref(title: str, year: str | None) -> dict | None:
    params = {'query.bibliographic': title, 'rows': 1}
    if year:
        params['filter'] = f'from-pub-date:{year}-01-01,until-pub-date:{year}-12-31'
    try:
        resp = requests.get(CROSSREF_URL, params=params, headers=HEADERS, timeout=15)
        resp.raise_for_status()
    except requests.RequestException as exc:
        return {'error': str(exc)}
    payload = resp.json()
    items = payload.get('message', {}).get('items', [])
    if not items:
        return None
    item = items[0]
    titles = item.get('title', [])
    return {
        'source_title': titles[0] if titles else '',
        'doi': item.get('DOI'),
        'year': item.get('issued', {}).get('date-parts', [[None]])[0][0],
        'venue': item.get('container-title', [''])[0],
    }


def query_openalex(title: str, year: str | None) -> dict | None:
    filter_str = f'title.search:{title}'
    if year:
        filter_str += f',publication_year:{year}'
    params = {'filter': filter_str, 'per-page': 1}
    try:
        resp = requests.get(OPENALEX_URL, params=params, headers=HEADERS, timeout=15)
        resp.raise_for_status()
    except requests.RequestException as exc:
        return {'error': str(exc)}
    data = resp.json()
    results = data.get('results', [])
    if not results:
        return None
    item = results[0]
    return {
        'source_title': item.get('title', ''),
        'doi': item.get('doi'),
        'year': item.get('publication_year'),
        'venue': item.get('host_venue', {}).get('display_name'),
    }


def query_semantic(title: str, year: str | None) -> dict | None:
    params = {'query': title, 'limit': 1, 'fields': 'title,year,doi,venue'}
    if year:
        params['year'] = year
    try:
        resp = requests.get(SEMANTIC_URL, params=params, headers=HEADERS, timeout=15)
        resp.raise_for_status()
    except requests.RequestException as exc:
        return {'error': str(exc)}
    payload = resp.json()
    data = payload.get('data', [])
    if not data:
        return None
    paper = data[0]
    return {
        'source_title': paper.get('title', ''),
        'doi': paper.get('doi'),
        'year': paper.get('year'),
        'venue': paper.get('venue'),
    }


def similarity(a: str, b: str) -> float:
    return SequenceMatcher(None, a.lower(), b.lower()).ratio()


SOURCES = [
    ('crossref', query_crossref),
    ('openalex', query_openalex),
    ('semantic', query_semantic),
]


def check_title(title: str, year: str | None) -> dict:
    attempts: list[dict] = []
    best: dict | None = None
    for name, func in SOURCES:
        result = func(title, year)
        attempt = {'source': name}
        if isinstance(result, dict) and 'error' in result:
            attempt.update({'status': 'error', 'error': result['error']})
        elif not result:
            attempt['status'] = 'not_found'
        else:
            attempt.update({
                'status': 'found',
                'doi': result.get('doi'),
                'year': result.get('year'),
                'venue': result.get('venue'),
                'title': result.get('source_title'),
            })
            attempt['match_score'] = similarity(title, result.get('source_title', ''))
            if not best or attempt['match_score'] > best['match_score']:
                best = attempt.copy()
        attempts.append(attempt)
    status = 'found' if best else 'not_found'
    return {'status': status, 'best': best, 'attempts': attempts}


def main() -> None:
    parser = argparse.ArgumentParser(description='Verify whether titles exist via Crossref/OpenAlex/Semantic Scholar.')
    parser.add_argument('--max', type=int, default=50, help='Maximum number of entries to check (default 50).')
    parser.add_argument('--pause', type=float, default=1.0, help='Seconds to wait between API calls (default 1s).')
    parser.add_argument('--output', type=Path, default=REPORT, help='Report file to write (JSON).')
    args = parser.parse_args()

    if not SOURCE.exists():
        raise FileNotFoundError('rough.md not found in repo root')
    entries = parse_entries(limit=args.max)
    report: list[dict] = []
    for idx, entry in enumerate(entries, 1):
        print(f"[{idx}/{len(entries)}] Checking: {entry['title']}")
        result = check_title(entry['title'], entry['year'] or None)
        report.append({
            'title': entry['title'],
            'status': result['status'],
            'best': result['best'],
            'attempts': result['attempts'],
            'query_year': entry['year'],
            'venue': entry['venue'],
        })
        time.sleep(args.pause)

    args.output.write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(f'Report written to {args.output} (checked {len(entries)} titles).')


if __name__ == '__main__':
    main()
