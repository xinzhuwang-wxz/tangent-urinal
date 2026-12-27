"""Deterministic SVG from occupied marker cells, without smoothing or interpolation."""

import math
import re


def render(rows, tmp):
    ink, muted, rule = "#122E45", "#486278", "#D5E2E9"
    colors = {"1": "#008D92", "2": "#3452AB", "3": "#743D96"}
    gate, energy = "#A95116", "#AC4C18"
    n, scale, left = 80, 0.675, 129
    right = left + 16*n*scale
    center = (left + right) / 2
    paths = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1440 882" width="1440" height="882" role="img" aria-labelledby="t d">',
        '<title id="t">液滴撞击液膜后的二维粒子分布与向上穿线指标</title>',
        '<desc id="d">相同速率、相同观察时间下，20 和 30 度的向上穿线动能低于 60 和 90 度。统计包含相连的液体。</desc>',
        '<rect width="1440" height="882" fill="white"/>',
        '<g font-family="PingFang SC, Microsoft YaHei, Noto Sans CJK SC, sans-serif">',
    ]
    add = paths.append

    def text(x, y, label, size=18, color=muted, weight=400, align="start"):
        add(f'<text x="{x:g}" y="{y:g}" font-size="{size}" fill="{color}" '
            f'font-weight="{weight}" text-anchor="{align}">{label}</text>')

    def line(x, y, x2, y2, color=rule, width=1, dash=""):
        extra = f' stroke-dasharray="{dash}"' if dash else ""
        add(f'<path d="M{x:g} {y:g} L{x2:g} {y2:g}" fill="none" '
            f'stroke="{color}" stroke-width="{width}"{extra}/>')

    text(30, 46, "浅角入射时，向上穿过观测线的动能较低", 31, ink, 650)
    text(32, 82, "二维惯性算例   ·   初始膜厚 0.20D   ·   每个直径 80 格   ·   tU/D = 1.5", 18)
    for x, tag, label in [(790, "1", "原液膜"), (903, "2", "入射液滴"), (1038, "3", "两者同格")]:
        add(f'<rect x="{x}" y="67" width="16" height="16" fill="{colors[tag]}"/>')
        text(x+24, 82, label, 17)
    line(1170, 75, 1211, 75, gate, 2, "7 4")
    text(1221, 82, "观测线  h + 0.25D", 17, gate)
    line(30, 106, 1410, 106)
    text(31, 138, "入射角", 18, ink, 600)
    text(left, 138, "末时刻的粒子分布", 18, ink, 600)
    text(right, 138, "角度从壁面切线量起，向右为正", 16, muted, 400, "end")
    text(1028, 138, "首次向上穿线量 / 入射液滴初始量", 18, ink, 600)
    for index, angle in enumerate((20, 30, 60, 90)):
        r = rows["base", n, angle]
        floor = 301 + index*158
        txt = (tmp / f"{angle}.snap").read_text(encoding="ascii").splitlines()
        if len(txt) != 6*n or any(len(row) != 20*n for row in txt):
            raise ValueError("unexpected marker image size")
        # Display the central 16D and y <= 2.5D. Confirm nothing above film is cropped.
        if any(("2" in row[:2*n]+row[-2*n:] or "3" in row[:2*n]+row[-2*n:]
                or (y >= 16 and (row[:2*n]+row[-2*n:]).strip("0"))
                or (y >= 200 and row.strip("0"))) for y, row in enumerate(txt)):
            raise ValueError("occupied elevated cells outside plot window")
        top = floor - 200*scale
        text(65, floor-82, f"{angle}°", 29, ink, 650, "middle")
        a = math.radians(angle)
        dx, dy = 42*math.cos(a), 42*math.sin(a)
        x, y = 65+0.5*dx, floor-38+0.5*dy
        line(x-dx, y-dy, x, y, ink, 2.6)
        for s in (-1, 1):
            line(x, y, x - 0.23*dx + s*0.12*dy, y - 0.23*dy - s*0.12*dx, ink, 2.6)
        line(38, y+6, 99, y+6, muted, 1.5)
        add(f'<rect x="{left}" y="{top:g}" width="{right-left:g}" height="{floor-top:g}" fill="#F4F8FB"/>')
        for tick in (-8, -4, 0, 4, 8):
            x = center + tick*n*scale
            line(x, top, x, floor, rule, 1, "3 5")
            if index == 3:
                text(x, floor+24, str(tick), 16, muted, 400, "middle")
        # A union of exactly occupied cells. Fill each material as a single path
        # to avoid hairline seams between adjacent rows at fractional scales.
        strips = {tag: [] for tag in colors}
        for j, row in enumerate(txt[:200]):
            for match in re.finditer(r"1+|2+|3+", row[2*n:-2*n]):
                w = match.end()-match.start()
                strips[match.group()[0]].append(f"M{match.start()} {j}h{w}v1h-{w}z")
        add(f'<g transform="translate({left} {floor:g}) scale({scale} {-scale})">')
        for tag, strip in strips.items():
            add(f'<path fill="{colors[tag]}" d="{"".join(strip)}"/>')
        add('</g>')
        y = floor - n*scale*0.45
        line(left, y, right, y, gate, 1.6, "6 5")
        line(left, floor, right, floor, ink, 1.6)
        for dy, metric, label, color in [(-88, "E25", "法向动能", energy), (-29, "M25", "质量", ink)]:
            v = r[metric] * 100
            y = floor + dy
            text(1028, y-4, label, 17, color)
            text(1398, y-4, f"{v:.2f}%", 23, color, 600, "end")
            line(1028, y+10, 1398, y+10, "#E7EEF2", 7)
            line(1028, y+10, 1028 + 370*v/40, y+10, color, 7)
    text(1035, 799, "条形刻度均为 0 至 40%", 16)
    text(center+62, 799, "x / D", 16, ink)
    line(30, 819, 1410, 819)
    text(31, 855, "每个粒子首次从下方向上穿线时计入，包含与主体相连的液体。条形显示累计量，左图只显示末时刻。", 18)
    add('</g></svg>')
    return "\n".join(paths) + "\n"
