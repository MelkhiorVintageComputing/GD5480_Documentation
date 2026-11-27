#!/usr/bin/env python3
"""The INT 10h BIOS functions of Appendices C2 and C3, as CSV and markdown.

Appendix C2 ("VGA BIOS") describes the 62 standard VGA BIOS functions in
section 5, each as

    5.20 Function 10h, Subfunction 02h: Set All Palette Registers ...
         [Entry]   register = value lines
         [Return]  ...
         [Notes]   numbered notes

Appendix C3 ("BIOS Extensions") describes the Cirrus Logic extensions
(all AH = 12h, selected by BL) in section 2, with "Input:" / "Output:"
blocks and free text around them.

Each function becomes one row of bios-functions.csv with its entry and
return registers and notes as text (line breaks kept, since they are
register lists). The function and subfunction are taken from the heading
(C2) or from the AH/BL lines of the first Input block (C3).

Checks: Table C2-1, "BIOS Routines Index" (PDF pages 560-562), and Table
C3-1, "Function Summary" (PDF page 611), are parsed and compared with the
descriptions: every index entry must have a description with the same
function and subfunction, on the page the index gives. Names are kept from
both, since they are often worded differently.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gd5480src as g  # noqa: E402

C2 = (562, 597)
C3 = (611, 619)
H = r'([0-9A-F]{1,4})h?'


def hexnorm(s):
    s = s.strip().rstrip('h').upper()
    return '%02X' % int(s, 16) if s else ''


def lines_of(a, b):
    out = []
    for p in range(a, b + 1):
        for l in g.body_lines(p):
            out.append((p, l))
    return out


def parse_c2():
    text = lines_of(*C2)
    head = re.compile(r'^\s*5\.(\d+)\s+Function\s+' + H +
                      r'(?:,\s*Subfunction:?\s+' + H + r')?:\s*(.+?)\s*$')
    stop = re.compile(r'^\s*6\.\s+VGA SLEEP')
    starts = [i for i, (_, l) in enumerate(text) if head.match(l)]
    end = next(i for i, (_, l) in enumerate(text) if stop.match(l))
    out = []
    for k, i in enumerate(starts):
        j = starts[k + 1] if k + 1 < len(starts) else end
        m = head.match(text[i][1])
        name = m.group(4)
        body = text[i + 1:j]
        # A heading too long for the line continues on the next one.
        while body and body[0][1].strip() and not body[0][1].strip().startswith('['):
            name += ' ' + body[0][1].strip()
            body = body[1:]
        blocks = {'entry': [], 'return': [], 'notes': []}
        cur = None
        for _, l in body:
            s = l.strip()
            b = re.match(r'^\[(Entry|Return|Notes?)\]$', s)
            if b:
                cur = {'Entry': 'entry', 'Return': 'return'}.get(b.group(1), 'notes')
                continue
            if cur:
                blocks[cur].append(l)
        out.append({'appendix': 'C2', 'section': '5.' + m.group(1),
                    'ah': hexnorm(m.group(2)),
                    'sub_register': 'AL' if m.group(3) else '',
                    'subfunction': hexnorm(m.group(3)) if m.group(3) else '',
                    'name': name,
                    'entry': block_text(blocks['entry']),
                    'return': block_text(blocks['return']),
                    'notes': block_text(blocks['notes']),
                    'pdf_page': text[i][0]})
    return out


def parse_c3():
    text = lines_of(*C3)
    head = re.compile(r'^\s*2\.(\d+)\s+(\S.+?)\s*$')
    stop = re.compile(r'^\s*3\.\s+VESA')
    starts = [i for i, (_, l) in enumerate(text)
              if head.match(l) and int(head.match(l).group(1)) >= 2]
    end = next(i for i, (_, l) in enumerate(text) if stop.match(l))
    out = []
    for k, i in enumerate(starts):
        j = starts[k + 1] if k + 1 < len(starts) else end
        m = head.match(text[i][1])
        body = text[i + 1:j]
        desc, ins, outs = [], [], []
        cur = desc
        for _, l in body:
            s = l.strip()
            mi = re.match(r'^(Input|Output):\s*(.*)$', s)
            if mi:
                cur = ins if mi.group(1) == 'Input' else outs
                if cur:
                    cur.append('')            # a second Input/Output pair
                if mi.group(2):
                    cur.append(' ' * 40 + mi.group(2))
                continue
            if cur is not desc and s and len(l) - len(l.lstrip()) < 12:
                cur = desc                    # back to prose
            cur.append(l)
        inp = block_text(ins)
        ah = re.search(r'\bAH\s*=\s*' + H, inp) or re.search(r'\bAX\s*=\s*([0-9A-F]{2})[0-9A-F]{2}h', inp)
        bl = re.search(r'\bBL\s*=\s*' + H, inp)
        out.append({'appendix': 'C3', 'section': '2.' + m.group(1),
                    'ah': hexnorm(ah.group(1)) if ah else '',
                    'sub_register': 'BL' if bl else '',
                    'subfunction': hexnorm(bl.group(1)) if bl else '',
                    'name': m.group(2), 'entry': inp,
                    'return': block_text(outs), 'notes': block_text(desc),
                    'pdf_page': text[i][0]})
    return out


def block_text(lines):
    """Dedent a block and drop blank lines at its ends; keep line breaks
    and the relative indentation of nested lists."""
    ls = [l.rstrip() for l in lines]
    while ls and not ls[0].strip():
        ls.pop(0)
    while ls and not ls[-1].strip():
        ls.pop()
    if not ls:
        return ''
    ind = min(len(l) - len(l.lstrip()) for l in ls if l.strip())
    out, prev_blank = [], False
    for l in ls:
        if not l.strip():
            if not prev_blank:
                out.append('')
            prev_blank = True
            continue
        prev_blank = False
        out.append(l[ind:])         # keep the printed alignment
    return '\n'.join(out)


def parse_index():
    rows = []
    for p in range(560, 563):
        for l in g.page(p).split('\n'):
            m = re.match(r'^\s*([0-9A-F]{2})h\s{2,}(?:([0-9A-F]{1,2})h?\s{2,})?(\S.*?)\s{2,}(C2-\d+)\s*$', l)
            if m:
                rows.append({'ah': hexnorm(m.group(1)),
                             'subfunction': hexnorm(m.group(2)) if m.group(2) else '',
                             'name': m.group(3), 'folio': m.group(4), 'page': p})
    return rows


def parse_c3_1():
    rows = []
    for l in g.page(611).split('\n'):
        m = re.match(r'^\s*([0-9A-F]{2})h\s{2,}([0-9A-F]{2})h\s{2,}(\S.*?)\s*$', l)
        if m:
            rows.append({'ah': m.group(1), 'subfunction': m.group(2), 'name': m.group(3)})
    return rows


def main():
    rows = parse_c2() + parse_c3()
    fol = g.folios()
    for r in rows:
        r['folio'] = fol.get(r['pdf_page'], '')
        r['part_file'], r['part_page'] = g.part_of(r['pdf_page'])
    findings = []

    idx = parse_index()
    by_fn = {}
    for r in rows:
        by_fn.setdefault((r['appendix'], r['ah'], r['subfunction']), []).append(r)
    for e in idx:
        d = by_fn.get(('C2', e['ah'], e['subfunction']))
        label = 'Function %sh%s' % (e['ah'], ', subfunction %sh' % e['subfunction']
                                    if e['subfunction'] else '')
        if not d:
            # The index writes "0Bh 00" for the first subfunction of 0Bh;
            # try without and with a subfunction before reporting.
            findings.append('Table C2-1 lists %s ("%s", page %s); no description '
                            'has that function/subfunction.' % (label, e['name'], e['folio']))
            continue
        d = d[0]
        d['index_name'] = e['name']
        d['index_folio'] = e['folio']
        if e['folio'] != d['folio']:
            findings.append('Table C2-1 gives page %s for %s ("%s"); the '
                            'description (section %s) is on page %s.'
                            % (e['folio'], label, e['name'], d['section'], d['folio']))
    listed = {(e['ah'], e['subfunction']) for e in idx}
    for r in rows:
        if r['appendix'] == 'C2' and (r['ah'], r['subfunction']) not in listed:
            findings.append('Section %s, Function %sh%s ("%s"), is not in Table C2-1.'
                            % (r['section'], r['ah'], ', subfunction %sh' % r['subfunction']
                               if r['subfunction'] else '', r['name']))
    c31 = parse_c3_1()
    for e in c31:
        d = by_fn.get(('C3', e['ah'], e['subfunction']))
        if not d:
            findings.append('Table C3-1 lists AH=%sh BL=%sh ("%s"); no description '
                            'in section 2 has those registers.' % (e['ah'], e['subfunction'], e['name']))
        else:
            d[0]['index_name'] = e['name']
    for key, ds in sorted(by_fn.items()):
        if len(ds) > 1:
            findings.append('%s sections %s all give AH=%sh %s=%sh (%s).'
                            % (key[0], ' and '.join(d['section'] for d in ds), key[1],
                               ds[0]['sub_register'], key[2],
                               '; '.join('"%s"' % d['name'] for d in ds)))
    listed = {(e['ah'], e['subfunction']) for e in c31}
    for r in rows:
        if r['appendix'] == 'C3' and (r['ah'], r['subfunction']) not in listed:
            findings.append('Section C3-%s ("%s", AH=%sh BL=%sh) is not in Table C3-1.'
                            % (r['section'], r['name'], r['ah'], r['subfunction']))

    keys = ['appendix', 'section', 'ah', 'sub_register', 'subfunction', 'name',
            'index_name', 'entry', 'return', 'notes', 'folio', 'pdf_page',
            'part_file', 'part_page']
    g.write_csv(os.path.join(g.HERE, 'bios-functions.csv'), keys,
                [[r.get(k, '') for k in keys] for r in rows])

    L = ['# CL-GD5480 BIOS functions (INT 10h)', '',
         'The INT 10h functions of the CL-GD5480 VGA BIOS: the standard VGA '
         'functions of Appendix C2 and the Cirrus Logic extensions (AH = 12h, '
         'selected by BL) of Appendix C3. Machine-readable, with the full entry '
         'and return registers and notes of every function: '
         '[`bios-functions.csv`](bios-functions.csv). Generated by '
         '[`make-bios-functions.py`](make-bios-functions.py).', '',
         'For the VESA BIOS Extension (VBE 2.0, DDC 2.0 and DPMS 1.0 are '
         'built in) the manual refers to the VESA standards rather than '
         'describing the functions. The display modes that function 00h sets '
         'are in [`DISPLAY-MODES.md`](DISPLAY-MODES.md).', '',
         '## Index', '',
         '| AH | Sub | Name | Section | Page |', '|---|---|---|---|---|']
    for r in rows:
        sub = ('%s=%sh' % (r['sub_register'], r['subfunction'])) if r['subfunction'] else ''
        L.append('| %sh | %s | [%s](#%s) | %s %s | [%s](%s#page=%d) |'
                 % (r['ah'], sub, g.md_cell(r['name']), anchor(r), r['appendix'],
                    r['section'], r['folio'], r['part_file'], r['part_page']))
    for app, title in (('C2', 'Appendix C2. Standard VGA BIOS functions'),
                       ('C3', 'Appendix C3. Cirrus Logic extensions')):
        L += ['', '## ' + title, '']
        for r in rows:
            if r['appendix'] != app:
                continue
            sub = (', %s = %sh' % (r['sub_register'], r['subfunction'])) if r['subfunction'] else ''
            L += ['<a id="%s"></a>' % anchor(r),
                  '### %s %s' % (r['section'], r['name']), '',
                  'AH = %sh%s. Manual page [%s](%s#page=%d).%s'
                  % (r['ah'], sub, r['folio'], r['part_file'], r['part_page'],
                     (' Listed in the index as "%s".' % r['index_name'])
                     if r.get('index_name') and r['index_name'].lower() != r['name'].lower()
                     else ''), '']
            for lab, k in (('Entry' if app == 'C2' else 'Input', 'entry'),
                           ('Return' if app == 'C2' else 'Output', 'return'),
                           ('Notes' if app == 'C2' else 'Description', 'notes')):
                if r[k]:
                    L += ['**%s**' % lab, '', '```', r[k], '```', '']
    L += ['## Checks', '',
          'Table C2-1 (BIOS Routines Index) and Table C3-1 (Function Summary) '
          'were compared with the descriptions. %s' %
          ('Disagreements:' if findings else 'They agree.'), '']
    L += ['- ' + f for f in findings]
    with open(os.path.join(g.HERE, 'BIOS-FUNCTIONS.md'), 'w') as fh:
        fh.write('\n'.join(L) + '\n')
    print('bios-functions.csv: %d functions (%d C2, %d C3); Table C2-1 %d rows, '
          'Table C3-1 %d rows; %d findings'
          % (len(rows), sum(r['appendix'] == 'C2' for r in rows),
             sum(r['appendix'] == 'C3' for r in rows), len(idx), len(c31), len(findings)))
    for f in findings:
        print('   ' + f)


def anchor(r):
    return 'fn-%s-%s' % (r['appendix'].lower(), r['section'].replace('.', '-'))


if __name__ == '__main__':
    main()
