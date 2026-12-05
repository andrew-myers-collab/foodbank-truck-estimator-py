"""CSV in. Columns: food,cases,length_cm,width_cm,height_cm,weight_kg (header optional)."""
import re

_NUMBER = re.compile(r"[+-]?(\d+\.?\d*|\.\d+)([eE][+-]?\d+)?$")


def split_records(text):
    """Split text into records of fields. Handle quotes, doubled quotes, CRLF and LF."""
    records = []
    rec, field = [], ""
    quoted = False
    row = start = 1
    i = 0

    def end_record():
        nonlocal rec, field, start
        rec.append(field)
        field = ""
        if not (len(rec) == 1 and rec[0].strip() == ""):
            records.append({"fields": rec, "row": start})
        rec = []
        start = row

    while i < len(text):
        c = text[i]
        if quoted:
            if c == '"':
                if text[i + 1:i + 2] == '"':
                    field += '"'
                    i += 1
                else:
                    quoted = False
            else:
                if c == "\n":
                    row += 1
                field += c
        elif c == '"' and field == "":
            quoted = True
        elif c == ",":
            rec.append(field)
            field = ""
        elif c == "\r":
            pass  # skip: LF ends the record
        elif c == "\n":
            row += 1
            end_record()
        else:
            field += c
        i += 1
    if field != "" or rec:
        end_record()
    return records


def to_number(s):
    """Return a float, or NaN when the text is empty or not a plain number."""
    s = "" if s is None else s.strip()
    return float(s) if _NUMBER.match(s) else float("nan")


def parse_csv(text):
    """Return a list of line dicts. Bad numbers stay NaN so the plan can report them (LIN001)."""
    records = split_records((text or "").removeprefix("﻿"))
    if records:
        f = [s.strip().lower() for s in records[0]["fields"]]
        if f[0] == "food" or (len(f) > 1 and f[1] == "cases"):
            records = records[1:]
    lines = []
    for r in records:
        f = r["fields"] + [None] * 6
        lines.append({
            "food": (f[0] or "").strip(), "cases": to_number(f[1]),
            "lengthCm": to_number(f[2]), "widthCm": to_number(f[3]),
            "heightCm": to_number(f[4]), "weightKg": to_number(f[5]),
            "row": r["row"],
        })
    return lines
