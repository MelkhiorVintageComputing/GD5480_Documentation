# Cirrus Logic CL-GD5480 documentation — split and extracted

The *CL-GD5480 Technical Reference Manual* (First Edition, November 1996): the reference for
Cirrus Logic's 64-bit SGRAM GUI accelerator of the CL-GD54xx family. This repository breaks it into one PDF per chapter and appendix, with a markdown index, and
extracts the tables a programmer needs as CSV files with markdown views:

- the complete register map, and every register's bit fields with their reset states and
  full descriptions;
- the display modes and their timings;
- the BitBLT raster operations;
- the INT 10h BIOS functions.

**The source PDFs are not in this repository** — see [Source documents](#source-documents)
below for how to identify the exact files everything here was derived from.

## Contents

| Directory | Manual | Parts | Also contains |
|---|---|--:|---|
| [`GD5480TR_split/`](GD5480TR_split/README.md) | CL-GD5480 Technical Reference Manual | 33 | register map, per-register bit fields, display modes, ROP codes, BIOS functions |

### [`GD5480TR_split/`](GD5480TR_split/README.md) — Technical Reference Manual

The 662-page manual as **33 PDFs**:

- front matter and table of contents;
- the eleven chapters, among them the bound-in *Advance Data Book* as Chapter 3, the five
  register chapters, and 116 pages of programming notes;
- the 17 appendices, from A1 connector pinouts to E1 glossary;
- the register index, the general index and the back matter.

The manual's own outline of 629 bookmarks is carried into the parts, each entry verified
against the page it claims, and 181 figure and table captions are added. The text of every
page of the parts is byte-for-byte that of the whole manual.

Start with these:

- **[`REGISTERS.md`](GD5480TR_split/REGISTERS.md)** — all 203 register descriptions of
  chapters 4–8 (VGA core, BitBLT, video capture and windows, PCI configuration,
  miscellaneous extensions) in one file. For each register: its address, then every bit
  field with its reset state and the manual's full description. As CSV:
  [`registers.csv`](GD5480TR_split/registers.csv),
  [`register-fields.csv`](GD5480TR_split/register-fields.csv) and
  [`register-bits.csv`](GD5480TR_split/register-bits.csv).
- **[`REGISTER-MAP.md`](GD5480TR_split/REGISTER-MAP.md)** — the Data Book's one-table
  register map, 253 rows: I/O port, index, MM/IO offset, and a link to each register's
  page.
- **[`DISPLAY-MODES.md`](GD5480TR_split/DISPLAY-MODES.md)** — the 27 extended modes and
  their 113 timings (pixel clock, horizontal and vertical frequency, minimum frame buffer),
  and the standard VGA modes.
- **[`ROP-CODES.md`](GD5480TR_split/ROP-CODES.md)** — the 28 BitBLT raster operations and
  the GR32 value for each.
- **[`BIOS-FUNCTIONS.md`](GD5480TR_split/BIOS-FUNCTIONS.md)** — the 62 standard VGA and 15
  Cirrus Logic INT 10h functions, with entry and return registers.

The source has a real text layer, so the data is **parsed, not transcribed**. It is then
checked against every other place the manual states the same fact. For register addresses
that is four witnesses: the description, the Data Book's register map, each chapter's
quick-reference table and the register index. The Internet Archive scan of the same
manual serves as an independent reading of the text.

The checks found **some twenty errors and inconsistencies in the manual**. Some examples:

- the Y-start clip registers GR4A–GR4B are described at the X-start registers' indexes;
- the chroma-key and stream-engine fill registers are given three different I/O ports
  (one of them, "3CDFh", outside the VGA port range);
- the register map lists GR7D as "GD7D" at port 3CDh;
- a BIOS extension is described with another function's BL code;
- two different horizontal frequencies are given for the same 1280 × 1024 at 60 Hz timing.

All of them are listed with page references in the
[directory README](GD5480TR_split/README.md#findings).

## Source documents

These are third-party copyrighted documents and are **not tracked here**: `.gitignore`
permanently excludes every PDF in the repository root. To reproduce or verify the derived
material, place your own copies in the repository root and check them against:

| File name | Size (bytes) | SHA-256 |
|---|--:|---|
| `GD5480TR-small.pdf` | 5,072,666 | `f7191b5a77710cf50fc6b64a823fbf31af2a41356543fffd4ed3795736c8144e` |
| `GD5480TR.pdf` | 19,933,112 | `3dea6c42ec719a6f99298219659846b1dea1d7cba7e6b0f7b0e7fd705ad4f441` |
| `Cirrus Logic GD5480.pdf` | 487,895 | `ea5c7ad4877aa806107d9272bb38c6284c5a4c11490f3e69b231ca7a1d166584` |

```sh
sha256sum -c <<'EOF'
f7191b5a77710cf50fc6b64a823fbf31af2a41356543fffd4ed3795736c8144e  GD5480TR-small.pdf
3dea6c42ec719a6f99298219659846b1dea1d7cba7e6b0f7b0e7fd705ad4f441  GD5480TR.pdf
ea5c7ad4877aa806107d9272bb38c6284c5a4c11490f3e69b231ca7a1d166584  Cirrus Logic GD5480.pdf
EOF
```

What each file is:

| File | Document | Digitisation | Pages | Used for |
|---|---|---|--:|---|
| `GD5480TR-small.pdf` | CL-GD5480 Technical Reference Manual, First Edition, November 1996 | **Native**: FrameMaker 5.1 → Acrobat Distiller 3.0 for Power Macintosh, February 1997. Real text layer, 629-entry outline. Owner-password encrypted (RC4, copying disallowed). | 662 | **Everything.** This is the edition the split and all page numbers refer to. |
| `GD5480TR.pdf` | The same manual | Internet Archive scan, 2020: 300 dpi page images (JPEG 2000 + JBIG2 mask) with a Tesseract OCR text layer, no outline. Same 662 pages in the same order. | 662 | Second witness only. `check-registers.py` confirms the native text against its OCR; its OCR misreads the digit 1 in about 3 % of register addresses. |
| `Cirrus Logic GD5480.pdf` | *CL-GD5480 Advance Data Book* v1.0, November 1996 | Native text, as redistributed by datasheetarchive.com (iText, 2013). 34-entry outline. | 40 | Not used. Its pages 1–39 are text-identical to the manual's PDF pages 36–74 (Chapter 3). Its page 40 is a sales-office list in place of the manual's blank page 3-40. It is in [`04-chapter-03-data-book.pdf`](GD5480TR_split/04-chapter-03-data-book.pdf). |

The two copies of the manual differ by a factor of four in size only because one is the
original vector PDF and the other a page-image scan. Their content is the same edition.
`GD5480TR-small.pdf` is the better one in every respect that matters here: exact text,
searchable, an outline, and a quarter of the size.

A checksum mismatch does not necessarily mean the wrong manual. It does mean the page
numbers recorded here may not line up with your copy, since every page range and page
reference was derived from the file above. The generators warn on a mismatch.

## How it was made

The parts are cut with `pdftk` from the decrypted source (`qpdf --decrypt`). Each part
takes the manual's own outline, remapped to the part's page numbering, after every entry
has been verified against its page. Figure and table captions are added from the body
pages. Verification after the split covers page-count conservation, byte-identical page
text, readability under `mutool`, and the absence of blank placeholder bookmarks.

The tables are parsed from `pdftotext -layout` text by Python generators that live next to
their output (`make-*.py`). Each generator writes a CSV and its markdown view, and reports
every disagreement it finds between sources rather than correcting it. The
[directory README](GD5480TR_split/README.md) documents the method, the caveats and the
findings.

This repository follows the method of a sister project that does the same for Motorola's
M68000-family manuals.
