"""
================================================================================
Script Name:    layer_manager.py
Description:    FontForge Python script that provides a graphical interface for
                managing custom layers across a single active glyph, selected
                glyphs, or the entire font.

                Supports creating new Background (Guide) or Foreground
                (Printable) layers, safely clearing/deleting custom layer
                contents without triggering C-level memory errors, and renaming
                or migrating layers across targeted glyph scopes while
                protecting built-in system layers (Fore, Back, Guide).

Copyright (c) 2026 Stefan Peev (https://github.com)

MIT License
Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

DISCLAIMER:
THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
================================================================================
"""
import fontforge


def get_target_glyphs(font, scope_index):
    if scope_index == 0:  # Current Active Glyph
        try:
            glyph = fontforge.activeGlyph()
            if glyph is not None:
                return [glyph]
        except Exception:
            pass
        fontforge.postError(
            "Error",
            "No active glyph found. Please open a glyph window or change scope.",
        )
        return []
    elif scope_index == 1:  # Selected Glyphs
        glyphs = list(font.selection.byGlyphs)
        if not glyphs:
            fontforge.postError(
                "Error", "No glyphs are currently selected in the font view."
            )
        return glyphs
    elif scope_index == 2:  # All Glyphs
        return list(font.glyphs())
    return []


def add_layer_action(font, scope_index):
    layer_name = fontforge.askString(
        "Add Layer", "Enter the name for the new layer:", "CustomLayer"
    )
    if not layer_name:
        return

    layer_type = fontforge.ask(
        "Layer Type",
        f"Select type for '{layer_name}':",
        ["Background (Guide)", "Foreground (Printable)"],
        0,
        1,
    )
    if layer_type == -1:
        return

    is_background = layer_type == 0

    if layer_name not in font.layers:
        font.layers.add(layer_name, is_background)

    glyphs = get_target_glyphs(font, scope_index)
    if not glyphs:
        return

    count = 0
    for glyph in glyphs:
        glyph.layers[layer_name] = fontforge.layer()
        count += 1

    fontforge.postNotice(
        "Success", f"Layer '{layer_name}' initialized on {count} glyph(s)."
    )


def delete_layer_action(font, scope_index):
    existing_layers = [
        l for l in font.layers if l not in ("Fore", "Back", "Guide")
    ]
    if not existing_layers:
        fontforge.postError(
            "Error", "No custom layers found to delete in this font."
        )
        return

    choice = fontforge.ask(
        "Delete Layer",
        "Select the custom layer to clear/delete:",
        existing_layers,
        0,
        -1,
    )
    if choice == -1:
        return

    target_layer = existing_layers[choice]
    glyphs = get_target_glyphs(font, scope_index)
    if not glyphs:
        return

    count = 0
    for glyph in glyphs:
        if target_layer in glyph.layers:
            # Safely clear the layer content instead of deleting from font.layers (prevents C-level crash)
            glyph.layers[target_layer] = fontforge.layer()
            count += 1

    if scope_index == 2:
        fontforge.postNotice(
            "Success",
            f"Cleared layer '{target_layer}' on all {count} glyph(s).\n\nNote: To remove the empty layer name from the master list safely, go to Element -> Font Info -> Layers.",
        )
    else:
        fontforge.postNotice(
            "Success",
            f"Cleared layer '{target_layer}' on {count} glyph(s).",
        )


def rename_layer_action(font, scope_index):
    existing_layers = [
        l for l in font.layers if l not in ("Fore", "Back", "Guide")
    ]
    if not existing_layers:
        fontforge.postError(
            "Error", "No custom layers found to rename in this font."
        )
        return

    choice = fontforge.ask(
        "Rename Layer", "Select the layer to rename:", existing_layers, 0, -1
    )
    if choice == -1:
        return

    old_name = existing_layers[choice]
    new_name = fontforge.askString(
        "Rename Layer", f"Enter new name for '{old_name}':", old_name
    )

    if not new_name or new_name == old_name:
        return

    if new_name in font.layers:
        fontforge.postError(
            "Error", f"A layer named '{new_name}' already exists."
        )
        return

    if scope_index == 2:
        # Safe in-place rename without deleting from font.layers
        font.layers[old_name].name = new_name
        fontforge.postNotice(
            "Success",
            f"Layer '{old_name}' safely renamed to '{new_name}' across the font.",
        )
    else:
        # Scoped migration: create new layer, copy data to target glyphs, clear old layer on target glyphs
        glyphs = get_target_glyphs(font, scope_index)
        if not glyphs:
            return

        is_bg = font.layers[old_name].is_background
        font.layers.add(new_name, is_bg)

        count = 0
        for glyph in glyphs:
            if old_name in glyph.layers:
                glyph.layers[new_name] = glyph.layers[old_name].dup()
                glyph.layers[old_name] = fontforge.layer()
                count += 1

        fontforge.postNotice(
            "Success",
            f"Migrated '{old_name}' to '{new_name}' for {count} glyph(s).",
        )


def run_layer_manager(register_obj=None, font=None):
    if font is None:
        font = fontforge.activeFont()
    if font is None:
        fontforge.postError("Error", "No active font open.")
        return

    actions = ["Add Layer", "Delete Layer", "Rename Layer", "Cancel"]
    action = fontforge.ask(
        "Layer Manager", "Select an operation:", actions, 0, 3
    )
    if action == -1 or action == 3:
        return

    scopes = [
        "Current Active Glyph",
        "Selected Glyphs",
        "All Glyphs in Font",
        "Cancel",
    ]
    scope = fontforge.ask(
        "Target Scope", "Apply this action to which glyphs?", scopes, 1, 3
    )
    if scope == -1 or scope == 3:
        return

    if action == 0:
        add_layer_action(font, scope)
    elif action == 1:
        delete_layer_action(font, scope)
    elif action == 2:
        rename_layer_action(font, scope)


# Register in Tools menu if loaded as a plugin
if hasattr(fontforge, "registerMenuItem"):
    fontforge.registerMenuItem(
        run_layer_manager,
        None,
        None,
        ("Font", "Glyph"),
        None,
        "Layer Manager...",
    )

# If executed directly via File -> Execute Script, run immediately
if __name__ == "__main__":
    run_layer_manager()
