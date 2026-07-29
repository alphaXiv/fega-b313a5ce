#!/usr/bin/env python3
"""Generate the reproduction report's SVG figures with the Python standard library."""

from __future__ import annotations

import html
from pathlib import Path


OUT = Path(__file__).resolve().parent / "images"
OUT.mkdir(exist_ok=True)

INK = "#18212b"
GRID = "#d9e1e8"
BLUE = "#2f6f9f"
ORANGE = "#d97736"
GREEN = "#3f8f6b"
PURPLE = "#7a5aa6"
RED = "#c55252"
GRAY = "#8794a1"
LIGHT = "#eef3f7"


def esc(value: object) -> str:
    return html.escape(str(value))


def svg_start(width: int = 1200, height: int = 660) -> list[str]:
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        "<style>",
        "text{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;fill:#18212b}",
        ".title{font-size:26px;font-weight:700}.subtitle{font-size:15px;fill:#52616f}",
        ".axis{font-size:14px}.small{font-size:12px}.label{font-size:14px;font-weight:600}",
        "</style>",
        '<rect width="100%" height="100%" fill="white"/>',
    ]


def text(x: float, y: float, value: object, cls: str = "axis", anchor: str = "start") -> str:
    return f'<text x="{x:.1f}" y="{y:.1f}" class="{cls}" text-anchor="{anchor}">{esc(value)}</text>'


def line(x1: float, y1: float, x2: float, y2: float, stroke: str = INK, width: float = 1.5, dash: str = "") -> str:
    dashed = f' stroke-dasharray="{dash}"' if dash else ""
    return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{stroke}" stroke-width="{width}"{dashed}/>'


def rect(x: float, y: float, width: float, height: float, fill: str, rx: float = 0) -> str:
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{width:.1f}" height="{height:.1f}" fill="{fill}" rx="{rx:.1f}"/>'


def circle(x: float, y: float, radius: float, fill: str, stroke: str = "white") -> str:
    return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{radius:.1f}" fill="{fill}" stroke="{stroke}" stroke-width="1.2"/>'


def write(name: str, parts: list[str]) -> None:
    parts.append("</svg>")
    (OUT / name).write_text("\n".join(parts) + "\n", encoding="utf-8")


def grouped_architecture() -> None:
    data = [
        ("ReLU", 9.87, 45.96, "6 seeds"),
        ("TopK", 17.44, 72.39, "5 seeds"),
        ("Matryoshka", 15.87, 68.82, "5 seeds"),
    ]
    p = svg_start()
    p += [
        text(70, 48, "Structured downstream effects appear across SAE architectures", "title"),
        text(70, 75, "Successful 16-shard RAVEL screen; percentages aggregate feature–seed rows", "subtitle"),
    ]
    x0, y0, w, h, ymax = 105, 120, 1000, 430, 80
    for tick in range(0, 81, 20):
        y = y0 + h - tick / ymax * h
        p += [line(x0, y, x0 + w, y, GRID, 1), text(x0 - 15, y + 5, tick, "axis", "end")]
    p += [line(x0, y0, x0, y0 + h), line(x0, y0 + h, x0 + w, y0 + h)]
    group_w, bar_w = w / len(data), 78
    for i, (name, overall, evidence, seeds) in enumerate(data):
        center = x0 + group_w * (i + 0.5)
        for dx, value, color in [(-45, overall, BLUE), (45, evidence, ORANGE)]:
            bh = value / ymax * h
            p += [
                rect(center + dx - bar_w / 2, y0 + h - bh, bar_w, bh, color, 6),
                text(center + dx, y0 + h - bh - 10, f"{value:.1f}%", "label", "middle"),
            ]
        p += [text(center, y0 + h + 34, name, "label", "middle"), text(center, y0 + h + 55, seeds, "small", "middle")]
    p += [
        text(105, 108, "Structured rows (%)", "small"),
        rect(755, 91, 18, 18, BLUE, 3),
        text(782, 106, "all geometry rows", "small"),
        rect(915, 91, 18, 18, ORANGE, 3),
        text(942, 106, "evidence-bearing rows", "small"),
    ]
    write("figure1_architecture_screen.svg", p)


