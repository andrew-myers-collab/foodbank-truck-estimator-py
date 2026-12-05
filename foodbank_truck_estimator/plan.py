"""Drive plan: cases -> pallets -> trucks. All values are metric.

Warning codes: PLN001 case does not fit, PLN002 weight limits the pallet, PLN003 layer result
far above the cube bound, PLN004/PLN005 truck limits (from truck.py), LIN001 invalid line.
"""
import math

from . import stacking, truck as truck_mod
from .csvio import to_number
from .mathx import EPS, round3

_FIELDS = [("cases", "cases"), ("lengthCm", "length"), ("widthCm", "width"),
           ("heightCm", "height"), ("weightKg", "weight")]


def _plural(n, word):
    return f"{n} {word}{'' if n == 1 else 's'}"


def _value(line, key):
    v = line.get(key)
    return to_number(v) if isinstance(v, str) and v.strip() != "" else v


def bad_reason(line):
    """Rule 10: return the reason when the line is not usable, else None."""
    if not isinstance(line, dict):
        return "the line is empty"
    food = line.get("food")
    if not isinstance(food, str) or food.strip() == "":
        return "the food name is empty"
    for key, label in _FIELDS:
        v = _value(line, key)
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or v <= 0:
            return f"{label} must be a number greater than 0"
    if float(_value(line, "cases")) % 1 != 0:
        return "cases must be a whole number"
    return None


def check_pallet(p):
    for k, name in [("lengthCm", "Pallet length"), ("widthCm", "Pallet width"),
                    ("maxHeightCm", "Pallet stack height"), ("maxKg", "Pallet weight limit")]:
        if not p.get(k, 0) > 0:
            raise ValueError(f"{name} must be greater than 0.")
    tare = p.get("tareKg") or 0
    if not tare >= 0:
        raise ValueError("Pallet tare weight cannot be negative.")
    if tare >= p["maxKg"]:
        raise ValueError("Pallet tare weight must be less than the weight limit.")


