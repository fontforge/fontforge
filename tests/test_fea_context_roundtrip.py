#Needs: fonts/Ambrosia.sfd

# Contextual rules must survive generateFeatureFile() followed by mergeFeature()

import os
import sys
import tempfile

import fontforge

SCRIPTS = (("DFLT", ("dflt",)), ("latn", ("dflt",)))


def add_single(font, table, name, values):
    font.addLookup(name, table + "_single", (), ())
    font.addLookupSubtable(name, name + "_sub")
    for glyph, value in values.items():
        if isinstance(value, str):
            font[glyph].addPosSub(name + "_sub", value)
        else:
            font[glyph].addPosSub(name + "_sub", *value)


def add_context(font, table, name, feature, fmt, rule):
    font.addLookup(name, table + "_contextchain", (), ((feature, SCRIPTS),))
    font.addContextualSubtable(name, name + "_sub", fmt, rule)


def roundtrip(font):
    with tempfile.TemporaryDirectory() as tmpdirname:
        fea = os.path.join(tmpdirname, "context.fea")
        font.generateFeatureFile(fea)
        with open(fea) as fea_file:
            text = fea_file.read()

        for lookup in font.gsub_lookups + font.gpos_lookups:
            font.removeLookup(lookup)
        assert not font.gsub_lookups and not font.gpos_lookups

        font.mergeFeature(fea)
        font.generateFeatureFile(fea)
        with open(fea) as fea_file:
            return text, fea_file.read()


def rules(text, keyword):
    return [" ".join(line.split()) for line in text.splitlines()
            if line.strip().startswith(keyword) and "'" in line]


def check(setup, keyword, expected):
    font = fontforge.open(sys.argv[1])
    for lookup in font.gsub_lookups + font.gpos_lookups:
        font.removeLookup(lookup)
    setup(font)
    before, after = roundtrip(font)
    assert expected(rules(before, keyword)), rules(before, keyword)
    assert expected(rules(after, keyword)), rules(after, keyword)
    font.close()


# A rule by glyphs without any lookup used to crash the export
def ignore_glyphs(font):
    add_context(font, "gsub", "Ign", "calt", "glyph", "A | B C | D")


check(ignore_glyphs, "ignore sub", lambda r: len(r) == 1)


# The substitution applies to the second glyph only, it is not a ligature
def second_glyph_sub(fmt, rule):
    def setup(font):
        add_single(font, "gsub", "Single", {"B": "C"})
        add_context(font, "gsub", "Ctx", "calt", fmt, rule)
    return setup


def sub_on_second(found):
    return (len(found) == 1 and " by " not in found[0]
            and found[0].count("'") == 2
            and found[0].rindex("lookup") > found[0].rindex("'"))


check(second_glyph_sub("glyph", "| A B @<Single> |"), "sub", sub_on_second)
check(second_glyph_sub("coverage", "| [A] [B] @<Single> |"), "sub", sub_on_second)

def featured_sub(font):
    # The nested lookup has a feature of its own and follows the contextual one
    font.addLookup("Ctx", "gsub_contextchain", (), (("calt", SCRIPTS),))
    font.addLookup("Single", "gsub_single", (), (("ss01", SCRIPTS),), "Ctx")
    font.addLookupSubtable("Single", "Single_sub")
    font["B"].addPosSub("Single_sub", "C")
    font.addContextualSubtable("Ctx", "Ctx_sub", "glyph", "| A B @<Single> |")


check(featured_sub, "sub", sub_on_second)


# Input glyphs without a position of their own used to be rejected on import
def second_glyph_pos(fmt, rule, values):
    def setup(font):
        add_single(font, "gpos", "Shift", values)
        add_context(font, "gpos", "Ctx", "kern", fmt, rule)
    return setup


check(second_glyph_pos("glyph", "| A B @<Shift> C |", {"B": (10, 0, 0, 0)}),
      "pos", lambda r: len(r) == 1 and r[0].count("'") == 3)
# B and E move by different amounts, that can not be written as one value
check(second_glyph_pos("coverage", "| [A] [B E] @<Shift> [C] |",
                       {"B": (10, 0, 0, 0), "E": (20, 0, 0, 0)}),
      "pos", lambda r: len(r) == 1 and "]'lookup Shift" in r[0])
# The nested lookup does not cover E, so E must not get the value of B
check(second_glyph_pos("coverage", "| [A] [B E] @<Shift> [C] |",
                       {"B": (10, 0, 0, 0)}),
      "pos", lambda r: len(r) == 1 and "]'lookup Shift" in r[0])


# A glyph with an unusable position, or a rule without any, is still an error
for rule in ("pos A' B' C;", "pos A' <anchor 100 100> B' 10;"):
    font = fontforge.open(sys.argv[1])
    for lookup in font.gsub_lookups + font.gpos_lookups:
        font.removeLookup(lookup)
    with tempfile.TemporaryDirectory() as tmpdirname:
        fea = os.path.join(tmpdirname, "bad.fea")
        with open(fea, "w") as fea_file:
            fea_file.write("feature kern { %s } kern;\n" % rule)
        font.mergeFeature(fea)
    assert not font.gpos_lookups, rule
    font.close()
