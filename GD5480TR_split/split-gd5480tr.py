#!/usr/bin/env python3
"""Split GD5480TR-small.pdf into one PDF per chapter / appendix, keeping and
extending its outline.

The source is the native FrameMaker 5.1 / Acrobat Distiller 3.0 PDF of the
CL-GD5480 Technical Reference Manual, First Edition, November 1996. It has a
real text layer and arrives with an outline of 629 bookmarks. It is
owner-password encrypted (RC4, copying disallowed), so it is decrypted with
qpdf into a temporary file first; the parts are written unencrypted.

What is done:

  * every chapter and appendix becomes a part, with its tab-divider page
    (which comes *before* the page the source bookmark points to) kept with
    it;
  * the source outline is carried into the parts, remapped to the new page
    numbering. Every numbered entry is verified against the page it claims
    by finding its number at the head of a line there. Two level-1 entries
    of the source, APPENDIXES and INDEXES, point into the table of contents
    (pp. 11 and 16) rather than at the material; they are dropped as roots
    and their children are placed by their own page numbers. Likewise the
    level-2 entries ASCII CHARACTER SET (p. 662) and EXTENDED DISPLAY MODES
    (p. 1) hang under TABLE OF CONTENTS in the source and are placed by page;
  * figure and table captions are added as bookmarks. The manual has no
    list of figures or tables, so they are read off the body: a caption is a
    line beginning "Figure n-m." or "Table n-m."; "(cont.)" repeats are
    skipped, and where FrameMaker set a side-note paragraph on the caption
    line the shortest non-sentence candidate on that page wins.
"""
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(os.path.dirname(HERE), 'GD5480TR-small.pdf')
NPAGES = 662

TITLE = 'CL-GD5480 Technical Reference Manual'

# (slug, first PDF page, last PDF page, root bookmark title)
PARTS = [
    ('00-front-matter',                              1,   3, 'Front Matter'),
    ('01-table-of-contents',                         4,  17, 'Table of Contents'),
    ('02-chapter-01-introduction',                  18,  21, '1. Introduction'),
    ('03-chapter-02-overview',                      22,  33, '2. Overview'),
    ('04-chapter-03-data-book',                     34,  75, '3. Data Book'),
    ('05-chapter-04-vga-core-registers',            76, 151, '4. VGA Core Registers'),
    ('06-chapter-05-bitblt-extension-registers',   152, 181, '5. BitBLT Extension Registers'),
    ('07-chapter-06-video-capture-and-window-registers', 182, 265,
     '6. Video Capture and Window Registers'),
    ('08-chapter-07-pci-configuration-registers',  266, 279, '7. PCI Configuration Registers'),
    ('09-chapter-08-miscellaneous-extension-registers', 280, 331,
     '8. Miscellaneous Extension Registers'),
    ('10-chapter-09-programming-notes',            332, 447, '9. Programming Notes'),
    ('11-chapter-10-detailed-pin-descriptions',    448, 457, '10. Detailed Pin Descriptions'),
    ('12-chapter-11-electrical-specifications',    458, 471, '11. Electrical Specifications'),
    ('13-appendix-a1-connector-pinouts',           472, 477, 'A1. Connector Pinouts'),
    ('14-appendix-b1-layout-guidelines',           478, 483, 'B1. Layout Guidelines'),
    ('15-appendix-b2-pci-bus-reference-design',    484, 501, 'B2. PCI Bus Reference Design'),
    ('16-appendix-b3-memory-configurations',       502, 507, 'B3. Memory Configurations'),
    ('17-appendix-b4-current-reference',           508, 509, 'B4. Current Reference'),
    ('18-appendix-b5-configuration-notes',         510, 513, 'B5. Configuration Notes'),
    ('19-appendix-b6-signature-generator',         514, 521, 'B6. Signature Generator'),
    ('20-appendix-b7-pin-scan',                    522, 529, 'B7. Pin Scan'),
    ('21-appendix-b8-ddc2b-i2c-support',           530, 531, 'B8. DDC2B/I2C Support'),
    ('22-appendix-b9-genlock-support',             532, 535, 'B9. GENLOCK Support'),
    ('23-appendix-b10-manufacturing-test',         536, 541, 'B10. Manufacturing Test'),
    ('24-appendix-b11-general-purpose-io',         542, 549, 'B11. General-Purpose I/O'),
    ('25-appendix-c1-software-support',            550, 555, 'C1. Software Support'),
    ('26-appendix-c2-vga-bios',                    556, 609, 'C2. VGA BIOS'),
    ('27-appendix-c3-bios-extensions',             610, 619, 'C3. BIOS Extensions'),
    ('28-appendix-d1-bbs-ftp-and-www',             620, 623,
     'D1. Cirrus Logic BBS, FTP, and WWW'),
    ('29-appendix-e1-glossary',                    624, 637, 'E1. Glossary and Bibliography'),
    ('30-register-index',                          638, 643, 'Register Index'),
    ('31-index',                                   644, 659, 'Index'),
    ('32-back-matter',                             660, 662, 'Back Matter'),
]

