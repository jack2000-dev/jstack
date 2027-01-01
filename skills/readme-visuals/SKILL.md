---
name: readme-visuals
description: "Generate zero-dependency, responsive dark-card SVG visuals for GitHub READMEs (comparison bar charts, multi-workload heatmaps, terminal previews). Use for /readme-visuals or when creating or upgrading README charts and visual assets."
disable-model-invocation: true
---

# README visuals

Build crisp, pure-SVG visuals for GitHub READMEs with Python 3 standard library only. Each visual renders inside a theme-agnostic dark card (`#0b0c0e`) at desktop (`1000px`) and phone (`480px`, `*-phone.svg`) widths, embedded with HTML `<picture>` tags.

Before plotting performance numbers, vet the measurements with [`/benchmark-checklist`](../benchmark-checklist/SKILL.md).

## Workflow

1. **Prepare data.** Collect benchmark results or CLI output into a JSON spec matching the schema in [`references/design-system.md`](references/design-system.md).
2. **Generate SVGs.** Run `scripts/generate_charts.py`:
   ```sh
   python3 scripts/generate_charts.py --input bench/charts.json --out docs/pictures
   ```
   Use `--demo` instead of `--input` to preview the sample bar chart, heatmap matrix, and terminal card.
3. **Customize if needed.** Copy `scripts/generate_charts.py` into the target repository (for example, `bench/pictures.py`) and reuse its `card()`, `text()`, `mid_text()`, and color tokens for custom hero banners or architecture diagrams. See [`references/design-system.md`](references/design-system.md) for hex codes, typography, and GitHub SVG constraints.
4. **Embed in `README.md`.** Use `<picture>` with a `600px` breakpoint, `width="100%"`, and descriptive `alt` text containing the headline numbers:
   ```html
   <p>
   <picture>
     <source media="(max-width: 600px)" srcset="docs/pictures/speed-phone.svg">
     <img src="docs/pictures/speed.svg" width="100%" alt="Throughput comparison across servers.">
   </picture>
   </p>
   ```
5. **Keep Markdown tables in sync (optional).** Wrap generated tables in `<!-- name -->` and `<!-- end -->` comments so a publish script updates them without touching surrounding text.

## Verify

Validate that every generated SVG is well-formed XML before finishing:

```sh
python3 -c "import xml.etree.ElementTree as ET, glob; [ET.parse(f) for f in sorted(glob.glob('docs/pictures/*.svg'))]; print('OK')"
```

Check four rules on every generated file:

- Both `<name>.svg` (`1000px`) and `<name>-phone.svg` (`480px`) exist.
- Each `<svg>` includes `<title>`, `role="img"`, and `@media(prefers-reduced-motion:reduce)`.
- Animated charts use negative `animation-delay` so static first-frame renderers show the final state.
- No external fonts or `<script>` tags appear in the SVG.
