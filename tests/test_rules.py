"""Rule tests: each rule ID fires and does not fire."""
import math
import unittest

from foodbank_truck_estimator import stacking, truck
from foodbank_truck_estimator.csvio import parse_csv, split_records, to_number
from foodbank_truck_estimator.mathx import js_round, round3
from foodbank_truck_estimator.plan import bad_reason, plan
from foodbank_truck_estimator.trucks import DEMO_PALLET, by_name

PALLET = DEMO_PALLET


def line(food="Item", cases=10, l=30, w=20, h=20, kg=5):
    return {"food": food, "cases": cases, "lengthCm": l, "widthCm": w, "heightCm": h, "weightKg": kg}


def codes(result):
    return [w["code"] for w in result["warnings"]]


class StackingTest(unittest.TestCase):
    def test_best_of_two_turns(self):
        lim = stacking.layer_limits(line(l=50, w=40, h=10), PALLET)
        self.assertEqual(lim["perLayer"], 6)  # turned: 3 x 2 beats 2 x 2
        self.assertEqual(lim["layers"], 15)

    def test_weight_cap(self):
        lim = stacking.layer_limits(line(kg=100), PALLET)
        self.assertEqual(lim["cap"], 14)  # (1500-20)/100
        self.assertEqual(lim["casesPerPallet"], 14)

    def test_whole_pallets_and_rest(self):
        r = stacking.pallets_for_item(line(cases=100, kg=100), PALLET)
        self.assertEqual((r["fullPallets"], r["remainderCases"]), (7, 2))

    def test_bad_size_raises(self):
        with self.assertRaises(ValueError):
            stacking.layer_limits(line(l=0), PALLET)


class PlanRulesTest(unittest.TestCase):
    def test_pln001_too_tall(self):
        r = plan([line(h=160)], PALLET)
        self.assertEqual(codes(r), ["PLN001"])
        self.assertIn("taller than the stack limit", r["warnings"][0]["message"])
        self.assertEqual(r["totals"]["casesNotFit"], 10)

    def test_pln001_too_wide(self):
        r = plan([line(l=130, w=110)], PALLET)
        self.assertIn("larger than the pallet floor", r["warnings"][0]["message"])

    def test_pln001_too_heavy(self):
        r = plan([line(kg=1600)], PALLET)
        self.assertIn("heavier than the pallet weight limit", r["warnings"][0]["message"])

    def test_pln001_not_fired_for_normal_case(self):
        self.assertNotIn("PLN001", codes(plan([line()], PALLET)))

    def test_pln002_weight_limits(self):
        self.assertIn("PLN002", codes(plan([line(kg=40)], PALLET)))

    def test_pln002_not_fired_when_space_limits(self):
        self.assertNotIn("PLN002", codes(plan([line(kg=1)], PALLET)))

    def test_pln003_cube_bound(self):
        # Tall cases that waste space: many pallets against a small volume bound.
        r = plan([line(cases=3, l=120, w=100, h=80, kg=5)], PALLET)
        self.assertEqual(r["totals"]["pallets"], 3)
        self.assertEqual(r["totals"]["cubePallets"], 2)
        self.assertIn("PLN003", codes(r))

    def test_pln003_not_fired_for_tight_pack(self):
        self.assertNotIn("PLN003", codes(plan([line(cases=20)], PALLET)))

    def test_lin001_each_reason(self):
        cases = [(line(food=""), "the food name is empty"),
                 (line(cases=0), "cases must be a number greater than 0"),
                 (line(l=-1), "length must be a number greater than 0"),
                 (line(w=float("nan")), "width must be a number greater than 0"),
                 (line(h="x"), "height must be a number greater than 0"),
                 (line(kg=0), "weight must be a number greater than 0"),
                 (line(cases=2.5), "cases must be a whole number"),
                 (None, "the line is empty")]
        for ln, why in cases:
            with self.subTest(why=why):
                self.assertEqual(bad_reason(ln), why)

    def test_lin001_message_and_order(self):
        r = plan([line(), line(food="Bad", cases=0, l=1)], PALLET)
        self.assertEqual(r["skipped"][0]["message"], "Line 2 (Bad) is skipped: cases must be a number greater than 0.")
        self.assertEqual(codes(r), ["LIN001"])

    def test_lin001_accepts_numeric_strings(self):
        self.assertIsNone(bad_reason(line(cases="12", l=" 30 ")))

    def test_mixed_pallet_heaviest_first(self):
        r = plan([line("Light", cases=4, kg=1), line("Heavy", cases=4, kg=20)], PALLET)
        mixed = [p for p in r["pallets"] if p["type"] == "mixed"]
        self.assertEqual(len(mixed), 1)
        self.assertEqual([c["food"] for c in mixed[0]["contents"]], ["Heavy", "Light"])

    def test_pallet_numbers_are_in_order(self):
        r = plan([line(cases=2000)], PALLET)
        self.assertEqual([p["no"] for p in r["pallets"]], list(range(1, len(r["pallets"]) + 1)))

    def test_bad_pallet_raises(self):
        with self.assertRaises(ValueError):
            plan([line()], dict(PALLET, tareKg=1500))

    def test_text_plural_and_percent(self):
        r = plan([line(cases=1)], PALLET, by_name("16 ft box truck"))
        self.assertTrue(r["text"][0].startswith("You need 1 pallet. They fit on 1 16 ft box truck"))
        self.assertEqual(r["text"][-1], "Quick bound by volume: 1 pallet.")