# Source level-1 entries that are not parts of their own: they are replaced by
# the part roots above. Their level-2 children are kept and placed by page.
SOURCE_ROOTS = {
    'COVER', 'TABLE OF CONTENTS', '1. INTRODUCTION', '2. OVERVIEW',
    '3. DATA BOOK', '4. VGA CORE REGISTERS', '5. BITBLT EXTENSION REGISTERS',
    '6. VIDEO CAPTURE AND WINDOW REGISTERS', '7. PCI CONFIGURATION REGISTERS',
    '8. MISCELLANEOUS EXTENSION REGISTERS', '9. PROGRAMMING NOTES',
    '10. DETAILED PIN DESCRIPTIONS', '11. ELECTRICAL SPECIFICATIONS',
    'APPENDIXES', 'INDEXES',
}
# Level-2 entries that name a whole appendix or index part: they become that
# part's root (the root title above), not an entry inside it.
PART_ALIASES = {
    'A1. CONNECTOR PINOUTS', 'B1. LAYOUT GUIDELINES',
    'B2. PCI BUS REFERENCE DESIGN', 'B3. MEMORY CONFIGURATIONS',
    'B4. CURRENT REFERENCE', 'B5. CONFIGURATION NOTES',
    'B6. SIGNATURE GENERATOR', 'B7. PIN SCAN', 'B8. DDC2B/I2C SUPPORT',
    'B9. GENLOCK SUPPORT', 'B10. MANUFACTURING TEST',
    'B11. GENERAL-PURPOSE I/O', 'C1. SOFTWARE SUPPORT', 'C2. VGA BIOS',
    'C3. BIOS EXTENSIONS', 'D1. CIRRUS LOGIC BBS, FTP, AND WWW',
    'E1. GLOSSARY', 'REGISTER INDEX', 'INDEX',
}

CAPTION = re.compile(
    r'^(\s*)(Figure|Table)\s+([0-9]{1,2}|[A-E][0-9]{1,2})-([0-9]{1,2})\.\s*(.*?)\s*$')
HEADING = re.compile(r'^\s*([0-9]{1,2}(?:\.[0-9]{1,2}){0,3})\.?\s')


def pages_of(path):
    out = subprocess.run(['pdftotext', '-layout', path, '-'],
                         capture_output=True, text=True, check=True).stdout
    chunks = out.split('\f')
    while chunks and not chunks[-1].strip():
        chunks.pop()
    return chunks


