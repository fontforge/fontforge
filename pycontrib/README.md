# FontForge Python Scripts

A collection of Python automation scripts for **FontForge**, designed to streamline the creation of fonts.

---

## Table of Contents

1. [Overview & Script Index](#overview--script-index)
2. [Installation](#installation)
3. [Scripts Documentation](#scripts-documentation)
   - [1. FontForge Simplepolator](#1-fontforge-simplepolator)
   - [2. FontForge Layer Manager](#2-fontforge-layer-manager)
   - [3. Interpolate Style Linked Font Family](#3-interpolate-style-linked-font-family)
   - [4. OpenType Feature Auditor for FontForge](#4-opentype-feature-auditor-for-fontforge)
4. [License & Disclaimer](#license--disclaimer)

---

## Overview & Script Index

| Script Name | File | Purpose | Scope |
| :--- | :--- | :--- | :--- |
| [**FontForge Simplepolator**](#1-fontforge-simplepolator) | `simplepolator.py` | A FontForge plug-in to generate interpolated glyph instances ("children") between two compatible master characters directly from the **Tools** menu. | - |
| [**FontForge Layer Manager**](#2-fontforge-layer-manager) | `layer_manager.py` | A lightweight, GUI-driven Python plugin for **FontForge** that simplifies batch layer management across a single active glyph, a custom selection of glyphs, or an entire font project. | - |
| [**Interpolate Style Linked Family**](#3-interpolate-style-linked-font-family) | `interpolate_style_linked_family.py` | Interactive dialog with nudge buttons and keyboard shortcuts (`±1`, `±5`, `±20`) for real-time anchor tuning. | - |
| [**OpenType Feature Auditor for FontForge**](#4-opentype-feature-auditor-for-fontforge) | `interpolate_style_linked_family.py` | Interactive dialog with nudge buttons and keyboard shortcuts (`±1`, `±5`, `±20`) for real-time anchor tuning. | - |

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
  Copy `[script_name]` to:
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

#### Activate

Completely restart **FontForge** after copying the file.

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

#### 🚀 Installation

#### Option 1: Install as a Permanent Menu Plugin (Recommended)
1. Locate your FontForge user `python` directory:
   * **Linux / macOS:** `~/.config/fontforge/python/`
   * **Windows:** `C:\Users\<YourUsername>\AppData\Roaming\FontForge\python\`
   *(Tip: You can verify your exact directory by running `import fontforge, os; fontforge.postNotice("Path", os.path.join(fontforge.getPrefs("PrefsDir") or "", "python"))` inside FontForge's script dialog.)*
2. Copy `layer_manager.py` into that `python` folder (create the folder if it does not exist).
3. Restart FontForge. The tool will appear under **Tools → Layer Manager...** in both the Font View and Glyph View.

#### Option 2: Run On-Demand (No Installation)
1. Open your font in FontForge.
2. Go to **File → Execute Script...**
3. Paste the contents of `layer_manager.py` (or load the file) and click **OK**.

#### 🛠️ Usage

1. Open your `.sfd` project in FontForge.
2. Launch **Tools → Layer Manager...**
3. Choose an **Operation**:
   * **Add Layer:** Enter a layer name and select whether it should act as a *Background (Guide)* or *Foreground (Printable)* layer.
   * **Delete Layer:** Select an existing custom layer to clear its contents.
   * **Rename Layer:** Select an existing custom layer and provide its new name.
4. Choose a **Target Scope**:
   * *Current Active Glyph*, *Selected Glyphs*, or *All Glyphs in Font*.

#### Technical Notes & Limitations

* **Removing Empty Layer Names from Master List:** To prevent stability issues in FontForge's C core, deleting a layer clears all outline data on the targeted glyphs rather than forcibly removing the key from `font.layers` via Python. If you wish to remove an unused layer name from the font's master layer table completely, navigate to **Element → Font Info → Layers** after clearing it.
* **File Format:** Always save your working files in FontForge's native **`.sfd`** format to preserve custom layers, as compiled formats like `.otf` and `.ttf` flatten or discard non-standard guide layers upon export.

#### 📄 License

Copyright (c) 2026 Stefan Peev. Released under the **MIT License**.

---

### 3. Interpolate Style-Linked Font Family

A FontForge Python plugin (`interpolate_style_linked_family.py`) that interpolates between two open master fonts (**Thin** and **Black**) to generate a complete, production-ready **9-weight static font family** with proper cross-platform OpenType style linking, OpenType layout features, and interpolated kerning.

#### ✨ Features

* **Complete 9-Weight Interpolation**: Linearly interpolates **Thin (100)**, **ExtraLight (200)**, **Light (300)**, **Regular (400)**, **Medium (500)**, **SemiBold (600)**, **Bold (700)**, **ExtraBold (800)**, and **Black (900)** static instances.
* **Geometry & Metrics Interpolation**: Interpolates cubic (PostScript) and quadratic (TrueType) glyph outlines, advance widths, and vertical font metrics (`ascent` and `descent`).
* **OpenType Feature Transfer (`GSUB`)**: Extracts OpenType layout features (ligatures, stylistic sets, small caps, etc.) from the Thin master via a temporary `.fea` file and merges them into every generated weight.
* **Class & Pair Kerning Interpolation (`GPOS`)**: Extracts both class-based kerning tables and flat kerning pairs from both masters and interpolates values across all weights.
* **Safe Topology Fallback**: Automatically detects missing glyphs or mismatched contour/point counts between masters and safely falls back to the Thin master outline without crashing.
* **Cross-Platform Style Linking**:
  * **RIBBI Naming (Windows / Microsoft Office)**: Links `Regular` and `Bold` under the base family name while assigning separate family entries for other weights (`<Family> <Weight>`).
  * **Preferred Family / Subfamily (Adobe / Figma / macOS)**: Populates SFNT `Preferred Family` and `Preferred Styles` records so all 9 weights group cleanly under a single family dropdown.
* **Multiple Export Formats**: Supports exporting directly to `.otf`, `.ttf`, `.ufo`, and `.sfd`.
* **Selective Glyph Generation**: Generates either the currently selected glyphs in the Thin master or the entire glyph set if no selection is active.

#### 📋 Requirements

* **FontForge** (with Python scripting support enabled)
* **Two Compatible Master Fonts**:
  1. Both masters must share the exact same **EM size** (e.g., `1000` or `2048`).
  2. Corresponding glyphs must have matching **contour counts**, **point counts**, **contour directions**, and **starting points** for smooth interpolation.

#### 🚀 Installation

Place `interpolate_style_linked_family.py` into your FontForge user plugins directory so it loads automatically in the GUI menu:

* **Windows**:
  ```text
  %APPDATA%\FontForge\python\
  ```
* **macOS**:
  ```text
  ~/Library/Application Support/FontForge/python/
  ```
* **Linux**:
  ```text
  ~/.config/FontForge/python/
  ```

Restart FontForge after copying the file. The script will appear under **Tools → Font → Generate Static Family** (or **Font → Generate Static Family** depending on your FontForge version).

#### 🛠️ Usage

1. **Open the Thin Master First**: Open your lightest master (`0.0` weight) in FontForge and ensure its window is the **active font**.
2. **Open the Black Master Second**: Open your heaviest master (`1.0` weight) in FontForge.
3. *(Optional)* **Select Specific Glyphs**: If you only want to test or export a subset of characters, highlight them in the Thin master's font view. Leave all unselected to export the full font.
4. **Run the Script**: Navigate to **Font → Generate Static Family** in the top menu bar.
5. **Configure Output Parameters**: In the dialog prompt, enter three comma-separated values:
   ```text
   Base Name, Format (.otf/.ttf/.ufo/.sfd), Output Folder
   ```
   **Example:**
   ```text
   InterNeue, .otf, /Users/designer/Fonts/Output
   ```
6. **Review Summary**: Once complete, a notification window will display the total number of generated weights, interpolated/missing/mismatched glyph counts, GSUB status, and interpolated kerning statistics.

#### 📊 Weight & Style Linking Matrix

The script uses the following interpolation factors, OS/2 weight classes, and SFNT naming rules:

| Style Name | Factor | OS/2 Weight | SFNT Family (RIBBI) | SFNT SubFamily | Preferred Family | Preferred Styles |
| :--- | :---: | :---: | :--- | :--- | :--- | :--- |
| **Thin** | `0.000` | `100` | `<Base> Thin` | `Regular` | `<Base>` | `Thin` |
| **ExtraLight** | `0.125` | `200` | `<Base> ExtraLight` | `Regular` | `<Base>` | `ExtraLight` |
| **Light** | `0.250` | `300` | `<Base> Light` | `Regular` | `<Base>` | `Light` |
| **Regular** | `0.375` | `400` | `<Base>` | `Regular` | `<Base>` | `Regular` |
| **Medium** | `0.500` | `500` | `<Base> Medium` | `Regular` | `<Base>` | `Medium` |
| **SemiBold** | `0.625` | `600` | `<Base> SemiBold` | `Regular` | `<Base>` | `SemiBold` |
| **Bold** | `0.750` | `700` | `<Base>` | `Bold` | `<Base>` | `Bold` |
| **ExtraBold** | `0.875` | `800` | `<Base> ExtraBold` | `Regular` | `<Base>` | `ExtraBold` |
| **Black** | `1.000` | `900` | `<Base> Black` | `Regular` | `<Base>` | `Black` |

#### ⚠️ Troubleshooting & Notes

* **Mismatch Count > 0**: If the summary reports `Mismatch` glyphs, check that those glyphs have identical point structures and contour orders in both masters. Use **Element → Correct Direction** and **Element → Set Start Point** in FontForge to fix incompatible outlines.
* **Kerning Extraction**: When exporting `GSUB` features, existing `feature kern { ... } kern;` blocks are stripped from the temporary feature file so interpolated `GPOS` kerning tables do not conflict with static Thin kerning.
* **Open Contours**: The outline drawer supports both closed paths and open contours, preserving curve types (`cubic` vs. `quadratic`).

#### 📄 License

Copyright © 2026 **Stefan Peev**  
Released under the [MIT License](https://opensource.org).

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

#### 🚀 Installation

1. **Download from GitHub:**
   * Download `opentype_feature_auditor_fontforge.py` directly.
   * Extract the downloaded ZIP archive to locate the `.py` script file.
2. **Locate the FontForge Python Scripts Folder:**
   * **Windows (Installed):** `C:\Users\<YourUsername>\AppData\Roaming\FontForge\python\`
   * **Windows (Portable):** `<FontForgePortableFolder>\share\fontforge\python\`
   * **macOS / Linux:** `~/.config/fontforge/python/` (or `~/.FontForge/python/`)
3. **Copy the Script:**
   * Copy `opentype_feature_auditor_fontforge.py` into the `python` folder.
4. **Restart FontForge:**
   * Close and **restart FontForge** so it automatically registers the new menu item.

#### 🛠 Usage

1. Open any font project in **FontForge**.
2. In the font window top menu bar, go to **Tools → OpenType Feature Auditor**.
3. Review the audit dialog (the report is also printed to FontForge's console/warnings output):
   * **CRITICAL ERRORS:** Missing glyphs, feature order conflicts, or unreachable ligatures.
   * **WARNINGS:** Unused classes, unused lookups, duplicate rules, or missing language declarations.
   * **OPTIMIZATIONS:** Repeated inline glyph lists with exact feature locations (`Found in: ...`).
4. Click **Copy @Classes** (when optimizations are found) or **Copy Report** to copy the output directly to your clipboard.

#### 📄 License

This project is licensed under the **MIT License** — see the script header or the `LICENSE` file for details.

# Others FontForge Python Scripts

In early 2013 this directory contained one file: excepthook.py.

Ben Martin added the simple directory. Many of these newly
added scripts (with the exception of those listed above) depend on the test.sfd example font file to work.
To keep the scripts simple, they expect to be run in the directory
that contains them. So they can find the test.sfd file as
"../test.sfd" for example.

The scripts have been included here to provide some basic, small,
scripts that might help shine some light on how to perform certain
tasks using the python interface to FontForge.

The scripts are mostly setup to call fontforge on themselves when run.
So for example, while in the simple directory you should be able
to just enter the following in a shell to run the script:

./load-font-and-show-name.py

[Glyph Alignment README——字形置位说明](GlyphAlignment/README.md)

[simplepolator.py](https://github.com/user-attachments/files/36539164/simplepolator.py)
[opentype_feature_auditor_fontforge.py](https://github.com/user-attachments/files/36539163/opentype_feature_auditor_fontforge.py)
[layer_manager.py](https://github.com/user-attachments/files/36539162/layer_manager.py)
[interpolate_style_linked_family.py](https://github.com/user-attachments/files/36539161/interpolate_style_linked_family.py)
