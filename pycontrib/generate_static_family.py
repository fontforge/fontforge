"""
Script Name: generate_static_family.py
Description: FontForge Python script to interpolate between two open masters
             (Active = Thin [0.0], Second = Black [1.0]) into a 9-weight
             style-linked static font family (.otf, .ttf, .ufo, .sfd).
Copyright (c) 2026 Stefan Peev (https://github.com) | License: MIT
"""
import fontforge, os, re, tempfile, traceback

WEIGHTS = (
    ("Thin", 0.000, 100), ("ExtraLight", 0.125, 200), ("Light", 0.250, 300),
    ("Regular", 0.375, 400), ("Medium", 0.500, 500), ("SemiBold", 0.625, 600),
    ("Bold", 0.750, 700), ("ExtraBold", 0.875, 800), ("Black", 1.000, 900),
)

def apply_style_linking(f, base, style, w):
    f.fontname, f.fullname, f.weight, f.os2_weight = f"{base}-{style}", f"{base} {style}", style, w
    fam, sub, mac = (base, "Regular", 0) if style == "Regular" else ((base, "Bold", 1) if style == "Bold" else (f"{base} {style}", "Regular", 0))
    f.familyname, f.macstyle, f.sfnt_names = fam, mac, ()
    for lang in ("English (US)", "English (British)"):
        for k, v in (("Family", fam), ("SubFamily", sub), ("Fullname", f"{base} {style}"), ("PostScriptName", f"{base}-{style}"), ("Preferred Family", base), ("Preferred Styles", style)):
            f.appendSFNTName(lang, k, v)

def export_features(src):
    if not (src.gsub_lookups or src.gpos_lookups): return None
    fd, path = tempfile.mkstemp(suffix=".fea")
    os.close(fd)
    try:
        src.generateFeatureFile(path)
        with open(path, "r", encoding="utf-8") as fp: txt = re.sub(r"feature\s+kern\s*\{.*?\}\s*kern\s*;", "", fp.read(), flags=re.DOTALL)
        with open(path, "w", encoding="utf-8") as fp: fp.write(txt)
        return path
    except Exception:
        if os.path.exists(path): os.remove(path)
        return None

def extract_kern(f):
    cls_subs, flat = [], {}
    for lk in f.gpos_lookups:
        l_type, _, l_feat = f.getLookupInfo(lk)
        if l_type != "gpos_pair": continue
        for st in f.getLookupSubtables(lk):
            if f.isKerningClass(st):
                c1, c2, off = f.getKerningClass(st)
                cls_subs.append((l_feat, c1, c2, list(off)))
                n2 = len(c2)
                for i1, g1s in enumerate(c1):
                    for i2, g2s in enumerate(c2):
                        v = off[i1 * n2 + i2]
                        if g1s and g2s and v != 0:
                            for g1 in g1s:
                                for g2 in g2s: flat[(g1, g2)] = v
            else:
                for g in f.glyphs():
                    for ps in g.getPosSub(st):
                        if ps[1] == "Pair" and ps[3] != 0: flat[(g.glyphname, ps[2])] = ps[3]
    return cls_subs, flat

def apply_kern(tf, t_cls, t_flat, b_cls, b_flat, fac):
    valid = {g.glyphname for g in tf.glyphs()}
    def_feat = (("kern", (("DFLT", ("dflt",)), ("latn", ("dflt",)), ("cyrl", ("dflt",)), ("grek", ("dflt",)))),)
    c_cnt, f_cnt = 0, 0
    if t_cls:
        same = len(t_cls) == len(b_cls) and all(len(a[1]) == len(b[1]) and len(a[2]) == len(b[2]) for a, b in zip(t_cls, b_cls))
        for idx, (feat, c1_raw, c2_raw, t_off) in enumerate(t_cls):
            c1 = [tuple(g for g in c if g in valid) if c else () for c in c1_raw]
            c2 = [tuple(g for g in c if g in valid) if c else () for c in c2_raw]
            n2, off = len(c2), []
            if same: off = [round(vt + (vb - vt) * fac) for vt, vb in zip(t_off, b_cls[idx][3])]
            else:
                for i1, g1s in enumerate(c1):
                    for i2, g2s in enumerate(c2):
                        vt, vb = t_off[i1 * n2 + i2], 0
                        for g1 in g1s:
                            for g2 in g2s:
                                if (g1, g2) in b_flat: vb = b_flat[(g1, g2)]; break
                            if vb: break
                        off.append(round(vt + (vb - vt) * fac))
            lk, st = f"Interp_KernCls_{idx}", f"Interp_KernClsSub_{idx}"
            tf.addLookup(lk, "gpos_pair", (), feat or def_feat)
            tf.addKerningClass(lk, st, c1, c2, off)
            c_cnt += len(c1) + len(c2)
    elif t_flat or b_flat:
        pairs = {k: round(t_flat.get(k, 0) + (b_flat.get(k, 0) - t_flat.get(k, 0)) * fac) for k in set(t_flat) | set(b_flat) if k[0] in valid and k[1] in valid}
        pairs = {k: v for k, v in pairs.items() if v}
        if pairs:
            tf.addLookup("Interp_KernPair", "gpos_pair", (), def_feat)
            tf.addLookupSubtable("Interp_KernPair", "Interp_KernPairSub")
            for (g1, g2), v in pairs.items(): tf[g1].addPosSub("Interp_KernPairSub", g2, v)
            f_cnt = len(pairs)
    return c_cnt, f_cnt