def read_outline(path):
    dump = subprocess.run(['pdftk', path, 'dump_data_utf8'],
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


def verify(title, page_text):
    """Does this entry's paragraph number start a line on its page?

    Entries without a number of at least two components (front-matter
    titles, the databook's own unnumbered headings) are taken on trust.
    """
    m = re.match(r'^([0-9]{1,2}(?:\.[0-9]{1,2}){1,3})\s', title)
    if not m:
        return True
    want = m.group(1)
    # The Data Book (chapter 3) is set in two columns, so a heading may
    # start the right-hand column, after a run of spaces mid-line.
    right = re.compile(r'\s{3}%s\s' % re.escape(want))
    for line in page_text.split('\n'):
        h = HEADING.match(line)
        if h and h.group(1) == want:
            return True
        if right.search(line):
            return True
    return False


def find_captions(pages):
    """(kind, number, page, line index, title) of every caption, first
    printing only."""
    out, seen = [], set()
    for i, page in enumerate(pages, 1):
        cands = {}
        for n, line in enumerate(page.split('\n')):
            m = CAPTION.match(line)
            if not m:
                continue
            kind = m.group(2)
            num = '%s-%s' % (m.group(3), m.group(4))
            text = m.group(5)
            if not text or text.endswith('(cont.)'):
                continue
            # Strip footnote markers left on the caption line ("VREF a").
            text = re.sub(r'\s+[a-c]$', '', text)
            sentence = text.endswith('.') or len(text) > 80
            cands.setdefault((kind, num), []).append((sentence, len(text), n, text))
        for key in sorted(cands, key=lambda k: min(c[2] for c in cands[k])):
            best = sorted(cands[key])[0]
            if best[0]:
                continue                     # only prose on that line
            # Numbering restarts inside the databook (Chapter 3 carries its
            # own Tables 1-1 ...), so uniqueness is per (page range, number);
            # scope it by part when used.
            out.append((key[0], key[1], i, best[2], best[3]))
    # Keep the first printing within each part.
    final = []
    for slug, first, last, _ in PARTS:
        seen = set()
        for c in out:
            if first <= c[2] <= last and (c[0], c[1]) not in seen:
                seen.add((c[0], c[1]))
                final.append(c)
    return final


def tidy(title):
    """Source bookmark titles are upper case at levels 1-2 for appendices
    and use (tm)/(r) for marks; keep them as they are except for doubled
    spaces."""
    return re.sub(r'\s{2,}', ' ', title).strip()


def main():
    with tempfile.TemporaryDirectory() as tmp:
        dec = os.path.join(tmp, 'decrypted.pdf')
        subprocess.run(['qpdf', '--decrypt', SRC, dec], check=True)
        pages = pages_of(dec)
        assert len(pages) == NPAGES, len(pages)

        outline = read_outline(dec)
        placed, rejected, dropped = [], [], []
        for title, level, page in outline:
            if level == 1 and title in SOURCE_ROOTS | {'READER RESPONSE CARD',
                                                       'SALES OFFICES'}:
                if title in ('READER RESPONSE CARD', 'SALES OFFICES'):
                    placed.append((title.title(), 2, page))
                else:
                    dropped.append(title)
                continue
            if level == 2 and title in PART_ALIASES:
                dropped.append(title)
                continue
            if level == 1:
                sys.exit('unexpected level-1 bookmark %r' % title)
            if verify(title, pages[page - 1]):
                placed.append((tidy(title), level, page))
            else:
                rejected.append((title, page))
        print('outline: %d bookmarks; %d replaced by part roots, %d carried '
              'and verified, %d unverified'
              % (len(outline), len(dropped), len(placed), len(rejected)))
        for title, page in rejected:
            print('   unverified: %-58s PDF page %d' % (title[:58], page))

        caps = find_captions(pages)
        print('captions: %d located (%d figures, %d tables)'
              % (len(caps), sum(c[0] == 'Figure' for c in caps),
                 sum(c[0] == 'Table' for c in caps)))

        # Page conservation.
        assert PARTS[0][1] == 1 and PARTS[-1][2] == NPAGES
        for a, b in zip(PARTS, PARTS[1:]):
            assert a[2] + 1 == b[1], (a, b)

        total, nmarks, carried = 0, 0, 0
        for slug, first, last, root in PARTS:
            dest = os.path.join(HERE, slug + '.pdf')
            subprocess.run(['pdftk', dec, 'cat', '%d-%d' % (first, last),
                            'output', dest], check=True)

            marks = [(root, 1, 1, (-2, -1))]
            for title, level, page in placed:
                if first <= page <= last:
                    # Source level 2 -> 2 in the part, level 3 -> 3, etc.;
                    # the root replaces the source's level 1.
                    marks.append((title, level, page - first + 1, (-1, 0)))
                    carried += 1
            for kind, num, page, line, title in caps:
                if first <= page <= last:
                    marks.append(('%s %s. %s' % (kind, num, title), 9,
                                  page - first + 1, (line, 1)))

            # Captions hang off the heading above them; no level may skip
            # (that is what makes pdftk insert blank placeholders).
            marks.sort(key=lambda m: (m[2], m[3]))
            heading, fixed = 1, []
            for t, lv, pg, _ in marks:
                if lv == 9:
                    lv = heading + 1
                else:
                    lv = min(lv, heading + 1)
                    heading = lv
                fixed.append((t, lv, pg))

            data = ['InfoBegin', 'InfoKey: Title',
                    'InfoValue: %s - %s' % (TITLE, root)]
            for t, lv, pg in fixed:
                data += ['BookmarkBegin', 'BookmarkTitle: %s' % t,
                         'BookmarkLevel: %d' % lv, 'BookmarkPageNumber: %d' % pg]
            info = os.path.join(tmp, 'info.txt')
            with open(info, 'w') as fh:
                fh.write('\n'.join(data) + '\n')
            subprocess.run(['pdftk', dest, 'update_info_utf8', info,
                            'output', dest + '.tmp'], check=True)
            os.replace(dest + '.tmp', dest)

            n = int(re.search(r'NumberOfPages: (\d+)',
                              subprocess.run(['pdftk', dest, 'dump_data'],
                                             capture_output=True,
                                             text=True).stdout).group(1))
            assert n == last - first + 1, (slug, n)
            total += n
            nmarks += len(fixed)
            print('%-58s pp %3d-%3d  %3d pages  %3d bookmarks'
                  % (slug + '.pdf', first, last, n, len(fixed)))
        assert carried == len(placed), (carried, len(placed))
        print('total %d pages (source has %d), %d bookmarks (%d carried from '
              'the source, %d part roots, %d captions)'
              % (total, NPAGES, nmarks, carried, len(PARTS), len(caps)))


if __name__ == '__main__':
    if not os.path.exists(SRC):
        sys.exit('%s not found - see the root README for how to identify it' % SRC)
    main()
