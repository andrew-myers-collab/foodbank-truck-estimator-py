# Golden files

Made by running the original `foodbank-truck-estimator` (JavaScript) on the three input files here.
The original has no JSON command, so the JSON files hold the output of its `plan()` function with
the demo pallet (120 x 100 cm, 150 cm stack, 1500 kg, 20 kg tare).

- `<case>.csv`: input. `clean` has no warnings, `defects` is the original sample drive, `edge` has a BOM, CRLF,
  quoted names, a blank line, and every kind of bad line and oversize case.
- `<case>.plan.json`: `plan()` result with no truck and with each of the four presets plus two small
  carts (`tiny cart`, `small cart`) that trigger PLN004 and PLN005.
- `<case>.demo.txt`: the text that `node demo.js <case>.csv` prints.

The tests compare the port output with these files.
