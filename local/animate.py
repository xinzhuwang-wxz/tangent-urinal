"""Render synchronized APIC occupancy frames as SVG or a silent, looping GIF."""

import argparse
from pathlib import Path
import shutil
import subprocess
import tempfile

from run import HERE, require
from series import PULSES, SHAPES, read_cases, read_history, read_images

INK, NOTE = "#112F49", "#456176"
FILM, JET, BOTH, GATE = "#008E93", "#324EAD", "#753C95", "#B05219"
GRID = "#D8E5EC"


def draw(frames, history, index):
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1336" height="1040" viewBox="0 0 1336 1040">',
        f'<title>入射角与入射形态对照，tU/D = {index/20:.2f}</title>',
        '<rect width="1336" height="1040" fill="#fff"/>',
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

    label(29, 46, "单滴、三滴列与短液柱撞击液膜", 32, INK, 650)
    label(31, 80, "二维 APIC   ·   同速入射   ·   初始膜厚 0.20D   ·   每直径 40 格", 18)
    label(1304, 46, f"tU/D    {index/20:.2f}  /  4.00", 24, INK, 600, "end")
    line(871, 73, 1304, 73, GRID, 5)
    if index:
        line(871, 73, 871+433*index/80, 73, JET, 5)
    add(f'<circle cx="{871+433*index/80:g}" cy="73" r="6" fill="{JET}"/>')
    line(30, 100, 1304, 100)
    for x, color, name in [(32, FILM, "原液膜"), (154, JET, "入射液体"), (293, BOTH, "两者同格")]:
        add(f'<rect x="{x}" y="117" width="15" height="15" fill="{color}"/>')
        label(x+23, 131, name, 17)
    line(436, 125, 472, 125, GATE, 2, "7 4")
    label(481, 131, "观测线  h + 0.25D", 17, GATE)
    label(1304, 131, "动能比为累计向上穿线的法向动能占本组初始总动能的比例", 17, NOTE, 400, "end")
    labels = ["单滴", "三滴列", "短液柱"]
    amounts = ["1 份", "3 份", "约 3 份"]
    for col, angle in enumerate((30, 60)):
        left, right = 152+592*col, 712+592*col
        center = (left+right)//2
        for row, shape in enumerate(SHAPES):
            key = shape, 40, angle
            energy = history[key, index]["E25"]
            top = 189 + row*255
            bottom = top+220
            if col == 0:
                label(30, top+98, labels[row], 25, INK, 650)
                label(31, top+128, amounts[row], 17)
            label(left, top-10, f"{angle}°", 23, INK, 650)
            line(left+80, top-17, right-179, top-17, "#E6EEF3", 6)
            if energy:
                line(left+80, top-17, left+80+(right-left-259)*energy/0.20, top-17, GATE, 6)
            label(right-82, top-10, "动能比", 17, NOTE, 400, "end")
            label(right, top-10, f"{100*energy:.2f}%", 20, GATE, 600, "end")
            add(f'<rect x="{left}" y="{top}" width="560" height="220" fill="#F2F7FA"/>')
            for x in range(-6, 7, 2):
                px = center + x*40
                line(px, top, px, bottom, "#B6CBD9" if x == 0 else GRID, 1, "3 5")
                if row == 2:
                    label(px, bottom+21, str(x), 15, NOTE, 400, "middle")
            for y in (2, 4):
                line(left, bottom-y*40, right, bottom-y*40, "#E2ECF1", 1)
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
    label(31, 940, "位置  x/D", 16)
    line(30, 956, 1304, 956)
    label(31, 985, "角度从壁面切线量起。图示中心 14D，动能统计覆盖全域。每个粒子只计首次向上穿线，包含相连液体。", 17)
    label(31, 1015, "一份指初始单滴质量。横条范围 0 至 20%。仅展示二维短时惯性响应，无法据此推算整机外溅率。", 17)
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
