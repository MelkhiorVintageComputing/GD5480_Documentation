#!/usr/bin/env python3
"""Display-mode tables as CSV, with a markdown view and cross-checks.

Sources, all in the Technical Reference Manual:

  * Table 3-1, "IBM Standard VGA Display Modes" (Data Book, PDF page 58);
  * Table 3-2, "Cirrus Logic Extended Display Modes" (PDF pages 59-62), one
    row per mode and refresh rate, with pixel clock, horizontal and vertical
    frequency and minimum frame buffer;
  * the "Extended Display Modes Summary" sheet bound in as PDF page 1, one
    row per mode with its refresh rates;
  * Table E1-2, "Standard Display Modes", and Table E1-3, "Cirrus Logic
    Extended Display Mode Numbers" (Appendix E1, PDF pages 628-629).

Table 3-1 and Table 3-2 become display-modes-standard.csv and
display-modes-extended.csv; the summary sheet and the two E1 tables are
used only to cross-check them, and every disagreement is listed in
DISPLAY-MODES.md.

The dagger the manual uses for "interlaced" is kept out of the values: a
mode or refresh it marks gets interlaced=yes. The VESA column header carries
a Symbol-font registered sign (U+F8E8 in the text layer), which is dropped.
"""
import collections
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gd5480src as g  # noqa: E402

DAGGER = '†'


def cols(line):
    return re.split(r'\s{2,}', line.strip())


def res(s):
    m = re.match(r'^(\d+)\s*×\s*(\d+)$', s)
    return (int(m.group(1)), int(m.group(2))) if m else (None, None)


def parse_standard():
    rows = []
    for line in g.page(58).split('\n'):
        c = cols(line)
        if len(c) == 10 and re.match(r'^[0-9A-F, ]+$', c[0]):
            w, h = res(c[5])
            rows.append({'mode': c[0], 'vesa_mode': c[1], 'colors': c[2],
                         'text_columns_rows': c[3].replace(' ', ''),
                         'char_cell': c[4].replace(' ', ''),
                         'width': w, 'height': h, 'type': c[6],
                         'pixel_clock_mhz': c[7], 'hfreq_khz': c[8],
                         'vfreq_hz': c[9], 'pdf_page': 58})
        elif len(c) >= 8 and re.match(r'^[0-9A-F, ]+$', c[0]):
            sys.exit('Table 3-1: unparsed row %r' % line)
    return rows


def parse_extended():
    rows = []
    for p in range(59, 63):
        for line in g.page(p).split('\n'):
            c = cols(line)
            if not c or not re.match(r'^[0-9A-F]{2}(, [0-9A-F]{2})?%s?$' % DAGGER, c[0]):
                continue
            if len(c) != 9:
                sys.exit('Table 3-2 p%d: unparsed row %r' % (p, line))
            mode, vesa, scr, colors, pix, hf, vf, fb, note = c
            inter = DAGGER in mode or DAGGER in vf or vf.rstrip(DAGGER).endswith('i')
            w, h = res(scr)
            rows.append({'mode': mode.rstrip(DAGGER), 'vesa_mode': vesa,
                         'width': w, 'height': h, 'colors': colors,
                         'pixel_clock_mhz': pix, 'hfreq_khz': hf,
                         'vfreq_hz': vf.rstrip(DAGGER).rstrip('i'),
                         'interlaced': 'yes' if inter else 'no',
                         'min_frame_buffer': fb,
                         'note': '' if note == '–' else note,
                         'dagger_on_mode': 'yes' if DAGGER in mode else '',
                         'dagger_on_vfreq': 'yes' if DAGGER in vf else '',
                         'pdf_page': p})
    return rows


def parse_summary_sheet():
    out = {}
    for line in g.page(1).split('\n'):
        c = cols(line)
        if len(c) == 5 and re.match(r'^[0-9A-F]{2}(, [0-9A-F]{2})?$', c[0]):
            out[(c[0], res(c[2]), c[3])] = {'vesa': c[1], 'refresh': c[4]}
    return out


def parse_e1_2():
    out = []
    for line in g.page(628).split('\n'):
        c = cols(line)
        if len(c) == 5 and re.match(r'^[0-9A-F]{1,2}(,[0-9A-F]{1,2})?$', c[0]):
            out.append({'mode': c[0], 'colors': c[1], 'an_res': c[2].replace(' ', ''),
                        'res': res(c[3]), 'type': c[4]})
    return out


def parse_e1_3():
    """Resolution x pixel size -> mode number(s). The columns are found by
    position under the header, since empty cells are just spaces."""
    text = g.page(629).split('\n')
    hdr = next(l for l in text if '4-bpp' in l)
    heads = [(m.start(), m.group(0)) for m in re.finditer(r'\d+-bpp', hdr)]
    out = {}
    for line in text:
        m = re.match(r'^\s*(\d+ × \d+)', line)
        if not m:
            continue
        r = res(m.group(1))
        for tok in re.finditer(r'[0-9A-F]{2}(?:/[0-9A-F]{2})?', line[m.end():]):
            pos = tok.start() + m.end()
            # nearest header by column centre
            col = min(heads, key=lambda h: abs(h[0] + len(h[1]) / 2 - pos - 1))[1]
            out[(r, col)] = tok.group(0)
    return out


