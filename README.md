# sci-plot

A Matplotlib plotting skill focused on figure aesthetics,
layout clarity, and visual self-verification.

[Browse the example gallery](gallery/README.md) for rendered figures and source scripts.

## Structure

```text
sci-plot/
├── SKILL.md                          # Concise entry point for agents
├── README.md                         # Human guide & maintenance principles
├── resources/styles/                 # Reusable .mplstyle starting themes
├── scripts/
│   ├── plot_kit.py                   # Matplotlib helpers
│   ├── plot_kit.pyi                  # Compact public API stub (kept in sync via pytest)
│   ├── check_env.py                  # Runtime font/LaTeX environment probe
│   └── check_layout.py               # Optional overlap & PNG clipping auditor
├── references/
│   ├── visual-taste.md               # High-level aesthetic standards & critique lens
│   └── matplotlib-pitfalls.md        # Verified Matplotlib edge cases & fixes
├── examples/                         # Runnable golden reference scripts
├── gallery/                          # Rendered examples for readers
└── tests/test_skill.py               # Automated regression & rendering checks
```

## Setup

Use Python 3.10+ and install the plotting dependencies in the environment
that runs the figures.

```bash
python -m pip install "matplotlib>=3.8" numpy cmcrameri==2.0.2
```

All themes use `cmc.lipari` for magnitudes. `plot_kit.style_context` imports
`cmcrameri` to register its colormaps with Matplotlib. For direct use of a
`.mplstyle` file, run `import cmcrameri` first.

## Refresh the gallery

Run an example from the skill directory to replace its matching PNG in
`gallery/`. For example, `python examples/01_lineplot_errorband.py` updates
`gallery/01_lineplot_errorband.png`. Review and commit both files together.
Tests write to temporary directories and leave the gallery unchanged.

## Quick Verification

Verification also requires `pillow` and `pytest`.

```bash
python -m pytest tests/test_skill.py -v
```

To make this skill available across all workspaces on a machine, copy or
symlink the `sci-plot/` directory into `~/.gemini/config/skills/sci-plot/`.

## Long-Term Maintenance Principles

1. **Specify outcomes, not rigid implementations**: Keep `SKILL.md` focused on
   what a great figure looks like and the mandatory visual QA loop. Treat
   `.mplstyle` sheets and `plot_kit.py` as optional accelerators so stronger
   models remain free to use native Matplotlib idioms whenever appropriate.
2. **Keep `SKILL.md` lean via progressive disclosure**. Measure the text an
   agent needs for typical tasks. Keep design choices in `references/visual-taste.md`
   and low-frequency edge cases (such as specialized rendering or non-Latin
   text setups) in `references/matplotlib-pitfalls.md` so routine tasks stay
   uncluttered.
3. **Accumulate real pitfalls, prune obsolete rules**: Only record Matplotlib
   traps verified to cause actual defects. Periodically delete boilerplate code
   recipes or rigid numeric thresholds that newer models already handle well on
   their own.
4. **Protect the quality floor with Golden examples**: Whenever styles or
   helpers change, run `pytest` and visually inspect the rendered examples to
   ensure visual quality only improves and never silently regresses.
5. **Feed real friction back into the skill**: When a generated figure needs
   repeated manual correction, distill the root cause into either a sharp
   critique item in `visual-taste.md`, a pitfall note in
   `matplotlib-pitfalls.md`, or a regression test case.
