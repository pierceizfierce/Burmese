"""Read-only local evidence validator. No cloud connection or credential use."""
import argparse
import json
import math
import operator
from pathlib import Path

# Each criterion represents an illustrative lab acceptance threshold.
# Replace thresholds only after agreement with the service owner.
RULES = [{'field': 'connected_peerings', 'op': '>=', 'limit': 2},
 {'field': 'overlapping_networks', 'op': '==', 'limit': 0},
 {'field': 'gateway_transit_reviewed', 'op': '==', 'limit': True}]
OPS = {"==": operator.eq, "<=": operator.le, ">=": operator.ge}

def evaluate(observations):
    """Return individual results; missing/invalid evidence fails closed."""
    if not isinstance(observations, dict):
        raise ValueError("Expected a JSON object.")
    results = []
    for rule in RULES:
        field, op, expected = rule["field"], rule["op"], rule["limit"]
        actual = observations.get(field)
        # bool is a subclass of int, so test types explicitly.
        valid = type(actual) is bool if type(expected) is bool else (
            type(actual) in (int, float) and math.isfinite(actual) and actual >= 0
        )
        passed = valid and OPS[op](actual, expected)
        results.append({"criterion": field, "operator": op, "expected": expected,
                        "status": "PASS" if passed else "FAIL",
                        "reason": "compared" if valid else "missing or invalid evidence"})
    return {"healthy": all(r["status"] == "PASS" for r in results), "checks": results}

def main():
    parser = argparse.ArgumentParser(description='Evaluate VNet peering state and address evidence')
    parser.add_argument("evidence", type=Path, help="Local normalized JSON evidence file")
    args = parser.parse_args()
    try:
        with args.evidence.open(encoding="utf-8") as source:
            report = evaluate(json.load(source))
    except (OSError, ValueError, OverflowError):
        print(json.dumps({"healthy": False, "error": "Cannot read or validate evidence"}))
        return 2
    print(json.dumps(report, indent=2))
    return 0 if report["healthy"] else 1

if __name__ == "__main__":
    raise SystemExit(main())

