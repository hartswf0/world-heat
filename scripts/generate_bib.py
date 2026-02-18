#!/usr/bin/env python3
import re
import unicodedata
from pathlib import Path

SOURCE = Path('rough.md')
TARGET = Path('bibliography_generated.bib')


def split_authors(line: str) -> list[str]:
    normalized = line.replace(' and ', ', ')
    parts = [part.strip().strip('.') for part in normalized.split(',') if part.strip()]
    authors = []
    seen_others = False
    for part in parts:
        lower = part.lower()
        if re.match(r'^\d+ more$', lower) or (lower.endswith('more') and lower.split()[0].isdigit()):
            if not seen_others:
                authors.append('others')
                seen_others = True
            continue
        if lower in ('others', 'et al', 'et al.'):
            if not seen_others:
                authors.append('others')
                seen_others = True
            continue
        authors.append(part)
    return authors


def format_author(name: str) -> str:
    if name.lower() == 'others':
        return 'others'
    tokens = name.split()
    if len(tokens) == 1:
        return tokens[0]
    return f"{tokens[-1]}, {' '.join(tokens[:-1])}"


def slugify(text: str) -> str:
    clean = unicodedata.normalize('NFKD', text)
    clean = clean.encode('ascii', 'ignore').decode('ascii')
    clean = re.sub(r'[^A-Za-z0-9]', '', clean)
    return clean.lower() or 'entry'


def make_key(title: str, first_author: str, year: str) -> str:
    base_author = first_author.split(',')[0].strip()
    key = slugify(base_author)
    first_word = title.split()[0] if title.split() else 'entry'
    key_word = slugify(first_word)
    year_part = year or 'xxxx'
    return f"{key}{year_part}{key_word}"


def choose_entry_type(venue: str) -> str:
    lower = venue.lower()
    if 'arxiv' in lower:
        return 'article'
    conference_keywords = [
        'conference', 'workshop', 'symposium', 'proceedings', 'meeting',
        'summit', 'colloquium', 'forum', 'icml', 'cvpr', 'neurips', 'iclr',
        'acl', 'ijcai', 'icra', 'usenix', 'facc', 'chi', 'hicss', 'splash',
        'sigir', 'uist', 'cscw', 'chiir', 'dis', 'www', 'aaai', 'cvpr',
    ]
    if any(keyword in lower for keyword in conference_keywords):
        return 'inproceedings'
    article_keywords = ['journal', 'magazine', 'review', 'political geography',
                        'science', 'frontiers', 'philosophy', 'hel', 'bioethics', 'artech']
    if any(keyword in lower for keyword in article_keywords):
        return 'article'
    return 'article'


def entry_field(entry_type: str, venue: str) -> tuple[str, str]:
    if entry_type == 'inproceedings':
        return 'booktitle', venue
    return 'journal', venue


def extract_year(venue: str) -> str:
    years = re.findall(r'(?:19|20)\d{2}', venue)
    return years[-1] if years else ''


def parse_entries(lines: list[str]) -> list[dict]:
    entries = []
    index = 0
    while index < len(lines):
        while index < len(lines) and not lines[index].strip():
            index += 1
        if index >= len(lines):
            break
        title = lines[index].strip()
        index += 1
        while index < len(lines) and not lines[index].strip():
            index += 1
        if index >= len(lines):
            break
        authors = lines[index].strip()
        index += 1
        while index < len(lines) and not lines[index].strip():
            index += 1
        if index >= len(lines):
            break
        venue = lines[index].strip()
        index += 1
        while index < len(lines) and not lines[index].strip():
            index += 1
        if index < len(lines) and lines[index].strip().lower() in {'full text', 'abstract only'}:
            index += 1
        while index < len(lines) and not lines[index].strip():
            index += 1
        entries.append({'title': title, 'authors': authors, 'venue': venue})
    return entries


def build_bib(entries: list[dict]) -> str:
    output = []
    seen_keys = {}
    for entry in entries:
        title = entry['title']
        authors_line = entry['authors']
        venue = entry['venue']
        year = extract_year(venue)
        entry_type = choose_entry_type(venue)
        field_name, field_value = entry_field(entry_type, venue)
        authors = split_authors(authors_line)
        if not authors:
            authors = ['Unknown']
        formatted_authors = [format_author(name) for name in authors]
        key = make_key(title, formatted_authors[0], year)
        count = 1
        base = key
        while key in seen_keys:
            count += 1
            key = f"{base}_{count}"
        seen_keys[key] = True
        safe_title = title.replace('{', '\{').replace('}', '\}')
        author_field = ' and '.join(formatted_authors)
        output.append(f"@{entry_type}{{{key},")
        output.append(f"  title={{{{{safe_title}}}}},")
        output.append(f"  author={{{author_field}}},")
        output.append(f"  {field_name}={{{field_value}}},")
        output.append(f"  year={{{year or 'xxxx'}}},")
        output.append("}\n")
    return '\n'.join(output)


def main() -> None:
    if not SOURCE.exists():
        raise FileNotFoundError('rough.md not found in repository root')
    lines = SOURCE.read_text(encoding='utf-8').splitlines()
    entries = parse_entries(lines)
    bib = build_bib(entries)
    TARGET.write_text(bib, encoding='utf-8')
    print(f'Generated {len(entries)} BibTeX entries into {TARGET}')


if __name__ == '__main__':
    main()
