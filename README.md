# foodbank-truck-estimator-py

[![ci](https://github.com/andrew-myers-collab/foodbank-truck-estimator-py/actions/workflows/ci.yml/badge.svg)](https://github.com/andrew-myers-collab/foodbank-truck-estimator-py/actions/workflows/ci.yml)

A food drive organizer must book a truck and bring pallets before the drive starts. A wrong guess costs a second trip or an empty truck. This tool turns the expected donations (cases by food type, with case size and weight) into a count of pallets and trucks, in plain words. It is a Python port (standard library only) of `foodbank-truck-estimator`, which is written in JavaScript. It gives the same results on the same data.

## Quick start

Python 3.12 or newer. No install step.

```
python -m unittest discover -s tests -t .
python -m foodbank_truck_estimator demo
python -m foodbank_truck_estimator demo my-drive.csv
```

CSV columns: `food,cases,length_cm,width_cm,height_cm,weight_kg`. The header is optional. CSV always uses cm and kg.
Exit code: 0 on success, 2 when the input file cannot be read (or the command is wrong).

## Sample output

```
Demo Neighborhood Drive: 1,150 cases
Pallets: 21 (cube bound 19)
16 ft box truck: 5 trucks. 26 ft box truck: 3 trucks.
Warning: Bottled water: weight limits this pallet, not space. [PLN002]
Warning: Tall Crate: one case is taller than the stack limit. It is not counted. [PLN001]
Skipped: Line 8 (Mystery box) is skipped: cases must be a number greater than 0. [LIN001]
```

The demo pallet has a 1500 kg weight limit. The water line has heavy cases (24 kg each), so weight limits the pallet before space does.

## How the estimate works

1. Each case type is placed on the pallet floor. The code tries both turns of the case and keeps the better count per layer.
2. Layers = stack height limit divided by case height, rounded down. Cases per pallet = layers times cases per layer, capped by the pallet weight limit (empty pallet weight included).
3. If one case does not fit (too tall, too large, or too heavy), the cases are not counted and a warning (PLN001) is shown. If weight sets the limit, the warning is PLN002.
4. Whole pallets come first. The cases left over are split into layers.
5. Leftover layers go on mixed pallets, heaviest layer first, first fit. A mixed pallet stops at the height and weight limit.
6. A volume check gives a lower bound: total case volume divided by 85 percent of the pallet volume. If the layer result is more than 25 percent above it, the tool warns (PLN003).
7. Pallets go on the truck floor, heaviest first. No pallet is stacked on another. A truck is full at its floor spaces or its weight limit (PLN004: a pallet is too heavy for the truck; PLN005: the pallet does not fit the floor).

Percent values in the text are rounded up. A line with a negative, zero, or non-number value is skipped and listed (LIN001).

Truck presets are in `foodbank_truck_estimator/trucks.py` (outside floor length x width in cm, payload in kg): cargo van, 16 ft box truck, 26 ft box truck, 53 ft trailer. These are typical values. Check your truck. Demo pallet: 120 x 100 cm, 150 cm stack height, 1500 kg limit, 20 kg empty weight.

## Design notes

- One module per step: `csvio` (CSV text to lines), `stacking` (one case type on a pallet), `plan` (pallets, mixed layers, checks, text), `truck` (floor and weight), `cli` (demo). Data is plain dicts with the same keys as the JSON of the original.
- `mathx.py` rounds half up like JavaScript `Math.round`. Python `round()` rounds half to even and would differ.
- The CSV splitter is hand written because the original treats a quote as special only at the start of a field, and counts line numbers for the skipped-line messages. The `csv` module does not do both.
- Golden files in `golden/` come from the original. The tests compare the full plan result and the demo text with them.

## Differences from the original

- Not ported: `index.html`, `view.js` (web page, print view), `units.js` (US/metric display switch), `session.js` (page state in `localStorage`), `foods.js` (food presets for the page form), `linesToCsv` (CSV export for the page), and the original JavaScript tests of those parts.
- The original has no command-line JSON report. The `plan()` function is the report: the golden JSON files hold its result.
- The error text for an unreadable file names the Python error, not the Node error. It goes to stderr with exit code 2, as in the original.
- The demo takes the command word `demo` before the optional file name. The sample file is `samples/sample-drive.csv`.
- A file that is not valid UTF-8 is read with replacement characters, as Node does.

## Limits

- This is a planning estimate. Check the real truck and pallet sizes. It is not exact.
- No route planning, cost, or maps. Mixed pallets use simple first fit, not a full optimizer.
- A pallet is not stacked on another. Cases are not checked for crush strength.
- Truck sizes are rounded typical values, not legal axle or road limits.

All data is synthetic.

## License

MIT. See `LICENSE`.
