"""Read saved Atlas traces and write a Markdown timing audit to stdout."""
import argparse
from collections import Counter
from itertools import product
import json
from math import ceil, isclose, isfinite
from pathlib import Path
from statistics import median
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from archived import snapshot


APPS = ("baseline", "adaptive")
COLUMNS = ["wheel_to_paint", "assembly", "present", "internal_total", "desktop_observed"]


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def quantile(values, p=.95):
    return sorted(values)[ceil(len(values) * p) - 1]


def delta(base, candidate):
    return 100 * (candidate / base - 1)


def checked(values, stats, where, *, instrumented=False):
    require(values and all(isfinite(v) and v >= 0 for v in values), where + " invalid time")
    fields = {"p95": quantile(values), "max": max(values)}
    if instrumented:
        fields.update(n=len(values), p50=median(values), p99=quantile(values, .99))
    elif "p99" not in stats:
        fields.update(n=len(values), median=median(values), min=min(values))
    else:
        fields.update(median=median(values), p99=quantile(values, .99))
    for key, expected in fields.items():
        require(stats.get(key) == round(expected, 3), f"{where} inconsistent {key}")
    return fields["p95"]


def pairs(data, hashes):
    # A launch round is a block. Reordering applications within the block is expected.
    n = len(hashes)
    rows = data["trials"]
    require(all(app in hashes for app in APPS) and rows and len(rows) % n == 0, "incomplete cohort")
    blocks = []
    for pos in range(0, len(rows), n):
        group = {row["app"]: row for row in rows[pos:pos + n]}
        require(group.keys() == hashes.keys(), "duplicate or missing application in a round")
        blocks.append(tuple(group[app] for app in APPS))
    return list(zip(*blocks))


def sensitivity(base, candidate):
    """Keep all actions from the same pair of processes together."""
    n = len(base)

    def difference(indices):
        return delta(*(quantile([x for i in indices for x in cohort[i]["scroll_ms"]])
                       for cohort in (base, candidate)))

    leave_out = [difference([i for i in range(n) if i != j]) for j in range(n)]
    text = f"{min(leave_out):+.1f}% to {max(leave_out):+.1f}%"
    if n == 5:
        # The saved five-round design has only 3125 ordered resamples.
        samples = [difference(ix) for ix in product(range(n), repeat=n)]
        text += f" | {quantile(samples, .025):+.1f}% to {quantile(samples, .975):+.1f}%"
    else:
        text += " | n/a"
    return text


def paired_report(name, data, discrete, clusters, retries):
    hashes = data["exe_sha256"]
    cohorts = pairs(data, hashes)
    actions = len(cohorts[0][0]["scroll_ms"])
    require(actions > 0 and actions % 2 == 0 and
            all(len(row[key]) == actions for rows in cohorts for row in rows for key in ("clicks_ms", "scroll_ms")),
            "unequal trials or incomplete action pairs")
    tag = f"{name} (`{hashes['adaptive'][:9]}`)"
    for key, summary, action in (("clicks_ms", "click_ms", "Click"), ("scroll_ms", "scroll_ms", "Wheel")):
        x, y = [[v for row in rows for v in row[key]] for rows in cohorts]
        require(min(x + y) > 0, "nonpositive latency")
        a, b = [checked(seq, data["summary"][app][summary], f"{name} {app} {action}")
                for app, seq in zip(APPS, (x, y))]
        tails = [f"{sum(v >= limit for v in x)} / {sum(v >= limit for v in y)}" for limit in (30, 50)]
        discrete.append(f"| {tag} | {action} | {len(cohorts[0])} x {actions} "
                        f"| {median(x):.2f} / {median(y):.2f} | {a:.3f} / {b:.3f} "
                        f"| {b-a:+.3f} ({delta(a,b):+.1f}%) | {tails[0]} | {tails[1]} |")
    by_direction, by_round = [], []
    for rows in cohorts:
        by_direction.append(" / ".join(str(sum(v >= 30 for row in rows for v in row["scroll_ms"][i::2]))
                                        for i in (0, 1)))
        by_round.append(", ".join(str(sum(v >= 30 for v in row["scroll_ms"])) for row in rows))
    ranges = sensitivity(*cohorts) if len(cohorts[0]) > 1 else "n/a | n/a"
    clusters.append(f"| {name} | {by_direction[0]} | {by_direction[1]} | {by_round[0]} | {by_round[1]} | {ranges} |")
    for (round_no, app), count in Counter((a["round"], a["app"]) for a in data.get("aborts", [])).items():
        require(0 < round_no <= len(cohorts[0]) and app in hashes and count <= 2, "invalid retry record")
        retries.append(f"{name} round {round_no} {app} ({count})")


def instrumented_report(name, data, lines):
    require(data["columns_ms"] == COLUMNS, "unexpected instrumentation columns")
    cohorts = pairs(data, data["instrumented_sha256"])
    counts = {len(row["samples"]) for rows in cohorts for row in rows}
    require(len(counts) == 1, "inconsistent wheel sample counts")
    for app, rows in zip(APPS, cohorts):
        events = []
        for trial, row in enumerate(rows, 1):
            require(row["samples"] and len(row["samples"]) % 2 == 0, "incomplete wheel trial")
            for seq, sample in enumerate(row["samples"], 1):
                require(len(sample) == 5 and isclose(sum(sample[:3]), sample[3], abs_tol=1e-6),
                        "inconsistent instrumented total")
                events.append((trial, seq, sample))
        columns = list(zip(*(event[2] for event in events)))
        for label, values in zip(COLUMNS, columns):
            checked(values, data["summary"][app][label], name + " " + app + " " + label, instrumented=True)
        slow = sorted(events, key=lambda event: event[2][-1], reverse=True)
        selected = [event for event in slow if event[2][-1] >= 30] or slow[:1]
        for trial, seq, sample in selected:
            times = " | ".join(f"{v:.3f}" for v in sample)
            direction = "down" if seq % 2 else "up"
            lines.append(f"| {name} {app} ({len(events)}) | {trial}.{seq} {direction} | {times} |")


