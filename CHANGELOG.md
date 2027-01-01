# Changelog

## v0.4.0 (2027-01-01)

### Added

- `/readme-visuals`: zero-dependency Python 3 skill for generating responsive dark-card SVG visuals for GitHub READMEs (animated comparison bar charts, multi-workload ratio heatmaps, and animated terminal output cards).
- Desktop (`1000px`) and phone (`480px`, `*-phone.svg`) output pairs with `<picture>` responsive Markdown templates, `<title>` accessibility tags, and `prefers-reduced-motion` support.
- `skills/readme-visuals/references/design-system.md` with color tokens, 7-tier heatmap scale, typography, GitHub CSP rules, and JSON input schema.
- `skills/readme-visuals/scripts/generate_charts.py` standalone CLI (`--demo` and `--input`) using only the Python 3 standard library.
- `skills/readme-visuals/agents/openai.yaml` Codex explicit-only policy (`allow_implicit_invocation: false`).

### Changed

- Listed `/readme-visuals` in `/tometo-help`.
- Bumped `plugin.json` version to `0.4.0`.

## v0.3.0

### Changed

- Shortened `/tometo-mode` and `/incident-triage` while keeping approval rules, client memory, check scripts, and guided mode.
- Opened playbooks only when their scripts, format, or checklist are needed.
- Shortened data pipeline and report instructions.

### Removed (breaking)

- Removed five playbooks that repeated a skill: `incident-response`, `infra-troubleshoot`, `infra-maintain`, `database-design`, and `infra-design`. Use the corresponding slash skills instead.
