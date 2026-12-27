"""Reproduce the pulse sensitivity study and the separate 95/5 transfer test."""

import argparse
import csv
import gzip
import math
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import tempfile

from run import HERE, build, call, parse, require

SHAPES = ("single", "train", "slug")
PULSES = [(shape, n, angle) for n in (20, 30, 40)
          for shape in SHAPES for angle in (30, 60)]
PAIRS = [(method, 40, angle) for method in ("apic", "flip")
         for angle in (20, 30, 60, 90)]
FIELDS = ("frame", "t_U_D", "N25", "film_N25", "E25", "film_E25",
          "N50", "film_N50", "E50", "film_E50")


def simulate(tmp, exe, job):
    mode, n, a = job
    trace = [tmp / f"{mode}-{n}-{a}.rle"] if job in PULSES else []
    row = call(exe, str(n), str(a), "0.2", "0.35", mode, *trace)
    print(f"{mode:6} N={n} angle={a} done", flush=True)
    return mode + "," + row


def assemble(tmp):
    history = ["mode,cells_D,deg," + ",".join(FIELDS)]
    images = []
    for shape, n, angle in PULSES:
        raw = (tmp / f"{shape}-{n}-{angle}.rle").read_text(encoding="ascii")
        history.extend(f"{shape},{n},{angle}," + line[1:]
                       for line in raw.splitlines() if line.startswith("@"))
        if n == 40:
            images.append(f"!{shape} {angle}\n" + raw)
    return "\n".join(history) + "\n", gzip.compress("".join(images).encode("ascii"), mtime=0)


def numeric(row):
    vals = {k: float(v) for k, v in row.items() if k != "mode"}
    require(all(map(math.isfinite, vals.values())), "nonfinite data")
    return vals


def read_cases(data, jobs):
    original = parse((HERE / "results.csv").read_text(encoding="utf-8"))
    cases = list(csv.DictReader(data.splitlines()))
    require(len(cases) == len(jobs), "unexpected case count")
    saved = {}
    for raw, key in zip(cases, jobs):
        mode, n, a = key
        r = numeric(raw)
        pulse = key in PULSES
        require((raw["mode"], r["cells_D"], r["deg"]) == key, f"{key} mislabeled")
        require((r["h_D"], r["cfl"], r["t_U_D"]) == (0.2, 0.35, 4 if pulse else 1.5),
                f"{key} incorrect parameters")
        factor = 3 if mode in ("slug", "train") else 1
        require(abs(r["drop_N"]/(n*n*factor) - math.pi) < 0.03 and
                r["film_N"] == (32 if pulse else 16)*n*n and
                r["drop_N"]+r["film_N"] == r["final_N"], f"{key} mass")
        require(r["max_mass_error"] < 1e-9 and r["max_px_error"] < 1e-8 and
                r["max_div_cell"] < 1e-7 and r["min_face_mass"] > 1e-8 and
                0 < r["end_KE_ratio"] <= r["peak_KE_ratio"] <= 1.000001,
                f"{key} conservation")
        require(r["edge_speed"] < 1e-5 and r["max_y_D"] < (10 if pulse else 6) - 2/n
                and 0 < r["max_cfl"] <= 0.3500001, f"{key} boundary or step")
        for suffix in ("25", "50"):
            count = r["N" + suffix]
            require(0 <= r["film_N" + suffix] <= count <= r["final_N"] and
                    abs(r["M" + suffix] - count/r["drop_N"]) < 1e-8 and
                    0 <= r["film_E" + suffix] <= r["E" + suffix], f"{key} crossings")
            if a == 90:
                require(abs(2*r["reverse_E" + suffix]-r["E" + suffix]) < 1e-4,
                        f"{key} symmetry")
        if not pulse:
            require((mode == "apic") == (r["max_velocity_gap"] == 0),
                    f"{key} unexpected velocity transfer")
        if mode == "apic":
            for field in ("E25", "E50", "M25", "M50"):
                require(abs(r[field]-original["base", n, a][field]) < 0.005,
                        f"{key} APIC baseline drift in {field}")
        saved[key] = r
    return saved


