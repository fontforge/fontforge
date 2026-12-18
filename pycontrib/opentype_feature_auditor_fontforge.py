import os
import re
import tempfile
import fontforge

FEA_KEYWORDS = {
    'feature', 'lookup', 'script', 'language', 'languagesystem', 'sub', 'substitute',
    'by', 'from', 'pos', 'position', 'ignore', 'rsub', 'reversesub', 'enum',
    'enumerate', 'lookupflag', 'useExtension', 'RightToLeft', 'IgnoreBaseGlyphs',
    'IgnoreLigatures', 'IgnoreMarks', 'UseMarkFilteringSet', 'MarkAttachmentType',
    'include', 'table', 'GDEF', 'GSUB', 'GPOS', 'head', 'hhea', 'name', 'OS_2',
    'vhea', 'vmtx', 'stat', 'GlyphClassDef', 'LigatureCaretByPos', 'LigatureCaretByIndex',
    'Attach', 'MarkGlyphSetsDef', 'exclude_dflt', 'include_dflt', 'required',
    'parameters', 'sizemenuname', 'featureNames', 'nameid', 'cvParameters',
    'FeatUILabelNameID', 'FeatUITooltipTextNameID', 'SampleTextNameID',
    'ParamUILabelNameID', 'Character', 'base', 'mark', 'ligature', 'cursive',
    'entry', 'exit', 'anchor', 'contourpoint', 'device', 'NULL', 'DFLT', 'dflt',
    'latn', 'cyrl', 'grek', 'BGR', 'SRB', 'MKD', 'RUS', 'ROM', 'MOL', 'notdef'
}

def get_full_fea_text(font):
    """Exports the active FontForge font's OpenType tables to a temporary .fea file and reads it."""
    fd, tmp_path = tempfile.mkstemp(suffix=".fea")
    os.close(fd)
    try:
        font.generateFeatureFile(tmp_path)
        with open(tmp_path, "r", encoding="utf-8") as f:
            return f.read()
    except Exception:
        return ""
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)

