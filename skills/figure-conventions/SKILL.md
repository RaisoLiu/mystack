---
name: figure-conventions
description: "Apply when creating or revising a figure, panel, video overlay, or figure caption. Exclude exploratory plots."
---

# Follow Figure Conventions

Make each panel readable without its caption.

## Typography and layout

- Use exactly three font sizes: 12 pt for panel letters,
  6.5 pt for titles, axis labels and values that identify
  a panel or tile, 5 pt for ticks and notes.
- Use 2 to 4 ticks per axis.
- Align panels. Panels in a column share left edges and
  panel-letter positions.
- Keep panel subtitles few and short.
- Put guide graphics (channel map, direction cue, key)
  into existing blank space inside a panel. Never add a
  panel or change panel layout or heights for them.

## Colour

- Bind one colour to each group or class. Use it in every
  panel, legend, outline and overlay of the figure set.
- Distinguish sub-categories within a group by lightness
  of that group's hue, not by a new hue.
- Draw embedding tiles on white with a thin grey frame.
  Keep legends frameless.

## Content

- Each panel must answer: its purpose, how it was
  computed, and what to look at.
- Put no interpretive or conclusion text on the figure.
- Put reading aids the reader needs (a labelled reference
  region, a "better" direction arrow) on the figure itself.
  Never rely on the caption for them.
- Label axes in terms the reader understands. The figure
  must show what is measured. Use the user's own name
  for a metric.
- Show raw next to processed data when a panel claims
  that processing is correct.
- Never draw physically impossible ranges (above 100 %,
  sensors outside the head).
- Follow the plotting conventions of the field.
- Redraw literature comparisons on a shared axis and
  scale. Never paste published images.

## Captions

- When the user supplies caption text, translate it
  faithfully and use it as is. Do not restructure it or
  add sentences.
- Figures and captions of papers are in English.

## Process

- Work one step at a time. Do only the step asked.
- Do not apply the same layout to other panels or
  figures unasked. Stop and wait for the next instruction.

Exploration plots are not figures. They need not be
assembled into figure panels.

## In matplotlib

The three sizes and the frameless legend, as defaults:

    plt.rcParams.update({
        "font.size": 5, "axes.titlesize": 6.5, "axes.labelsize": 6.5,
        "xtick.labelsize": 5, "ytick.labelsize": 5,
        "legend.fontsize": 5, "legend.frameon": False,
    })

Set each panel letter by hand:
`fig.text(x, y, "a", fontsize=12, fontweight="bold")`.

## Check

Open the rendered image and compare it with this list before
you say the step is done. A figure you have not looked at is
not verified.
