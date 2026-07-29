# /// script
# requires-python = ">=3.10"
# dependencies = [
#     "marimo>=0.16.0",
# ]
# ///

import marimo

__generated_with = "0.23.15"
app = marimo.App(width="medium")


@app.cell
def _():
    import marimo as mo

    return (mo,)


@app.cell
def _(mo):
    mo.md(r"""
    # Downstream geometry of sparse-autoencoder features

    Sparse autoencoders split a model's internal activity into features that
    can often be described in human terms. This notebook examines the paper's
    deeper proposal: some features not only represent concepts, but also act
    like reusable functions by steering later computation in a coherent
    direction.

    **Reproduction verdict: partially reproduced.** Ten successful
    16-shard Kubernetes runs support the paper's qualitative distinction:
    value-like factual features often have structured downstream effects,
    whereas causally useful pointer-like sorting features remain diffuse.
    The measured prevalence is strongly sensitive to how many contexts must
    support each feature.
    """)
    return


@app.cell
def _():
    architecture_screen = [
        {
            "architecture": "ReLU",
            "seeds": 6,
            "structured_all_pct": 9.87,
            "structured_evidence_pct": 45.96,
        },
        {
            "architecture": "TopK",
            "seeds": 5,
            "structured_all_pct": 17.44,
            "structured_evidence_pct": 72.39,
        },
        {
            "architecture": "Matryoshka",
            "seeds": 5,
            "structured_all_pct": 15.87,
            "structured_evidence_pct": 68.82,
        },
    ]
    support_results = [
        {
            "architecture": "TopK",
            "minimum_contexts": 8,
            "geometry_rows": 21892,
            "evidence_rows": 6107,
            "structured_rows": 3944,
            "structured_all_pct": 18.02,
            "structured_evidence_pct": 64.58,
        },
        {
            "architecture": "TopK",
            "minimum_contexts": 16,
            "geometry_rows": 21892,
            "evidence_rows": 2728,
            "structured_rows": 1296,
            "structured_all_pct": 5.92,
            "structured_evidence_pct": 47.51,
        },
        {
            "architecture": "TopK",
            "minimum_contexts": 32,
            "geometry_rows": 21892,
            "evidence_rows": 1310,
            "structured_rows": 335,
            "structured_all_pct": 1.53,
            "structured_evidence_pct": 25.57,
        },
        {
            "architecture": "Matryoshka",
            "minimum_contexts": 8,
            "geometry_rows": 30860,
            "evidence_rows": 8328,
            "structured_rows": 4890,
            "structured_all_pct": 15.85,
            "structured_evidence_pct": 58.72,
        },
        {
            "architecture": "Matryoshka",
            "minimum_contexts": 16,
            "geometry_rows": 30860,
            "evidence_rows": 3300,
            "structured_rows": 1166,
            "structured_all_pct": 3.78,
            "structured_evidence_pct": 35.33,
        },
    ]
    lsc_results = [
        {
            "setting": "128 examples",
            "structured": 0,
            "diffuse": 81,
            "undefined": 197,
            "total": 278,
        },
        {
            "setting": "512 examples",
            "structured": 0,
            "diffuse": 47,
            "undefined": 113,
            "total": 160,
        },
    ]
    return architecture_screen, lsc_results, support_results


