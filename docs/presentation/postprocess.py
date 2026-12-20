"""Finish the deck written by build.js: animations, transitions, theme colours, fixed dates.

    python postprocess.py presentation.raw.pptx Презентація.pptx theme.json

Shapes named ``a_NN_…`` float in step by step when the slide opens; shapes with the same NN appear
together, and anything lying inside an animated shape (text on a card, an icon) appears with it.
Every slide gets a fade transition. Zip entry times and document dates are fixed, so the same
inputs always give the same file.
"""
import io
import json
import re
import uuid
import sys
import zipfile

from lxml import etree

NS = {
    "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
}
P = "{%s}" % NS["p"]
A = "{%s}" % NS["a"]
STEP_MS = 150   # pause between consecutive steps
DUR_MS = 500    # duration of one entrance
RISE = ".035"   # Float In: start this fraction of the slide height lower
FIXED_ZIP_TIME = (2026, 12, 1, 0, 0, 0)
FIXED_DATE = "2026-12-01T00:00:00Z"


def _anim(nid, spid, attr, start):
    return f"""<p:anim calcmode="lin" valueType="num"><p:cBhvr additive="base"><p:cTn id="{nid}" dur="{DUR_MS}" decel="100000" fill="hold"/>
  <p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl><p:attrNameLst><p:attrName>{attr}</p:attrName></p:attrNameLst></p:cBhvr>
  <p:tavLst><p:tav tm="0"><p:val><p:strVal val="{start}"/></p:val></p:tav><p:tav tm="100000"><p:val><p:strVal val="#{attr}"/></p:val></p:tav></p:tavLst></p:anim>"""


def effect(nid, spid, delay):
    """PowerPoint "Float In" (fade + slight rise), started "With Previous" after `delay` ms."""
    return f"""<p:par><p:cTn id="{nid}" presetID="42" presetClass="entr" presetSubtype="0" fill="hold" grpId="0" nodeType="withEffect">
  <p:stCondLst><p:cond delay="{delay}"/></p:stCondLst><p:childTnLst>
  <p:set><p:cBhvr><p:cTn id="{nid + 1}" dur="1" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst></p:cTn>
    <p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl><p:attrNameLst><p:attrName>style.visibility</p:attrName></p:attrNameLst></p:cBhvr>
    <p:to><p:strVal val="visible"/></p:to></p:set>
  <p:animEffect transition="in" filter="fade"><p:cBhvr><p:cTn id="{nid + 2}" dur="{DUR_MS}"/>
    <p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl></p:cBhvr></p:animEffect>
  {_anim(nid + 3, spid, "ppt_x", "#ppt_x")}
  {_anim(nid + 4, spid, "ppt_y", "#ppt_y+" + RISE)}
</p:childTnLst></p:cTn></p:par>"""


def timing_xml(groups):
    """groups: list of lists of (spid, kind); a group appears at once, groups one after another.
    All effects sit in one time node that starts when the slide opens, each with its own delay."""
    nid = 5
    effects = []
    for k, group in enumerate(groups):
        for spid, _ in group:
            effects.append(effect(nid, spid, k * STEP_MS))
            nid += 5
    # charts and tables need no build entry (a bldGraphic makes PowerPoint refuse the file)
    bld = "".join(f'<p:bldP spid="{spid}" grpId="0" animBg="1"/>' for g in groups for spid, kind in g if kind == "sp")
    return f"""<p:timing xmlns:p="{NS['p']}"><p:tnLst><p:par><p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot"><p:childTnLst>
<p:seq concurrent="1" nextAc="seek"><p:cTn id="2" dur="indefinite" nodeType="mainSeq"><p:childTnLst>
<p:par><p:cTn id="3" fill="hold"><p:stCondLst><p:cond delay="indefinite"/><p:cond evt="onBegin" delay="0"><p:tn val="2"/></p:cond></p:stCondLst><p:childTnLst>
<p:par><p:cTn id="4" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst>
{''.join(effects)}
</p:childTnLst></p:cTn></p:par>
</p:childTnLst></p:cTn></p:par>
</p:childTnLst></p:cTn>
<p:prevCondLst><p:cond evt="onPrev" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:prevCondLst>
<p:nextCondLst><p:cond evt="onNext" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:nextCondLst></p:seq>
</p:childTnLst></p:cTn></p:par></p:tnLst>{('<p:bldLst>' + bld + '</p:bldLst>') if bld else ''}</p:timing>"""


def bbox(el):
    off = el.find(".//a:xfrm/a:off", NS)
    ext = el.find(".//a:xfrm/a:ext", NS)
    if off is None:
        off, ext = el.find("p:xfrm/a:off", NS), el.find("p:xfrm/a:ext", NS)
    if off is None or ext is None:
        return None
    x, y = int(off.get("x")), int(off.get("y"))
    return (x, y, x + int(ext.get("cx")), y + int(ext.get("cy")))


