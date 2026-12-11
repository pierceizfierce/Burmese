"""Educational inventory-based patch plan. No remote execution by default.

Generate a plan rather than handling spreadsheet passwords or executing upgrades.
Use the OS-specific command only in an approved maintenance window.
"""

import argparse
import csv
from pathlib import Path

PATCH_COMMANDS = {
    "linux": "sudo apt update && sudo apt upgrade",
    "windows": "Review approved Windows Update policy and maintenance window",
}


def build_plan(inventory):
    """Validate each CSV row without connecting to any host."""
    with Path(inventory).open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if not {"IP", "OS"}.issubset(reader.fieldnames or []):
            raise ValueError("CSV must contain IP and OS columns")
        for number, row in enumerate(reader, start=2):
            host = row["IP"].strip()
            platform = row["OS"].strip().lower()
            if not host or platform not in PATCH_COMMANDS:
                raise ValueError(f"Invalid host or OS on inventory row {number}")
            yield host, PATCH_COMMANDS[platform]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inventory", help="Local CSV containing IP and OS")
    args = parser.parse_args()
    try:
        for host, command in build_plan(args.inventory):
            print(f"{host}: {command}")
    except (OSError, ValueError) as exc:
        parser.exit(2, f"Inventory error: {exc}\n")


if __name__ == "__main__":
    main()