def draw_contour(pen, ct, cb, fac):
    n = len(ct)
    if not n: return
    pts = [(round(ct[i].x + (cb[i].x - ct[i].x) * fac), round(ct[i].y + (cb[i].y - ct[i].y) * fac), ct[i].on_curve) for i in range(n)]
    if ct.is_quadratic:
        pen.qCurveTo(*[(x, y) for x, y, _ in pts])
        pen.closePath() if ct.closed else pen.endPath()
        return
    s = next((i for i, p in enumerate(pts) if p[2]), 0)
    pen.moveTo((pts[s][0], pts[s][1]))
    i = 1
    while i <= n:
        cx, cy, on1 = pts[(s + i) % n]
        if on1:
            if i < n or not ct.closed: pen.lineTo((cx, cy))
            i += 1
        else:
            c2x, c2y, on2 = pts[(s + i + 1) % n]
            ex, ey, on3 = pts[(s + i + 2) % n]
            if not on2 and on3: pen.curveTo((cx, cy), (c2x, c2y), (ex, ey)); i += 3
            else: pen.lineTo((cx, cy)); i += 1
    pen.closePath() if ct.closed else pen.endPath()

def main():
    tf = fontforge.activeFont()
    if not tf: return fontforge.postError("Error", "No active font found (Thin master).")
    bf = next((f for f in fontforge.fonts() if f != tf), None)
    if not bf: return fontforge.postError("Error", "Please open the second master font (Black).")
    if tf.em != bf.em: return fontforge.postError("Error", f"EM sizes must match ({tf.em} vs {bf.em}).")

    t_lyr, b_lyr = tf.activeLayer, bf.activeLayer
    d_dir = os.path.dirname(tf.path) if tf.path else os.path.expanduser("~")
    base = (os.path.splitext(os.path.basename(tf.path))[0] if tf.path else (tf.familyname or "MyFont")).split("-")[0].strip()

    ans = fontforge.askString("Generate Static Family", "Base Name, Format (.otf/.ttf/.ufo/.sfd), Output Folder:", f"{base}, .otf, {d_dir}")
    if not ans or ans.count(",") < 2: return
    fam, ext, out_dir = [p.strip() for p in ans.split(",", 2)]
    ext = ext.lower() if ext.startswith(".") else "." + ext.lower()
    if not os.path.exists(out_dir): return fontforge.postError("Error", f"Folder not found:\n{out_dir}")

    glyphs = list(tf.selection.byGlyphs) or list(tf.glyphs())
    fea = export_features(tf)
    t_cls, t_flat = extract_kern(tf)
    b_cls, b_flat = extract_kern(bf)
    gen, has_fea, k_stat, st = [], False, (0, 0), {"ok": 0, "miss": 0, "bad": 0}

    try:
        for style, fac, w in WEIGHTS:
            of = fontforge.font()
            of.encoding, of.em, of.version, of.os2_version = "UnicodeFull", tf.em, "1.0", 4
            of.ascent, of.descent = round(tf.ascent + (bf.ascent - tf.ascent) * fac), round(tf.descent + (bf.descent - tf.descent) * fac)
            apply_style_linking(of, fam, style, w)
            of.createChar(-1, ".notdef").width = int(of.em // 2)
            st = {"ok": 0, "miss": 0, "bad": 0}

            for gt in glyphs:
                gn = gt.glyphname
                if gn == ".notdef": continue
                ng = of.createChar(gt.unicode, gn)
                tl, tw = gt.layers[t_lyr], gt.width
                if gn not in bf: ng.layers[1], ng.width = tl.dup(), tw; st["miss"] += 1; continue
                gb = bf[gn]
                bl, bw = gb.layers[b_lyr], gb.width
                iw = round(tw + (bw - tw) * fac)
                if not len(tl) and not len(bl): ng.width = iw; st["ok"] += 1; continue
                if len(tl) != len(bl) or any(len(tl[i]) != len(bl[i]) for i in range(len(tl))): ng.layers[1], ng.width = tl.dup(), tw; st["bad"] += 1; continue
                pen = ng.glyphPen()
                for i in range(len(tl)): draw_contour(pen, tl[i], bl[i], fac)
                pen = None
                ng.width = iw
                st["ok"] += 1

            if fea:
                try: of.mergeFeature(fea); has_fea = True
                except Exception: pass
            k_stat = apply_kern(of, t_cls, t_flat, b_cls, b_flat, fac)

            fn = f"{fam}-{style}{ext}"
            op = os.path.join(out_dir, fn)
            if ext == ".sfd": of.save(op)
            elif ext == ".ufo": of.generate(op)
            else: of.generate(op, flags=("opentype", "round"))
            of.close()
            gen.append(fn)
    finally:
        if fea and os.path.exists(fea): os.remove(fea)

    fontforge.postNotice("Complete", f"Generated {len(gen)} weights in:\n{out_dir}\n\nInterpolated: {st['ok']} | Missing: {st['miss']} | Mismatch: {st['bad']}\nGSUB transferred: {'Yes' if has_fea else 'No'} | Kern classes: {k_stat[0]} (pairs: {k_stat[1]})")

def run_from_menu(data, font):
    try: main()
    except Exception: fontforge.postError("Script Error", traceback.format_exc())

if fontforge.hasUserInterface():
    fontforge.registerMenuItem(run_from_menu, None, None, "Font", None, "Generate Static Family")