@app.cell
def _(architecture_screen):
    def _headline_svg(rows):
        colors = {"all": "#2f6f9f", "evidence": "#d97736"}
        width, height = 820, 420
        x0, y0, chart_w, chart_h = 70, 35, 710, 315
        ymax = 80
        pieces = [
            f'<svg viewBox="0 0 {width} {height}" width="100%" '
            'xmlns="http://www.w3.org/2000/svg">',
            '<rect width="100%" height="100%" fill="white"/>',
            "<style>text{font-family:system-ui,sans-serif;fill:#18212b}"
            ".tick{font-size:12px}.label{font-size:14px;font-weight:600}</style>",
        ]
        for tick in range(0, 81, 20):
            y = y0 + chart_h - tick / ymax * chart_h
            pieces.append(
                f'<line x1="{x0}" y1="{y}" x2="{x0 + chart_w}" y2="{y}" '
                'stroke="#d9e1e8"/>'
            )
            pieces.append(
                f'<text x="{x0 - 12}" y="{y + 4}" text-anchor="end" '
                f'class="tick">{tick}</text>'
            )
        group_w = chart_w / len(rows)
        for index, row in enumerate(rows):
            center = x0 + group_w * (index + 0.5)
            for offset, key, color_key in [
                (-30, "structured_all_pct", "all"),
                (30, "structured_evidence_pct", "evidence"),
            ]:
                value = row[key]
                bar_height = value / ymax * chart_h
                x = center + offset - 23
                y = y0 + chart_h - bar_height
                pieces.append(
                    f'<rect x="{x}" y="{y}" width="46" height="{bar_height}" '
                    f'fill="{colors[color_key]}" rx="4"/>'
                )
                pieces.append(
                    f'<text x="{center + offset}" y="{y - 7}" '
                    f'text-anchor="middle" class="tick">{value:.1f}%</text>'
                )
            pieces.append(
                f'<text x="{center}" y="{y0 + chart_h + 28}" '
                f'text-anchor="middle" class="label">{row["architecture"]}</text>'
            )
            pieces.append(
                f'<text x="{center}" y="{y0 + chart_h + 46}" '
                f'text-anchor="middle" class="tick">{row["seeds"]} seeds</text>'
            )
        pieces.extend(
            [
                '<rect x="450" y="4" width="14" height="14" fill="#2f6f9f"/>',
                '<text x="472" y="16" class="tick">all geometry rows</text>',
                '<rect x="590" y="4" width="14" height="14" fill="#d97736"/>',
                '<text x="612" y="16" class="tick">evidence-bearing rows</text>',
                "</svg>",
            ]
        )
        return "".join(pieces)

    headline_svg = _headline_svg(architecture_screen)
    return (headline_svg,)


@app.cell
def _(headline_svg, mo):
    mo.vstack(
        [
            mo.md("## Headline architecture screen"),
            mo.Html(headline_svg),
            mo.md(
                """
                Blue bars use every geometry row as the denominator. Orange bars
                exclude rows without enough effect evidence or a defined
                geometry. All three architectures show structured downstream
                effects, with the strongest evidence-bearing rates for TopK and
                Matryoshka.
                """
            ),
        ]
    )
    return


@app.cell
def _(mo):
    architecture_choice = mo.ui.dropdown(
        options=["TopK", "Matryoshka"],
        value="TopK",
        label="Architecture",
    )
    architecture_choice
    return (architecture_choice,)


@app.cell
def _(architecture_choice, mo, support_results):
    chosen_support_rows = [
        row
        for row in support_results
        if row["architecture"] == architecture_choice.value
    ]
    mo.vstack(
        [
            mo.md(
                f"""
                ## Context-support sensitivity: {architecture_choice.value}

                Raising the minimum number of retained contexts makes the
                geometry test more selective. The table separates the fraction
                among all rows from the fraction among evidence-bearing rows.
                """
            ),
            mo.ui.table(chosen_support_rows, selection=None, pagination=False),
        ]
    )
    return


@app.cell
def _(lsc_results, mo):
    mo.vstack(
        [
            mo.md(
                """
                ## Causal importance does not guarantee simple geometry

                In the list-sorting task, ablating selected features harmed task
                performance more than ablating random features. Nevertheless,
                none of the successfully measured geometry rows entered a
                structured family. Increasing the evaluation set fourfold
                reproduced the result.
                """
            ),
            mo.ui.table(lsc_results, selection=None, pagination=False),
        ]
    )
    return


@app.cell
def _(mo, support_results):
    mo.vstack(
        [
            mo.md(
                """
                ## Interpretation

                The successful measurements support a task-dependent
                concept/function distinction. Value-like factual features often
                steer a coherent direction or low-dimensional subspace, while
                pointer-like sorting features can matter causally without
                exhibiting those geometries. Prevalence estimates are not
                universal: they depend strongly on the context-support threshold
                and on whether rows lacking evidence are included.

                Cancelled and failed runs are excluded from this notebook's
                claims. The table below contains only successful aggregate
                measurements used in the sensitivity analysis.
                """
            ),
            mo.ui.table(support_results, selection=None, pagination=True),
        ]
    )
    return


if __name__ == "__main__":
    app.run()