def run_audit():
    font = fontforge.activeFont()
    if not font:
        return None, 0, ["No active font found in FontForge."], list(), list()

    font_name = font.fontname or font.familyname or "Untitled Font"
    fea_code = get_full_fea_text(font)
    if not fea_code.strip():
        return font_name, 0, list(), ["The current font has no OpenType feature code."], list()

    clean_code = re.sub(r'#.*', '', fea_code)
    code_nt = re.sub(r'table\s+[A-Z0-9_]+\s*\{.*?\}\s*[A-Z0-9_]+\s*;', '', clean_code, flags=re.DOTALL)
    score, errors, warnings, opts = 100, list(), list(), list()

    all_glyphs = {'.notdef'} | {g.glyphname for g in font.glyphs()}
    def_lkps = set(re.findall(r'lookup\s+([a-zA-Z0-9_.-]+)(?:\s+useExtension)?\s*\{', code_nt))
    ref_lkps = set(re.findall(r'\blookup\s+([a-zA-Z0-9_.-]+)', code_nt))
    def_cls = {c.lstrip('@') for c in re.findall(r'(@[a-zA-Z0-9_.-]+)\s*=', code_nt)}
    ignored = FEA_KEYWORDS | def_lkps | ref_lkps | def_cls

    chunks = re.findall(r'(?:sub|substitute|pos|position|ignore)\s+(.*?);', code_nt, re.DOTALL) + \
             re.findall(r'@[a-zA-Z0-9_.-]+\s*=\s*\[(.*?)\]\s*;', code_nt, re.DOTALL)
    tokens = set()
    for ch in chunks:
        cl = re.sub(r'<[^>]+>|\blookup\s+[a-zA-Z0-9_.-]+|\bmark\s+@?[a-zA-Z0-9_.-]+|@[a-zA-Z0-9_.-]+', '', ch)
        for cand in re.findall(r'(?<![\\-])\b\.?[a-zA-Z_][a-zA-Z0-9_.]*\b', cl):
            if cand not in ignored and not cand.isdigit() and not cand.startswith('.'):
                tokens.add(cand)

    missing = sorted(tokens - all_glyphs)
    if missing:
        score -= min(30, len(missing) * 5)
        errors.append(f"Missing glyphs: {', '.join(missing[:10])}" + (f" (+{len(missing)-10} more)" if len(missing) > 10 else ""))

    for cls in sorted(set(re.findall(r'(@[a-zA-Z0-9_.-]+)\s*=', code_nt))):
        if not cls.endswith(('_Lt', '_Rt', '_1st', '_2nd')) and not cls.startswith(('@MMK_', '@kc')) and not re.match(r'^@mark\d*$', cls):
            if len(re.findall(re.escape(cls) + r'\b', clean_code)) <= 1:
                score -= 3
                warnings.append(f"Unused OpenType class: {cls}")

    for lkp in sorted(def_lkps):
        mentions = len(re.findall(r'\blookup\s+' + re.escape(lkp) + r'\b', code_nt))
        defs = len(re.findall(r'\blookup\s+' + re.escape(lkp) + r'(?:\s+useExtension)?\s*\{', code_nt))
        in_feat = re.search(r'feature\s+[a-z0-9]{4}\s*\{.*?\blookup\s+' + re.escape(lkp) + r'(?:\s+useExtension)?\s*\{', code_nt, re.DOTALL)
        if not in_feat and (mentions - defs) <= 0:
            score -= 5
            warnings.append(f"Unused global lookup: '{lkp}'")

    # Track repeated groups and exact features/prefix where they appear
    secs = dict()
    p_part = re.sub(r'feature\s+[a-z0-9]{4}\s*\{.*?\}\s*[a-z0-9]{4}\s*;', '', code_nt, flags=re.DOTALL)
    if p_part.strip():
        secs['prefix'] = p_part
    for m in re.finditer(r'feature\s+([a-z0-9]{4})\s*\{(.*?)\}\s*\1\s*;', code_nt, re.DOTALL):
        secs[m.group(1)] = secs.get(m.group(1), "") + "\n" + m.group(2)

    groups, g_locs = dict(), dict()
    for s_name, s_code in secs.items():
        for grp in re.findall(r'\[([a-zA-Z0-9_.\s-]+)\]', s_code):
            norm = " ".join(grp.split())
            if len(norm.split()) > 2:
                groups[norm] = groups.get(norm, 0) + 1
                g_locs.setdefault(norm, list())
                if s_name not in g_locs[norm]:
                    g_locs[norm].append(s_name)
    for grp, cnt in groups.items():
        if cnt > 2:
            score -= 3
            locs = ", ".join(g_locs.get(grp, list()))
            opts.append(f"Repeated group [{grp[:30]}...] ({cnt}x | Found in: {locs}) -> extract to @class.")

    f_ord = re.findall(r'feature\s+([a-z0-9]{4})\s*\{', code_nt)
    if 'liga' in f_ord and 'locl' in f_ord and f_ord.index('liga') < f_ord.index('locl'):
        score -= 10
        errors.append("Feature order: 'liga' precedes 'locl'. Put 'locl' first.")
    if 'smcp' in f_ord and 'liga' in f_ord and f_ord.index('liga') < f_ord.index('smcp'):
        score -= 5
        warnings.append("Feature order: 'liga' precedes 'smcp'.")

    blocks = {f"lookup {m.group(1)}": m.group(2) for m in re.finditer(r'lookup\s+([a-zA-Z0-9_.-]+)(?:\s+useExtension)?\s*\{(.*?)\}\s*\1\s*;', code_nt, re.DOTALL)}
    for m in re.finditer(r'feature\s+([a-z0-9]{4})\s*\{(.*?)\}\s*\1\s*;', code_nt, re.DOTALL):
        blocks[f"feature {m.group(1)}"] = re.sub(r'lookup\s+([a-zA-Z0-9_.-]+)(?:\s+useExtension)?\s*\{.*?\}\s*\1\s*;', '', m.group(2), flags=re.DOTALL)

    for b_name, b_code in blocks.items():
        seen = set()
        for r in [" ".join(x.split()) for x in re.findall(r'\b(?:sub|substitute|pos|position)\s+.*?;', b_code)]:
            if r in seen:
                score -= 5
                warnings.append(f"Duplicate rule in [{b_name}]: '{r}'")
            seen.add(r)
        ligs = [s[0].strip() for s in re.findall(r'(?<!\')\bsub\s+([a-zA-Z0-9_.\s]+?)\s+by\s+[a-zA-Z0-9_.]+\s*;', b_code) if len(s[0].strip().split()) >= 2]
        for i in range(len(ligs)):
            for j in range(i + 1, len(ligs)):
                if ligs[j].startswith(ligs[i] + " ") and len(ligs[j]) > len(ligs[i]):
                    score -= 10
                    errors.append(f"Unreachable ligature in [{b_name}]: '{ligs[i]}' before '{ligs[j]}'.")

    if any(g.endswith('-cy') or g.startswith('afii100') or g in {'Acyr', 'Be', 'Ve', 'Ge', 'De'} for g in all_glyphs):
        if not re.search(r'languagesystem\s+cyrl\s+dflt\s*;', clean_code):
            score -= 5
            warnings.append("Missing 'languagesystem cyrl dflt;' in prefix.")
        if not re.search(r'languagesystem\s+cyrl\s+BGR\s*;', clean_code) or not re.search(r'language\s+BGR\b', clean_code):
            score -= 5
            opts.append("Verify 'languagesystem cyrl BGR;' and 'language BGR' in 'locl'.")

    return font_name, max(0, score), errors, warnings, opts
