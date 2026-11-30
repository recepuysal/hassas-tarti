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

# ---- yerlesim (kart koordinati mm, aci derece): pcb_yer.py ----
import sys; sys.path.insert(0, D)
from pcb_yer import YER, KILITLI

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
    if ref in KILITLI:
        fp.SetLocked(True)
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
