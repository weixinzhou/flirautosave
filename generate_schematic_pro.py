#!/usr/bin/env python3
"""
Generates JLCEDA Professional (.epro2) schematic for TPS82130 12V→5V/2A buck converter.
Reads DEVICE/SYMBOL/FOOTPRINT sections from template (lines 1-252), adds fresh SCH/SCH_PAGE.
Output: tps82130_5v2a.epro2
"""

import json, uuid, zipfile, io

TEMPLATE = "/tmp/epro2_extracted/ProDoc_TPS82130_5V_2A_2026-06-01.epru"
OUT_EPRO2 = "tps82130_5v2a.epro2"

# UUIDs from template
U1_SYM  = "cdb78695111c3038"
U1_DEV  = "758a0b9a429b32b1"
CAP_SYM = "82142da729b13f6d"
CAP_DEV = "d05895a60ba7fa83"
RES_SYM = "c2a766f8e04fb11b"
RES_DEV = "ad94b94303dcfae5"

_t = [0]
def tk():
    _t[0] += 1
    return _t[0]

def uid16():
    return uuid.uuid4().hex[:16]

def J(d):
    return json.dumps(d, ensure_ascii=False, separators=(',', ':'))

def rec(head_d, body_d):
    return f"{J(head_d)}||{J(body_d)}|"

# ── schematic-level records ───────────────────────────────────────────────────

def line_rec(x1, y1, x2, y2, grp):
    return rec(
        {"type": "LINE", "ticket": tk(), "id": uid16()},
        {"lineGroup": grp,
         "startX": x1, "startY": y1, "endX": x2, "endY": y2,
         "strokeColor": None, "strokeStyle": None, "fillColor": None,
         "strokeWidth": 1, "fillStyle": None}
    )

def ele_ph(data_type, max_val, idx):
    return rec(
        {"type": "ELE_PLACEHOLDER", "ticket": tk(), "id": f"placeholder{idx}"},
        {"dataType": data_type, "max": max_val}
    )

def _sym_attr_body(key, val, parent, zi, x=None, y=None, vv=None, special=False):
    if special:  # Symbol key: has rotation=0, fontWeight=false etc even when x=None
        return {"x": None, "y": None, "rotation": 0, "color": None, "fontFamily": None,
                "fontSize": None, "fontWeight": False, "italic": False, "underline": False,
                "align": "LEFT_BOTTOM", "value": val, "keyVisible": None, "valueVisible": None,
                "key": key, "fillColor": None, "parentId": parent, "zIndex": zi, "locked": False}
    elif x is not None:
        return {"x": x, "y": y, "rotation": 0, "color": None, "fontFamily": None,
                "fontSize": None, "fontWeight": False, "italic": False, "underline": False,
                "align": "LEFT_BOTTOM", "value": val, "keyVisible": None, "valueVisible": vv,
                "key": key, "fillColor": None, "parentId": parent, "zIndex": zi, "locked": False}
    else:
        return {"x": None, "y": None, "rotation": None, "color": None, "fontFamily": None,
                "fontSize": None, "fontWeight": None, "italic": None, "underline": None,
                "align": None, "value": val, "keyVisible": None, "valueVisible": None,
                "key": key, "fillColor": None, "parentId": parent, "zIndex": zi}

def _name_attr_body(val, parent, zi, x, y):
    # Name ATTR: has x/y but fontWeight=None (different from Designator)
    return {"x": x, "y": y, "rotation": 0, "color": None, "fontFamily": None,
            "fontSize": None, "fontWeight": None, "italic": None, "underline": None,
            "align": None, "value": val, "keyVisible": None, "valueVisible": True,
            "key": "Name", "fillColor": None, "parentId": parent, "zIndex": zi}

def attr_rec(key, val, parent, zi, x=None, y=None, vv=None, special=False, name=False):
    if name:
        body = _name_attr_body(val, parent, zi, x, y)
    else:
        body = _sym_attr_body(key, val, parent, zi, x, y, vv, special)
    return rec({"type": "ATTR", "ticket": tk(), "id": uid16()}, body)