import subprocess
import sys

def copy_to_clipboard(text):
    """Cross-platform clipboard copy without tkinter."""
    if not text:
        return False
    try:
        if sys.platform == "win32":
            p = subprocess.Popen(["clip"], stdin=subprocess.PIPE, shell=True)
            p.communicate(input=text.encode("utf-16le"))
            return True
        elif sys.platform == "darwin":
            p = subprocess.Popen(["pbcopy"], stdin=subprocess.PIPE)
            p.communicate(input=text.encode("utf-8"))
            return True
        else:
            p = subprocess.Popen(["xclip", "-selection", "clipboard"], stdin=subprocess.PIPE)
            p.communicate(input=text.encode("utf-8"))
            return True
    except Exception:
        return False

def build_suggested_classes():
    font = fontforge.activeFont()
    if not font:
        return ""
    fea_code = get_full_fea_text(font)
    clean_code = re.sub(r'#.*', '', fea_code)
    code_nt = re.sub(r'table\s+[A-Z0-9_]+\s*\{.*?\}\s*[A-Z0-9_]+\s*;', '', clean_code, flags=re.DOTALL)

    secs = dict()
    p_part = re.sub(r'feature\s+[a-z0-9]{4}\s*\{.*?\}\s*[a-z0-9]{4}\s*;', '', code_nt, flags=re.DOTALL)
    if p_part.strip():
        secs['prefix'] = p_part
    for m in re.finditer(r'feature\s+([a-z0-9]{4})\s*\{(.*?)\}\s*\1\s*;', code_nt, re.DOTALL):
        secs[m.group(1)] = secs.get(m.group(1), "") + "\n" + m.group(2)

    groups_count, groups_locs = dict(), dict()
    for s_name, s_code in secs.items():
        for grp in re.findall(r'\[([a-zA-Z0-9_.\s-]+)\]', s_code):
            norm = " ".join(grp.split())
            if len(norm.split()) > 2:
                groups_count[norm] = groups_count.get(norm, 0) + 1
                groups_locs.setdefault(norm, list())
                if s_name not in groups_locs[norm]:
                    groups_locs[norm].append(s_name)

    lines = list()
    idx = 1
    for grp, cnt in groups_count.items():
        if cnt > 2:
            locs = ", ".join(groups_locs.get(grp, list()))
            lines.append(f"# Used {cnt} times | Found in: {locs}\n@opt_group_{idx} = [{grp}];")
            idx += 1
    return "\n\n".join(lines)

def launch_auditor_ui(*args):
    fn, sc, err, wrn, opt = run_audit()
    if not fn:
        fontforge.postError("OpenType Feature Auditor", "No active font found in FontForge.")
        return

    sections = list()
    for title, items in [("CRITICAL ERRORS:", err), ("WARNINGS:", wrn), ("OPTIMIZATIONS:", opt)]:
        if items:
            sections.append(title + "\n" + "\n".join(f"  * {i}" for i in items))

    report_body = "\n\n".join(sections) if sections else "Excellent! All checks passed cleanly."
    header = f"Font: {fn}  |  SCORE: {sc}/100\n" + ("-" * 52) + "\n"
    full_report = header + report_body

    print("\n" + full_report + "\n")

    suggested = build_suggested_classes()
    if suggested:
        choice = fontforge.ask(
            f"OpenType Audit — Score: {sc}/100",
            full_report + "\n\nCopy suggested @classes to clipboard?",
            ["Copy @Classes", "Copy Report", "Close"]
        )
        if choice == 0:
            copy_to_clipboard(suggested)
            fontforge.postNotice("Copied", "Suggested @classes copied to clipboard!")
        elif choice == 1:
            copy_to_clipboard(full_report)
            fontforge.postNotice("Copied", "Full audit report copied to clipboard!")
    else:
        choice = fontforge.ask(
            f"OpenType Audit — Score: {sc}/100",
            full_report,
            ["Copy Report", "Close"]
        )
        if choice == 0:
            copy_to_clipboard(full_report)
            fontforge.postNotice("Copied", "Full audit report copied to clipboard!")

if fontforge.hasUserInterface():
    fontforge.registerMenuItem(launch_auditor_ui, None, None, "Font", None, "OpenType Feature Auditor")
