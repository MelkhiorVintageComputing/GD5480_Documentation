"""Shared access to the source manual for the generators in this directory.

The source, GD5480TR-small.pdf, is owner-password encrypted; it is decrypted
with qpdf into a cache directory and its text extracted once with
`pdftotext -layout`, which preserves the column layout of the register and
bit tables. Nothing here writes into the repository.
"""
import functools
import hashlib
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(os.path.dirname(HERE), 'GD5480TR-small.pdf')
SCAN = os.path.join(os.path.dirname(HERE), 'GD5480TR.pdf')
SHA256 = 'f7191b5a77710cf50fc6b64a823fbf31af2a41356543fffd4ed3795736c8144e'
NPAGES = 662
CACHE = os.environ.get('GD5480_CACHE',
                       os.path.join(os.path.expanduser('~'), '.cache', 'gd5480-doc'))

# PDF page ranges of the parts, as produced by split-gd5480tr.py. Duplicated
# from there (rather than imported) so the generators do not depend on pdftk.
PART_RANGES = [
    ('00-front-matter', 1, 3), ('01-table-of-contents', 4, 17),
    ('02-chapter-01-introduction', 18, 21), ('03-chapter-02-overview', 22, 33),
    ('04-chapter-03-data-book', 34, 75),
    ('05-chapter-04-vga-core-registers', 76, 151),
    ('06-chapter-05-bitblt-extension-registers', 152, 181),
    ('07-chapter-06-video-capture-and-window-registers', 182, 265),
    ('08-chapter-07-pci-configuration-registers', 266, 279),
    ('09-chapter-08-miscellaneous-extension-registers', 280, 331),
    ('10-chapter-09-programming-notes', 332, 447),
    ('11-chapter-10-detailed-pin-descriptions', 448, 457),
    ('12-chapter-11-electrical-specifications', 458, 471),
    ('13-appendix-a1-connector-pinouts', 472, 477),
    ('14-appendix-b1-layout-guidelines', 478, 483),
    ('15-appendix-b2-pci-bus-reference-design', 484, 501),
    ('16-appendix-b3-memory-configurations', 502, 507),
    ('17-appendix-b4-current-reference', 508, 509),
    ('18-appendix-b5-configuration-notes', 510, 513),
    ('19-appendix-b6-signature-generator', 514, 521),
    ('20-appendix-b7-pin-scan', 522, 529),
    ('21-appendix-b8-ddc2b-i2c-support', 530, 531),
    ('22-appendix-b9-genlock-support', 532, 535),
    ('23-appendix-b10-manufacturing-test', 536, 541),
    ('24-appendix-b11-general-purpose-io', 542, 549),
    ('25-appendix-c1-software-support', 550, 555),
    ('26-appendix-c2-vga-bios', 556, 609),
    ('27-appendix-c3-bios-extensions', 610, 619),
    ('28-appendix-d1-bbs-ftp-and-www', 620, 623),
    ('29-appendix-e1-glossary', 624, 637),
    ('30-register-index', 638, 643), ('31-index', 644, 659),
    ('32-back-matter', 660, 662),
]


def part_of(page):
    """(part file name, page within that part) for a source PDF page."""
    for slug, first, last in PART_RANGES:
        if first <= page <= last:
            return slug + '.pdf', page - first + 1
    raise ValueError(page)


def _check_source():
    if not os.path.exists(SRC):
        sys.exit('%s not found - see the root README for how to identify it' % SRC)
    h = hashlib.sha256()
    with open(SRC, 'rb') as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b''):
            h.update(chunk)
    if h.hexdigest() != SHA256:
        print('warning: %s is not the edition this was derived from '
              '(SHA-256 mismatch); page numbers may not line up' % SRC,
              file=sys.stderr)


@functools.lru_cache(None)
def decrypted():
    _check_source()
    os.makedirs(CACHE, exist_ok=True)
    dec = os.path.join(CACHE, 'GD5480TR-decrypted.pdf')
    if not os.path.exists(dec) or os.path.getmtime(dec) < os.path.getmtime(SRC):
        subprocess.run(['qpdf', '--decrypt', SRC, dec + '.tmp'], check=True)
        os.replace(dec + '.tmp', dec)
    return dec


@functools.lru_cache(None)
def pages():
    """Layout text of every page, index 0 = PDF page 1."""
    out = subprocess.run(['pdftotext', '-layout', decrypted(), '-'],
                         capture_output=True, text=True, check=True).stdout
    chunks = out.split('\f')
    while chunks and not chunks[-1].strip():
        chunks.pop()
    assert len(chunks) == NPAGES, len(chunks)
    return chunks


def page(n):
    return pages()[n - 1]


FOLIO = re.compile(r'^(?:[0-9]{1,2}|[A-E][0-9]{1,2}|F)-(?:[0-9]{1,3}|[ivx]+)$')


@functools.lru_cache(None)
def folios():
    """PDF page -> printed folio (e.g. 92 -> '4-17'), read off the footer."""
    out = {}
    for i, text in enumerate(pages(), 1):
        lines = [l for l in text.split('\n') if l.strip()]
        for line in reversed(lines[-3:]):
            toks = [t for t in re.split(r'\s{2,}', line.strip())]
            hits = [t for t in toks if FOLIO.match(t)]
            if hits:
                out[i] = hits[0]
                break
    return out


@functools.lru_cache(None)
def folio_to_page():
    m = {}
    for p, f in folios().items():
        m.setdefault(f, p)
    return m


@functools.lru_cache(None)
def outline():
    dump = subprocess.run(['pdftk', decrypted(), 'dump_data_utf8'],
                          capture_output=True, text=True, check=True).stdout
    out, title, level = [], None, None
    for line in dump.split('\n'):
        if line.startswith('BookmarkTitle: '):
            title = line[15:]
        elif line.startswith('BookmarkLevel: '):
            level = int(line[15:])
        elif line.startswith('BookmarkPageNumber: '):
            out.append((title, level, int(line[20:])))
    return out


def body_lines(n):
    """Lines of PDF page n without the running header and footer."""
    lines = page(n).split('\n')
    while lines and not lines[-1].strip():
        lines.pop()
    if lines and ('Copyright 1996' in lines[-1] or FOLIO.match(lines[-1].strip())
                  or 'November 1996' in lines[-1]):
        lines.pop()
    i = 0
    while i < len(lines) and not lines[i].strip():
        i += 1
    if i < len(lines) and 'CL-GD5480 Technical Reference Manual' in lines[i]:
        lines = lines[i + 1:]
    return lines


def write_csv(path, header, rows):
    import csv
    with open(path, 'w', newline='') as fh:
        w = csv.writer(fh, lineterminator='\n')
        w.writerow(header)
        w.writerows(rows)


def md_cell(s):
    return str(s).replace('|', '\\|').replace('\n', '<br>')
