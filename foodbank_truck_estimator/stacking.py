"""Pallet stacking for one case type. One item per layer. All values are metric."""
from .mathx import fl


def _need(v, name):
    try:
        ok = float(v) > 0
    except (TypeError, ValueError):
        ok = False
    if not ok:
        raise ValueError(f"{name} must be greater than 0.")
    return float(v)


def layer_limits(item, pallet):
    """Limits for one case type on one pallet type."""
    l = _need(item["lengthCm"], "Case length")
    w = _need(item["widthCm"], "Case width")
    h = _need(item["heightCm"], "Case height")
    kg = _need(item["weightKg"], "Case weight")
    pl = _need(pallet["lengthCm"], "Pallet length")
    pw = _need(pallet["widthCm"], "Pallet width")
    ph = _need(pallet["maxHeightCm"], "Pallet stack height")
    max_kg = _need(pallet["maxKg"], "Pallet weight limit")
    tare = float(pallet.get("tareKg") or 0)
    # Rule 1: best of the two rotations on the pallet footprint.
    per_layer = max(fl(pl / l) * fl(pw / w), fl(pl / w) * fl(pw / l))
    # Rule 2: layers by height, then a cap by weight.
    layers = fl(ph / h)
    space_cases = per_layer * layers
    cap = fl((max_kg - tare) / kg)
    return {"perLayer": per_layer, "layers": layers, "spaceCases": space_cases, "cap": cap,
            "casesPerPallet": max(0, min(space_cases, cap))}


def pallets_for_item(item, pallet):
    lim = layer_limits(item, pallet)
    cases = item["cases"]
    if not cases >= 0:
        raise ValueError("Cases must be 0 or more.")
    if lim["casesPerPallet"] < 1:
        return {"perLayer": lim["perLayer"], "layers": lim["layers"], "casesPerPallet": 0,
                "fullPallets": 0, "remainderCases": cases}
    full = fl(cases / lim["casesPerPallet"])
    return {"perLayer": lim["perLayer"], "layers": lim["layers"], "casesPerPallet": lim["casesPerPallet"],
            "fullPallets": full, "remainderCases": cases - full * lim["casesPerPallet"]}
