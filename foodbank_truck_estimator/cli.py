"""Command line. Usage: python -m foodbank_truck_estimator demo [file.csv]. Exit 0 ok, 2 input or usage error."""
import math
import os
import sys

from .csvio import parse_csv
from .plan import plan
from .trucks import DEMO_PALLET, by_name

USAGE = "Usage: python -m foodbank_truck_estimator demo [file.csv]"
SAMPLE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "samples", "sample-drive.csv")


def _truck_line(r, t):
    n = r["truck"]["trucks"]
    base = f"{t['name']}: {n} {'truck' if n == 1 else 'trucks'}"
    if n != 1:
        return base + "."
    pct = math.ceil(r["truck"]["perTruck"][0]["weightKg"] / t["payloadKg"] * 100 - 1e-9)
    return f"{base} ({r['truck']['loaded']} of {r['truck']['positionsPerTruck']} floor spaces, {pct} percent of weight limit)."


def demo_lines(lines, name):
    """Return the demo summary lines for the parsed input lines."""
    t16, t26 = by_name("16 ft box truck"), by_name("26 ft box truck")
    small, large = plan(lines, DEMO_PALLET, t16), plan(lines, DEMO_PALLET, t26)
    out = [f"{name}: {small['totals']['casesIn']:,} cases",
           f"Pallets: {small['totals']['pallets']} (cube bound {small['totals']['cubePallets']})",
           f"{_truck_line(small, t16)} {_truck_line(large, t26)}"]
    for w in small["warnings"]:
        if w["code"].startswith("PLN") and w["code"] != "PLN004":
            out.append(f"Warning: {w['message']} [{w['code']}]")
    out += [f"Skipped: {s['message']} [{s['code']}]" for s in small["skipped"]]
    return out


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    if not args or args[0] != "demo" or len(args) > 2:
        print(USAGE, file=sys.stderr)
        return 2
    file = args[1] if len(args) == 2 else SAMPLE
    try:
        with open(file, encoding="utf-8", errors="replace", newline="") as f:
            lines = parse_csv(f.read())
        if not lines:
            raise ValueError("no data lines")
    except (OSError, ValueError) as e:
        print(f'Cannot read the input file "{file}": {e}', file=sys.stderr)
        return 2
    name = "Demo Neighborhood Drive" if os.path.basename(file) == "sample-drive.csv" else os.path.basename(file)
    sys.stdout.reconfigure(newline="\n")  # same line ends on Windows and Linux
    print("\n".join(demo_lines(lines, name)))
    return 0
