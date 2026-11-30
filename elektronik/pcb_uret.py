"""Hassas Tarti - PCB yerlesim taslagi (KiCad pcbnew API).
KiCad'in kendi Python'u ile calistir:
  "C:\\Program Files\\KiCad\\10.0\\bin\\python.exe" pcb_uret.py
Girdi: tarti.net (kicad-cli sch export netlist). Cikti: tarti.kicad_pcb
Kart 80 x 50 mm, R3, 4x M3 (koseden 4 mm). Ust kenar = arka duvar (USB/anten tarafi),
alt kenar = yuk hucresi tarafi, sol = ekran seridi tarafi, sag = USB-C karti tarafi.
Yollar CIZILMEZ (yerlesim + hava telleri). Yerlesim elle iyilestirilecek.
"""
import os, re, glob
import pcbnew

D = os.path.dirname(os.path.abspath(__file__))
FPDIR = sorted(glob.glob(r"C:\Program Files\KiCad\*\share\kicad\footprints"))[-1]
W, H, R = 80.0, 50.0, 3.0
OX, OY = 100.0, 100.0          # kartin sol ust kosesi (KiCad koordinati)

# ---- netlist ----
s = open(os.path.join(D, "tarti.net"), encoding="utf-8").read()
comps = {}
for m in re.finditer(r'\(comp\s*\(ref "([^"]+)"\)\s*\(value "([^"]*)"\)\s*\(footprint "([^"]*)"\)', s):
    comps[m.group(1)] = (m.group(2), m.group(3))
pinnet = {}
ns = s[s.find("(nets"):]
for blk in re.split(r"\(net\s*\(code", ns)[1:]:
    name = re.search(r'\(name "([^"]*)"\)', blk).group(1).lstrip("/")
    for r_, p_ in re.findall(r'\(ref "([^"]+)"\)\s*\(pin "([^"]+)"\)', blk):
        pinnet[(r_, p_)] = name

# ---- yerlesim (kart koordinati mm, aci derece) ----
YER = {
    # islemci: modul govdesi ust kenara dayali (y 0..25.5); anten bolgesi (ust ~5 mm, genislik 48 mm) bakirsiz/parcasiz
    "U4": (62, 12.1, 0), "C8": (73.5, 15, 90), "C9": (76.5, 15, 90), "R6": (73.5, 19, 90), "C7": (76.5, 19, 90),
    "SW1": (40, 11.5, 0), "SW2": (40, 18.5, 0), "D2": (47, 10, 0), "R7": (50, 10, 90),
    "BZ1": (43, 28, 0), "D3": (50.5, 23, 90), "Q3": (50.5, 30, 0), "R17": (50.5, 34, 90),
    # guc (sag alt)
    "J1": (75, 32, 90), "U1": (69.5, 29.5, 0), "D1": (69.5, 35, 90), "Q1": (64, 35.5, 0), "U2": (62.3, 30, 0), "U3": (56, 30, 0),
    "J2": (63, 45.5, 0),
    # pil akim olcer: INA219 U3-Q1 arasinda, shunt pil soketinin yaninda (kisa, kalin yol)
    # pil NTC + sarj izni (buzzer alti bosluk)
    "Q4": (43, 36.5, 0), "R20": (47.5, 36.5, 90), "R21": (42, 41.5, 0), "C20": (46, 41.5, 0),
    "U7": (57, 35.5, 0), "C19": (60.4, 35.5, 90), "RS1": (55, 46.5, 0), "R18": (47.2, 46.5, 90), "R19": (49.4, 46.5, 90),
    # olcum (sol alt, yuk hucresi tarafi)
    "J3": (23, 45.5, 0), "U5": (23, 32, 90), "Y1": (23, 23.5, 0), "C11": (15, 27, 90), "C12": (31, 27, 90),
    "FB2": (17, 39.5, 90), "FB3": (20, 39.5, 90), "R8": (23, 39.5, 90), "R9": (26, 39.5, 90), "C10": (29, 39.5, 90),
    "U6": (35, 29, 0), "C15": (33, 34, 90), "C16": (36, 34, 90), "C17": (39, 35, 90), "C18": (31, 31, 90),
    "Q2": (34, 40, 0), "R11": (38, 40, 90), "R13": (35, 24.5, 90),
    "FB1": (12, 31, 90), "C13": (12, 34.5, 90), "C14": (12, 38, 90), "R10": (15, 34.5, 90), "NT1": (38, 46, 0),
    # konnektorler
    "J4": (10.5, 18, 90), "J5": (20, 4.5, 0), "J6": (29.5, 4.5, 0),
}
GUC_PASIF = ["C1", "C2", "R1", "R2", "R3", "C3", "C4", "C5", "R4", "R5", "C6", "R16", "R14", "R15"]
for i, ref in enumerate(GUC_PASIF):
    YER[ref] = (51.5 + (i % 7) * 3.0, 39.5 + (i // 7) * 2.6, 0)

DELIKLER = [(4, 4), (W - 4, 9), (4, H - 4), (W - 4, H - 4)]   # kart koordinati; tarti.py PCB_DELIKLER ile esles
mm = pcbnew.FromMM
V = lambda x, y: pcbnew.VECTOR2I(mm(OX + x), mm(OY + y))

board = pcbnew.BOARD()
board.SetCopperLayerCount(2)
board.GetDesignSettings().m_MinThroughDrill = mm(0.2)   # ESP32 termal vialari 0,2 mm (JLCPCB yapabiliyor)

# kenar (yuvarlatilmis dikdortgen)
def cizgi(a, b):
    sh = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_SEGMENT)
    sh.SetLayer(pcbnew.Edge_Cuts); sh.SetWidth(mm(0.1)); sh.SetStart(V(*a)); sh.SetEnd(V(*b)); board.Add(sh)

def yay(bas, orta, son):
    sh = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_ARC)
    sh.SetLayer(pcbnew.Edge_Cuts); sh.SetWidth(mm(0.1)); sh.SetArcGeometry(V(*bas), V(*orta), V(*son)); board.Add(sh)