class TruckRulesTest(unittest.TestCase):
    def test_floor_positions_turn(self):
        self.assertEqual(truck.floor_positions(480, 230, 120, 100), (8, False))
        self.assertEqual(truck.floor_positions(100, 240, 120, 100), (2, True))

    def test_pln004_heavy_pallet(self):
        r = truck.load_trucks([{"id": 1, "weightKg": 800}], by_name("cargo van"), PALLET)
        self.assertEqual((r["unloadable"], r["trucks"]), ([1], 0))
        self.assertEqual(r["warnings"][0]["code"], "PLN004")

    def test_pln005_floor_too_small(self):
        tiny = {"name": "cart", "lengthCm": 60, "widthCm": 50, "payloadKg": 900}
        r = truck.load_trucks([{"id": 1, "weightKg": 50}], tiny, PALLET)
        self.assertEqual(r["warnings"][0]["code"], "PLN005")

    def test_truck_not_fired_when_fits(self):
        r = truck.load_trucks([{"id": 1, "weightKg": 50}], by_name("16 ft box truck"), PALLET)
        self.assertEqual((r["warnings"], r["trucks"], r["loaded"]), ([], 1, 1))

    def test_empty_pallet_list(self):
        r = truck.load_trucks([], by_name("cargo van"), PALLET)
        self.assertEqual(r["trucks"], 0)

    def test_heaviest_first_and_new_truck_at_weight_limit(self):
        pallets = [{"id": i, "weightKg": 400} for i in range(1, 4)]
        r = truck.load_trucks(pallets, by_name("cargo van"), PALLET)
        self.assertEqual(r["trucks"], 3)  # payload 700: one 400 kg pallet each


class CsvTest(unittest.TestCase):
    def test_header_optional(self):
        self.assertEqual(len(parse_csv("food,cases,length_cm,width_cm,height_cm,weight_kg\nA,1,2,3,4,5\n")), 1)
        self.assertEqual(len(parse_csv("A,1,2,3,4,5\n")), 1)

    def test_quotes_and_crlf(self):
        r = parse_csv('"A, b",1,2,3,4,5\r\n"C ""x""",1,2,3,4,5\r\n')
        self.assertEqual([x["food"] for x in r], ["A, b", 'C "x"'])

    def test_row_numbers_skip_blank_lines(self):
        self.assertEqual([r["row"] for r in parse_csv("A,1,1,1,1,1\n\nB,1,1,1,1,1\n")], [1, 3])

    def test_bom_removed(self):
        self.assertEqual(parse_csv("﻿A,1,1,1,1,1")[0]["food"], "A")

    def test_to_number(self):
        self.assertEqual(to_number(" 4.5 "), 4.5)
        for bad in ("", "abc", "1_0", None):
            self.assertTrue(math.isnan(to_number(bad)))

    def test_split_records_unterminated_quote(self):
        self.assertEqual(len(split_records('"abc,1')), 1)


class MathTest(unittest.TestCase):
    def test_js_round_half_up(self):
        self.assertEqual((js_round(2.5), js_round(3.5), js_round(0.5)), (3, 4, 1))

    def test_round3(self):
        self.assertEqual(round3(1.23449), 1.234)


if __name__ == "__main__":
    unittest.main()