BPP = {'16P': '4-bpp', '256P': '8-bpp', '32K': '16-bpp', '64K': '16-bpp',
       '16M': '24-bpp'}


def refresh_label(r):
    return r['vfreq_hz'] + ('i' if r['interlaced'] == 'yes' else '')


def main():
    std = parse_standard()
    ext = parse_extended()
    sheet = parse_summary_sheet()
    e12 = parse_e1_2()
    e13 = parse_e1_3()
    findings = []

    # Summary sheet vs Table 3-2.
    by_mode = collections.OrderedDict()
    for r in ext:
        by_mode.setdefault((r['mode'], (r['width'], r['height']), r['colors']),
                           []).append(r)
    for key, rs in by_mode.items():
        t32 = ', '.join(refresh_label(r) for r in rs)
        s = sheet.get(key)
        if not s:
            findings.append('Mode %s (%dx%d, %s) is in Table 3-2 but not on the '
                            'summary sheet (page 1).' % (key[0], key[1][0], key[1][1], key[2]))
            continue
        if s['refresh'].replace(' ', '') != t32.replace(' ', ''):
            findings.append('Mode %s %dx%d %s: summary sheet gives refresh %s, '
                            'Table 3-2 has rows for %s.'
                            % (key[0], key[1][0], key[1][1], key[2], s['refresh'], t32))
        vesa = rs[0]['vesa_mode']
        if s['vesa'] != vesa:
            findings.append('Mode %s: summary sheet VESA number %s, Table 3-2 %s.'
                            % (key[0], s['vesa'], vesa))
    for key in sheet:
        if key not in by_mode:
            findings.append('Mode %s is on the summary sheet but not in Table 3-2.'
                            % key[0])
    # Interlace marking: note 1 says the dagger marks interlaced modes, but
    # the table is not consistent about where it puts it. One finding.
    both = [r['mode'] for r in ext if r['dagger_on_mode'] and r['dagger_on_vfreq']]
    none = [r['mode'] for r in ext if r['interlaced'] == 'yes'
            and not (r['dagger_on_mode'] or r['dagger_on_vfreq'])]
    if both or none:
        findings.append('Table 3-2 marks interlaced timings inconsistently: '
                        'with the dagger of its note 1 on the mode number, on '
                        'the refresh ("43i†"), on both (modes %s), or with the '
                        '"i" alone and no dagger (modes %s). Every row with an '
                        '"i" or a dagger is taken as interlaced here.'
                        % (', '.join(both), ', '.join(none)))
    # Arithmetic: horizontal frequency x lines ~ ... (not checkable without
    # totals); check that each mode has one VESA number and one FB minimum.
    for key, rs in by_mode.items():
        if len({r['vesa_mode'] for r in rs}) > 1:
            findings.append('Mode %s has more than one VESA number in Table 3-2.' % key[0])
    # Rows that share resolution, refresh and pixel clock describe the same
    # monitor timing and should share the horizontal frequency.
    timing = collections.defaultdict(set)
    for r in ext:
        timing[(r['width'], r['height'], refresh_label(r), r['pixel_clock_mhz'])].add(
            (r['hfreq_khz'], r['mode']))
    for (w, h, vf, pix), hs in sorted(timing.items()):
        if len({x[0] for x in hs}) > 1:
            findings.append('%dx%d at %s Hz, %s MHz: Table 3-2 gives horizontal '
                            'frequencies %s for the same timing.'
                            % (w, h, vf, pix, ', '.join('%s kHz (mode %s)' % x
                                                        for x in sorted(hs))))
    # Table E1-2 vs Table 3-1.
    for e in e12:
        m = [s for s in std if s['mode'].replace(' ', '') == e['mode']]
        if not m:
            findings.append('Table E1-2 mode %s is not in Table 3-1.' % e['mode'])
            continue
        s = m[0]
        if e['res'] != (s['width'], s['height']):
            findings.append('Mode %s: Table E1-2 gives %dx%d, Table 3-1 %dx%d.'
                            % (e['mode'], e['res'][0], e['res'][1], s['width'], s['height']))
        if e['an_res'] != s['text_columns_rows']:
            findings.append('Mode %s: Table E1-2 gives %s characters, Table 3-1 %s.'
                            % (e['mode'], e['an_res'], s['text_columns_rows']))
    # Table E1-3 vs Table 3-2.
    have = collections.defaultdict(set)
    for r in ext:
        bpp = BPP.get(r['colors'])
        for m in r['mode'].split(', '):
            have[((r['width'], r['height']), bpp)].add(m)
    stdmodes = {m for r in std for m in r['mode'].replace(' ', '').split(',')}
    for (rs, bpp), modes in sorted(e13.items()):
        want = set(modes.split('/')) - stdmodes      # mode 12 is standard VGA
        got = have.get((rs, bpp), set())
        if not want <= got:
            where = ', '.join(sorted(want - got))
            findings.append('Table E1-3 gives mode %s for %dx%d at %s; Table 3-2 '
                            'has %s.' % (where, rs[0], rs[1], bpp,
                                         ', '.join(sorted(got)) or 'no such mode'))
            if bpp == '32-bpp':
                findings[-1] += (' Section 9.4.1.10 (page 9-15) says the BIOS '
                                 'always sets the 24-bpp mode instead, and a '
                                 '32-bpp mode has to be made from it by '
                                 'reprogramming SR7 and the offset.')

    g.write_csv(os.path.join(g.HERE, 'display-modes-standard.csv'),
                list(std[0].keys()), [list(r.values()) for r in std])
    keys = [k for k in ext[0].keys() if not k.startswith('dagger')]
    g.write_csv(os.path.join(g.HERE, 'display-modes-extended.csv'), keys,
                [[r[k] for k in keys] for r in ext])

    part, pp = g.part_of(59)
    L = ['# CL-GD5480 display modes', '',
         'The BIOS display modes of the CL-GD5480 as the Technical Reference '
         'Manual lists them. Generated by [`make-display-modes.py`]'
         '(make-display-modes.py); do not edit by hand.', '',
         '- [`display-modes-extended.csv`](display-modes-extended.csv) - '
         'Table 3-2, one row per mode and refresh rate (%d rows);' % len(ext),
         '- [`display-modes-standard.csv`](display-modes-standard.csv) - '
         'Table 3-1, the IBM standard VGA modes (%d rows).' % len(std), '',
         'Table 3-2 is in the Data Book, [%s page %d](%s#page=%d). The manual '
         'notes that "the \'official\' mode list is in the BIOS release '
         'document" and that some modes are not supported by all monitors. '
         'Colours: `P` means palettized (16P = 4 bpp planar, 256P = 8 bpp); '
         '32K = 15 bpp (5:5:5), 64K = 16 bpp (5:6:5), 16M = 24 bpp. '
         '"GTF" marks timings computed with the VESA Generalized Timing '
         'Formula. *Min FB* is the minimum frame buffer.' % (part, pp, part, pp),
         '', '## Extended modes at a glance', '',
         '| Mode | VESA | Resolution | Colours | Refresh (Hz; i = interlaced) | Min FB |',
         '|---|---|---|---|---|---|']
    for key, rs in by_mode.items():
        L.append('| %s | %s | %d × %d | %s | %s | %s |'
                 % (key[0], rs[0]['vesa_mode'], key[1][0], key[1][1], key[2],
                    ', '.join(refresh_label(r) for r in rs),
                    rs[0]['min_frame_buffer']))
    L += ['', '## Table 3-2. Cirrus Logic Extended Display Modes', '',
          '| Mode | VESA | Resolution | Colours | Pixel clock (MHz) | H freq (kHz) '
          '| V freq (Hz) | Interlaced | Min FB | Note |',
          '|---|---|---|---|--:|--:|--:|---|---|---|']
    for r in ext:
        L.append('| %s | %s | %d × %d | %s | %s | %s | %s | %s | %s | %s |'
                 % (r['mode'], r['vesa_mode'], r['width'], r['height'], r['colors'],
                    r['pixel_clock_mhz'], r['hfreq_khz'], r['vfreq_hz'],
                    r['interlaced'], r['min_frame_buffer'], r['note']))
    L += ['', '## Table 3-1. IBM Standard VGA Display Modes', '',
          '| Mode | VESA | Colours | Chars | Cell | Resolution | Type | Pixel clock (MHz) '
          '| H freq (kHz) | V freq (Hz) |', '|---|---|---|---|---|---|---|--:|--:|--:|']
    for r in std:
        L.append('| %s | %s | %s | %s | %s | %d × %d | %s | %s | %s | %s |'
                 % (r['mode'], r['vesa_mode'], r['colors'], r['text_columns_rows'],
                    r['char_cell'], r['width'], r['height'], r['type'],
                    r['pixel_clock_mhz'], r['hfreq_khz'], r['vfreq_hz']))
    L += ['', 'The note under Table 3-1: EGA-compatible text modes (8 × 14 font) '
          'and graphics modes F and 10 use a 16-dot font with the bottom two '
          'lines truncated unless the TSRFONT utility is loaded.', '',
          '## Cross-checks', '',
          'Table 3-2 was compared with the summary sheet bound in as PDF page 1, '
          'Table 3-1 with Table E1-2, and Table 3-2 with the mode-number grid of '
          'Table E1-3 (Appendix E1). %s' % ('Disagreements:' if findings else
                                             'They agree.'), '']
    for f in findings:
        L.append('- ' + f)
    with open(os.path.join(g.HERE, 'DISPLAY-MODES.md'), 'w') as fh:
        fh.write('\n'.join(L) + '\n')
    print('display modes: %d extended rows (%d modes), %d standard; %d findings'
          % (len(ext), len(by_mode), len(std), len(findings)))
    for f in findings:
        print('   ' + f)


if __name__ == '__main__':
    main()