def read_history(data, pulses):
    rows = list(csv.DictReader(data.splitlines()))
    require(len(rows) == 81*len(pulses), "unexpected frame count")
    out = {}
    for i, row in enumerate(rows):
        job, frame = PULSES[i//81], i%81
        vals = numeric(row)
        key = (row["mode"], vals.pop("cells_D"), vals.pop("deg"))
        require(key == job and vals["frame"] == frame and
                vals["t_U_D"] == frame/20, "incorrect sampling time")
        previous = out.get((job, frame-1))
        for field in FIELDS[2:]:
            if previous:
                require(vals[field] >= previous[field], f"{job} nonmonotone {field}")
            else:
                require(vals[field] == 0, f"{job} initial crossings")
            if frame == 80:
                require(abs(vals[field] - pulses[job][field]) < 1e-8,
                        f"{job} final {field} differs from simulation")
        out[job, frame] = vals
    return out


def read_images(blob, history):
    frames = {}
    key = None
    for line in gzip.decompress(blob).decode("ascii").splitlines():
        if line.startswith("!"):
            name, angle = line[1:].split()
            key = name, 40, int(angle)
            require(key in PULSES, "bad image key")
        elif line.startswith("@"):
            values = [float(v) for v in line[1:].split(",")]
            frame = int(values[0])
            require(values == [history[key, frame][field] for field in FIELDS],
                    "frame and trajectory mismatch")
            require((key, frame) not in frames, "duplicate image")
            segments = frames[key, frame] = []
            last = -1
        else:
            material, x, y, length = map(int, line.split())
            index = y*1600+x+800
            require(material in (1, 2, 3) and -800 <= x < x+length <= 800 and
                    0 <= y < 400 and index >= last, "invalid image run")
            segments.append((material, x, y, length))
            last = index+length
    require(len(frames) == 486 and all(frames.values()), "incomplete occupancy maps")
    return frames


def validate(pulse_data, pair_data, trajectory, blob):
    results = read_cases(pulse_data, PULSES)
    pairs = read_cases(pair_data, PAIRS)
    history = read_history(trajectory, results)
    read_images(blob, history)
    print("Validated 18 pulse cases, 8 transfer cases, 1458 samples and 486 occupancy maps.")
    for n in (20, 30, 40):
        for angle in (30, 60):
            # Fresh-film, noninteracting reference. Ages at t*=4 are 4, 2.75 and 1.5.
            fresh = sum(history[("single", n, angle), i]["E25"] for i in (80, 55, 30))/3
            train = results["train", n, angle]["E25"]
            print(f"N={n} angle={angle} E25 train={train:.4%} fresh-film={fresh:.4%}")
    for a in (20, 30, 60, 90):
        x, y = pairs["apic", 40, a], pairs["flip", 40, a]
        print(f"angle={a} E25 APIC={x['E25']:.4%} 95/5={y['E25']:.4%} "
              f"95/5 peak step gain={y['max_step_gain']:.3g}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs", type=int, choices=(1, 2), default=1)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    targets = [HERE / s for s in ("pulses.csv", "transfer.csv", "history.csv", "frames.rle.gz")]
    if args.check:
        validate(*(path.read_text(encoding="ascii") for path in targets[:3]), targets[-1].read_bytes())
        return
    with tempfile.TemporaryDirectory(dir=HERE) as scratch:
        tmp = Path(scratch)
        exe = build(tmp)
        order = sorted(PULSES+PAIRS, key=lambda k: -(k[1] if k in PULSES else 10))
        with ThreadPoolExecutor(max_workers=args.jobs) as pool:
            jobs = {k: pool.submit(simulate, tmp, exe, k) for k in order}
            pulse_data = "mode,"+call(exe, "--extended")+"".join(jobs[k].result() for k in PULSES)
            pair_data = "mode,"+call(exe, "--pair")+"".join(jobs[k].result() for k in PAIRS)
        trajectory, blob = assemble(tmp)
        validate(pulse_data, pair_data, trajectory, blob)
        for path, data in zip(targets, (pulse_data, pair_data, trajectory)):
            path.write_text(data, encoding="ascii")
        targets[-1].write_bytes(blob)


if __name__ == "__main__":
    main()