def inside(a, b, tol=20000):
    return a[0] >= b[0] - tol and a[1] >= b[1] - tol and a[2] <= b[2] + tol and a[3] <= b[3] + tol


def area(bb):
    return (bb[2] - bb[0]) * (bb[3] - bb[1])


def animate_slide(xml):
    """Shapes named a_NN_… form step NN (several shapes may share a step).
    Any shape lying inside a bigger animated shape (text or icon on a card) appears with that card,
    so a card never shows up empty."""
    root = etree.fromstring(xml)
    shapes = []  # (step or None, spid, kind, bbox)
    for el in root.find("p:cSld/p:spTree", NS):
        kind = etree.QName(el).localname
        if kind not in ("sp", "pic", "graphicFrame", "cxnSp"):
            continue
        c = el.find(".//p:cNvPr", NS)
        if c is None or el.find(".//p:nvPr/p:ph", NS) is not None:
            continue
        m = re.match(r"a_(\d+)_", c.get("name", ""))
        shapes.append((int(m.group(1)) if m else None, c.get("id"), kind, bbox(el)))
    named = [s for s in shapes if s[0] is not None]
    groups = {}
    for step, spid, kind, bb in shapes:
        hosts = [n for n in named if n[1] != spid and n[3] and bb and inside(bb, n[3]) and area(n[3]) > area(bb)]
        if hosts:
            step = min(hosts, key=lambda n: area(n[3]))[0]
        if step is not None:
            groups.setdefault(step, []).append((spid, kind))
    for old in root.findall("p:transition", NS) + root.findall("p:timing", NS):
        root.remove(old)
    clr = root.find("p:clrMapOvr", NS)
    pos = list(root).index(clr) + 1 if clr is not None else 1
    root.insert(pos, etree.fromstring(f'<p:transition xmlns:p="{NS["p"]}" spd="med"><p:fade/></p:transition>'))
    ordered = [groups[k] for k in sorted(groups)]
    if ordered:
        root.insert(pos + 1, etree.fromstring(timing_xml(ordered)))
    return etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)


def apply_theme(xml, theme):
    root = etree.fromstring(xml)
    scheme = root.find(".//a:clrScheme", NS)
    scheme.set("name", theme["name"])
    for key, hexval in theme["colors"].items():
        slot = scheme.find(f"a:{key}", NS)
        for child in list(slot):
            slot.remove(child)
        etree.SubElement(slot, A + "srgbClr", val=hexval)
    for tag, face in (("majorFont", theme["headFontFace"]), ("minorFont", theme["bodyFontFace"])):
        root.find(f".//a:{tag}/a:latin", NS).set("typeface", face)
    return etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)


def fix_dates(xml):
    text = xml.decode("utf-8")
    text = re.sub(r"(<dcterms:(?:created|modified)[^>]*>)[^<]*(<)", rf"\g<1>{FIXED_DATE}\2", text)
    return text.encode("utf-8")


def fix_section_ids(xml):
    """pptxgenjs gives sections random GUIDs; derive them from the section name instead."""
    text = xml.decode("utf-8")

    def repl(m):
        return f'{m.group(1)}id="{{{uuid.uuid5(uuid.NAMESPACE_URL, m.group(2))}}}"'
    text = re.sub(r'(<p14:section name="([^"]*)" )id="\{[^}]*\}"', repl, text)
    return text.encode("utf-8")


def normalize_zip(data):
    """Embedded chart workbooks are zips too: fix their entry times and document dates."""
    out = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(data)) as zin, zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            if item.is_dir():
                continue
            inner = zin.read(item.filename)
            if item.filename == "docProps/core.xml":
                inner = fix_dates(inner)
            info = zipfile.ZipInfo(item.filename, FIXED_ZIP_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            zout.writestr(info, inner)
    return out.getvalue()


def main(src, dst, theme_path):
    theme = json.load(open(theme_path, encoding="utf-8"))
    with zipfile.ZipFile(src) as zin, zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            if item.is_dir():  # folder entries break opening through cloud services
                continue
            data = zin.read(item.filename)
            if re.fullmatch(r"ppt/slides/slide\d+\.xml", item.filename):
                data = animate_slide(data)
            elif re.fullmatch(r"ppt/theme/theme\d+\.xml", item.filename):
                data = apply_theme(data, theme)
            elif item.filename == "docProps/core.xml":
                data = fix_dates(data)
            elif item.filename == "ppt/presentation.xml":
                data = fix_section_ids(data)
            elif item.filename.endswith(".xlsx"):
                data = normalize_zip(data)
            info = zipfile.ZipInfo(item.filename, FIXED_ZIP_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            zout.writestr(info, data)


if __name__ == "__main__":
    main(*sys.argv[1:4])
