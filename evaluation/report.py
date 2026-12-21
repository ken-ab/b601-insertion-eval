"""Summarize B601 episodes and check the public trial table. Python 3.10+."""
import argparse
import csv
import io
import math
import zipfile
from collections import defaultdict
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[1]
DEVELOPMENT = ("demo", "sft", "recap", "warmup", "segment")
CHANNELS = ("shoulder_pan", "shoulder_lift", "elbow_flex", "wrist_flex",
            "wrist_yaw", "wrist_roll", "gripper")
FIELDS = ["frame", "time_s"] + [f"{kind}_{ch}" for kind in ("state", "action") for ch in CHANNELS]


def read(name):
    with (ROOT / name).open(encoding="ascii", newline="") as f:
        return list(csv.DictReader(f))


def group(index):
    stages = defaultdict(list)
    for row in index:
        stage = row["stage"]
        n = len(stages[stage]) + 1
        filename = f"{stage}{n:02}.csv" if stage in ("A", "B") else f"{stage}_{n:03}.csv"
        if int(row["episode"]) != n or row["file"] != filename:
            raise ValueError(f"Check episode order for {stage}")
        labels = ("demo",) if stage == "demo" else ("success", "failure")
        if row["outcome"] not in labels or row["takeover"] not in ("0", "1"):
            raise ValueError(f"Check labels for {filename}")
        if int(row["frames"]) <= 0 or int(row["frames"]) / 25 != float(row["duration_s"]):
            raise ValueError(f"Check duration for {filename}")
        stages[stage].append(row)
    return dict(stages)


def check_trials(stages, trials):
    expected = [(k, row["episode"], row["outcome"]) for k in ("A", "B") for row in stages[k]]
    if [(r["batch"], r["trial"], r["outcome"]) for r in trials] != expected:
        raise ValueError("Trial table differs from episode index")


def verify_frames(stages):
    for stage, rows in stages.items():
        with zipfile.ZipFile(ROOT / "episodes" / f"{stage}.zip") as z:
            if z.namelist() != [r["file"] for r in rows]:
                raise ValueError(f"Check archive members for {stage}")
            for r in rows:
                with z.open(r["file"]) as raw:
                    reader = csv.reader(io.TextIOWrapper(raw, encoding="ascii"))
                    if next(reader) != FIELDS:
                        raise ValueError(r["file"])
                    count = 0
                    for line in reader:
                        if (len(line) != len(FIELDS) or int(line[0]) != count
                                or float(line[1]) != count / 25
                                or not all(map(math.isfinite, map(float, line[2:])))):
                            raise ValueError(f"{r['file']} frame {count}")
                        count += 1
                    if count != int(r["frames"]):
                        raise ValueError(r["file"])


def score(rows):
    return sum(r["outcome"] == "success" and r["takeover"] == "0" for r in rows), len(rows)


def throughput(rows, mode):
    return 3600 / mean(float(r["cycle_s"]) for r in rows if r["mode"] == mode)


def render(stages, path):
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1080 204" width="1080" height="204">',
           '<title>End-to-end evaluation, 51 valid trials</title>',
           '<rect width="1080" height="204" rx="12" fill="#101d2b"/>',
           '<g font-family="Arial,sans-serif" font-size="19" fill="#ecf4fc">']

    def label(x, y, text):
        svg.append(f'<text x="{x}" y="{y}">{text}</text>')

    def mark(x, y, success):
        if success:
            svg.append(f'<circle cx="{x}" cy="{y}" r="7" fill="#79e4ce"/>')
        else:
            svg.append(f'<path d="M{x} {y-8}l8 8-8 8-8-8z" fill="#ffb267"/>')

    label(28, 36, "FULL TASK    /    42 OF 51 VALID TRIALS")
    for x, tag in [(760, "Success"), (930, "Failure")]:
        mark(x, 29, tag == "Success")
        label(x + 18, 36, tag)
    for y, key in [(82, "A"), (130, "B")]:
        wins, n = score(stages[key])
        label(28, y + 6, f"{key}    {wins} / {n}")
        for i, r in enumerate(stages[key], 1):
            mark(140 + 22 * i, y, score([r])[0])
    for n in (1, 10, 20, 30, 40):
        label(134 + 22 * n, 181, str(n))
    label(28, 181, "Trial")
    path.write_text("\n".join(svg + ["</g></svg>"]) + "\n", encoding="utf-8", newline="\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--svg", type=Path, help="Write the evaluation chart")
    parser.add_argument("--verify", action="store_true", help="Read and verify every frame")
    args = parser.parse_args()
    index = read("episodes/index.csv")
    groups = group(index)
    check_trials(groups, read("results/trials.csv"))
    if args.verify:
        verify_frames(groups)
        print("Frame checks passed")
    for title, rows in [("Development", [r for r in index if r["stage"] in DEVELOPMENT]),
                        ("Published", index)]:
        print(f"{title}: {len(rows)} episodes, {sum(int(r['frames']) for r in rows):,} frames")
    for key in ("sft", "recap", "fullft", "segment_eval", "A", "B", "A+B"):
        wins, n = score(groups["A"] + groups["B"] if key == "A+B" else groups[key])
        print(f"{key:13} {wins}/{n} = {wins/n:.2%} without takeover")
    timing = read("results/timing.csv")
    for mode in ("full", "segment"):
        print(f"{mode}: {throughput(timing, mode):.2f} episodes/h")
    for r in read("results/replay.csv"):
        if r["episodes"] in ("14", "120"):
            print(f"K={r['episodes']:3} {r['initialization']:15} hit rate {float(r['limit_fraction']):.2%}")
    if args.svg:
        render(groups, args.svg)


if __name__ == "__main__":
    main()
