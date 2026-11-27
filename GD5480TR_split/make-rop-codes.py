#!/usr/bin/env python3
"""The BitBLT raster operations as CSV, with a markdown view and checks.

The table in the GR32 register description (section 5.12, PDF pages
169-170) lists the 28 two-operand Microsoft ROPs the BitBLT engine
implements: 16 source/destination and 16 pattern/destination operations,
the four that use neither source nor pattern (0, 1, D, Dn) listed once,
each with its reverse-Polish name, an infix form, the value to program in
GR32, the Microsoft name and the Microsoft ROP code. It is parsed into
rop-codes.csv.

Three independent checks are made, and any disagreement is reported:

  * every ROP's RPN expression is evaluated on the standard ternary-ROP
    operand bytes (P = F0h, S = CCh, D = AAh); the result must equal the
    ROP3 index byte of the Microsoft ROP code (bits 23:16), and the infix
    form must evaluate to the same thing;
  * a source operation and the pattern operation with the same logic must
    have the same GR32 value (the manual says so), and Table 9-14 in
    Chapter 9 (PDF page 356) must pair them the same way;
  * Table 9-15 (PDF page 357) gives, for each GR32 value, the result for
    the four (S, D) input combinations; it must match the evaluated logic.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gd5480src as g  # noqa: E402

P, S, D = 0xF0, 0xCC, 0xAA


def rpn(expr):
    """Evaluate a Microsoft RPN ROP name such as 'DPon' or 'PDxn' on the
    ternary operand bytes. Operands are pushed; a, o, x, n operate."""
    if expr in ('0', '1'):
        return 0xFF * int(expr)
    st = []
    for ch in expr:
        if ch in 'PSD':
            st.append({'P': P, 'S': S, 'D': D}[ch])
        elif ch == 'n':
            st.append(~st.pop() & 0xFF)
        else:
            b, a = st.pop(), st.pop()
            st.append({'a': a & b, 'o': a | b, 'x': a ^ b}[ch])
    assert len(st) == 1, expr
    return st[0]


def infix(expr):
    """Evaluate the manual's infix form: ~ not, . and, + or, ~= xor,
    = xnor."""
    e = expr.replace(' ', '')
    if e in ('0', '1'):
        return 0xFF * int(e)
    py = e.replace('~=', '^').replace('=', '^~').replace('.', '&').replace('+', '|')
    py = py.replace('P', str(P)).replace('S', str(S)).replace('D', str(D))
    return eval(py) & 0xFF                        # noqa: S307 - our own string


def parse_gr32():
    rows = []
    for p in (169, 170):
        for line in g.page(p).split('\n'):
            c = re.split(r'\s{2,}', line.strip())
            if len(c) == 5 and re.match(r'^[0-9A-F]{8}$', c[4]):
                rpn_, inf, gr32, name, code = c
                rows.append({'rpn': rpn_, 'infix': inf, 'gr32': gr32,
                             'microsoft_name': '' if name == '–' else name,
                             'microsoft_rop': code, 'pdf_page': p})
    return rows


def parse_9_14():
    """Pairs (source RPN, pattern RPN, GR32) from Table 9-14. Each entry is
    set on three lines: names above, RPN and GR32 in the middle, codes
    below."""
    out = []
    for line in g.page(356).split('\n'):
        c = re.split(r'\s{2,}', line.strip())
        if len(c) == 3 and re.match(r'^[0-9A-F]{2}$', c[2]) and \
                re.match(r'^([PSD01]|[PSD]{2}[aoxn]+|[PSD]n)$', c[0]):
            out.append(tuple(c))
    return out


def parse_9_15():
    out = {}
    for line in g.page(357).split('\n'):
        m = re.match(r'^\s*([01])\s+([01])\s+([01])\s+([01])\s{2,}(.+?)\s{2,}([0-9A-F]{2})\s*$', line)
        if m:
            out[m.group(6)] = (''.join(m.group(i) for i in range(1, 5)), m.group(5))
    return out


def main():
    rows = parse_gr32()
    findings = []
    for r in rows:
        v = rpn(r['rpn'])
        r['rop3'] = '%02X' % v
        ms = int(r['microsoft_rop'][2:4], 16)
        if ms != v:
            findings.append('%s: Microsoft ROP %s has index %02Xh, but %s evaluates '
                            'to %02Xh.' % (r['rpn'], r['microsoft_rop'], ms, r['rpn'], v))
        try:
            vi = infix(r['infix'])
            if vi != v:
                findings.append('%s: the infix form "%s" evaluates to %02Xh, the RPN '
                                'to %02Xh.' % (r['rpn'], r['infix'], vi, v))
        except Exception as e:                     # noqa: BLE001
            findings.append('%s: infix form "%s" does not parse (%s).'
                            % (r['rpn'], r['infix'], e))
        uses = 'P' if 'P' in r['rpn'] else 'S'
        r['operands'] = 'pattern, destination' if uses == 'P' else (
            'source, destination' if 'S' in r['rpn'] else 'destination only'
            if 'D' in r['rpn'] else 'none')
        # Logic as a function of (X, D) where X is S or P: 4-bit string for
        # (X,D) = 11, 10, 01, 00.
        t = ''
        for x in (1, 0):
            for d in (1, 0):
                pv = x if uses == 'P' else 0
                sv = x if uses == 'S' else 0
                t += str((v >> (pv * 4 + sv * 2 + d)) & 1)
        r['truth_xd_11_10_01_00'] = t

    # Same logic, same GR32.
    by_truth = {}
    for r in rows:
        by_truth.setdefault(r['truth_xd_11_10_01_00'], set()).add(r['gr32'])
    for t, codes in sorted(by_truth.items()):
        if len(codes) > 1:
            findings.append('Logic %s has more than one GR32 value: %s.' % (t, ', '.join(sorted(codes))))
    # Table 9-15.
    t915 = parse_9_15()
    gr32_truth = {}
    for t, codes in by_truth.items():
        for c in codes:
            gr32_truth[c] = t
    for code, (t, desc) in sorted(t915.items()):
        if gr32_truth.get(code) != t:
            findings.append('Table 9-15 gives GR32 = %sh the truth table %s ("%s"); '
                            'the GR32 table\'s ROPs with that value compute %s.'
                            % (code, t, desc, gr32_truth.get(code, 'nothing')))
    if len(t915) != 16:
        findings.append('Table 9-15 parsed to %d rows, not 16.' % len(t915))
    # Table 9-14.
    t914 = parse_9_14()
    gr = {r['rpn']: r['gr32'] for r in rows}
    for src, pat, code in t914:
        for x in (src, pat):
            if gr.get(x) != code:
                findings.append('Table 9-14 gives %s GR32 = %sh; the GR32 table '
                                'gives %s.' % (x, code, gr.get(x, 'no such ROP')))
    if len(t914) != 16:
        findings.append('Table 9-14 parsed to %d rows, not 16.' % len(t914))

    desc_of = {c: d for c, (t, d) in t915.items()}
    keys = ['rpn', 'infix', 'operands', 'gr32', 'microsoft_name', 'microsoft_rop',
            'rop3', 'truth_xd_11_10_01_00', 'description', 'pdf_page']
    for r in rows:
        r['description'] = desc_of.get(r['gr32'], '')
    g.write_csv(os.path.join(g.HERE, 'rop-codes.csv'), keys,
                [[r[k] for k in keys] for r in rows])

    part, pp = g.part_of(169)
    L = ['# CL-GD5480 BitBLT raster operations', '',
         'The 28 Microsoft raster operations the BitBLT engine implements (16 '
         'with a source, 16 with a pattern, the four that use neither counted '
         'once), and '
         'the value to program in **GR32** (BLT ROP) for each. From the table in '
         'the GR32 description ([%s page %d](%s#page=%d)), checked against '
         'Tables 9-14 and 9-15 of Chapter 9. Machine-readable: '
         '[`rop-codes.csv`](rop-codes.csv). Generated by '
         '[`make-rop-codes.py`](make-rop-codes.py).' % (part, pp, part, pp), '',
         'GR32 holds one of only 16 values: the engine combines two operands, and '
         'a source ROP and the pattern ROP with the same logic use the same value; '
         'whether the second operand is the source or the pattern is decided by '
         'GR30 (pattern copy, colour expansion). ROPs that do not use the source '
         '(such as `Dn`) must not be used with colour expansion.', '',
         'Notation: RPN as Microsoft writes it (`a` and, `o` or, `x` xor, `n` not; '
         '`DPon` = NOT (D OR P)). Infix as the manual writes it (`~` not, `.` '
         'and, `+` or, `~=` xor, `=` xnor). *ROP3* is the Windows ternary ROP '
         'index, recomputed here from the RPN with P = F0h, S = CCh, D = AAh. '
         '*Truth* is the result for (operand, D) = 11, 10, 01, 00.', '',
         '## By GR32 value', '',
         '| GR32 | Logic | Truth | Source ROP | Pattern ROP |', '|---|---|---|---|---|']
    order = [c for c in t915] or sorted({r['gr32'] for r in rows})
    for code in sorted(order, key=lambda c: t915.get(c, ('', ''))[0]):
        src = [r for r in rows if r['gr32'] == code and r['operands'] != 'pattern, destination']
        pat = [r for r in rows if r['gr32'] == code and r['operands'] == 'pattern, destination']

        def fmt(rs):
            return '<br>'.join('`%s` %s' % (r['rpn'], r['microsoft_name'] or '')
                               for r in rs) or '–'
        L.append('| %sh | %s | %s | %s | %s |'
                 % (code, desc_of.get(code, ''), gr32_truth.get(code, ''),
                    fmt(src), fmt(pat)))
    L += ['', '## As listed in the GR32 description (by Microsoft ROP)', '',
          '| RPN | Infix | GR32 | Microsoft name | Microsoft ROP | ROP3 |',
          '|---|---|---|---|---|---|']
    for r in rows:
        L.append('| `%s` | `%s` | %sh | %s | %s | %sh |'
                 % (r['rpn'], r['infix'], r['gr32'], r['microsoft_name'] or '–',
                    r['microsoft_rop'], r['rop3']))
    L += ['', '## Checks', '']
    if findings:
        L += ['- ' + f for f in findings]
    else:
        L.append('All 28 RPN expressions evaluate to the index byte of their '
                 'Microsoft ROP code and agree with their infix forms; every pair of '
                 'source and pattern ROPs with the same logic shares one GR32 value; '
                 'Table 9-14 pairs and codes them identically; and Table 9-15\'s truth '
                 'table agrees with the evaluated logic for all 16 GR32 values.')
    with open(os.path.join(g.HERE, 'ROP-CODES.md'), 'w') as fh:
        fh.write('\n'.join(L) + '\n')
    print('rop-codes.csv: %d ROPs, %d GR32 values; Table 9-14 %d rows, '
          'Table 9-15 %d rows; %d findings'
          % (len(rows), len(by_truth), len(t914), len(t915), len(findings)))
    for f in findings:
        print('   ' + f)


if __name__ == '__main__':
    main()
