"""Truck load estimate. Pallets stay on the floor: no pallet is stacked on another."""
from .mathx import EPS, fl, round1, round3


def floor_positions(truck_l, truck_w, pallet_l, pallet_w):
    """Floor positions: best of the two ways to turn the pallet."""
    a = fl(truck_l / pallet_l) * fl(truck_w / pallet_w)
    b = fl(truck_l / pallet_w) * fl(truck_w / pallet_l)
    return (b, True) if b > a else (a, False)


def load_trucks(pallets, truck, footprint):
    """pallets: [{id, weightKg}] with gross weight. Return the truck result dict."""
    for v, name in [(truck["lengthCm"], "Truck length"), (truck["widthCm"], "Truck width"),
                    (truck["payloadKg"], "Truck payload"), (footprint["lengthCm"], "Pallet length"),
                    (footprint["widthCm"], "Pallet width")]:
        if not float(v) > 0:
            raise ValueError(f"{name} must be greater than 0.")
    payload = float(truck["payloadKg"])
    positions, turned = floor_positions(float(truck["lengthCm"]), float(truck["widthCm"]),
                                        float(footprint["lengthCm"]), float(footprint["widthCm"]))
    result = {"positionsPerTruck": positions, "turned": turned, "trucks": 0, "trips": 0, "loaded": 0,
              "unloadable": [], "perTruck": [], "warnings": []}
    if not pallets:
        return result
    if positions < 1:
        result["unloadable"] = [p["id"] for p in pallets]
        result["warnings"].append({"code": "PLN005", "message": "The pallet does not fit on the truck floor."})
        return result
    bins = []
    for p in sorted(pallets, key=lambda p: -p["weightKg"]):  # stable: ties keep input order
        if p["weightKg"] > payload + EPS:
            result["unloadable"].append(p["id"])
            continue
        b = next((b for b in bins if len(b["ids"]) < positions and b["weight"] + p["weightKg"] <= payload + EPS), None)
        if b is None:
            b = {"ids": [], "weight": 0}
            bins.append(b)
        b["ids"].append(p["id"])
        b["weight"] += p["weightKg"]
    if result["unloadable"]:
        result["warnings"].append({"code": "PLN004", "message": "One pallet is heavier than the truck can carry."})
    result["trucks"] = len(bins)
    result["trips"] = len(bins)  # one vehicle makes one trip for each load
    result["loaded"] = sum(len(b["ids"]) for b in bins)
    result["perTruck"] = [{
        "truck": i + 1, "pallets": len(b["ids"]), "ids": b["ids"],
        "weightKg": round3(b["weight"]),
        "positionFillPct": round1(len(b["ids"]) / positions * 100),
        "weightFillPct": round1(b["weight"] / payload * 100),
    } for i, b in enumerate(bins)]
    return result
