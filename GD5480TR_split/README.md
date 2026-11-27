# CL-GD5480 Technical Reference Manual — split and extracted

The *CL-GD5480 Technical Reference Manual*, First Edition, November 1996 (Cirrus Logic,
64-bit SGRAM GUI accelerator), 662 pages, as **33 PDFs**, plus machine-readable tables of its
registers, display modes, raster operations and BIOS calls.

The source is `GD5480TR-small.pdf`: the native FrameMaker 5.1 / Acrobat Distiller 3.0 file,
with a real text layer and an outline of 629 bookmarks. It is owner-password encrypted (RC4,
copying disallowed). The parts are written decrypted. See the [root README](../README.md) for
how to identify the source and for the other two files that came with it.

## Derived data

| File | What | Rows | Markdown view |
|---|---|--:|---|
| [`register-map.csv`](register-map.csv) | Table 5-1 of the Data Book: every register with its I/O port, index, MM/IO offset and page | 253 | [`REGISTER-MAP.md`](REGISTER-MAP.md) |
| [`registers.csv`](registers.csv) | One row per register description in chapters 4–8: address block, size, access, page, notes | 203 | [`REGISTERS.md`](REGISTERS.md) |
| [`register-fields.csv`](register-fields.csv) | One row per bit field, with its name and full description | 548 | [`REGISTERS.md`](REGISTERS.md) |
| [`register-bits.csv`](register-bits.csv) | The summary table at the head of each description, as printed, with the *Reset State* column | 1567 | [`REGISTERS.md`](REGISTERS.md) |
| [`display-modes-extended.csv`](display-modes-extended.csv) | Table 3-2: every extended mode and refresh rate, with pixel clock, H/V frequency and minimum frame buffer | 113 | [`DISPLAY-MODES.md`](DISPLAY-MODES.md) |
| [`display-modes-standard.csv`](display-modes-standard.csv) | Table 3-1: the IBM standard VGA modes | 12 | [`DISPLAY-MODES.md`](DISPLAY-MODES.md) |
| [`rop-codes.csv`](rop-codes.csv) | The BitBLT raster operations and their GR32 values | 28 | [`ROP-CODES.md`](ROP-CODES.md) |
| [`bios-functions.csv`](bios-functions.csv) | INT 10h: the standard VGA BIOS functions (App. C2) and Cirrus Logic extensions (App. C3), with entry/return registers and notes | 77 | [`BIOS-FUNCTIONS.md`](BIOS-FUNCTIONS.md) |