def plan(lines, pallet, truck=None, cube_fill=0.85):
    check_pallet(pallet)
    tare = pallet.get("tareKg") or 0
    warnings, skipped, not_fit, pallets, layers = [], [], [], [], []
    cases_in = 0
    cube_cm3 = 0

    for i, raw in enumerate(lines or []):
        reason = bad_reason(raw)
        row = raw.get("row") or i + 1 if isinstance(raw, dict) else i + 1
        if reason:
            food = raw.get("food") if isinstance(raw, dict) else None
            name = f" ({food})" if food else ""
            skipped.append({"row": row, "food": food or "", "code": "LIN001",
                            "message": f"Line {row}{name} is skipped: {reason}."})
            continue
        item = {"food": raw["food"].strip(), "cases": int(_value(raw, "cases")),
                "lengthCm": float(_value(raw, "lengthCm")), "widthCm": float(_value(raw, "widthCm")),
                "heightCm": float(_value(raw, "heightCm")), "weightKg": float(_value(raw, "weightKg"))}
        cases_in += item["cases"]
        lim = stacking.layer_limits(item, pallet)
        # Rule 3: a case that does not fit is listed and not counted.
        if lim["casesPerPallet"] < 1:
            if lim["layers"] < 1:
                why = "one case is taller than the stack limit"
            elif lim["perLayer"] < 1:
                why = "one case is larger than the pallet floor"
            else:
                why = "one case is heavier than the pallet weight limit"
            not_fit.append({"food": item["food"], "cases": item["cases"]})
            warnings.append({"code": "PLN001", "message": f"{item['food']}: {why}. It is not counted."})
            continue
        cube_cm3 += item["cases"] * item["lengthCm"] * item["widthCm"] * item["heightCm"]
        if lim["cap"] < lim["spaceCases"]:
            warnings.append({"code": "PLN002", "message": f"{item['food']}: weight limits this pallet, not space."})
        # Rule 4: whole pallets.
        res = stacking.pallets_for_item(item, pallet)
        full_layers = math.ceil(res["casesPerPallet"] / res["perLayer"] - EPS)
        for _ in range(res["fullPallets"]):
            pallets.append({
                "type": "full", "contents": [{"food": item["food"], "cases": res["casesPerPallet"]}],
                "cases": res["casesPerPallet"], "heightCm": round3(full_layers * item["heightCm"]),
                "grossKg": round3(res["casesPerPallet"] * item["weightKg"] + tare)})
        # Rule 5: the remainder becomes layers.
        rem = res["remainderCases"]
        while rem > 0:
            n = min(rem, res["perLayer"], lim["cap"])
            layers.append({"food": item["food"], "cases": n, "heightCm": item["heightCm"], "kg": n * item["weightKg"]})
            rem -= n

    # Rule 5: first fit, heaviest layer first, so heavy layers sit low.
    layers.sort(key=lambda ly: -ly["kg"])
    mixed = []
    for ly in layers:
        m = next((x for x in mixed if x["height"] + ly["heightCm"] <= pallet["maxHeightCm"] + EPS
                  and x["kg"] + ly["kg"] <= pallet["maxKg"] + EPS), None)
        if m is None:
            m = {"height": 0, "kg": tare, "layers": []}
            mixed.append(m)
        m["height"] += ly["heightCm"]
        m["kg"] += ly["kg"]
        m["layers"].append(ly)
    for m in mixed:
        contents = []
        for ly in m["layers"]:
            c = next((x for x in contents if x["food"] == ly["food"]), None)
            if c:
                c["cases"] += ly["cases"]
            else:
                contents.append({"food": ly["food"], "cases": ly["cases"]})
        pallets.append({"type": "mixed", "contents": contents, "cases": sum(ly["cases"] for ly in m["layers"]),
                        "heightCm": round3(m["height"]), "grossKg": round3(m["kg"])})
    for no, p in enumerate(pallets, 1):
        p["no"] = no

    # Rule 6: cube cross-check.
    cube_pallets = 0
    if cube_cm3 > 0:
        vol = pallet["lengthCm"] * pallet["widthCm"] * pallet["maxHeightCm"] * cube_fill
        cube_pallets = math.ceil(cube_cm3 / vol - EPS)
    if len(pallets) > cube_pallets * 1.25 + EPS:
        warnings.append({"code": "PLN003", "message": (
            f"The layer result ({len(pallets)} pallets) is more than 25 percent above the quick bound "
            f"({cube_pallets}). Tall or odd cases leave empty space.")})

    totals = {"casesIn": cases_in, "casesPlaced": sum(p["cases"] for p in pallets),
              "casesNotFit": sum(n["cases"] for n in not_fit),
              "fullPallets": sum(1 for p in pallets if p["type"] == "full"),
              "mixedPallets": len(mixed), "pallets": len(pallets), "cubePallets": cube_pallets}

    # Rule 7: trucks.
    tr = None
    if truck:
        tr = truck_mod.load_trucks([{"id": p["no"], "weightKg": p["grossKg"]} for p in pallets], truck, pallet)
        warnings.extend(tr["warnings"])
    warnings.extend({"code": "LIN001", "message": s["message"]} for s in skipped)

    return {"pallets": pallets, "totals": totals, "notFit": not_fit, "skipped": skipped, "truck": tr,
            "trucks": tr["trucks"] if tr else 0, "trips": tr["trips"] if tr else 0,
            "warnings": warnings, "text": describe(totals, tr, truck)}


def describe(totals, tr, truck):
    """Rule 8: plain words. Percent values round up."""
    out = []
    head = f"You need {_plural(totals['pallets'], 'pallet')}."
    if not truck or not tr or tr["trucks"] == 0:
        out.append(head)
    else:
        spaces = tr["trucks"] * tr["positionsPerTruck"]
        kg = sum(t["weightKg"] for t in tr["perTruck"])
        pct = math.ceil(kg / (tr["trucks"] * truck["payloadKg"]) * 100 - EPS)
        used = f"({tr['loaded']} of {spaces} floor spaces, {pct} percent of the weight limit)"
        if tr["trucks"] == 1:
            out.append(f"{head} They fit on 1 {truck['name']} {used}.")
        else:
            out.append(f"{head} They need {_plural(tr['trucks'], truck['name'])}, or "
                       f"{_plural(tr['trips'], 'trip')} with one {truck['name']} {used}.")
    if tr and tr["unloadable"]:
        out.append(f"{_plural(len(tr['unloadable']), 'pallet')} cannot go on this truck.")
    if totals["casesNotFit"] > 0:
        out.append(f"Cases that do not fit on a pallet and are not counted: {totals['casesNotFit']}.")
    out.append(f"Quick bound by volume: {_plural(totals['cubePallets'], 'pallet')}.")
    return out