k = R * (1 - 0.7071068)
cizgi((R, 0), (W - R, 0)); cizgi((W, R), (W, H - R)); cizgi((W - R, H), (R, H)); cizgi((0, H - R), (0, R))
yay((W - R, 0), (W - k, k), (W, R)); yay((W, H - R), (W - k, H - k), (W - R, H))
yay((R, H), (k, H - k), (0, H - R)); yay((0, R), (k, k), (R, 0))

# netler
netler = {}
for n in sorted(set(pinnet.values())):
    ni = pcbnew.NETINFO_ITEM(board, n); board.Add(ni); netler[n] = ni

def fp_yukle(fpid):
    lib, name = fpid.split(":")
    return pcbnew.FootprintLoad(os.path.join(FPDIR, lib + ".pretty"), name)

eksik = []
for ref, (val, fpid) in sorted(comps.items()):
    if ref.startswith("#") or not fpid:
        continue
    fp = fp_yukle(fpid)
    if fp is None:
        eksik.append(f"{ref}: {fpid}"); continue
    fp.SetReference(ref); fp.SetValue(val)
    x, y, a = YER.get(ref, (85, 5 + len(eksik) * 4, 0))   # yeri tanimsizsa kartin disina
    if ref not in YER:
        eksik.append(f"{ref}: yer tanimli degil")
    fp.SetPosition(V(x, y)); fp.SetOrientationDegrees(a)
    if fpid.endswith("SOT-23-8"):   # 0,65 mm adim: pedler arasi 0,15 mm (JLCPCB min 0,127) -> yerel aciklik
        fp.SetLocalClearance(mm(0.15))
    for pad in fp.Pads():
        n = pinnet.get((ref, pad.GetNumber()))
        if n:
            pad.SetNet(netler[n])
    board.Add(fp)

# M3 montaj delikleri
# sag ust delik anten bolgesinden cikmak icin 9 mm asagida (kasa bosu tarti.py ile ayni)
for (x, y) in DELIKLER:
    fp = fp_yukle("MountingHole:MountingHole_3.2mm_M3")
    fp.SetReference(f"H{len([1 for f in board.GetFootprints() if f.GetReference().startswith('H')]) + 1}")
    fp.SetPosition(V(x, y)); board.Add(fp)

# baslik yazisi (arka serigrafi)
t = pcbnew.PCB_TEXT(board)
t.SetText("HASSAS TARTI v1"); t.SetLayer(pcbnew.B_SilkS); t.SetPosition(V(W / 2, H / 2))
t.SetTextSize(pcbnew.VECTOR2I(mm(2), mm(2))); t.SetMirrored(True); board.Add(t)

cikti = os.path.join(D, "tarti.kicad_pcb")
pcbnew.SaveBoard(cikti, board)
print(f"{len(comps)} bilesen, {len(netler)} net -> tarti.kicad_pcb")
if eksik:
    print("UYARI:", "; ".join(eksik))