def continuous_report(name, data, lines):
    hashes = data["binary_sha256"]
    for app, rows in zip(APPS, pairs(data, hashes)):
        stats = data["summary"][app]
        for row in rows:
            times = row["intervals_ns"]
            require(len(times) == 2 * data["pairs_per_trial"] and sum(times) == row["elapsed_ns"]
                    and len(row["stationary_getpixel_ns"]) == 24, "inconsistent continuous trial")
        intervals = [n / 1e6 for row in rows for n in row["intervals_ns"]]
        stationary = [n / 1e6 for row in rows for n in row["stationary_getpixel_ns"]]
        require(all(isfinite(t) and t >= 0 for t in stationary), "invalid observer sample")
        p95 = checked(intervals, stats["interval_ms"], f"{name} {app}")
        stalls = sum(v >= 50 for v in intervals)
        require(stats["at_least_50_ms"] == stalls and stats["observed_scrolls"] == len(intervals),
                "inconsistent continuous summary")
        lines.append(f"| {name} | {app} `{hashes[app][:9]}` | {len(intervals)} "
                     f"| {median(intervals):.3f} / {p95:.3f} | {stalls} | {len(stationary)} "
                     f"| {median(stationary):.3f} / {quantile(stationary):.3f} |")


def report(folder):
    discrete, clusters, retries, wheels, continuous = [], [], [], [], []
    anchor = json.loads((folder / "paired.json").read_text(encoding="utf8"))
    for kind in ("paired", "wheel", "continuous"):
        files = sorted(folder.glob(kind + "*.json"))
        require(files, f"missing {kind} traces")
        runs = [(path.stem, json.loads(path.read_text(encoding="utf8"))) for path in files]
        for name, data in sorted(runs, key=lambda pair: pair[1].get("utc", "")):
            require(data["machine"] == anchor["machine"] and data["dpi"] == anchor["dpi"],
                    name + " machine or DPI mismatch")
            if kind == "wheel":
                instrumented_report(name, data, wheels)
                continue
            hashes = data["exe_sha256" if kind == "paired" else "binary_sha256"]
            require(hashes["baseline"] == anchor["exe_sha256"]["baseline"], name + " baseline mismatch")
            photos = [anchor["assets"][f"{i}.jpg"] for i in range(7)]
            require((data["assets"] == anchor["assets"] if kind == "paired" else data["asset_sha256"] == photos),
                    name + " photo mismatch")
            if kind == "paired":
                paired_report(name, data, discrete, clusters, retries)
            else:
                continuous_report(name, data, continuous)
    return "\n".join([
        "# Atlas input timing audit", "",
        f"Saved {anchor['machine']['refresh_hz']} Hz, {anchor['dpi']} DPI desktop observations in ms. "
        f"Baseline `{anchor['exe_sha256']['baseline'][:9]}` comes first in each pair. "
        "SHA-256 prefixes identify the candidate binaries. Runs are kept separate.", "",
        "| Run (candidate) | Input | Rounds x actions each | Median | p95 | p95 change | >=30 ms | >=50 ms |",
        "|---|---|---|---|---|---|---|---|", *discrete, "",
        "The nearest-rank p95 in 60 actions is the fourth largest. A few stalls can move it sharply. "
        "30 ms is an exploratory tail threshold. The 50 ms column counts stalls.", "",
        ("Recorded aborted attempts before successful retries include " + ", ".join(retries) + ". "
         if retries else "No aborted attempts were recorded. ") +
        "Only completed trials contribute. The current harness permits two retries per application per round.", "",
        "## Wheel events at or above 30 ms", "",
        "| Run | Baseline down / up | Candidate down / up | Baseline by round | Candidate by round "
        "| p95 change omitting one round | Paired resampling range |",
        "|---|---|---|---|---|---|---|", *clusters, "",
        "Each process starts with down and alternates directions. The requested pause cycles through 61 to 67 ms. "
        "The sequence confounds direction with position and delay. The final column spans the 2.5th to 97.5th "
        "percentiles of all 3,125 ordered resamples of five whole paired rounds with replacement. "
        "These small samples show sensitivity and cannot establish equivalence.", "",
        "## Instrumented wheel events", "",
        "Rows include desktop delays of at least 30 ms, or the slowest observation if none reached 30 ms. "
        "Round and event numbers start at one. These binaries have separate instrumentation.", "",
        "| Run and app (n) | Round.event | Wheel to paint | Scene | Present call | Internal total | Desktop |",
        "|---|---|---|---|---|---|---|", *wheels, "",
        "Internal timing starts at wheel dispatch and ends on return from the presentation call. "
        "Desktop timing spans posting through pixel detection. Neither measures physical display time.", "",
        "## Continuous scrolling and stationary observation", "",
        "| Run | App and binary | Changes | Interval median / p95 | >=50 ms | Reads | Stationary GetPixel median / p95 |",
        "|---|---|---|---|---|---|---|", *continuous, "",
        "Each visible change permits the next wheel event. The stationary read probe runs separately, "
        "so its percentiles cannot be subtracted from scroll latency.", ""
    ])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, help="Use local traces instead of the v0.3.0 archive")
    args = parser.parse_args()
    if args.data is not None:
        print(report(args.data), end="")
    else:
        with snapshot("v0.3.0", "benchmarks/030") as tree:
            print(report(tree / "benchmarks/030"), end="")
