# FontForge Python Scripts

A collection of Python automation scripts for **FontForge**, designed to streamline the creation of fonts.

---

## Table of Contents

1. [Overview & Script Index](#overview--script-index)
2. [Installation](#installation)
3. [Scripts Documentation](#scripts-documentation)
   - [1. FontForge Simplepolator](#1-fontforge-simplepolator)
   - [2. FontForge Layer Manager](#2-fontforge-layer-manager)
   - [3. FontForge Fit Curve](#3-fontforge-fit-curve)
   - [4. OpenType Feature Auditor for FontForge](#4-opentype-feature-auditor-for-fontforge)
   - [5. FontForge Guidelines](#5-fontforge-guidelines)
   - [6. Generate Static Family](#6-generate-static-family)
   - [7. FontForge Glyph Alignment and Transform Plugin](#7-fontforge-glyph-alignment-and-transform-plugin)
   - [8. Other FontForge Python Scripts](#8-other-fontforge-python-scripts)

---

## Overview & Script Index

| Script Name | File | Purpose | Scope |
| :--- | :--- | :--- | :--- |
| [**FontForge Simplepolator**](#1-fontforge-simplepolator) | `simplepolator.py` | A FontForge plug-in to generate interpolated glyph instances ("children") between two compatible master characters directly from the **Tools** menu. | - |
| [**FontForge Layer Manager**](#2-fontforge-layer-manager) | `layer_manager.py` | A lightweight, GUI-driven Python plugin for **FontForge** that simplifies batch layer management across a single active glyph, a custom selection of glyphs, or an entire font project. | - |
| [**FontForge Fit Curve**](#3-fontforge-fit-curve) | `fitcurve.py` | A Python 3 plugin for [FontForge](https://fontforge.org) that adds a **Fit curve** command to the **Tools** menu in the Glyph window. It adjusts the handle tension ("squareness" or roundness) of selected Cubic Bézier curve segments by a given percentage without altering their tangent angles. | - |
| [**OpenType Feature Auditor for FontForge**](#4-opentype-feature-auditor-for-fontforge) | `opentype_feature_auditor_fontforge.py` | A native Python diagnostic and linting tool for **FontForge** that audits OpenType Feature (`.fea`) tables, scores code quality from `0` to `100`, detects common compilation or lookup ordering bugs, and suggests class optimizations using FontForge's built-in dialog interface. | - |
| [**FontForge Guidelines**](#5-fontforge-guidelines) | `guidelines.py` | A Python 3 plugin for [FontForge](https://fontforge.org) that adds a **Guidelines** submenu to the **Tools** menu in the Glyph window. It automatically creates and manages per-glyph horizontal, vertical, italic/angled, two-point vector, midpoint, and contour-center guidelines on a dedicated, non-exporting background layer named `glyph.guides`. | - |
| [**Generate Static Family**](#6-generate-static-family) | `generate_static_family.py` | A Python 3 plugin for [FontForge](https://fontforge.org) that adds a **Generate Static Family** command to the **Tools** menu in the Font window. | - |
| [**FontForge Glyph Alignment and Transform Plugin**](#7-fontforge-glyph-alignment-and-transform-plugin) | `GlyphAlignment.py` | This is a Python plugin for FontForge that adds quick glyph alignment and custom 2D transformation tools to the menu bar. | - |
| [**Other FontForge Python Scripts**](#8-other-fontforge-python-scripts) | `simple` & `excepthook.py` | - | - |

---

## 🚀 Installation

Place the Python script in FontForge's Python startup directory so it loads automatically when FontForge starts.

### 🚀 Standard Installations

- **Linux / macOS:**
  Copy `[script_name].py` to:
  ```text
  ~/.FontForge/python/
  ```
  *(or `~/.config/fontforge/python/` depending on your FontForge build)*

- **Windows (Installed):**
  Copy `[script_name].py` to:
  ```text
  %APPDATA%\FontForge\python\
  ```

### 🚀 Portable Installations (Windows)
1. Locate your portable FontForge directory and open the Python startup folder:
   ```text
   <FontForgePortable>\share\fontforge\python\
   ```
   *(Create the `python` folder if it does not already exist. You can verify the exact startup paths inside FontForge via **File > Execute Script...** by running `import fontforge; fontforge.postNotice("Paths", str(fontforge.scriptPath()))`.)*
2. Copy `[script_name].py` into that folder.

### Activate
Completely restart **FontForge** after copying the file.

---

## Scripts Documentation

### 1. FontForge Simplepolator

A FontForge plug-in to generate interpolated glyph instances ("children") between two compatible master characters directly from the **Tools** menu. See how it works in the [video tutorial](https://www.youtube.com/watch?v=QzUyu032LxM).

Inspired by the Simplepolator FontLab/RoboFont script by Pablo Impallari ([Simplepolation](http://www.impallari.com/projects/overview/simplepolation)) to apply Gunnlaugur SE Briem's interpolation method ([Briem's Method](http://66.147.242.192/~operinan/2/2.3.3a/2.3.3.02.tests.htm)).

#### ✨ Features

- **Tools Menu Integration:** Registers directly under **Tools > Simplepolator** in FontForge's Font view.
- **Smart Selection Guard:** Automatically enables the menu item only when **exactly 2 glyphs** are selected (otherwise grayed out).
- **Automatic Compatibility Check:** Verifies contour counts, point counts per contour, and component reference counts between both selected glyphs before interpolating, reporting exact mismatches if found.
- **Interactive Step Prompt:** Prompts for the desired number of intermediate interpolated glyphs (default: `5`) each time the tool is executed.
- **Automatic Advance Width Interpolation:** Linearly interpolates both foreground outlines and glyph advance widths, creating unencoded glyph slots named `<glyphname>.interp_<percentage>`.

#### 🛠️ Usage

1. Open your font in **FontForge** (Font view).
2. Select **exactly 2 compatible glyphs** (e.g., a Light master glyph and a Bold master glyph).
3. In the top menu bar, click **Tools > Simplepolator**.
   - *If fewer or more than 2 glyphs are selected, **Simplepolator** will appear grayed out.*
   - *If the two glyphs have different contour, point, or reference counts, a warning dialog will display the exact mismatch.*
4. Enter the number of intermediate children you want to generate (e.g., `5`) and click **OK**.
5. FontForge will generate the new interpolated glyphs at the end of the font table named `<first_glyph>.interp_16`, `<first_glyph>.interp_33`, etc.

#### 📄 License & Credits

- **Copyright (c) 2012**, Dave Crossland (`dave@understandingfonts.com`)
- **Copyright (c) 2012**, Michal Nowakowski (`miszka@limes.com.pl`)
- **Copyright (c) 2026**, Stefan Peev (`localfonts.eu@gmail.com`)

Licensed under the **BSD 3-Clause License**. See the header inside `simplepolator.py` for full license terms.

---

### 2. FontForge Layer Manager

A lightweight, GUI-driven Python plugin (`layer_manager.py`) for **FontForge** that simplifies batch layer management across a single active glyph, a custom selection of glyphs, or an entire font project.

#### ✨ Features

* **Add Custom Layers:** Create new **Background (Guide)** or **Foreground (Printable)** layers and initialize them across your chosen glyph scope.
* **Safe Layer Deletion:** Clear all contours, points, and references from a custom layer without triggering C-level memory crashes (`Segmentation Fault`) in FontForge.
* **Rename & Migrate Layers:** Rename custom layers in place across the entire font, or migrate layer contents to a new layer name for specific glyphs.
* **Flexible Target Scopes:** Apply any operation to:
  * **Current Active Glyph** (when editing in the Glyph View)
  * **Selected Glyphs** (highlighted in the Font View)
  * **All Glyphs in Font**
* **System Layer Protection:** Automatically hides and protects built-in FontForge layers (`Fore`, `Back`, `Guide`) from accidental deletion or renaming.

#### Workflow & UI Preview

```text
FontForge Menu: [ Tools ] ──▶ [ Layer Manager... ]
                                      │
                                      ▼
                     ┌─────────────────────────────────┐
                     │          Layer Manager          │
                     │       Select an operation:      │
                     │                                 │
                     │  [ Add Layer ]                  │
                     │  [ Delete Layer ]               │
                     │  [ Rename Layer ]               │
                     │  [ Cancel ]                     │
                     └────────────────┬────────────────┘
                                      │
                                      ▼
                     ┌─────────────────────────────────┐
                     │          Target Scope           │
                     │  Apply this action to which...? │
                     │                                 │
                     │  [ Current Active Glyph ]       │
                     │  [ Selected Glyphs ]            │
                     │  [ All Glyphs in Font ]         │
                     │  [ Cancel ]                     │
                     └────────────────┬────────────────┘
                                      │
        ┌─────────────────────────────┼─────────────────────────────┐
        ▼                             ▼                             ▼
┌───────────────┐             ┌───────────────┐             ┌───────────────┐
│   Add Layer   │             │ Delete Layer  │             │ Rename Layer  │
├───────────────┤             ├───────────────┤             ├───────────────┤
│ 1. Enter Name │             │ 1. Pick Layer │             │ 1. Pick Layer │
│ 2. Pick Type: │             │ 2. Clear Data │             │ 2. Enter New  │
│   • Background│             │    on Target  │             │    Name       │
│   • Foreground│             │    Glyphs     │             │ 3. Rename /   │
│ 3. Initialize │             │               │             │    Migrate    │
└───────────────┘             └───────────────┘             └───────────────┘
```

#### 🛠️ Usage

1. Open your `.sfd` project in FontForge.
2. Launch **Tools > Layer Manager...**
3. Choose an **Operation**:
   * **Add Layer:** Enter a layer name and select whether it should act as a *Background (Guide)* or *Foreground (Printable)* layer.
   * **Delete Layer:** Select an existing custom layer to clear its contents.
   * **Rename Layer:** Select an existing custom layer and provide its new name.
4. Choose a **Target Scope**:
   * *Current Active Glyph*, *Selected Glyphs*, or *All Glyphs in Font*.

#### Technical Notes & Limitations

* **Removing Empty Layer Names from Master List:** To prevent stability issues in FontForge's C core, deleting a layer clears all outline data on the targeted glyphs rather than forcibly removing the key from `font.layers` via Python. If you wish to remove an unused layer name from the font's master layer table completely, navigate to **Element > Font Info > Layers** after clearing it.
* **File Format:** Always save your working files in FontForge's native **`.sfd`** format to preserve custom layers, as compiled formats like `.otf` and `.ttf` flatten or discard non-standard guide layers upon export.

#### 📄 License

Copyright (c) 2026 Stefan Peev. Released under the **MIT License**.

---

### 3. FontForge Fit Curve

A Python 3 plugin for [FontForge](https://fontforge.org) that adds a **Fit curve** command to the **Tools** menu in the Glyph window. 

It adjusts the handle tension ("squareness" or roundness) of selected Cubic Bézier curve segments by a given percentage without altering their tangent angles.

#### ✨ Features

* **Preserve Tangent Angles:** Moves control points strictly along their existing handle vectors toward or away from their point of intersection.
* **Percentage-Based Tension:** 
  * `0` collapses the control points onto the on-curve points, turning the curve into a straight line.
  * `100` moves both control points to their exact intersection (convergence point).
  * Intermediate values (e.g., `55`–`75`) create smooth, balanced curves.
  * Values greater than `100` push control points past the intersection.
* **Batch Editing:** Adjusts all selected curve segments on the active glyph layer simultaneously.

#### 📋 Requirements

* FontForge built with **Python 3** support.

#### 🛠️ Usage

1. Open any glyph in the **Glyph** window.
2. Select both on-curve endpoints of the Cubic Bézier curve segment(s) you wish to modify.
3. Navigate to **Tools > Fit curve** in the top menu bar.
4. Enter a percentage value in the dialog box and click **OK**.

#### Limitations

* Only affects **Cubic Bézier** curves (TrueType quadratic splines are ignored).
* Segments whose tangent handles are parallel will not be modified, as their handles do not intersect.

#### 📄 License & Credits

* **Copyright (c) 2026 Stefan Peev**
* Based on original work Copyright (c) 2012 **Daniele Capo**

This project is licensed under the **MIT License**. See the header of `fitcurve.py` for the full license text.

---

### 4. OpenType Feature Auditor for FontForge

A native Python diagnostic and linting tool for **FontForge** that audits OpenType Feature (`.fea`) tables, scores code quality from `0` to `100`, detects common compilation or lookup ordering bugs, and suggests class optimizations using FontForge's built-in dialog interface.

#### ✨ Features

* **Quality Score (`0–100`):** Evaluates the overall health of your OpenType `GSUB`/`GPOS` tables and displays a clear summary score.
* **Glyph Inventory Validation:**
  * Scans rules and classes for glyph names that do not exist in the active font.
* **Class & Lookup Hygiene:**
  * Identifies unused OpenType `@classes` (automatically ignoring auto-generated kerning and mark classes such as `_Lt`, `_Rt`, `MMK_`, `kc`, and `mark`).
  * Detects unused global `lookup` blocks that are never called in any feature.
* **Logic, Ordering & Duplicate Checks:**
  * **Feature & Lookup Ordering:** Warns if `liga` precedes `locl` or `smcp` in lookup execution order.
  * **Unreachable Ligatures:** Flags shorter ligature rules placed before longer ones within the same lookup (e.g., `sub f f by ...` before `sub f f i by ...`).
  * **Duplicate Rules:** Detects identical `sub` or `pos` statements within the same lookup or feature.
* **Cyrillic & Bulgarian (`BGR`) Localization Checks:**
  * Automatically checks fonts containing Cyrillic glyphs for `languagesystem cyrl dflt;`, `languagesystem cyrl BGR;`, and `language BGR` blocks in `locl`.
* **Smart Optimization Helper (`Copy @Classes`):**
  * Finds repeated inline glyph groups (`[...]`) used 3 or more times, shows the exact features where they appear (`Found in: ...`), and copies ready-to-paste `@class` definitions directly to your system clipboard.
* **Zero External Dependencies:** Uses only FontForge's built-in `fontforge` module and standard Python libraries (`re`, `tempfile`, `subprocess`) — works reliably even in portable builds without `tkinter`.

#### 📋 Requirements

* **FontForge** with Python 3 scripting support enabled (compatible with standard desktop and Portable builds on Windows, macOS, and Linux).

#### 🛠️ Usage

1. Open any font project in **FontForge**.
2. In the font window top menu bar, go to **Tools > OpenType Feature Auditor**.
3. Review the audit dialog (the report is also printed to FontForge's console/warnings output):
   * **CRITICAL ERRORS:** Missing glyphs, feature order conflicts, or unreachable ligatures.
   * **WARNINGS:** Unused classes, unused lookups, duplicate rules, or missing language declarations.
   * **OPTIMIZATIONS:** Repeated inline glyph lists with exact feature locations (`Found in: ...`).
4. Click **Copy @Classes** (when optimizations are found) or **Copy Report** to copy the output directly to your clipboard.

#### 📄 License

This project is licensed under the **MIT License** — see the script header or the `LICENSE` file for details.

---

### 5. FontForge Guidelines

A Python 3 plugin for [FontForge](https://fontforge.org) that adds a **Guidelines** submenu to the **Tools** menu in the Glyph window. 

It automatically creates and manages per-glyph horizontal, vertical, italic/angled, two-point vector, midpoint, and contour-center guidelines on a dedicated, non-exporting background layer named `glyph.guides`.

#### ✨ Features

* **Non-Destructive Layer Management:** Automatically generates a non-exporting background layer (`glyph.guides`) if it doesn't already exist, keeping your active drawing layers clean.
* **Point-Based Guidelines:**
  * **Horizontal / Vertical / Both:** Draws guidelines through any number of selected points simultaneously.
  * **Italic / Angled Guidelines:** Uses the font's `italicangle` property automatically—or prompts you to enter a custom slant angle in degrees if the font's italic angle is `0`.
* **Geometric & Construction Guidelines:**
  * **Guide through 2 points:** Draws a continuous straight guideline extending through two selected points.
  * **Midpoint between 2 points:** Calculates the exact midpoint between two selected points and prompts you to draw a Vertical, Horizontal, or Both guidelines.
  * **Contour center guide:** Calculates the bounding-box center of one or more selected contours and prompts you to draw a Vertical, Horizontal, or Both guidelines.
* **Quick Cleanup Tools:**
  * Undo/delete the most recently added guideline in the current glyph.
  * Clear all guidelines in the active glyph.
  * Clear all guidelines across every glyph in the entire font.

#### 📋 Requirements

* FontForge built with **Python 3** support.

#### 🛠️ Usage

1. Open any glyph in the **Glyph** window.
2. Select the target point(s) or contour(s) depending on the guide type you want to create.
3. Navigate to **Tools > Guidelines** in the top menu bar and choose a command:

| Command | Selection Required | Action |
| :--- | :--- | :--- |
| **Horizontal guidelines** | 1 or more points | Draws horizontal guides through each selected point. |
| **Vertical guidelines** | 1 or more points | Draws vertical guides through each selected point. |
| **Hor/Vert guidelines** | 1 or more points | Draws both horizontal and vertical guides through each selected point. |
| **Italic guidelines** | 1 or more points | Draws slanted guides matching the font's italic angle (or custom angle). |
| **Hor/Italic guidelines** | 1 or more points | Draws both horizontal and italic/angled guides through each selected point. |
| **Guide through 2 points** | Exactly 2 points | Draws an extended vector line passing through both points. |
| **Midpoint between 2 points...** | Exactly 2 points | Prompts to draw a Vertical, Horizontal, or Both guides at the midpoint. |
| **Contour center guide...** | At least 1 point on target contour(s) | Prompts to draw a Vertical, Horizontal, or Both guides at the bounding-box center. |
| **Delete last guide** | None | Removes the last guideline drawn in the current glyph. |
| **Clear glyph guidelines** | None | Removes all guidelines from the current glyph. |
| **Clear guidelines in ALL glyphs** | None | Removes all guidelines across the entire font. |

> **Tip:** Make sure the `glyph.guides` layer is set to visible in your **Layers** palette if you do not immediately see your guidelines on the canvas.

#### 📄 License & Credits

* **Copyright (c) 2026 Stefan Peev**
* Based on original work Copyright (c) 2012 **Daniele Capo**

This project is licensed under the **MIT License**. See the header of the script for full license text.

---

### 6. Generate Static Family

A Python 3 plugin for [FontForge](https://fontforge.org) that adds a **Generate Static Family** command to the **Tools** menu in the Font window. 

It interpolates between two open master fonts (**Thin** `[0.0]` and **Black** `[1.0]`) to generate a complete, style-linked 9-weight static font family in `.otf`, `.ttf`, `.ufo`, or `.sfd` format—complete with interpolated kerning and OpenType features.

#### ✨ Features

* **9-Weight Static Family Interpolation:** Automatically generates all standard CSS/OpenType weights from `100` to `900`:
  * **Thin** (`0.000` / `100`)
  * **ExtraLight** (`0.125` / `200`)
  * **Light** (`0.250` / `300`)
  * **Regular** (`0.375` / `400`)
  * **Medium** (`0.500` / `500`)
  * **SemiBold** (`0.625` / `600`)
  * **Bold** (`0.750` / `700`)
  * **ExtraBold** (`0.875` / `800`)
  * **Black** (`1.000` / `900`)
* **Proper Style Linking & Naming:** Configures OS/2 weights, MacStyle flags, PostScript names, and SFNT name tables (`Family`, `SubFamily`, `Preferred Family`, `Preferred Styles`) across US and UK English locales so `Regular` and `Bold` link properly while additional weights group cleanly.
* **Kerning & OpenType Feature Transfer:**
  * Interpolates both **class-based kerning** (`gpos_pair` classes) and **flat pair kerning** between masters.
  * Automatically exports and merges GSUB/GPOS OpenType feature tables from the Thin master into every generated weight.
* **Cubic & Quadratic Spline Support:** Handles both PostScript Cubic Bézier and TrueType Quadratic outlines, as well as vertical metric interpolation (`ascent` and `descent`).
* **Selective or Full Font Export:** Exports only selected glyphs if a selection is active in the Font window, or the entire glyph set if nothing is selected.

#### 📋 Requirements

* FontForge built with **Python 3** support.
* Two compatible master fonts open simultaneously (matching `EM` size, contour count, and point order/count per contour).

#### 🛠️ Usage

1. Open both your **Thin** master and your **Black** master in FontForge.
2. Make sure the **Thin** master is the currently active window (`[0.0]`). The script automatically detects the second open font as the **Black** master (`[1.0]`).
3. *(Optional)* Select specific glyphs in the Font window if you only want to test-generate a subset of characters.
4. Navigate to **Tools > Generate Static Family** in the Font window menu bar.
5. In the prompt dialog, enter the **Base Name**, **Format** (`.otf`, `.ttf`, `.ufo`, or `.sfd`), and **Output Folder** separated by commas:
   ```text
   MyFont, .otf, /path/to/output/folder
   ```
6. Click **OK**. Once complete, a summary dialog reports the number of interpolated glyphs, any missing or mismatched contours (which fall back to the Thin master), and transferred kerning/GSUB statistics.

#### Master Compatibility Notes

* Both open fonts must share the exact same **EM size** (e.g., `1000` or `2048`).
* For a glyph to interpolate smoothly, both masters must have the **same number of contours**, and each corresponding contour must have the **same number of points** and starting point order.
* Any glyph missing from the Black master—or containing mismatched point counts—will safely fall back to the Thin master outline without interrupting the batch export.

#### 📄 License

* **Copyright (c) 2026 Stefan Peev**

This project is licensed under the **MIT License**. See the header of `generate_static_family.py` for full license details.

---

### 7. FontForge Glyph Alignment and Transform Plugin

A lightweight Python plugin for [FontForge](https://fontforge.org) that adds 15-direction quick glyph alignment and a command-driven 2D affine transformation tool to both the Font and Glyph (Char) views. See the [README.md](https://github.com/StefanPeev/fontforge/tree/master/pycontrib/GlyphAlignment) of the Plugin.


#### ✨ Features

* **15-Direction Alignment:** Instantly align selected glyphs to any edge, corner, or center point of their em-square/advance box without altering the glyph's original advance width (`width`) or vertical advance (`vwidth`).
* **Custom Transformation Prompt:** Execute chained mathematical transformations (translate, absolute position, scale, rotate, flip) via a single text input dialog.
* **Batch & Single Editing:** Works seamlessly on multiple selected glyphs in the **Font View** or an active glyph in the **Char View**.
* **Bilingual UI:** Automatically detects your system locale and displays menus and prompts in **English** or **Chinese**.

#### 🛠️ Usage

##### 1. Glyph Alignment (15 Directions)
Select one or more glyphs in the Font View (or open a single glyph in the Char View) and navigate to **Tools > Glyph Alignment** to snap the glyph's bounding box to:

* **Centers:** Center in Height & Width, Center in Height, Center in Width
* **Edges:** Top, Bottom, Left, Right
* **Edge Centers:** Center Top, Center Bottom, Center Left, Center Right
* **Corners:** Top Left, Top Right, Bottom Left, Bottom Right

##### 2. Transformation Command
Open **Tools > Glyph Alignment > Transformation Command** to launch the input dialog. You can chain multiple commands together in a single string.

#### 📄 Supported Commands

| Command | Alias | Action | Example |
| :--- | :--- | :--- | :--- |
| `x<val>` | `xy<val>` | Move horizontally by `<val>` units | `x50`, `x-20` |
| `y<val>` | `xy<val>` | Move vertically by `<val>` units | `y100`, `xy25` |
| `z<val>` | `zt<val>` | Move horizontally relative to left bounding box edge | `z0` |
| `t<val>` | `zt<val>` | Move vertically relative to bottom bounding box edge | `t10`, `zt0` |
| `w<val>` | `wh<val>` | Scale width by factor `<val>` (around center) | `w1.5`, `w120%` |
| `h<val>` | `hw<val>` | Scale height by factor `<val>` (around center) | `h0.8`, `wh50%` |
| `r<deg>` | — | Rotate clockwise by `<deg>` degrees (around center) | `r45`, `r90` |
| `l<deg>` | — | Rotate counter-clockwise by `<deg>` degrees (around center) | `l15`, `l180` |
| `fh` | — | Flip horizontally (around center) | `fh` |
| `fv` | — | Flip vertically (around center) | `fv` |

#### 📄 Command Syntax Tips
* **Chaining:** Separate or combine commands freely: `x20 y-10 r45` or `w120% h80% fh`.
* **Percentages:** Append `%` to automatically divide by 100 (e.g., `w150%` is evaluated as `1.5`).
* **Math Expressions:** Basic arithmetic (`+`, `-`, `*`, `/`, `()`) is supported inside values (e.g., `x100/2`, `r360/8`).

#### 📄 License

This project is open-source and free to modify and distribute.

---

### 8. Other FontForge Python Scripts

In early 2013 this directory contained one file: `excepthook.py`.

Ben Martin added the simple directory. Many of these newly
added scripts (with the exception of those listed above) depend on the `test.sfd` example font file to work.
To keep the scripts simple, they expect to be run in the directory
that contains them. So they can find the `test.sfd` file as
`../test.sfd` for example.

The scripts have been included here to provide some basic, small,
scripts that might help shine some light on how to perform certain
tasks using the python interface to FontForge.

The scripts are mostly set up to call fontforge on themselves when run.
So for example, while in the simple directory you should be able
to just enter the following in a shell to run the script:

`./load-font-and-show-name.py`

[Glyph Alignment README——字形置位说明](GlyphAlignment/README.md)


