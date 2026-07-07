"""Generate SYNTHETIC demo data for the forex choropleth map.

The forex map (michmoney/js/pages/Choropleth.jsx) renders
michmoney/static/util/forex_prices.csv.  This script fills that file with
random Gaussian noise under the country/year headers borrowed from
vulnerability.csv -- the values are fabricated demo data for visualization
purposes only, NOT real exchange rates.

Usage:
    python scripts/generate_demo_forex_data.py
"""

import csv
import pathlib
import random

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
INPUT_CSV = REPO_ROOT / "michmoney" / "static" / "util" / "vulnerability.csv"
OUTPUT_CSV = REPO_ROOT / "michmoney" / "static" / "util" / "forex_prices.csv"


def main() -> None:
    with open(INPUT_CSV, newline="") as input_csv:
        reader = csv.reader(input_csv)
        rows = list(reader)

    header, data_rows = rows[0], rows[1:]
    num_years = len(header) - 2  # first two columns are country name and ISO3

    with open(OUTPUT_CSV, "w", newline="") as output_csv:
        writer = csv.writer(output_csv)
        writer.writerow(header)
        for input_row in data_rows:
            rand_list = [round(random.gauss(0, 0.5), 3) for _ in range(num_years)]  # noqa: S311 -- demo data
            writer.writerow(input_row[:2] + rand_list)

    print(f"Wrote synthetic demo forex data for {len(data_rows)} countries to {OUTPUT_CSV}")


if __name__ == "__main__":
    main()
