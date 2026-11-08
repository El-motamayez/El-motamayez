#!/usr/bin/env python3
"""
import-sections.py
---------------------------------------------------------------------------
Converts the teacher's spreadsheet of the recent-section forms
(«روابط فورمات الأقسام — المتميز في القدرات الكمي.xlsx») into the source
export that tools/build-data.mjs reads:

    data/source/الأقسام الحديثة.json

Run it whenever the sheet changes, then `npm run verify`:

    python tools/import-sections.py "path/to/sheet.xlsx"

The sheet carries a «رابط التعديل» column. That link grants write access to
the live form, so it is dropped here and never reaches the repository —
build-data.mjs refuses to run if one slips through.

Requires openpyxl (pip install openpyxl).
"""

import json
import re
import sys
from pathlib import Path

try:
    import openpyxl
except ImportError:  # pragma: no cover
    sys.exit("openpyxl is required: pip install openpyxl")

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "source" / "الأقسام الحديثة.json"

HEADERS = {
    "القسم": "number",
    "اسم الفورم": "title",
    "عدد الأسئلة": "questions",
    "الرابط المختصر": "short",
    "رابط الفورم": "url",
}

ARABIC_INDIC = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")


def clean(value):
    return re.sub(r"\s+", " ", str(value)).strip() if value is not None else ""


def main(argv):
    if len(argv) < 2:
        sys.exit(__doc__)
    sheet_path = Path(argv[1])
    wb = openpyxl.load_workbook(sheet_path, data_only=True, read_only=True)
    ws = wb.worksheets[0]
    rows = ws.iter_rows(values_only=True)

    header = [clean(h) for h in next(rows)]
    index = {}
    for i, name in enumerate(header):
        key = HEADERS.get(name)
        if key:
            index[key] = i
    missing = [k for k in ("number", "title", "url") if k not in index]
    if missing:
        sys.exit(f"sheet is missing columns for: {', '.join(missing)}")

    forms = []
    for row in rows:
        if row is None or all(c is None for c in row):
            continue
        get = lambda key: row[index[key]] if key in index and index[key] < len(row) else None

        raw_number = clean(get("number")).translate(ARABIC_INDIC)
        try:
            number = int(float(raw_number))
        except ValueError:
            print(f"   ! skipped a row with no section number: {row[:2]}")
            continue

        record = {"القسم": number, "الاسم": clean(get("title"))}

        questions = get("questions")
        if questions not in (None, ""):
            record["عدد الأسئلة"] = int(float(str(questions).translate(ARABIC_INDIC)))

        short = clean(get("short"))
        url = clean(get("url"))
        if short:
            record["الرابط المختصر"] = short
        if url:
            record["الرابط الكامل"] = url
        forms.append(record)

    forms.sort(key=lambda r: r["القسم"])

    payload = {
        "المشروع": "المتميز في القدرات الكمي — الأقسام الحديثة",
        "المعلّم": "الأستاذ / محمد أسامه — مدرب القدرات الكمي",
        "عدد الفورمات": len(forms),
        "إجمالي الأسئلة": sum(r.get("عدد الأسئلة", 0) for r in forms),
        "الفورمات": forms,
    }

    text = json.dumps(payload, ensure_ascii=False, indent=1)
    if "/edit" in text:
        sys.exit("refusing to write: an edit link survived the conversion")

    OUT.write_text(text + "\n", encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)}: {len(forms)} sections, "
          f"{payload['إجمالي الأسئلة']} questions")


if __name__ == "__main__":
    main(sys.argv)
