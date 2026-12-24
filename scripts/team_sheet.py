"""The Excel sheet the team fills in, and the step that turns it into data/test/team_test.csv.

    .venv/bin/python scripts/team_sheet.py new FILE.xlsx       make an empty sheet (never overwrites)
    .venv/bin/python scripts/team_sheet.py read FILE.xlsx      copy the filled lines, then run the checks
"""
import subprocess
import sys
from pathlib import Path

import pandas as pd
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/test/team_test.csv"
LANGS = {"Hindi": "hi", "Hinglish": "hinglish", "English": "en"}
SCAM = ["kyc", "otp", "job", "lottery", "delivery", "digital_arrest", "loan", "bill", "other"]
SAFE = ["bank se paise kate ya aaye", "bank ka asli OTP", "courier / order", "school ya coaching notice", "bijli ya phone ka bill",
        "dost se baat", "ghar walon se baat", "doctor / appointment", "ticket ya booking", "kaam ya project ki baat"]
HEAD = ["No.", "Message (yahan likho)", "Scam / Safe", "Language", "Scam type", "Idea (sirf madad ke liye)", "Writer initials"]
PER = 17


def new(path: Path):
    if path.exists():
        raise SystemExit(f"{path} already exists. Nothing was changed.")
    wb = Workbook()
    ws = wb.active
    ws.title = "Messages"
    ws.append(HEAD)
    n = 0
    for lang in LANGS:
        for label, ideas in (("scam", SCAM), ("safe", SAFE)):
            for i in range(PER):
                n += 1
                idea = ideas[(i + 3 * list(LANGS).index(lang)) % len(ideas)]
                ws.append([n, None, label, lang, idea if label == "scam" else None, None if label == "scam" else idea, None])
    last, top = n + 1, Alignment(vertical="top", wrap_text=True)
    for row in ws.iter_rows(min_row=2, max_row=last):
        tint = PatternFill("solid", fgColor="FBE9E7" if row[2].value == "scam" else "E6F4EA")
        for c in row:
            c.alignment = top
        row[1].number_format = "@"  # text, so a message is never read as a formula or a number
        row[2].fill = tint
        ws.row_dimensions[row[0].row].height = 48
    for c in ws[1]:
        c.font, c.fill, c.alignment = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor="1F3A8A"), Alignment(vertical="center", wrap_text=True)
    ws.row_dimensions[1].height = 32
    for col, w in zip("ABCDEFG", (6, 80, 13, 12, 16, 30, 12)):
        ws.column_dimensions[col].width = w
    for col, opts in (("C", ["scam", "safe"]), ("D", list(LANGS)), ("E", SCAM)):
        dv = DataValidation(type="list", formula1='"' + ",".join(opts) + '"', allow_blank=True)
        ws.add_data_validation(dv)
        dv.add(f"{col}2:{col}{last}")
    ws.freeze_panes = "C2"
    h = wb.create_sheet("Rules")
    for line in ["Kaise bharna hai",
                 "1. Sirf 'Message' aur 'Writer initials' bharo. Baaki pehle se bhara hai, zaroorat ho to badal sakte ho.",
                 "2. Message khud likho. AI se mat likhwao aur website se copy mat karo.",
                 "3. Asli private message mat daalo. Naam, phone, account number aur OTP hamesha nakli rakho.",
                 "4. Kuch safe messages mushkil rakho: asli OTP, bank debit alert, courier, school notice.",
                 "5. Har message alag ho. Sirf naam ya number badalna alag nahi ginta.",
                 "6. Khaali line chalegi, par total kam se kam 100 aur har language mein kam se kam 15 scam + 15 safe chahiye.",
                 "7. Kaam baant lo: 3 log ho to ek-ek language."]:
        h.append([line])
    h["A1"].font = Font(bold=True, size=14)
    h.column_dimensions["A"].width = 110
    wb.save(path)
    print(f"{n} lines ready: {path}")


def read(path: Path, out: Path = OUT) -> int:
    if out.with_suffix(".lock.json").exists():
        raise SystemExit("The team test is already frozen. Nothing was changed.")
    rows = []
    for r in load_workbook(path)["Messages"].iter_rows(min_row=2, max_col=7, values_only=True):
        _, text, label, lang, kind, _, who = [("" if v is None else str(v)).strip() for v in r]
        if text:
            rows.append((text, label.lower(), LANGS.get(lang.title(), lang.lower()), kind if label.lower() == "scam" else "", who))
    pd.DataFrame(rows, columns=["text", "label", "language", "scam_type", "writer"]).to_csv(out, index=False, encoding="utf-8-sig")
    return subprocess.run([sys.executable, str(ROOT / "scripts/check_test_set.py"), "--file", str(out)]).returncode


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in ("new", "read"):
        raise SystemExit(__doc__)
    path = Path(sys.argv[2]).expanduser()
    raise SystemExit(new(path) if sys.argv[1] == "new" else read(path))
