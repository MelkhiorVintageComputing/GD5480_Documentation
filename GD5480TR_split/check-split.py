#!/usr/bin/env python3
"""Verify the split parts against the source manual.

  * the parts' page counts sum to the source's 662, in contiguous ranges;
  * the concatenated text of the parts is byte-for-byte the text of the
    whole (decrypted) manual, page by page (`pdftotext -layout`);
  * every part opens under mutool, is unencrypted, and has an outline with
    no blank titles (the placeholders pdftk inserts when a level is skipped)
    and no level that skips one;
  * every bookmark points at a page inside its part.

Exits non-zero on the first class of failure, after reporting all of it.
"""
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gd5480src as g  # noqa: E402


def text_pages(path):
    out = subprocess.run(['pdftotext', '-layout', path, '-'],
                         capture_output=True, text=True, check=True).stdout
    chunks = out.split('\f')
    if chunks and not chunks[-1].strip():
        chunks.pop()
    return chunks


def dump(path):
    return subprocess.run(['pdftk', path, 'dump_data_utf8'],
                          capture_output=True, text=True, check=True).stdout


def main():
    bad = 0
    whole = g.pages()
    expect = 1
    allmarks = 0
    for slug, first, last in g.PART_RANGES:
        path = os.path.join(g.HERE, slug + '.pdf')
        if first != expect:
            print('FAIL %s starts at %d, expected %d' % (slug, first, expect))
            bad += 1
        expect = last + 1
        d = dump(path)
        n = int(re.search(r'NumberOfPages: (\d+)', d).group(1))
        if n != last - first + 1:
            print('FAIL %s has %d pages, expected %d' % (slug, n, last - first + 1))
            bad += 1
        pages = text_pages(path)
        # pdftotext drops a trailing empty page's form feed; compare what
        # is there and require the count to match.
        for k in range(n):
            mine = pages[k] if k < len(pages) else ''
            if mine != whole[first - 1 + k]:
                print('FAIL %s page %d differs from source page %d'
                      % (slug, k + 1, first + k))
                bad += 1
        info = subprocess.run(['mutool', 'info', path], capture_output=True,
                              text=True)
        if info.returncode or 'Encryption' in info.stdout and \
                'Encryption object' in info.stdout:
            print('FAIL %s: mutool info: %s' % (slug, info.stderr.strip()[:200]))
            bad += 1
        marks = re.findall(r'BookmarkTitle: (.*)\nBookmarkLevel: (\d+)\n'
                           r'BookmarkPageNumber: (\d+)', d)
        prev = 0
        for t, lv, pg in marks:
            lv, pg = int(lv), int(pg)
            if not t.strip():
                print('FAIL %s: blank bookmark at level %d' % (slug, lv))
                bad += 1
            if lv > prev + 1:
                print('FAIL %s: level jumps %d -> %d at %r' % (slug, prev, lv, t))
                bad += 1
            if not 1 <= pg <= n:
                print('FAIL %s: bookmark %r points at page %d of %d' % (slug, t, pg, n))
                bad += 1
            prev = lv
        allmarks += len(marks)
    if expect - 1 != g.NPAGES:
        print('FAIL parts end at page %d, source has %d' % (expect - 1, g.NPAGES))
        bad += 1
    print('%d parts, %d pages, %d bookmarks; %s'
          % (len(g.PART_RANGES), expect - 1, allmarks,
             'all checks passed' if not bad else '%d FAILURES' % bad))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
