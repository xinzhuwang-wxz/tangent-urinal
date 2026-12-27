"""Render synchronized APIC occupancy frames as SVG or a silent, looping GIF."""

import argparse
from pathlib import Path
import shutil
import subprocess
import tempfile

from run import HERE, require
from series import PULSES, SHAPES, read_cases, read_history, read_images

INK, NOTE = "#eff6fa", "#b4c9d4"
FILM, JET, BOTH, GATE = "#55dfc3", "#5eb9ff", "#b59be2", "#fac861"
GRID = "#28404f"


def draw(frames, history, index):
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1336" height="910" viewBox="0 0 1336 910">',
        f'<title>入射角与入射形态对照，tU/D = {index/20:.2f}</title>',
        '<rect width="1336" height="910" fill="#081621"/>',
        '<g font-family="PingFang SC, Microsoft YaHei, Noto Sans CJK SC, sans-serif">',
    ]
    add = parts.append

    def label(x, y, text, size=18, color=NOTE, bold=400, anchor="start"):
        add(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" '
            f'font-weight="{bold}" text-anchor="{anchor}">{text}</text>')

    def line(x, y, x2, y2, color=GRID, width=1, dash=""):
        pattern = f' stroke-dasharray="{dash}"' if dash else ""
        add(f'<path d="M{x:g} {y:g} L{x2:g} {y2:g}" fill="none" '
            f'stroke="{color}" stroke-width="{width}"{pattern}/>')

    label(1304, 46, f"tU/D = {index/20:.2f}", 23, INK, 600, "end")
    for x, color, name in [(155, FILM, "原液膜"), (305, JET, "入射液体"), (476, BOTH, "两者同格")]:
        add(f'<rect x="{x}" y="28" width="16" height="16" fill="{color}"/>')
        label(x+25, 43, name, 19)
    line(676, 36, 713, 36, GATE, 2, "7 4")
    label(724, 43, "观测线  h + 0.25D", 19, GATE)
    labels = ["单滴", "三滴列", "短液柱"]

    for col, angle in enumerate((30, 60)):
        left, right = 152+592*col, 712+592*col
        center = (left+right)//2
        for row, shape in enumerate(SHAPES):
            key = shape, 40, angle
            energy = history[key, index]["E25"]
            top = 106 + row*255
            bottom = top+220
            if col == 0:
                label(27, top+98, labels[row], 25, INK, 650)
                label(28, top+131, "(%s)" % "abc"[row], 20)
            label(left, top-10, f"{angle}°", 23, INK, 650)
            line(left+80, top-17, right-179, top-17, "#334e5c", 6)
            if energy:
                line(left+80, top-17, left+80+(right-left-259)*energy/0.20, top-17, GATE, 6)
            label(right-82, top-10, "动能比", 17, NOTE, 400, "end")
            label(right, top-10, f"{100*energy:.2f}%", 20, GATE, 600, "end")
            add(f'<rect x="{left}" y="{top}" width="560" height="220" fill="#0e2332"/>')
            for x in range(-6, 7, 2):
                px = center + x*40
                line(px, top, px, bottom, "#446576" if x == 0 else GRID, 1, "3 5")
                if row == 2:
                    label(px, bottom+21, str(x), 15, NOTE, 400, "middle")
            for y in (2, 4):
                line(left, bottom-y*40, right, bottom-y*40, "#273d4c", 1)
            material_runs = {1: [], 2: [], 3: []}
            for material, x0, y, width in frames[key, index]:
                x1 = max(-280, x0)
                x2 = min(280, x0+width)
                if x1 < x2 and y < 220:
                    w = x2-x1
                    material_runs[material].append(f"M{center+x1} {bottom-y}h{w}v-1h-{w}z")
            for material, color in ((1, FILM), (2, JET), (3, BOTH)):
                path = "".join(material_runs[material])
                if path:
                    add(f'<path fill="{color}" d="{path}"/>')
            line(left, bottom-18, right, bottom-18, GATE, 1.5, "6 4")
            line(left, bottom, right, bottom, INK, 1.5)
    label(426, 890, "x / D", 19, INK, 500, "middle")
    label(1018, 890, "x / D", 19, INK, 500, "middle")
    add('</g></svg>')
    return "\n".join(parts) + "\n"


def encode(tmp):
    # Two passes keep memory use independent of the number of simulation frames.
    ff = ["ffmpeg", "-nostdin", "-loglevel", "error", "-threads", "1", "-filter_threads", "1",
          "-filter_complex_threads", "1", "-framerate", "10", "-i", str(tmp / "%03d.png")]
    palette = tmp / "palette.png"
    subprocess.run([*ff, "-vf", "palettegen", "-frames:v", "1", "-threads", "1",
                    str(palette)], check=True)
    gif = tmp / "pulses.gif"
    subprocess.run([*ff, "-i", str(palette), "-lavfi", "paletteuse=dither=none",
                    "-an", "-loop", "0", "-final_delay", "115", "-threads", "1", str(gif)],
                   check=True)
    gif.replace(HERE / gif.name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--frames", action="store_true", help="write 81 SVG files in frames/")
    parser.add_argument("--gif", action="store_true", help="requires rsvg-convert and ffmpeg")
    args = parser.parse_args()
    if not (args.frames or args.gif):
        parser.error("choose --frames, --gif or both")
    if args.gif:
        require(shutil.which("rsvg-convert") and shutil.which("ffmpeg"),
                "use --frames without --gif to render SVGs with Python alone")
    results = read_cases((HERE / "pulses.csv").read_text(encoding="ascii"), PULSES)
    history = read_history((HERE / "history.csv").read_text(encoding="ascii"), results)
    frames = read_images((HERE / "frames.rle.gz").read_bytes(), history)
    if args.frames:
        (HERE / "frames").mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=HERE) as folder:
        tmp = Path(folder)
        for index in range(81):
            svg = draw(frames, history, index)
            if args.frames:
                (HERE / "frames" / f"{index:03d}.svg").write_text(svg, encoding="utf-8")
            if args.gif:
                with (tmp / f"{index:03d}.png").open("wb") as target:
                    subprocess.run(["rsvg-convert"], input=svg.encode("utf-8"),
                                   stdout=target, check=True)
        if args.gif:
            encode(tmp)


if __name__ == "__main__":
    main()
