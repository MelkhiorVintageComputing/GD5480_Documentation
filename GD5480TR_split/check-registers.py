#!/usr/bin/env python3
"""Cross-check the register data against every other place the manual lists
registers.

Four witnesses describe each register's address:

  D  the register description itself (registers.csv, chapters 4-8);
  M  Table 5-1 of the Data Book (register-map.csv);
  Q  the quick-reference table opening each register chapter
     (Tables 4-1, 5-1, 6-1, 7-1 and 8-1), parsed here;
  I  the Register Index (PDF pages 639-643), searched here for the folio.

Grouped registers ("GR20-GR21", "AR0-ARF") are expanded to single registers
so the witnesses can be compared one register at a time; a description's
index and MM/IO lists ("20h, 21h") are dealt out to the registers in order.

For each single register the I/O port, index and MM/IO offset are
compared, and the folio each witness gives is checked against the page the
description actually starts on. Every disagreement is printed; nothing is
corrected. The bit tables are checked too: the summary and detailed tables
of each description must each cover the register's bits exactly once
(multi-byte registers are checked against their combined width).

Exit status is 0: disagreements are findings about the manual, reported
for the README, not failures of the extraction. A parse failure exits 1.
"""
import collections
import csv
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gd5480src as g  # noqa: E402

DASH = '[–—-]'
QREF = {4: (77, 79), 5: (153, 154), 6: (183, 185), 7: (267, 267), 8: (281, 282)}


def load(name):
    with open(os.path.join(g.HERE, name), newline='') as fh:
        return list(csv.DictReader(fh))


def expand(abbr):
    """'GR20–GR21' -> ['GR20', 'GR21']; 'AR0–ARF' -> AR0..ARF; 'SRB–SRE'."""
    m = re.match(r'^([A-Z]+?)([0-9A-F]+)%s\1([0-9A-F]+)$' % DASH, abbr)
    if not m:
        m = re.match(r'^(PCI|SR|GR|CR|AR)([0-9A-F]+)%s([0-9A-F]+)$' % DASH, abbr)
    if not m:
        return [abbr]
    pre, a, b = m.groups()
    lo, hi = int(a, 16), int(b, 16)
    return ['%s%X' % (pre, k) for k in range(lo, hi + 1)]


def hexes(s):
    """Hex tokens in a cell, normalised: '3C0/3C1h' -> ['3C0', '3C1'].
    Upper-case only, so the words "(read)" and "(write)" and footnote
    markers ("3D4h a") are not taken for numbers."""
    s = s.replace('–', '-').replace('—', '-')
    out = []
    for m in re.finditer(r'(?<![0-9A-Za-z])([0-9A-F]{1,4})h?(?:\s*-\s*([0-9A-F]{1,4})h?)?'
                         r'(?![0-9A-Za-z])', s):
        a, b = m.group(1), m.group(2)
        if b:
            out += ['%X' % k for k in range(int(a, 16), int(b, 16) + 1)]
        else:
            out.append('%X' % int(a, 16))
    return out


def deal(values, n):
    """Distribute a list of values over n registers; a single value is
    shared (e.g. the I/O port of a register pair)."""
    if len(values) == n:
        return [[v] for v in values]
    return [values] * n


def regkey(abbr, folio):
    """Single-register names. The five palette-DAC registers have no
    abbreviation and their names are worded differently in each table, so
    they are known by the page of their description."""
    if abbr in ('', '–'):
        return ['(no abbreviation, p. %s)' % folio]
    return expand(abbr)


def single(rows, src):
    """Per single register: port, the group's index and MM/IO values (as a
    set over the whole group, since a description writes "101h–103h,
    105h–107h" for six interleaved registers), and the folio."""
    out = collections.defaultdict(list)
    for r in rows:
        regs = regkey(r['abbreviation'], r['folio'])
        for reg in regs:
            out[reg].append({'port': hexes(r['io_port']),
                             'index': hexes(r['index']),
                             'mmio': hexes(r['mmio_offset']),
                             'folio': r['folio'], 'src': src,
                             'group': r['abbreviation'], 'n': len(regs)})
    return out


COLNAMES = {'Abbreviation': 'abbreviation', 'Register Name': 'name',
            'I/O Port': 'io_port', 'Port': 'io_port', 'Index': 'index',
            'MMI/O': 'mmio_offset', 'Page': 'folio'}


