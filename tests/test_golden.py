"""Golden tests: the port output equals the output of the original on the same input."""
import json
import os
import unittest

from foodbank_truck_estimator.cli import demo_lines
from foodbank_truck_estimator.csvio import parse_csv
from foodbank_truck_estimator.plan import plan
from foodbank_truck_estimator.trucks import DEMO_PALLET, TRUCKS

GOLDEN = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "golden")
EXTRA = [{"name": "tiny cart", "lengthCm": 100, "widthCm": 90, "payloadKg": 900},
         {"name": "small cart", "lengthCm": 60, "widthCm": 50, "payloadKg": 900}]


def read(name):
    with open(os.path.join(GOLDEN, name), encoding="utf-8", newline=None) as f:
        return f.read()


class GoldenTest(unittest.TestCase):
    def check(self, case):
        lines = parse_csv(read(case + ".csv"))
        golden = json.loads(read(case + ".plan.json"))
        self.assertEqual(len(lines), golden["lines"])
        self.assertEqual(plan(lines, DEMO_PALLET, None), golden["noTruck"])
        for t in TRUCKS + EXTRA:
            with self.subTest(truck=t["name"]):
                self.assertEqual(plan(lines, DEMO_PALLET, t), golden[t["name"]])
        self.assertEqual("\n".join(demo_lines(lines, case + ".csv")) + "\n", read(case + ".demo.txt"))

    def test_clean(self):
        self.check("clean")

    def test_defects(self):
        self.check("defects")

    def test_edge(self):
        self.check("edge")

    def test_sample_equals_defects_input(self):
        sample = os.path.join(os.path.dirname(GOLDEN), "samples", "sample-drive.csv")
        with open(sample, encoding="utf-8") as f:
            self.assertEqual(f.read(), read("defects.csv"))


if __name__ == "__main__":
    unittest.main()