def support_sensitivity() -> None:
    series = {
        "TopK · all rows": ([8, 16, 32], [18.02, 5.92, 1.53], BLUE, "solid"),
        "TopK · evidence-bearing": ([8, 16, 32], [64.58, 47.51, 25.57], ORANGE, "solid"),
        "Matryoshka · all rows": ([8, 16], [15.85, 3.78], GREEN, "solid"),
        "Matryoshka · evidence-bearing": ([8, 16], [58.72, 35.33], PURPLE, "solid"),
    }
    p = svg_start()
    p += [
        text(70, 48, "Structured prevalence falls as stronger context support is required", "title"),
        text(70, 75, "Only successful 16-seed full-profile and support-sensitivity runs are shown", "subtitle"),
    ]
    x0, y0, w, h, ymax = 105, 120, 1000, 430, 70
    xs = {8: x0 + 80, 16: x0 + 455, 32: x0 + 900}
    for tick in range(0, 71, 10):
        y = y0 + h - tick / ymax * h
        p += [line(x0, y, x0 + w, y, GRID, 1), text(x0 - 15, y + 5, tick, "axis", "end")]
    p += [line(x0, y0, x0, y0 + h), line(x0, y0 + h, x0 + w, y0 + h)]
    for name, (thresholds, values, color, _) in series.items():
        points = []
        for threshold, value in zip(thresholds, values):
            x, y = xs[threshold], y0 + h - value / ymax * h
            points.append((x, y))
        p.append(
            f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in points)}" fill="none" stroke="{color}" stroke-width="4"/>'
        )
        for (x, y), value in zip(points, values):
            p += [circle(x, y, 7, color), text(x, y - 13, f"{value:.1f}%", "small", "middle")]
    for threshold, x in xs.items():
        p.append(text(x, y0 + h + 35, threshold, "label", "middle"))
    p += [text(605, 625, "Minimum retained contexts per feature", "axis", "middle")]
    legend_y = [105, 130, 155, 180]
    for (name, (_, _, color, _)), ly in zip(series.items(), legend_y):
        p += [line(760, ly, 798, ly, color, 4), circle(779, ly, 5, color), text(810, ly + 5, name, "small")]
    write("figure2_support_sensitivity.svg", p)


def geometry_composition() -> None:
    rows = [
        ("TopK · min 8", [12676, 3109, 2163, 3944], 21892),
        ("Matryoshka · min 8", [17460, 5072, 3438, 4890], 30860),
        ("TopK · min 16", [15552, 3612, 1432, 1296], 21892),
        ("TopK · min 32", [17546, 3036, 975, 335], 21892),
        ("Matryoshka · min 16", [21579, 5981, 2134, 1166], 30860),
    ]
    colors = [LIGHT, GRAY, RED, GREEN]
    labels = ["insufficient effect evidence", "undefined geometry", "diffuse / unresolved", "structured"]
    p = svg_start()
    p += [
        text(70, 48, "Higher support thresholds move rows out of structured classes", "title"),
        text(70, 75, "Composition of all successful full-profile and sensitivity geometry rows", "subtitle"),
    ]
    x0, y0, w, row_h = 260, 130, 835, 62
    for i, (name, counts, total) in enumerate(rows):
        y = y0 + i * 92
        p += [text(x0 - 18, y + 35, name, "label", "end")]
        cursor = x0
        for count, color in zip(counts, colors):
            rw = count / total * w
            p.append(rect(cursor, y, rw, row_h, color, 2))
            if rw > 70:
                p.append(text(cursor + rw / 2, y + 38, f"{100 * count / total:.1f}%", "small", "middle"))
            cursor += rw
    for tick in range(0, 101, 20):
        x = x0 + tick / 100 * w
        p += [line(x, 590, x, 598, INK), text(x, 620, f"{tick}%", "axis", "middle")]
    lx = 250
    for label, color in zip(labels, colors):
        p += [rect(lx, 92, 17, 17, color, 2), text(lx + 25, 106, label, "small")]
        lx += [190, 150, 155, 0][labels.index(label)]
    write("figure3_geometry_composition.svg", p)


