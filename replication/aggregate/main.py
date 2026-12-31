"""Rebuild selected Draft06.1 exhibits from frozen aggregate inputs."""
import csv
from hashlib import sha256
import json
from pathlib import Path
from statistics import mean

from plot_figures import render

HERE = Path(__file__).resolve().parent
OUTPUT = HERE / "outputs"
RULES = ("resource", "rebate")
INPUTS = {"PLOT_SERIES.csv", "STEADY_LEVELS.csv", "DYNAMIC_WINDOWS.csv", "CHECKS.json"}


def rows(name):
    with (HERE / "data" / name).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def write(name, records):
    with (OUTPUT / name).open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)


def main():
    manifest = json.loads((HERE / "INPUT_SHA256.json").read_text(encoding="utf8"))
    if set(manifest) != {f"data/{n}" for n in INPUTS}:
        raise ValueError("Unexpected aggregate input manifest")
    for relative, digest in manifest.items():
        if sha256((HERE / relative).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Frozen input does not match its SHA-256: {relative}")

    levels = rows("STEADY_LEVELS.csv")
    windows = rows("DYNAMIC_WINDOWS.csv")
    series = [
        {"closure": row["closure"], "period": int(row["period"]),
         **{key: float(value) for key, value in row.items() if key not in ("closure", "period")}}
        for row in rows("PLOT_SERIES.csv")
    ]
    checks = json.loads((HERE / "data/CHECKS.json").read_text(encoding="utf8"))
    hours, timing, claims, labor = [], [], [], []
    for rule in RULES:
        path = [row for row in series if row["closure"] == rule]
        if [row["period"] for row in path] != list(range(1, 81)):
            raise ValueError(f"Incomplete or unordered frozen path: {rule}")
        onset = {
            f"{variable}_first_negative": next(row["period"] for row in path if row[field] < 0)
            for variable, field in (("hours", "total_hours"), ("investment", "investment_gap"), ("capital", "capital_gap"))
        }
        onset["capital_peak"] = max(path, key=lambda row: row["capital_gap"])["period"]
        if onset != {k: v["period"] for k, v in checks["timing_both"][rule].items()}:
            raise ValueError(f"Timing does not match the frozen record: {rule}")
        hours.append(dict(closure=rule, first=path[0]["total_hours"], second=path[1]["total_hours"],
                          first_negative=onset["hours_first_negative"], mean_1_5=mean(row["total_hours"] for row in path[:5])))
        timing.append(dict(closure=rule, **{k: onset[k] for k in checks["timing_both"][rule]}))
        for window in (row for row in windows if row["closure"] == rule):
            low, high = map(int, window["window"].split("-"))
            selected = path[low - 1:high]
            labor.append(dict(closure=rule, window=window["window"], **{
                k: mean(row[k] for row in selected)
                for k in ("total_hours", "rural_share", "hour_efficiency", "effective_labor")
            }))
            for group in ("R", "U", "total"):
                net = group + "_net" if group != "total" else "capital_pct"
                claims.append(dict(closure=rule, window=window["window"], group=group,
                                   scale=mean(row[group + "_scale"] for row in selected),
                                   allocation=mean(row[group + "_allocation"] for row in selected),
                                   net=mean(row[net] for row in selected)))
    OUTPUT.mkdir(exist_ok=True)
    write("STEADY_LEVELS.csv", levels)
    write("TABLE_3.csv", hours)
    write("TABLE_4.csv", timing)
    write("TABLE_5.csv", [row for row in windows if row["window"] == "1-20"])
    write("TABLE_C3.csv", claims)
    write("TABLE_H1.csv", windows)
    write("TABLE_H2.csv", labor)
    render(series, OUTPUT / "figures")
    print("Rebuilt 8 figures and exported 7 aggregate tables for Draft06.1.")


if __name__ == "__main__":
    main()

