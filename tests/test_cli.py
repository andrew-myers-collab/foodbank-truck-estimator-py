"""Input and demo tests: each gives the documented exit code."""
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def run(*args):
    return subprocess.run([sys.executable, "-m", "foodbank_truck_estimator", *args], cwd=ROOT,
                          capture_output=True, text=True)


class CliTest(unittest.TestCase):
    def test_demo_exit_0_and_summary(self):
        r = run("demo")
        self.assertEqual(r.returncode, 0)
        self.assertTrue(r.stdout.startswith("Demo Neighborhood Drive: 1,150 cases\nPallets: 21 (cube bound 19)\n"))
        self.assertIn("[PLN001]", r.stdout)
        self.assertIn("[LIN001]", r.stdout)

    def test_demo_with_file(self):
        r = run("demo", os.path.join("golden", "clean.csv"))
        self.assertEqual((r.returncode, r.stdout.splitlines()[0]), (0, "clean.csv: 1,100 cases"))

    def test_missing_file_exit_2(self):
        r = run("demo", "no-such-file.csv")
        self.assertEqual(r.returncode, 2)
        self.assertIn("Cannot read the input file", r.stderr)

    def test_empty_file_exit_2(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "empty.csv")
            open(p, "w").close()
            self.assertEqual(run("demo", p).returncode, 2)

    def test_header_only_file_exit_2(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "h.csv")
            with open(p, "w") as f:
                f.write("food,cases,length_cm,width_cm,height_cm,weight_kg\n")
            self.assertEqual(run("demo", p).returncode, 2)

    def test_bad_value_file_still_runs(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "bad.csv")
            with open(p, "w") as f:
                f.write("A,x,1,1,1,1\nB,2,30,20,20,5\n")
            r = run("demo", p)
            self.assertEqual(r.returncode, 0)
            self.assertIn("Skipped: Line 1 (A)", r.stdout)

    def test_wrong_command_exit_2(self):
        self.assertEqual(run("plan").returncode, 2)

    def test_no_command_exit_2(self):
        self.assertEqual(run().returncode, 2)

    def test_too_many_args_exit_2(self):
        self.assertEqual(run("demo", "a", "b").returncode, 2)


if __name__ == "__main__":
    unittest.main()
