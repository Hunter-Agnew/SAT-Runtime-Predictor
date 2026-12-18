"""Write a self-contained SVG from the benchmark CSV."""

import math
import sys
from statistics import median

from .evaluate import cost, read
from .measure import RATIOS, SIZES


def chart(rows):
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 980 494" width="980" height="494">',
        '<rect width="980" height="494" rx="14" fill="#101c32"/>',
    ]

    def label(x, y, title, size=18, color="#eef4ff", anchor="middle"):
        parts.append(
            f'<text x="{x}" y="{y}" fill="{color}" font-family="Arial,sans-serif" font-size="{size}" text-anchor="{anchor}">{title}</text>'
        )

    label(32, 43, "Median MiniSat runtime (ms)", 28, anchor="start")
    label(32, 76, "Variables", 16, "#a7bbd5", "start")
    label(536, 76, "Target clauses per variable", 16, "#a7bbd5")
    colors = [
        "#203451",
        "#264765",
        "#2a5970",
        "#276974",
        "#207b7c",
        "#3fada0",
        "#76d2b2",
        "#bfefd0",
        "#ffe099",
    ]
    for j, r in enumerate(RATIOS):
        label(178 + j * 119, 110, f"{r:g}")
    for i, n in enumerate(SIZES):
        y = 123 + 52 * i
        label(66, y + 30, n, 20)
        for j, r in enumerate(RATIOS):
            x = 178 + 119 * j
            value = median(
                cost(a)
                for a in rows
                if int(a["variables"]) == n and int(a["clauses"]) == round(n * r)
            )
            band = max(0, min(8, math.floor(math.log2(value / 0.05)) + 1))
            parts.append(
                f'<rect x="{x - 56}" y="{y}" width="112" height="45" rx="6" fill="{colors[band]}"/>'
            )
            label(x, y + 29, f"{value:.2f}", 18, "#0b2033" if band >= 5 else "#ffffff")
    label(
        32,
        470,
        "Darker cells are faster. Color steps double from 0.05 ms to 6.4 ms.",
        16,
        "#bbcee5",
        "start",
    )
    return "\n".join(parts + ["</svg>"])


if __name__ == "__main__":
    print(chart(read(sys.argv[1])))
