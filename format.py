#!/usr/bin/env python3

import argparse
import json
import pathlib
import statistics


def main():
    repo_root = pathlib.Path(__name__).parent
    runs_root = repo_root / "runs"
    default_run_path = max(runs_root.glob("*.json"))

    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--run",
        metavar="PATH",
        type=pathlib.Path,
        default=default_run_path,
        help="Default: %(default)s",
    )
    args = parser.parse_args()

    data = json.loads(args.run.read_text())
    cases = sorted(
        data["libs"].values(),
        key=lambda c: (c["crate"] if c["crate"] else "", c["name"]),
    )

    print(
        "Name | Overhead (release) | Build (debug) | Parse (release) | Memory Overhead (release) | Downloads | Version"
    )
    print(
        "-----|--------------------|---------------|-----------------|---------------------------|-----------|--------"
    )
    for case in cases:
        if case["name"] != "null":
            count_link = (
                "![Download count](https://img.shields.io/crates/dr/{})".format(
                    case["crate"]
                )
            )
        else:
            count_link = "-"
        row = [
            case["name"],
            fmt_size(case, cases[0]),
            fmt_time(case, "build"),
            fmt_time(case, "run"),
            fmt_mem(case, cases[0]),
            count_link,
            case["version"] if case["version"] else "-",
        ]
        print(" | ".join(row))
    print()
    print(
        f"*System: {data['os']} {data['os_ver']} ({data['arch']}), {data.get('rustc', '')} w/ `-j {data['cpus']}`*"
    )


def fmt_time(case, bench):
    bench = case[bench]
    if bench is None:
        return "N/A"

    row = bench["results"][0]
    if "summary" in row:
        # hyperfine 2.x.x
        value = row["summary"]["time_wall_clock"]["median"]
    else:
        # hyperfine 1.x.x
        value = row["median"]

    if value < 1:
        value *= 1000
        return f"{value:.0f}ms"
    else:
        return f"{value:.0f}s"


def fmt_size(case, null_case):
    delta = (case["size"] - null_case["size"]) / 1024
    return f"{delta:,.0f} KiB"


def fmt_mem(case, null_case):
    bench = case["run"]
    if bench is None:
        return "N/A"

    row = bench["results"][0]
    null = null_case["run"]["results"][0]

    if "summary" in row:
        # hyperfine 2.x.x
        value = (
            row["summary"]["memory_peak_resident"]["mean"]
            - null["summary"]["memory_peak_resident"]["mean"]
        )
    elif "memory_usage_byte" in row:
        # hyperfine 1.x.x
        value = statistics.mean(row["memory_usage_byte"]) - statistics.mean(
            null["memory_usage_byte"]
        )
    else:
        return "N/A"

    if value > (1 << 20):
        value /= 1 << 20
        return f"{value:.0f}MiB"
    elif value > 1024:
        value /= 1024
        return f"{value:.0f}KiB"
    else:
        return f"{value:.0f}B"


if __name__ == "__main__":
    main()