**[`REGISTERS.md`](REGISTERS.md)** is the main reference. It starts with an index of all 203
register descriptions. Then, for each register, it gives the address line, a table of its
fields (bits, name, reset value, the manual's full description), and any register-level note.
It is about 250 kB, which keeps it readable in one go by a person or a language model. Every
markdown page links back to the part PDF at the manual's own page.

Each CSV is UTF-8 with a header row. Every row records the PDF page of the source manual it
came from, so any value can be checked against the page. The `.csv` and `.md` files are
generated: rerun the `make-*.py` scripts instead of editing them.

## Parts

Page ranges are contiguous, do not overlap, and cover all 662 pages. Each chapter and appendix
starts with its tab-divider page, which comes one page *before* the page its source bookmark
points to.

| Part | Printed folios | PDF pages | Pages | Bookmarks | Captions |
|---|---|---|--:|--:|--:|
| [`00-front-matter.pdf`](00-front-matter.pdf) | – | 1–3 | 3 | 3 | 0 |
| [`01-table-of-contents.pdf`](01-table-of-contents.pdf) | – | 4–17 | 14 | 3 | 0 |
| [`02-chapter-01-introduction.pdf`](02-chapter-01-introduction.pdf) | 1-2–1-4 | 18–21 | 4 | 7 | 2 |
| [`03-chapter-02-overview.pdf`](03-chapter-02-overview.pdf) | 2-2–2-12 | 22–33 | 12 | 26 | 7 |
| [`04-chapter-03-data-book.pdf`](04-chapter-03-data-book.pdf) | 3-ii–3-40 | 34–75 | 42 | 48 | 15 |
| [`05-chapter-04-vga-core-registers.pdf`](05-chapter-04-vga-core-registers.pdf) | 4-2–4-76 | 76–151 | 76 | 66 | 4 |
| [`06-chapter-05-bitblt-extension-registers.pdf`](06-chapter-05-bitblt-extension-registers.pdf) | 5-2–5-30 | 152–181 | 30 | 24 | 1 |
| [`07-chapter-06-video-capture-and-window-registers.pdf`](07-chapter-06-video-capture-and-window-registers.pdf) | 6-2–6-84 | 182–265 | 84 | 73 | 1 |
| [`08-chapter-07-pci-configuration-registers.pdf`](08-chapter-07-pci-configuration-registers.pdf) | 7-2–7-14 | 266–279 | 14 | 12 | 1 |
| [`09-chapter-08-miscellaneous-extension-registers.pdf`](09-chapter-08-miscellaneous-extension-registers.pdf) | 8-2–8-52 | 280–331 | 52 | 43 | 3 |
| [`10-chapter-09-programming-notes.pdf`](10-chapter-09-programming-notes.pdf) | 9-2–9-116 | 332–447 | 116 | 187 | 79 |
| [`11-chapter-10-detailed-pin-descriptions.pdf`](11-chapter-10-detailed-pin-descriptions.pdf) | 10-2–10-10 | 448–457 | 10 | 10 | 0 |
| [`12-chapter-11-electrical-specifications.pdf`](12-chapter-11-electrical-specifications.pdf) | 11-2–11-14 | 458–471 | 14 | 21 | 16 |
| [`13-appendix-a1-connector-pinouts.pdf`](13-appendix-a1-connector-pinouts.pdf) | A1-2–A1-6 | 472–477 | 6 | 6 | 5 |
| [`14-appendix-b1-layout-guidelines.pdf`](14-appendix-b1-layout-guidelines.pdf) | B1-2–B1-6 | 478–483 | 6 | 16 | 3 |
| [`15-appendix-b2-pci-bus-reference-design.pdf`](15-appendix-b2-pci-bus-reference-design.pdf) | B2-2–B2-12 | 484–501 | 18 | 35 | 7 |
| [`16-appendix-b3-memory-configurations.pdf`](16-appendix-b3-memory-configurations.pdf) | B3-2–B3-6 | 502–507 | 6 | 11 | 7 |
| [`17-appendix-b4-current-reference.pdf`](17-appendix-b4-current-reference.pdf) | B4-2 | 508–509 | 2 | 3 | 0 |
| [`18-appendix-b5-configuration-notes.pdf`](18-appendix-b5-configuration-notes.pdf) | B5-2–B5-4 | 510–513 | 4 | 6 | 2 |
| [`19-appendix-b6-signature-generator.pdf`](19-appendix-b6-signature-generator.pdf) | B6-2–B6-8 | 514–521 | 8 | 22 | 3 |
| [`20-appendix-b7-pin-scan.pdf`](20-appendix-b7-pin-scan.pdf) | B7-2–B7-8 | 522–529 | 8 | 8 | 2 |
| [`21-appendix-b8-ddc2b-i2c-support.pdf`](21-appendix-b8-ddc2b-i2c-support.pdf) | B8-2 | 530–531 | 2 | 3 | 1 |
| [`22-appendix-b9-genlock-support.pdf`](22-appendix-b9-genlock-support.pdf) | B9-2–B9-4 | 532–535 | 4 | 6 | 1 |
| [`23-appendix-b10-manufacturing-test.pdf`](23-appendix-b10-manufacturing-test.pdf) | B10-2–B10-6 | 536–541 | 6 | 13 | 2 |
| [`24-appendix-b11-general-purpose-io.pdf`](24-appendix-b11-general-purpose-io.pdf) | B11-2–B11-8 | 542–549 | 8 | 17 | 7 |
| [`25-appendix-c1-software-support.pdf`](25-appendix-c1-software-support.pdf) | C1-2–C1-6 | 550–555 | 6 | 16 | 1 |
| [`26-appendix-c2-vga-bios.pdf`](26-appendix-c2-vga-bios.pdf) | C2-2–C2-54 | 556–609 | 54 | 83 | 6 |
| [`27-appendix-c3-bios-extensions.pdf`](27-appendix-c3-bios-extensions.pdf) | C3-2–C3-10 | 610–619 | 10 | 23 | 1 |
| [`28-appendix-d1-bbs-ftp-and-www.pdf`](28-appendix-d1-bbs-ftp-and-www.pdf) | D1-2–D1-4 | 620–623 | 4 | 7 | 1 |
| [`29-appendix-e1-glossary.pdf`](29-appendix-e1-glossary.pdf) | E1-2–E1-14 | 624–637 | 14 | 5 | 3 |
| [`30-register-index.pdf`](30-register-index.pdf) | F-2–F-6 | 638–643 | 6 | 1 | 0 |
| [`31-index.pdf`](31-index.pdf) | F-8–F-22 | 644–659 | 16 | 1 | 0 |
| [`32-back-matter.pdf`](32-back-matter.pdf) | – | 660–662 | 3 | 4 | 0 |
| **Total** | | | **662** | **809** | **181** |

Notes on the parts:

- **00 – front matter.** PDF page 1 is a one-page *Extended Display Modes Summary* bound in
  before the cover: each extended mode with its VESA number, resolution, colours and refresh
  rates. It is the quickest mode reference in the manual and is cross-checked in
  [`DISPLAY-MODES.md`](DISPLAY-MODES.md). The cover and the copyright notice follow it.
- **04 – Chapter 3, Data Book.** The *CL-GD5480 Advance Data Book v1.0* is bound into the
  manual as Chapter 3, with its own page style, its own two-column layout, and its own table
  and section numbering ("Table 1-1. Host Interface", "5. REGISTER MAP"). It contains the pin
  summary (§1), the display-mode tables (§3), the VGA port map (§4), the complete register
  map, Table 5-1 (§5), the package drawing (§6) and the ordering code (§7). The standalone
  `Cirrus Logic GD5480.pdf` is the same document; see the root README.
- **05–09 – Chapters 4–8, the registers.** Every register has the same layout: a heading, an
  address block, a one-line-per-bit summary table, prose, and a detailed bit table. That is
  what the register CSVs are built from. Each chapter opens with a quick-reference table
  (Tables 4-1, 5-1, 6-1, 7-1, 8-1), which the checker uses as a third witness.
- **10 – Chapter 9, Programming Notes**, is the longest part (116 pages). Its main topics:
  resource addressing and MM/IO, pixel formats, the BitBLT engine (with the ROP tables),
  video windows and capture, the stream engine, the cursor, synthesizer programming, CRTC
  timing, interrupts. It ends with 50 pages of programming examples (§9.17).
- **12 – Chapter 11** has the AC timing tables and figures. They are not extracted in this
  pass.

## Outline

The outline is the manual's own, carried through and remapped to each part. A part's
chapter or appendix title becomes its root. Every numbered entry was verified against the
page it claims, by finding its paragraph number at the head of a line there; in the Data
Book's two-column layout that can also be the head of the right-hand column. All 629 source
bookmarks are accounted for:

- 595 are carried into a part and verified;
- 34 are replaced by part roots. These are the 13 level-1 chapter entries, the cover entry,
  the two misplaced level-1 entries described next, and the level-2 entries that name a
  whole appendix or index.

Two level-1 entries of the source, **APPENDIXES** and **INDEXES**, point into the table of
contents (pp. 11 and 16) and not at the material. The appendices and indexes they parent are
placed by their own pages.

The 181 **figure and table captions** are added as bookmarks under the heading they follow.
The manual has no list of figures or tables, so they are read off the body pages. A
caption's continuation ("(cont.)") is skipped, and so is a line where FrameMaker set a
side-note paragraph beside the caption number.

## Verification

[`check-split.py`](check-split.py) verifies:

- the parts cover pages 1–662 contiguously;
- **the text of every page of every part is byte-for-byte the text of the same page of the
  whole manual** (`pdftotext -layout`);
- every part opens under `mutool`;
- no outline has a blank title (the placeholders `pdftk` inserts when a level is skipped), a
  skipped level, or a bookmark outside its part.

```
$ python3 check-split.py
33 parts, 662 pages, 809 bookmarks; all checks passed
```

[`check-registers.py`](check-registers.py) compares four witnesses of every register's address:

- **D**, the description itself;
- **M**, Table 5-1 of the Data Book;
- **Q**, the chapter's quick-reference table;
- **I**, the Register Index.

Grouped registers (`GR20–GR21`, `AR0–ARF`) are expanded so that the witnesses can be compared
one register at a time: 203 descriptions cover 266 single registers. The checker also
requires the summary and detailed bit tables of every description to cover the register's
bits exactly once. When the Internet Archive scan `GD5480TR.pdf` is present, it is used as a
second witness of the text: every address value must appear on the same page of the scan's
OCR text. 405 of 417 do. The other 12 were inspected one by one, and all are OCR misreadings
of the digit 1 (`01h` read as `Oth`, `31h` as `3ih`). That confirms the native text layer.

The display-mode, ROP and BIOS generators run their own checks and print what they find (see
the findings below).

## Findings

These are disagreements found **in the manual itself**. The extracted data records what each
source says and does not correct it. Each finding below was confirmed on the page, and the
address and table errors were also confirmed in the independent scan.

### Register addresses

1. **GR4A–GR4B (BLT Clip Rectangle Y-Start) is given index `48h, 49h`** in its description
   (§5.20, page 5-28). Those are the indexes of GR48–GR49 (X-Start). The Data Book's register
   map and Chapter 5's quick-reference table (both numbered Table 5-1) give 4Ah and 4Bh.
2. **GR17 is given index `17Dh`** in its description (§8.26, page 8-34). Both tables give 17h.
3. **GR1C–GR1F (Chroma Key) are given I/O port `3DFh`** in their description (§6.70,
   page 6-82). Table 6-1 gives 3DFh for GR1C and **3D5h** (the CRTC data port) for
   GR1D–GR1F. Table 5-1 gives 3CFh, the graphics-controller data port every other GR
   register uses.
4. **GR38–GR3B (Stream Engine Fill Value) are given port `3CDFh (GR38) 3D5h (GR39–GR3B)`**
   in their description (§6.71, page 6-83). "3CDFh" lies outside the VGA's 3B0h–3DFh port
   range. Table 6-1 gives 3DFh and 3D5h, and has no MM/IO column. Table 5-1 gives 3CFh. The
   description gives MM/IO offsets 120h–123h, which neither Chapter 6 table shows.
5. **CR79 is given port 3DFh** in Table 6-1. Its description and Table 5-1 give 3D5h.
6. **Table 5-1 (Data Book) lists GR7D as "GD7D" at port 3CDh, and GR7E at port 3CEh**
   (page 3-35). GR7F is at 3CFh, as are the description and Table 8-1 for all three.
7. **Table 5-1 lists GR4F at port 3C4h** (the sequencer index port). Everything else gives
   3CFh.
8. **Table 5-1 gives CR1F index 1Dh**. The description of CR1E–CR1F and Table 8-1 give 1Fh.
9. **SR10 and SR11 (graphics cursor X/Y position)** are each decoded at eight indexes (10h,
   30h, 50h … F0h and 11h, 31h … F1h). Their descriptions explain why: bits 7:5 of the index
   carry the low three bits of the cursor position. Both tables list only 10h and 11h. This
   is noted, not counted as an error.

### Register descriptions

10. **GR5's detailed bit table omits bit 2** (§4.51, page 4-64). The summary table lists it
    as Reserved.
11. **CR63's detailed table prints bit 0 as "0:"** (§6.45, page 6-55).
12. SR13 and SR19 define some bits twice, as alternative meanings: SR13[5:0] for a 32 × 32
    cursor and SR13[5:2] for a 64 × 64 cursor; SR19[7:0] as the signature result and
    SR19[1:0] as a byte select on write. Both are kept in
    [`register-fields.csv`](register-fields.csv).
13. Minor typography. The address block uses both "MM/IO Offset" and "MMI/O Offset". GR3's
    block omits the colons after "Index" and "Access Type". Some register names differ
    between the description and Table 5-1. Two of these are substantive:
    - **PCI14** is "PCI Relocatable VGA/MMIO Base Address" in the description and "PCI VGA
      I/O and BitBLT Control Base Address" in Table 5-1;
    - **GR19** is "GPIO Port Timing" and "GPIO Port Configuration".

### Display modes

14. **Mode 7E (1152 × 864, 16M colours)** is listed at 70, 75, 85 and **100** Hz on the
    page-1 summary sheet. Table 3-2 has no 100 Hz row for it.
15. **1280 × 1024 at 60 Hz with a 108 MHz clock is given two horizontal frequencies** in
    Table 3-2: 63.9 kHz (modes 75, 77) and **65 kHz** (modes 69, 6D). The VESA timing is
    63.98 kHz. Similarly, 800 × 600 at 60 Hz is 37.8 kHz in four rows and 37.9 kHz for
    mode 5C.
16. **Table E1-3 (Appendix E1) lists 32-bpp mode numbers 76, 72 and 73** (640 × 480,
    800 × 600, 1024 × 768). Table 3-2 does not have them, and §9.4.1.10 says the BIOS always
    sets the 24-bpp mode instead.
17. **Table E1-2 gives mode F as 640 × 250.** Table 3-1 has 640 × 350, as does the C2
    function 00h table.
18. Table 3-2 marks interlaced timings inconsistently. Its note 1 says a dagger (†) marks
    them, but the dagger may sit on the mode number, on the refresh, or on both, and some
    rows have only an "i". In the CSV, every row with an "i" or a dagger is
    `interlaced=yes`.

### BIOS

19. **Appendix C3 §2.13, "Return Chip Capabilities", gives BL = BCh**, the code of §2.14,
    "Set Mode Refresh Rate". Table C3-1 lists Return Capabilities as **BL = A7h**. The
    CSV keeps BCh, as the description prints it; see `bios-functions.csv` row C3 2.13.
20. Table C2-1 gives page C2-20 for function 11h subfunction 02h. The description is on
    page C2-22.

### Outline

21. The Data Book's "ADVANTAGES AND BENEFITS" is bookmarked as "**AVANTAGES** AND
    BENEFITS". The caption of Data Book Table 1-9 reads "Powera and Ground": a footnote
    marker is set against the word. Both are kept as they are in the source.

The ROP tables have no findings. All 28 Microsoft ROP codes match their RPN expressions,
and Tables 9-14 and 9-15 agree with the GR32 table.

## How it was made

```sh
python3 split-gd5480tr.py       # the parts (pdftk; ~10 minutes, it is slow on this file)
python3 check-split.py
python3 make-register-map.py
python3 make-registers.py
python3 check-registers.py
python3 make-display-modes.py
python3 make-rop-codes.py
python3 make-bios-functions.py
```

The scripts expect `GD5480TR-small.pdf` in the repository root, and use `qpdf`, `pdftk`,
`pdftotext` (poppler) and `mutool`. [`gd5480src.py`](gd5480src.py) decrypts the source once
into `~/.cache/gd5480-doc/` (override with `GD5480_CACHE`) and holds the folio map, the part
ranges and the page-text helpers the generators share. The generators are deterministic:
running them again reproduces the committed files byte for byte.

Everything is **parsed from the text layer**, not transcribed. FrameMaker's layout survives
`pdftotext -layout` well enough to read the address blocks, the bit tables and the
multi-column tables by their column positions. The places where that is not straightforward
are handled explicitly in the code:

- names wrapped onto a second line in Table 5-1;
- the left/right-page indent difference when a bit table continues onto the next page;
- tables inside field descriptions;
- the Reset State column holding values such as `ROM 7FFE [7]`;
- a hyphen at a line end, which may be FrameMaker's soft hyphen ("con-tinue") or a real one
  ("least-significant"). This is decided by which spelling the manual uses elsewhere.

Unlike the Motorola manuals in the sister repository, this file's fonts decode correctly:
×, ÷, –, µ and ’ come through as themselves. The one Symbol-font glyph left is the
registered sign in Table 3-2's "VESA®" column header, which the text layer gives as U+F8E8;
it is dropped.
