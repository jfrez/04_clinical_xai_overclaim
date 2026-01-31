#!/usr/bin/env python3
from __future__ import annotations

import csv
import sys
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable
from xml.sax.saxutils import escape


XLSX_MAX_CELL_CHARS = 32767


def excel_col(n: int) -> str:
    """1-based index -> Excel column letters."""
    if n <= 0:
        raise ValueError("Column index must be >= 1")
    out = []
    while n:
        n, r = divmod(n - 1, 26)
        out.append(chr(ord("A") + r))
    return "".join(reversed(out))


def sanitize_xml_text(value: str) -> str:
    # Excel strings are XML 1.0; disallow most C0 controls.
    cleaned = []
    for ch in value:
        code = ord(ch)
        if ch in ("\t", "\n", "\r"):
            cleaned.append(ch)
        elif 0x20 <= code <= 0xD7FF or 0xE000 <= code <= 0xFFFD or 0x10000 <= code <= 0x10FFFF:
            cleaned.append(ch)
        # else: drop invalid control chars
    return "".join(cleaned)


@dataclass(frozen=True)
class ExportResult:
    rows: int
    cols: int
    truncated_cells: int


def tsv_to_rows(tsv_path: Path) -> list[list[str]]:
    with tsv_path.open("r", encoding="utf-8", errors="ignore", newline="") as f:
        return list(csv.reader(f, delimiter="\t"))


def build_sheet_xml(rows: list[list[str]]) -> tuple[str, ExportResult]:
    if not rows:
        raise ValueError("No rows found")

    cols = max(len(r) for r in rows)
    truncated = 0

    sheet_rows = []
    for r_idx, row in enumerate(rows, start=1):
        cells = []
        for c_idx in range(1, cols + 1):
            raw = row[c_idx - 1] if c_idx - 1 < len(row) else ""
            raw = sanitize_xml_text(raw)
            if len(raw) > XLSX_MAX_CELL_CHARS:
                raw = raw[:XLSX_MAX_CELL_CHARS]
                truncated += 1
            # inline strings keeps the file self-contained without sharedStrings.xml
            cell_ref = f"{excel_col(c_idx)}{r_idx}"
            text = escape(raw)
            # preserve leading/trailing spaces
            cells.append(
                f'<c r="{cell_ref}" t="inlineStr"><is><t xml:space="preserve">{text}</t></is></c>'
            )
        sheet_rows.append(f'<row r="{r_idx}">{"".join(cells)}</row>')

    xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        "<sheetData>"
        + "".join(sheet_rows)
        + "</sheetData>"
        "</worksheet>"
    )
    return xml, ExportResult(rows=len(rows), cols=cols, truncated_cells=truncated)


def write_xlsx(rows: list[list[str]], out_path: Path, sheet_name: str = "manual_extraction") -> ExportResult:
    sheet_xml, result = build_sheet_xml(rows)

    content_types = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>
  <Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>
  <Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>
</Types>
"""

    rels = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>
</Relationships>
"""

    workbook = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"
          xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">
  <sheets>
    <sheet name="{escape(sheet_name)}" sheetId="1" r:id="rId1"/>
  </sheets>
</workbook>
"""

    workbook_rels = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>
  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>
</Relationships>
"""

    # Minimal stylesheet (required by some Excel readers)
    styles = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
  <fonts count="1">
    <font>
      <sz val="11"/>
      <color theme="1"/>
      <name val="Calibri"/>
      <family val="2"/>
    </font>
  </fonts>
  <fills count="2">
    <fill><patternFill patternType="none"/></fill>
    <fill><patternFill patternType="gray125"/></fill>
  </fills>
  <borders count="1">
    <border><left/><right/><top/><bottom/><diagonal/></border>
  </borders>
  <cellStyleXfs count="1">
    <xf numFmtId="0" fontId="0" fillId="0" borderId="0"/>
  </cellStyleXfs>
  <cellXfs count="1">
    <xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>
  </cellXfs>
  <cellStyles count="1">
    <cellStyle name="Normal" xfId="0" builtinId="0"/>
  </cellStyles>
</styleSheet>
"""

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", content_types)
        z.writestr("_rels/.rels", rels)
        z.writestr("xl/workbook.xml", workbook)
        z.writestr("xl/_rels/workbook.xml.rels", workbook_rels)
        z.writestr("xl/styles.xml", styles)
        z.writestr("xl/worksheets/sheet1.xml", sheet_xml)

    return result


def main(argv: list[str]) -> int:
    if len(argv) not in (3, 4):
        print(f"Usage: {argv[0]} <in.tsv> <out.xlsx> [sheet_name]", file=sys.stderr)
        return 2

    in_path = Path(argv[1])
    out_path = Path(argv[2])
    sheet_name = argv[3] if len(argv) == 4 else "manual_extraction"

    rows = tsv_to_rows(in_path)
    result = write_xlsx(rows, out_path, sheet_name=sheet_name)
    print(
        f"Wrote {out_path} with {result.rows} rows x {result.cols} cols; "
        f"truncated_cells={result.truncated_cells}",
        file=sys.stderr,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))

