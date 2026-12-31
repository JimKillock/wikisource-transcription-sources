#!/usr/bin/env python3
"""Build catalogue.tsv from the CAMENA TEI mirror (nevenjovanovic/camena-neolatinlit).

Superseded by `python3 wstools.py books sources build` in wikisource-transcription-tools
(2026-12-31), which writes catalogue.tsv together with sources/Camena.json, with a work's
_back file as part of the work. Kept for the old standalone use; its table still has 553 rows.

Two header forms: bare TEI.2 tags and TEI.2 with TEIform attributes; both read.

The mirror holds CAMENA's TEI XML texts (CC BY-SA). Each work has a TEI header
with its author, title and the printed edition CAMENA transcribed (sourceDesc:
place, printer, year); a work may be split into several XML files (_1, _2,
_front, _idx). This script groups the files into works and writes one row per
work, so a book project can be chosen without browsing CAMENA by hand.

Usage: python3 build_catalogue.py [--clone DIR] [--out catalogue.tsv]
Clones the mirror (blobless, ~600 MB of text on checkout) into DIR
(default: work/camena-neolatinlit, git-ignored) unless it is already there.
"""
import argparse
import collections
import csv
import html
import os
import re
import subprocess
import sys

MIRROR = 'https://github.com/nevenjovanovic/camena-neolatinlit'
COLLECTIONS = {'cera': 'Epistolae (cera): early modern letters',
               'historicapolitica': 'Historica & politica',
               'poemata': 'Poetica',
               'thesaurus': 'Thesaurus eruditionis (scholarly texts, incl. SJ)'}
# Part suffixes of a work split over several files: _1, _3.2, _1-2, _front, _idx, _index_II.
PART = re.compile(r'(_(front|idx|index|indices)(_[A-Z]+)?|_\d+(\.\d+)?(-\d+)?)$', re.I)
COLUMNS = ['collection', 'work', 'author', 'title', 'short_title', 'edition',
           'parts', 'pages', 'camena_path', 'files']


def text(fragment):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', fragment))).strip()


def first(pattern, s):
    m = re.search(pattern, s, re.S | re.I)
    return (m.group(1) if m.groups() else m.group(0)) if m else ''


def header(path):
    # CAMENA's older TEI.2 files write the tags bare (<titleStmt>); the converted
    # ones carry TEIform attributes (<titleStmt TEIform="titleStmt">), so every tag
    # is matched with any attributes after its name.
    s = open(path, 'rb').read().decode('iso-8859-1', errors='replace')
    stmt = first(r'<titleStmt\b[^>]*>(.*?)</titleStmt\s*>', s)
    src = first(r'<sourceDesc\b[^>]*>(.*?)</sourceDesc\s*>', s)
    titles = [(re.search(r'type\s*=\s*"([^"]*)"', attrs, re.I), body)
              for attrs, body in re.findall(r'<title\b([^>]*)>(.*?)</title\s*>', stmt, re.S | re.I)]
    main = [text(body) for kind, body in titles if not kind or kind[1].lower() not in ('sub', 'short')]
    short = [text(body) for kind, body in titles if kind and kind[1].lower() == 'short']
    return dict(title=main[0] if main else '',
                short=short[0] if short else '',
                author=text(first(r'<author\b[^>]*>(.*?)</author\s*>', stmt)),
                edition=' ; '.join(text(b) for b in re.findall(r'<bibl\b[^>]*>(.*?)</bibl\s*>', src, re.S)),
                href=first(r'<note\b[^>]*type="href"[^>]*>(.*?)</note\s*>', s[:40000]).strip(),
                pages=s.count('<pb'))


def clone(dest):
    if os.path.isdir(os.path.join(dest, '.git')):
        subprocess.run(['git', '-C', dest, 'pull', '-q', '--ff-only'], check=False)
        return
    os.makedirs(os.path.dirname(os.path.abspath(dest)) or '.', exist_ok=True)
    subprocess.run(['git', 'clone', '-q', '--depth', '1', '--filter=blob:none', MIRROR, dest], check=True)


def catalogue(root):
    files = sorted(os.path.join(d, n) for d, _, names in os.walk(root) if '/.git' not in d and '.git' not in d.split(os.sep)
                   for n in names if n.endswith('.xml'))
    works = collections.OrderedDict()
    for f in files:
        coll, name = os.path.relpath(f, root).split(os.sep)[:2]
        h = header(f)
        stem = re.sub(r'\.xml$', '', name, flags=re.I)
        while PART.search(stem):
            stem = PART.sub('', stem)
        key = coll + '/' + stem
        w = works.setdefault(key, dict(headers=[], files=[], pages=0))
        w['headers'].append(h); w['files'].append(f'{coll}/{name}'); w['pages'] += h['pages']
    rows = []
    for key, w in works.items():
        hs = [h for h in w['headers'] if h['title']] or w['headers']
        pick = lambda field: max((h[field] for h in hs), key=len)  # noqa: E731
        editions = collections.Counter(h['edition'] for h in w['headers'] if h['edition'])
        coll, work = key.split('/', 1)
        rows.append(dict(collection=coll, work=work, author=pick('author'), title=pick('title'),
                         short_title=max((h['short'] for h in w['headers']), key=len),
                         edition=editions.most_common(1)[0][0] if editions else '',
                         parts=len(w['files']), pages=w['pages'],
                         camena_path=pick('href'), files=' '.join(w['files'])))
    rows.sort(key=lambda r: (r['collection'], r['author'].casefold(), r['work']))
    return rows


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--clone', default=os.path.join(here, 'work', 'camena-neolatinlit'))
    ap.add_argument('--out', default=os.path.join(here, 'catalogue.tsv'))
    a = ap.parse_args()
    clone(a.clone)
    rows = catalogue(a.clone)
    with open(a.out, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, COLUMNS, delimiter='\t', lineterminator='\n'); w.writeheader(); w.writerows(rows)
    counts = collections.Counter(r['collection'] for r in rows)
    print(f'{len(rows)} works in {len({r["collection"] for r in rows})} collections -> {a.out}')
    for c, n in sorted(counts.items()):
        print(f'  {c}: {n} works ({COLLECTIONS.get(c, "")})')
    return 0


if __name__ == '__main__':
    sys.exit(main())