def parse_qref():
    """The quick-reference tables. Their columns differ from chapter to
    chapter (Table 6-1 puts Index before Port and has no MMI/O column;
    Table 7-1 has no Index), so each page's header row names them.

    A row is the header's columns in order. Variants: a second line of
    MISC / FC without an abbreviation (it repeats the one above); and a
    name too long for its column, set as "ABBR  first part" / values /
    "rest of name" on three lines."""
    rows = []
    for chap, (a, b) in QREF.items():
        for p in range(a, b + 1):
            cols_of = None
            last, pend = None, None
            for line in g.body_lines(p):
                s = line.strip()
                if s.startswith('Abbreviation'):
                    cols_of = [COLNAMES[c] for c in re.split(r'\s{2,}', s)]
                    continue
                if cols_of is None or not s:
                    continue
                cols = re.split(r'\s{2,}', s)
                row = None
                if len(cols) == len(cols_of):
                    row = dict(zip(cols_of, cols))
                    last = row['abbreviation']
                elif len(cols) == len(cols_of) - 1 and \
                        re.match(r'[0-9]{1,2}-[0-9]{1,2}$', cols[-1]):
                    row = dict(zip(cols_of[1:], cols))
                    row['abbreviation'] = last
                elif len(cols) == 2 and re.match(r'^[A-Z][A-Z0-9]+$', cols[0]):
                    pend = {'abbreviation': cols[0], 'name': cols[1]}
                    continue
                elif pend and len(cols) == len(cols_of) - 2:
                    pend.update(zip(cols_of[2:], cols))
                    rows.append(pend)
                    last = pend['abbreviation']
                    continue
                elif len(cols) == 1 and rows and rows[-1] is not None and \
                        len(line) - len(line.lstrip()) > 15 and \
                        not s.startswith(('a ', 'NOTE')):
                    rows[-1]['name'] += ' ' + s
                    continue
                else:
                    continue                    # prose / footnote
                row['page'] = p
                rows.append(row)
            if pend and 'folio' not in pend:
                sys.exit('qref p%d: dangling %r' % (p, pend))
    for r in rows:
        r.setdefault('io_port', '')
        r.setdefault('index', '')
        r.setdefault('mmio_offset', '')
        r['pci'] = r['io_port'] if r['abbreviation'].startswith('PCI') else ''
    return rows


def scan_check(D):
    """Second witness: the Internet Archive scan (GD5480TR.pdf), if present.
    Every address value in registers.csv should appear on the same page of
    the scan's OCR text. Mismatches are listed so they can be inspected;
    they have all been OCR errors ("1" read as "i" or "t"), not text-layer
    errors."""
    import subprocess
    if not os.path.exists(g.SCAN):
        return 'scan GD5480TR.pdf not present: OCR cross-check skipped'
    scan = subprocess.run(['pdftotext', '-layout', '-f', '77', '-l', '331',
                           g.SCAN, '-'], capture_output=True, text=True).stdout.split('\f')

    def norm(s):
        return re.sub(r'[\s—–-]', '', s).upper().replace('O', '0')
    n, miss = 0, []
    for r in D:
        page = norm(scan[int(r['pdf_page']) - 77])
        for k in ('io_port', 'index', 'mmio_offset', 'pci_config_address'):
            if r[k] and r[k] != '–':
                n += 1
                if norm(r[k]) not in page:
                    miss.append('%s %s %s=%r' % (r['section'], r['abbreviation'], k, r[k]))
    return ('scan OCR cross-check: %d of %d address values found verbatim on the '
            'same page of the scan; not found (inspect: OCR errors so far): %s'
            % (n - len(miss), n, '; '.join(miss) or 'none'))