def make_component(part_id, cx, cy, rot, zi,
                   sym, dev, desig, name_val,
                   des_x, des_y, nm_x, nm_y,
                   dev_zi, des_zi, fp_zi, nm_zi, reuse_zi, grp_zi, ch_zi):
    """Return list of records: COMPONENT + 9 ATTRs."""
    cid = uid16()
    rows = []
    rows.append(rec(
        {"type": "COMPONENT", "ticket": tk(), "id": cid},
        {"partId": part_id, "x": cx, "y": cy, "rotation": rot,
         "isMirror": False, "attrs": {}, "zIndex": zi}
    ))
    rows.append(attr_rec("Symbol",     sym,   cid, 1,        special=True))
    rows.append(attr_rec("Device",     dev,   cid, dev_zi))
    rows.append(attr_rec("Unique ID",  "",    cid, -2))
    rows.append(attr_rec("Designator", desig, cid, des_zi, des_x, des_y, True))
    rows.append(attr_rec("Footprint",  None,  cid, fp_zi))
    rows.append(attr_rec("Name",       name_val, cid, nm_zi, nm_x, nm_y, name=True))
    rows.append(attr_rec("Reuse Block",None,  cid, reuse_zi))
    rows.append(attr_rec("Group ID",   None,  cid, grp_zi))
    rows.append(attr_rec("Channel ID", None,  cid, ch_zi))
    return rows

# ── build SCH + SCH_PAGE sections ─────────────────────────────────────────────

def build_sch_section():
    sch_uuid = uuid.uuid4().hex[:16] + uuid.uuid4().hex[:16]  # 32-char
    page_uuid = uuid.uuid4().hex[:16] + uuid.uuid4().hex[:16]
    rows = []

    # ── SCH DOCHEAD + META ──
    rows.append(rec(
        {"type": "DOCHEAD", "ticket": tk()},
        {"docType": "SCH", "client": "c11100f2087dbf4b",
         "uuid": sch_uuid, "updateTime": 1748764800000,
         "version": "1748764800000", "editVersion": "3.2.121", "user": {}}
    ))
    rows.append(rec(
        {"type": "META", "ticket": tk(), "id": "META"},
        {"title": "TPS82130_12V_5V_2A", "board": "", "zIndex": None}
    ))

    # ── SCH_PAGE DOCHEAD + CANVAS + META ──
    rows.append(rec(
        {"type": "DOCHEAD", "ticket": tk()},
        {"docType": "SCH_PAGE", "client": "c11100f2087dbf4b",
         "uuid": page_uuid, "updateTime": 1748764800000,
         "version": "1748764800000", "editVersion": "3.2.121", "user": {}}
    ))
    rows.append(rec(
        {"type": "CANVAS", "ticket": tk(), "id": "CANVAS"},
        {"originX": 0, "originY": 0}
    ))
    rows.append(rec(
        {"type": "META", "ticket": tk(), "id": "META"},
        {"title": "TPS82130_5V_2A",
         "schematic": sch_uuid, "zIndex": 1}
    ))

    # ── Wires ────────────────────────────────────────────────────────────────
    # VIN bus (e1): y=235, C1/C2/R3 tops connect here, drops at x=420 to U1 VIN
    for seg in [
        (165,235, 420,235),   # VIN bus main
        (270,265, 270,235),   # C1 pin1 → bus
        (340,265, 340,235),   # C2 pin1 → bus
        (310,295, 310,235),   # R3 pin1 → bus
        (420,235, 420,360),   # VIN drops to U1 level
        (420,360, 395,360),   # connects to U1 VIN
    ]:
        rows.append(line_rec(*seg, "e1"))

    # EN wiring (e2): R3 pin2 → U1 EN
    for seg in [
        (310,335, 310,350),
        (310,350, 395,350),
    ]:
        rows.append(line_rec(*seg, "e2"))

    # VOUT bus (e3): exits U1 VOUT_R right then up, feeds C3/C4/R1 tops
    for seg in [
        (395,380, 485,380),   # VOUT_L ↔ VOUT_R internal
        (485,380, 500,380),   # exit right
        (500,380, 500,235),   # up to VOUT bus level
        (500,235, 660,235),   # VOUT bus main
        (540,265, 540,235),   # C3 pin1 → bus
        (600,265, 600,235),   # C4 pin1 → bus
        (580,360, 580,235),   # R1 pin1 → bus
    ]:
        rows.append(line_rec(*seg, "e3"))

    # FB voltage divider (e4): U1 FB → R1 pin2 / R2 pin1 junction
    for seg in [
        (485,370, 490,370),   # FB exits right (avoids VOUT_R at y=380)
        (490,370, 490,400),   # drops down
        (490,400, 580,400),   # to R1 pin2
        (580,400, 580,420),   # R1pin2 → R2pin1
    ]:
        rows.append(line_rec(*seg, "e4"))

    # GND bus (e5): all grounds collected at y=480
    for seg in [
        (165,480, 680,480),   # GND bus main
        (270,305, 270,480),   # C1 pin2
        (340,305, 340,480),   # C2 pin2
        (395,370, 380,370),   # U1 GND exits left (avoids VOUT_L at y=380)
        (380,370, 380,480),   # U1 GND drops
        (540,305, 540,480),   # C3 pin2
        (600,305, 600,480),   # C4 pin2
        (580,460, 580,480),   # R2 pin2
        (485,340, 470,340),   # U1 EP exits left
        (470,340, 470,480),   # U1 EP drops to GND
    ]:
        rows.append(line_rec(*seg, "e5"))

    # ── Components ───────────────────────────────────────────────────────────
    # ELE_PLACEHOLDER for entire component section
    rows.append(ele_ph("COMPONENT", 152, 1))

    # U1: TPS82130 at (440,360) rot=0
    u1_rows = make_component(
        "TPS82130SILR.1", 440, 360, 0, 168,
        U1_SYM, U1_DEV,
        "U1", None,
        405, 330, 405, 400,
        38, 2, 47, 68, 70, 71, 72
    )
    rows.append(u1_rows[0])         # COMPONENT record
    rows.append(ele_ph("ATTR", 540, 2))  # ELE_PLACEHOLDER for ATTRs (first comp only)
    rows.extend(u1_rows[1:])        # 9 ATTRs

    # C1: 10µF/25V input cap at (270,285) rot=90
    rows.extend(make_component(
        "TCC0603X5R106K250CT.1", 270, 285, 90, 170,
        CAP_SYM, CAP_DEV,
        "C1", "10µF/25V",
        284, 268, 284, 280,
        15, 2, 24, 32, 34, 35, 36
    ))

    # C2: 100nF input cap at (340,285) rot=90
    rows.extend(make_component(
        "TCC0603X5R106K250CT.1", 340, 285, 90, 172,
        CAP_SYM, CAP_DEV,
        "C2", "100nF",
        354, 268, 354, 280,
        15, 2, 24, 32, 34, 35, 36
    ))

    # C3: 22µF/10V output cap at (540,285) rot=90
    rows.extend(make_component(
        "TCC0603X5R106K250CT.1", 540, 285, 90, 174,
        CAP_SYM, CAP_DEV,
        "C3", "22µF/10V",
        554, 268, 554, 280,
        15, 2, 24, 32, 34, 35, 36
    ))

    # C4: 100nF output cap at (600,285) rot=90
    rows.extend(make_component(
        "TCC0603X5R106K250CT.1", 600, 285, 90, 176,
        CAP_SYM, CAP_DEV,
        "C4", "100nF",
        614, 268, 614, 280,
        15, 2, 24, 32, 34, 35, 36
    ))

    # R3: 100kΩ EN pull-up at (310,315) rot=90
    rows.extend(make_component(
        "RC0201FR-07100KL.1", 310, 315, 90, 178,
        RES_SYM, RES_DEV,
        "R3", "100kΩ",
        324, 298, 324, 310,
        9, 2, 18, 29, 31, 32, 33
    ))

    # R1: 750kΩ feedback top at (580,380) rot=90
    rows.extend(make_component(
        "RC0201FR-07100KL.1", 580, 380, 90, 180,
        RES_SYM, RES_DEV,
        "R1", "750kΩ",
        594, 363, 594, 375,
        9, 2, 18, 29, 31, 32, 33
    ))

    # R2: 100kΩ feedback bottom at (580,440) rot=90
    rows.extend(make_component(
        "RC0201FR-07100KL.1", 580, 440, 90, 182,
        RES_SYM, RES_DEV,
        "R2", "100kΩ",
        594, 423, 594, 435,
        9, 2, 18, 29, 31, 32, 33
    ))

    return rows