def seed_stability() -> None:
    values = {
        "TopK · min 8": [595, 568, 595, 569, 568, 588, 566, 545, 570, 595, 567, 608, 575, 571, 566, 570],
        "TopK · min 16": [595, 568, 595, 569, 568, 588, 566, 545, 570, 595, 567, 608, 575, 571, 566, 570],
        "TopK · min 32": [595, 568, 595, 569, 568, 588, 566, 545, 570, 595, 567, 608, 575, 571, 566, 570],
        "Matryoshka · min 8": [840, 834, 867, 831, 845, 837, 862, 852, 838, 832, 819, 850, 834, 815, 813, 831],
        "Matryoshka · min 16": [840, 834, 867, 831, 845, 837, 862, 852, 838, 832, 819, 850, 834, 815, 813, 831],
    }
    p = svg_start()
    p += [
        text(70, 48, "Value-like feature selection is stable across random seeds", "title"),
        text(70, 75, "Each dot is one successful seed; support changes geometry eligibility, not upstream feature selection", "subtitle"),
    ]
    x0, y0, w, h, ymin, ymax = 150, 120, 930, 430, 500, 900
    for tick in range(500, 901, 100):
        y = y0 + h - (tick - ymin) / (ymax - ymin) * h
        p += [line(x0, y, x0 + w, y, GRID, 1), text(x0 - 15, y + 5, tick, "axis", "end")]
    names = list(values)
    for i, name in enumerate(names):
        x = x0 + (i + 0.5) * w / len(names)
        color = BLUE if name.startswith("TopK") else GREEN
        for j, value in enumerate(values[name]):
            jitter = ((j % 5) - 2) * 5
            y = y0 + h - (value - ymin) / (ymax - ymin) * h
            p.append(circle(x + jitter, y, 5, color, "white"))
        mean = sum(values[name]) / len(values[name])
        ym = y0 + h - (mean - ymin) / (ymax - ymin) * h
        p += [line(x - 35, ym, x + 35, ym, INK, 4)]
        top, bottom = name.split(" · ")
        p += [
            text(x, y0 + h + 30, top, "label", "middle"),
            text(x, y0 + h + 49, bottom, "small", "middle"),
            text(x, y0 + h + 68, f"mean {mean:.1f}", "small", "middle"),
        ]
    write("figure4_seed_stability.svg", p)


def lsc_diagnostic() -> None:
    causal = [
        ("TopK", 0.3555, 0.0563),
        ("Matryoshka", 0.2731, 0.1107),
        ("ReLU", 0.0549, 0.0309),
    ]
    geometry = [("128 examples", 0, 81, 197), ("512 examples", 0, 47, 113)]
    p = svg_start()
    p += [
        text(70, 48, "LSC features are causally important yet geometrically diffuse", "title"),
        text(70, 75, "Successful 16-seed measurements; the 512-example test changes sampling but not the conclusion", "subtitle"),
        text(85, 118, "A. Mean task-score drop after ablation", "label"),
        text(650, 118, "B. Geometry-label composition", "label"),
    ]
    x0, y0, w, h, ymax = 90, 150, 460, 360, 0.45
    for tick in [0, 0.1, 0.2, 0.3, 0.4]:
        y = y0 + h - tick / ymax * h
        p += [line(x0, y, x0 + w, y, GRID, 1), text(x0 - 10, y + 5, f"{tick:.1f}", "small", "end")]
    for i, (name, selected, random) in enumerate(causal):
        center = x0 + (i + 0.5) * w / len(causal)
        for dx, value, color in [(-25, selected, BLUE), (25, random, GRAY)]:
            bh = value / ymax * h
            p += [rect(center + dx - 20, y0 + h - bh, 40, bh, color, 4), text(center + dx, y0 + h - bh - 8, f"{value:.3f}", "small", "middle")]
        p.append(text(center, y0 + h + 30, name, "small", "middle"))
    p += [rect(115, 545, 16, 16, BLUE, 2), text(140, 558, "selected features", "small"), rect(265, 545, 16, 16, GRAY, 2), text(290, 558, "random features", "small")]
    gx, gy, gw, gh = 700, 180, 400, 95
    for i, (name, structured, diffuse, undefined) in enumerate(geometry):
        y = gy + i * 170
        total = structured + diffuse + undefined
        cursor = gx
        for count, color in [(undefined, GRAY), (diffuse, RED), (structured, GREEN)]:
            rw = count / total * gw
            p.append(rect(cursor, y, rw, gh, color, 3))
            if count:
                p.append(text(cursor + rw / 2, y + 55, f"{count}", "label", "middle"))
            cursor += rw
        p += [text(gx - 15, y + 55, name, "small", "end"), text(gx + gw / 2, y + gh + 25, f"0 structured of {total}", "small", "middle")]
    p += [rect(735, 545, 16, 16, GRAY, 2), text(760, 558, "undefined", "small"), rect(850, 545, 16, 16, RED, 2), text(875, 558, "diffuse", "small"), rect(960, 545, 16, 16, GREEN, 2), text(985, 558, "structured", "small")]
    write("figure5_lsc_diagnostic.svg", p)


grouped_architecture()
support_sensitivity()
geometry_composition()
seed_stability()
lsc_diagnostic()
print(f"Wrote 5 figures to {OUT}")