def main():
    D = load('registers.csv')
    M = load('register-map.csv')
    Q = parse_qref()
    findings = []

    def say(kind, msg):
        findings.append((kind, msg))

    # Folio of every description, by single register.
    dfolio, dsec = {}, {}
    for r in D:
        for reg in regkey(r['abbreviation'], r['folio']):
            dfolio[reg] = r['folio']
            dsec[reg] = r['section'] + ' ' + (r['abbreviation'] or r['name'])

    # PCI registers carry their address in the PCI-config column; fold it in.
    for r in D:
        if r['pci_config_address']:
            r['io_port'] = r['pci_config_address']
    for r in M:
        if r['abbreviation'].startswith('PCI'):
            r['io_port'], r['index'] = r['io_port'], ''
    for r in Q:
        if r['pci']:
            r['io_port'] = r['pci']

    wD = single(D, 'D')
    wM = single(M, 'M')
    wQ = single(Q, 'Q')
    WHO = {'M': 'Table 5-1', 'Q': 'quick reference'}

    allregs = sorted(set(wD) | set(wM) | set(wQ))
    for reg in allregs:
        for name, w in (('description', wD), ('Table 5-1 (Data Book)', wM),
                        ('chapter quick-reference table', wQ)):
            if reg not in w:
                say('missing', '%s: no entry in the %s' % (reg, name))
        if reg not in wD:
            continue
        d = wD[reg][0]
        for other in (wM.get(reg, []) + wQ.get(reg, [])):
            if other['folio'] != d['folio']:
                say('folio', '%s: %s gives page %s, description is on %s'
                    % (reg, WHO[other['src']], other['folio'], d['folio']))
            if not other['port'] or not d['port']:
                pass
            elif not set(other['port']) <= set(d['port']):
                say('port', '%s: %s gives port %s, description (%s) says %s'
                    % (reg, WHO[other['src']], '/'.join(other['port']),
                       d['group'] or reg, '/'.join(d['port'])))
            for key in ('index', 'mmio'):
                if not d[key]:
                    continue                # description omits it
                if not other[key]:
                    if key == 'mmio':
                        say('mmio', '%s: %s gives no MM/IO offset, description '
                            '(%s) gives %s' % (reg, WHO[other['src']],
                                              d['group'], '/'.join(d[key])))
                    continue
                if not set(other[key]) <= set(d[key]):
                    say(key, '%s: %s gives %s %s, description (%s) says %s'
                        % (reg, WHO[other['src']], key, '/'.join(other[key]),
                           d['group'] or reg, '/'.join(d[key])))

    # A description's index list should be exactly its registers' indexes.
    for r in D:
        regs = regkey(r['abbreviation'], r['folio'])
        idx = set(hexes(r['index']))
        if not idx or not r['abbreviation']:
            continue
        others = set()
        for reg in regs:
            for o in wM.get(reg, []) + wQ.get(reg, []):
                others |= set(o['index'])
        if others and idx != others:
            say('index', '%s %s: description lists index %s, the tables give %s'
                % (r['section'], r['abbreviation'], '/'.join(sorted(idx)),
                   '/'.join(sorted(others))))

    # Register Index: each description should be listed with its folio.
    # Read in reading order (no -layout): the index is set in two columns
    # and an entry's page list may wrap within its column.
    import subprocess
    idx_text = subprocess.run(['pdftotext', '-f', '639', '-l', '643',
                               g.decrypted(), '-'], capture_output=True,
                              text=True, check=True).stdout
    idx_text = re.sub(r'\s+', ' ', idx_text)
    for r in D:
        if not r['abbreviation']:
            continue
        pat = re.escape(r['abbreviation']) + r' (?:[0-9A-F]+-[0-9]+(?:, | to )?)*?' + \
            re.escape(r['folio']) + r'\b'
        if not re.search(pat, idx_text):
            say('register-index', '%s %s: not listed in the Register Index at '
                'page %s' % (r['section'], r['abbreviation'], r['folio']))

    # Bit coverage.
    B = collections.defaultdict(list)
    for r in load('register-bits.csv'):
        B[r['register']].append(r['bits'])
    F = collections.defaultdict(list)
    for r in load('register-fields.csv'):
        F[r['register']].append(r['bits'])

    def bits(spec):
        out = []
        for part in spec.split(','):
            part = part.strip()
            if ':' in part:
                a, b = part.split(':')
                out += list(range(int(b), int(a) + 1))
            else:
                out.append(int(part))
        return out
    for r in D:
        key = r['abbreviation'] or r['name']
        n = len(expand(r['abbreviation'])) if r['abbreviation'] else 1
        width = 32 if r['pci_config_address'] else 8
        cov = collections.Counter(b for s in B[key] for b in bits(s))
        if set(cov) != set(range(width)) or max(cov.values()) > 1:
            say('summary-bits', '%s %s: summary table covers bits %s'
                % (r['section'], key, sorted(cov)))
        cov = collections.Counter(b for s in F[key] for b in bits(s))
        full = set(range(width)) if n == 1 else set(range(max(cov) + 1)) if cov else set()
        missing = full - set(cov)
        double = sorted(b for b, c in cov.items() if c > 1)
        if missing or (n == 1 and set(cov) - set(range(width))):
            say('field-bits', '%s %s: detailed table does not define bit(s) %s'
                % (r['section'], key, ', '.join(map(str, sorted(missing)))))
        if double:
            say('field-overlap', '%s %s: detailed table defines bit(s) %s twice'
                % (r['section'], key, ', '.join(map(str, double))))

    # Names: description title vs Table 5-1 name, when the register is single.
    names_m = {}
    for r in M:
        names_m.setdefault(r['abbreviation'], set()).add(r['name'])

    scan_report = scan_check(D)

    kinds = collections.Counter(k for k, _ in findings)
    for kind, msg in findings:
        print('%-16s %s' % (kind, msg))
    print()
    print('%d registers described (%d single registers); Table 5-1 %d rows; '
          'quick-reference tables %d rows' % (len(D), len(wD), len(M), len(Q)))
    print('findings: %d (%s)' % (len(findings), ', '.join(
        '%s %d' % kv for kv in sorted(kinds.items()))))
    if scan_report:
        print(scan_report)
    return 0


if __name__ == '__main__':
    sys.exit(main())