def main():
    # Read lines 1-252 from template (all DEVICE/SYMBOL/FOOTPRINT sections)
    with open(TEMPLATE, encoding="utf-8") as f:
        template_lines = f.readlines()
    header_lines = template_lines[:252]  # lines 1-252 (0-indexed: 0-251)

    # Build new SCH+SCH_PAGE records
    _t[0] = 0  # reset counter
    sch_rows = build_sch_section()

    # Combine
    epru_lines = [l.rstrip("\n") for l in header_lines] + sch_rows

    epru_content = "\n".join(epru_lines) + "\n"

    # Package as .epro2 (ZIP)
    project_json = json.dumps({
        "title": "TPS82130_12V_5V_2A",
        "cbb_project": False,
        "editorVersion": "3.2.121",
        "introduction": "",
        "description": "TPS82130 12V input to 5V/2A output buck converter",
        "tags": "[]"
    }, ensure_ascii=False, indent=2)

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("project2.json", project_json)
        zf.writestr("TPS82130_12V_5V_2A.epru", epru_content)
    buf.seek(0)

    with open(OUT_EPRO2, "wb") as f:
        f.write(buf.read())

    print(f"✓  Written: {OUT_EPRO2}")
    print(f"   EPRU lines: {len(epru_lines)}")
    print("   Import: JLCEDA Professional → 文件 → 打开 → 选择此 .epro2 文件")


if __name__ == "__main__":
    main()
