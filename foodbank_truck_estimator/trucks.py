"""Truck presets. Outside floor length x width (cm) and payload (kg). Typical values: check your truck."""

TRUCKS = [
    {"name": "cargo van", "lengthCm": 300, "widthCm": 130, "payloadKg": 700},
    {"name": "16 ft box truck", "lengthCm": 480, "widthCm": 230, "payloadKg": 2500},
    {"name": "26 ft box truck", "lengthCm": 780, "widthCm": 240, "payloadKg": 4500},
    {"name": "53 ft trailer", "lengthCm": 1600, "widthCm": 250, "payloadKg": 20000},
]

# Demo pallet. The weight limit makes the water line weight-limited (PLN002).
DEMO_PALLET = {"lengthCm": 120, "widthCm": 100, "maxHeightCm": 150, "maxKg": 1500, "tareKg": 20}


def by_name(name):
    return next(t for t in TRUCKS if t["name"] == name)
