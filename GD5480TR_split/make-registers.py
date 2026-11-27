#!/usr/bin/env python3
"""registers.csv, register-bits.csv, register-fields.csv and REGISTERS.md
from the register descriptions of chapters 4-8.

Every register description in the manual has the same three-part shape:

  4.12 SR1: Sequencer Clocking Mode               <- heading (also a bookmark)
        I/O Port Address:     3C5h                <- header block
        Index:                01h
        Size (bits):          8
        Access Type:          Read/write

        Bit                 Description [Reset State]
        7:6                 Reserved              <- summary table, one line
        5                   Full Bandwidth           per bit or bit group
        ...
        <prose>

        Bit                 Description
        7:6                 Reserved              <- detailed table: the bit
        5                   Full Bandwidth: If this bit is ...   range, the
                            ...                      field name before the
                                                     colon, and its text

The three parts become, respectively, one row of registers.csv, rows of
register-bits.csv (as printed: a summary line of a multi-byte register such
as GR20-GR21 reads "BLT Width [4] / [12]", bit 4 of each byte in turn) and
rows of register-fields.csv (the fields as the detailed table defines them,
with their full description text).

Headings are taken from the outline (which the split verifies against the
pages) and located in the text by their section number. The running header
and footer of each page are removed, so a description continuing on the
next page reads on without a break; "(cont.)" repeats of the Bit /
Description heading are dropped.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gd5480src as g  # noqa: E402

CHAPTERS = {4: 'VGA Core Registers', 5: 'BitBLT Extension Registers',
            6: 'Video Capture and Window Registers',
            7: 'PCI Configuration Registers',
            8: 'Miscellaneous Extension Registers'}
FIRST, LAST = 77, 331                                    # chapters 4-8

TITLE = re.compile(r'^(\d)\.(\d+)\s+(?:(.+?):\s*)?(.+)$')
HEADKEYS = {
    'I/O Port Address': 'io_port', 'Index': 'index', 'MM/IO Offset': 'mmio_offset',
    'Size (bits)': 'size_bits', 'Access Type': 'access',
    'PCI Configuration Address': 'pci_config_address',
}
HEADKEYS['MMI/O Offset'] = 'mmio_offset'       # spelled both ways
# The colon is missing after a few keys (GR3: "Index", "Access Type").
HEADLINE = re.compile(r'^\s*(%s):?\s{2,}(.*?)\s*$'
                      % '|'.join(re.escape(k) for k in HEADKEYS))
BITHEAD = re.compile(r'^(\s*)Bit\s{2,}Description(?:\s{2,}(Reset State))?\s*$')
# A bit range is "7", "7:6", or a list such as "5, 3:2" (SR3).
BITROW = re.compile(r'^(\s*)(\d{1,2}(?::\d{1,2})?(?:, ?\d{1,2}(?::\d{1,2})?)*)'
                    r'(:?\s{2,})(\S.*?)\s*$')   # CR63 prints bit 0 as "0:"


def outline_registers():
    """(section, abbreviation, name, pdf page) for each register heading."""
    out = []
    for title, level, page in g.outline():
        if level != 2:
            continue
        m = TITLE.match(title)
        if m and int(m.group(1)) in CHAPTERS and FIRST <= page <= LAST:
            # Five palette-DAC registers (4.5-4.9) have no abbreviation.
            out.append(('%s.%s' % (m.group(1), m.group(2)),
                        (m.group(3) or '').strip(), page))
    return out


def stream():
    """All body lines of chapters 4-8 as (pdf page, line)."""
    cont = re.compile(r'^\s*\d\.\d+\s+.*\(cont\.\)\s*$')
    for p in range(FIRST, LAST + 1):
        for line in g.body_lines(p):
            if not cont.match(line):
                yield p, line


def split_sections(regs):
    """Cut the line stream at each register heading; returns the full title
    as printed (the bookmark truncates long ones) and the lines."""
    lines = list(stream())
    starts = []
    pos = 0
    for sec, abbr, page in regs:
        if abbr:
            pat = re.compile(r'^\s*%s\s+(%s):\s*(.+?)\s*$'
                             % (re.escape(sec), re.escape(abbr)))
        else:
            pat = re.compile(r'^\s*%s\s+()(.+?)\s*$' % re.escape(sec))
        for i in range(pos, len(lines)):
            m = pat.match(lines[i][1])
            if m and lines[i][0] >= page:
                starts.append((i, m.group(2)))
                pos = i + 1
                break
        else:
            sys.exit('heading %s %s not found from page %d' % (sec, abbr, page))
    # A section ends at the next heading, or at the next chapter heading
    # ("5. BITBLT ...") / chapter introduction, whichever is first.
    out = []
    for k, (i, name) in enumerate(starts):
        j = starts[k + 1][0] if k + 1 < len(starts) else len(lines)
        body = lines[i + 1:j]
        for n, (p, l) in enumerate(body):
            if re.match(r'^\s*\d\.\s+[A-Z][A-Z /]+$', l):
                body = body[:n]
                break
        out.append((name, lines[i][0], body))
    return out


_VOCAB = None


def vocab():
    """Word counts over the whole manual, hyphenated compounds included,
    counting only words that are not broken at a line end."""
    global _VOCAB
    if _VOCAB is None:
        import collections
        c = collections.Counter()
        for text in g.pages():
            for line in text.split('\n'):
                line = re.sub(r'[A-Za-z]+-\s*$', '', line)
                for w in re.findall(r'[A-Za-z]+(?:-[A-Za-z]+)*', line):
                    c[w.lower()] += 1
        _VOCAB = c
    return _VOCAB


def dedent_join(texts):
    """Join wrapped lines of a description. FrameMaker hyphenates at line
    ends: a trailing '-' before a lower-case continuation is a soft hyphen."""
    s = ''
    for t in texts:
        t = t.strip()
        if not t:
            continue
        if not s:
            s = t
        elif re.search(r'[a-z]-$', s) and t[:1].islower():
            # FrameMaker's soft hyphen ("con-" "tinue") or a real one
            # broken at the line end ("least-" "significant")? Decide by
            # the manual's own usage of the two spellings elsewhere.
            a = re.search(r'([A-Za-z]+)-$', s).group(1)
            b = re.match(r'[A-Za-z]+', t)
            b = b.group(0) if b else ''
            hy, joined = vocab().get((a + '-' + b).lower(), 0), vocab().get((a + b).lower(), 0)
            s = s + t if hy > joined else s[:-1] + t
        elif re.search(r'[A-Z]{2}-$', s) and re.match(r'[A-Z]{2}', t):
            s = s[:-1] + t                      # "WHITE-" "NESS"
        elif re.search(r'[A-Za-z]-$', s):
            s += t                              # real hyphen: "X-" "Y"
        else:
            s += ' ' + t
    return s


def parse_section(body):
    head, summary, fields, reset_col, notes = {}, [], [], None, []
    i, n = 0, len(body)
    # Header block.
    while i < n:
        l = body[i][1]
        m = HEADLINE.match(l)
        if m:
            head[HEADKEYS[m.group(1)]] = m.group(2)
            i += 1
            continue
        if BITHEAD.match(l) or (l.strip() and not m):
            break
        i += 1
    # Summary table.
    if i < n and BITHEAD.match(body[i][1]):
        hm = BITHEAD.match(body[i][1])
        if hm.group(2):
            reset_col = body[i][1].index('Reset State')
        i += 1
        while i < n:
            l = body[i][1]
            m = BITROW.match(l)
            if not m:
                break
            text = m.group(4)
            reset = ''
            if reset_col is not None:
                # The reset value sits under the "Reset State" heading.
                # It starts after the last run of spaces that reaches that
                # column; PCI2C's reset states are BIOS ROM locations such
                # as "ROM 7FFE [7]", so the value itself may contain spaces.
                gaps = [g_ for g_ in re.finditer(r'\s{2,}', l)
                        if g_.start() > len(m.group(1)) + len(m.group(2)) + 1]
                if gaps and gaps[-1].end() >= reset_col - 6:
                    reset = l[gaps[-1].end():].strip()
                    text = l[len(m.group(1)) + len(m.group(2)) +
                             len(m.group(3)):gaps[-1].start()].strip()
            summary.append((m.group(2), text, reset, body[i][0]))
            i += 1
    # Prose, then the detailed table.
    while i < n and not BITHEAD.match(body[i][1]):
        i += 1
    if i < n:
        textcol = None
        i += 1
        cur, lastpage, findent, innote = None, None, None, False
        while i < n:
            p, l = body[i]
            if BITHEAD.match(l):            # repeated on a continuation page
                i += 1
                continue
            if cur is not None and p != lastpage:
                # Left and right pages are indented differently, so the
                # text column is re-learnt from the first bit row of a page.
                textcol, lastpage = None, p
            m = BITROW.match(l)
            # A new field's bit number sits in the bit column (the indent of
            # the first field, give or take the page offset); rows of a table
            # inside a description are indented to the text column or beyond.
            if m and (findent is None or len(m.group(1)) <= findent + 4) and \
                    (textcol is None or len(m.group(1)) < textcol - 4):
                if cur:
                    fields.append(cur)
                textcol = len(m.group(1)) + len(m.group(2)) + len(m.group(3))
                findent = len(m.group(1))
                cur = [m.group(2), [m.group(4)], p, []]
                lastpage = p
                innote = False
            elif cur is not None and textcol is None and not innote:
                # Continuation text before the first bit row of a new page:
                # take it as indented under the current field.
                cur[1].append(l.strip())
            elif cur is not None:
                if not l.strip():
                    (notes if innote else cur[1]).append('')
                elif innote or len(l) - len(l.lstrip()) < textcol - 1:
                    # Text back at the bit column after the table: a NOTE
                    # about the whole register, not part of the last field.
                    innote = True
                    notes.append(l.strip())
                else:
                    cur[1].append(l[textcol:] if len(l) > textcol else l.strip())
            i += 1
        if cur:
            fields.append(cur)
    return head, summary, fields, describe(notes)


def field_name(text):
    m = re.match(r'^(.{1,90}?):\s', text + ' ')
    if m and not re.search(r'\b(If|When|This|The)\b', m.group(1)[:3]):
        return m.group(1).strip()
    return text.strip().rstrip('.')


def describe(lines):
    """Turn a field's text lines into paragraphs; lines set as an inner
    table (runs of three or more spaces inside) keep their line breaks."""
    paras, cur = [], []
    for t in lines:
        if re.search(r'\S\s{3,}\S', t):
            if cur:
                paras.append(dedent_join(cur))
                cur = []
            paras.append(re.sub(r'\s{3,}', ' | ', t.strip()))
        elif not t.strip():
            if cur:
                paras.append(dedent_join(cur))
                cur = []
        else:
            cur.append(t)
    if cur:
        paras.append(dedent_join(cur))
    return '\n'.join(p for p in paras if p)


def bitset(bits):
    """The set of bit numbers a printed range covers ("5, 3:2" -> {5,3,2})."""
    out = set()
    for part in bits.split(','):
        part = part.strip()
        if ':' in part:
            a, b = part.split(':')
            out |= set(range(int(b), int(a) + 1))
        else:
            out.add(int(part))
    return out


def msb_lsb(bits):
    """Highest and lowest bit. For a non-contiguous list (only SR3's
    "5, 3:2") these bound the field; `bits` gives the exact set."""
    s = bitset(bits)
    return max(s), min(s)


def main():
    regs = outline_registers()
    sections = split_sections(regs)
    rrows, brows, frows = [], [], []
    for (sec, abbr, page), (name, hpage, body) in zip(regs, sections):
        head, summary, fields, notes = parse_section(body)
        chap = int(sec.split('.')[0])
        part, pp = g.part_of(hpage)
        key = abbr or name
        rrows.append([abbr, name, sec, CHAPTERS[chap],
                      head.get('io_port', ''), head.get('index', ''),
                      head.get('mmio_offset', ''),
                      head.get('pci_config_address', ''),
                      head.get('size_bits', ''), head.get('access', ''),
                      g.folios().get(hpage, ''), hpage, part, pp,
                      len(summary), len(fields), notes])
        for bits, text, reset, p in summary:
            hi, lo = msb_lsb(bits)
            brows.append([key, bits, hi, lo, text, reset, p])
        for bits, lines, p, _ in fields:
            hi, lo = msb_lsb(bits)
            desc = describe(lines)
            frows.append([key, bits, hi, lo, field_name(desc), desc, p])
    g.write_csv(os.path.join(g.HERE, 'registers.csv'),
                ['abbreviation', 'name', 'section', 'chapter', 'io_port',
                 'index', 'mmio_offset', 'pci_config_address', 'size_bits',
                 'access', 'folio', 'pdf_page', 'part_file', 'part_page',
                 'summary_rows', 'field_rows', 'notes'], rrows)
    g.write_csv(os.path.join(g.HERE, 'register-bits.csv'),
                ['register', 'bits', 'msb', 'lsb', 'name_as_printed',
                 'reset_state', 'pdf_page'], brows)
    g.write_csv(os.path.join(g.HERE, 'register-fields.csv'),
                ['register', 'bits', 'msb', 'lsb', 'field', 'description',
                 'pdf_page'], frows)
    write_md(rrows, brows, frows, os.path.join(g.HERE, 'REGISTERS.md'))
    print('registers.csv: %d registers; register-bits.csv: %d rows; '
          'register-fields.csv: %d rows' % (len(rrows), len(brows), len(frows)))
    for r in rrows:
        if not r[14] or not r[15]:
            print('   no %s table: %s %s' % ('summary' if not r[14] else 'detail',
                                          r[2], r[0]))


def anchor(key):
    return 'reg-' + re.sub(r'[^a-z0-9]+', '-', key.lower()).strip('-')


def field_reset(bits, summary):
    """A field's reset value from the per-bit Reset State column of the
    summary table: binary (and hex) when every bit has a 0/1 value, the
    value itself when all bits agree, otherwise the bits' values in order.
    Only single-byte summaries map bit-for-bit onto a field."""
    vals = []
    for b in sorted(bitset(bits), reverse=True):
        v = [r for r in summary if b in bitset(r[1])]
        if not v or not v[0][5]:
            return ''
        vals.append(v[0][5])
    if all(v in ('0', '1') for v in vals):
        s = ''.join(vals)
        if len(s) == 1:
            return s
        if len(s) < 4:
            return s + 'b'
        return '%sb (%0*Xh)' % (s, (len(s) + 3) // 4, int(s, 2))
    if len(set(vals)) == 1:
        return vals[0]
    # A run such as P7 P6 ... P0 or "ROM 7FFE [7]" ... "[0]" -> P[7:0].
    ms = [re.match(r'^(.*?)\s?\[?(\d+)\]?$', v) for v in vals]
    if all(ms) and len({m.group(1) for m in ms}) == 1:
        nums = [int(m.group(2)) for m in ms]
        if nums == list(range(nums[0], nums[-1] - 1, -1)):
            pre = ms[0].group(1)
            return '%s%s[%d:%d]' % (pre, ' ' if ' ' in pre else '', nums[0], nums[-1])
    return ' '.join(vals)


def write_md(rrows, brows, frows, path):
    bits_of, fields_of = {}, {}
    for r in brows:
        bits_of.setdefault(r[0], []).append(r)
    for r in frows:
        fields_of.setdefault(r[0], []).append(r)
    L = ['# CL-GD5480 registers, field by field',
         '',
         'Every register description of the CL-GD5480 Technical Reference '
         'Manual (chapters 4 to 8), with its address and every bit field, '
         'reset state and description as the manual gives them. Generated by '
         '[`make-registers.py`](make-registers.py) from the manual\'s text '
         'layer; do not edit by hand.',
         '',
         'Machine-readable versions:',
         '',
         '- [`registers.csv`](registers.csv) - one row per register '
         'description (address, size, access, page);',
         '- [`register-fields.csv`](register-fields.csv) - one row per field, '
         'with its full description;',
         '- [`register-bits.csv`](register-bits.csv) - the summary table at '
         'the head of each description, as printed, with the per-bit '
         '*Reset State* column where the manual has one.',
         '',
         'Conventions:',
         '',
         '- **Bits** are as printed. A multi-byte register (e.g. `GR20–GR21`) '
         'has one description covering all its bytes, and its fields are '
         'numbered across the combined value (`12:0`).',
         '- **Reset** comes from the summary table\'s *Reset State* column, '
         'which only the chapter 7 and 8 registers (and a few others) have. '
         'Values such as `P7` or `GPIOD3` mean the bit is latched from that '
         'pin at reset; PCI2C\'s `ROM 7FFE [7]` means it is loaded from that '
         'BIOS ROM location.',
         '- Tables inside a description are kept as lines with cells '
         'separated by `|`.',
         '- Registers at I/O port 3Dxh are at 3Bxh in monochrome mode '
         '(MISC[0] = 0).',
         '- Where the manual disagrees with itself about an address, this '
         'file shows what the description says; see the findings in '
         '[`README.md`](README.md#findings) and '
         '[`REGISTER-MAP.md`](REGISTER-MAP.md) for the Data Book\'s table.',
         '']
    chap = None
    # Index.
    L += ['## Index', '',
          '| Register | Name | I/O port | Index | MM/IO | Section |',
          '|---|---|---|---|---|---|']
    for r in rrows:
        key = r[0] or r[1]
        port = r[4] or ('PCI config ' + r[7] if r[7] else '')
        L.append('| [%s](#%s) | %s | %s | %s | %s | %s |'
                 % (g.md_cell(r[0] or '–'), anchor(key), g.md_cell(r[1]),
                    g.md_cell(port), g.md_cell(r[5]), g.md_cell(r[6]), r[2]))
    L.append('')
    for r in rrows:
        (abbr, name, sec, chapter, port, index, mmio, pci, size, access,
         folio, pdf, part, pp, _, _, notes) = r
        key = abbr or name
        if chapter != chap:
            chap = chapter
            L += ['## Chapter %s. %s' % (sec.split('.')[0], chapter), '']
        L.append('<a id="%s"></a>' % anchor(key))
        L.append('### %s %s' % (sec, (abbr + ': ' if abbr else '') + name))
        L.append('')
        addr = []
        if port:
            addr.append('I/O port **%s**' % port)
        if pci:
            addr.append('PCI configuration address **%s**' % pci)
        if index and index != '–':
            addr.append('index **%s**' % index)
        if mmio:
            addr.append('MM/IO offset **%s**' % mmio)
        if size:
            addr.append('%s bits' % size)
        if access:
            addr.append(access.lower())
        L.append('%s. Manual page [%s](%s#page=%d).' %
                 ('; '.join(addr) or 'Address not given', folio, part, pp))
        L.append('')
        summ = [[x[0], x[1], x[2], x[3], x[4], x[5]] for x in bits_of.get(key, [])]
        flds = fields_of.get(key, [])
        single_byte = not (abbr and re.search('[–—]', abbr))
        L += ['| Bits | Field | Reset | Description |', '|---|---|---|---|']
        for _, bits, hi, lo, fname, desc, _ in flds:
            reset = field_reset(bits, summ) if single_byte else ''
            body = desc
            if body.startswith(fname):
                body = body[len(fname):].lstrip(':').strip()
            L.append('| %s | %s | %s | %s |' % (bits, g.md_cell(fname),
                                                 g.md_cell(reset),
                                                 g.md_cell(body)))
        if not single_byte and summ:
            L += ['', 'Bit layout of each byte, as printed:', '',
                  '| Bit | Byte 0 / 1 / ... |', '|---|---|']
            for s in summ:
                L.append('| %s | %s |' % (s[1], g.md_cell(s[4])))
        if notes:
            L += ['', g.md_cell(notes).replace('<br>', '  \n')]
        L.append('')
    with open(path, 'w') as fh:
        fh.write('\n'.join(L) + '\n')


if __name__ == '__main__':
    main()
