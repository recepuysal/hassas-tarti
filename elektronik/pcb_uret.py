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
from pcb_yer import YER, KILITLI, ETIKET, PIN_ETIKET, BUTON_ADI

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

# serigrafi: yalniz kucuk referans (or. Q1); deger ve diger yazilar gizli
def etiket(fp):
    r = fp.Reference(); r.SetTextSize(pcbnew.VECTOR2I(mm(0.8), mm(0.8))); r.SetTextThickness(mm(0.12))
    fp.Value().SetVisible(False)
    for it in fp.GraphicalItems():
        if isinstance(it, pcbnew.PCB_TEXT) and it.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS) and it.GetText() not in ("${REFERENCE}", "+"):
            it.SetVisible(False)

# KiCad 10 kutuphanesi SOIC-8-1EP EP2.41x3.3 icin olmayan .step'i gosteriyor; govde ayni (3,9x4,9), yalniz alt ped farkli
MODEL_DUZELT = {"SOIC-8-1EP_3.9x4.9mm_P1.27mm_EP2.41x3.3mm.step": "SOIC-8-1EP_3.9x4.9mm_P1.27mm_EP2.41x3.81mm.step"}
eksik = []
for ref, (val, fpid) in sorted(comps.items()):
    if ref.startswith("#") or not fpid:
        continue
    fp = fp_yukle(fpid)
    if fp is None:
        eksik.append(f"{ref}: {fpid}"); continue
    fp.SetReference(ref); fp.SetValue(val)
    etiket(fp)
    if any(e in m.m_Filename for m in fp.Models() for e in MODEL_DUZELT):   # olmayan 3B dosyasi -> govdesi ayni dosya
        yeni = []
        for m in fp.Models():
            n = pcbnew.FP_3DMODEL(); n.m_Filename = m.m_Filename
            for e, y in MODEL_DUZELT.items():
                n.m_Filename = n.m_Filename.replace(e, y)
            n.m_Scale, n.m_Rotation, n.m_Offset, n.m_Show, n.m_Opacity = m.m_Scale, m.m_Rotation, m.m_Offset, m.m_Show, m.m_Opacity
            yeni.append(n)
        fp.Models().clear()
        for n in yeni:
            fp.Add3DModel(n)
    for pd in fp.Pads():   # termal via delikleri 0,2 -> 0,3 mm (JLCPCB 2 katman en kucuk delik 0,3 mm, ek ucretsiz)
        if pd.GetAttribute() == pcbnew.PAD_ATTRIB_PTH and pd.GetDrillSize().x < pcbnew.FromMM(0.3):
            pd.SetDrillSize(pcbnew.VECTOR2I(mm(0.3), mm(0.3)))
            try:
                pd.SetSize(pcbnew.VECTOR2I(mm(0.6), mm(0.6)))
            except TypeError:   # KiCad 9+: katman basina padstack
                pd.SetSize(pcbnew.F_Cu, pcbnew.VECTOR2I(mm(0.6), mm(0.6)))
    x, y, a = YER.get(ref, (85, 5 + len(eksik) * 4, 0))   # yeri tanimsizsa kartin disina
    if ref not in YER:
        eksik.append(f"{ref}: yer tanimli degil")
    fp.SetPosition(V(x, y)); fp.SetOrientationDegrees(a)
    if ref in ETIKET:
        fp.Reference().SetPosition(V(*ETIKET[ref])); fp.Reference().SetTextAngleDegrees(0)
    if ref in KILITLI:
        fp.SetLocked(True)
    if fpid.endswith("SOT-23-8"):   # 0,65 mm adim: pedler arasi 0,15 mm (JLCPCB min 0,127) -> yerel aciklik
        fp.SetLocalClearance(mm(0.15))
    for pad in fp.Pads():
        n = pinnet.get((ref, pad.GetNumber()))
        if n:
            pad.SetNet(netler[n])
    board.Add(fp)

# pin etiketleri: konnektor govdesinin onunde, her pin hizasinda kutu + yazi (F.Silkscreen)
PE_KUTU, PE_YAZI, PE_KAL = 1.5, 0.85, 0.13     # serit derinligi, yazi boyu, cizgi
def sk_cizgi(a, b):
    sh = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_SEGMENT)
    sh.SetLayer(pcbnew.F_SilkS); sh.SetWidth(mm(0.12)); sh.SetStart(a); sh.SetEnd(b); board.Add(sh)
for ref, (yon, adlar, isim) in PIN_ETIKET.items():
    fp = board.FindFootprintByReference(ref)
    cy = fp.GetCourtyard(pcbnew.F_CrtYd).BBox()
    pedler = {p.GetNumber(): p.GetPosition() for p in fp.Pads()}
    yatay = yon in ("alt", "ust")              # pinler yatay sirada -> kutular yan yana
    adim = (pedler["2"] - pedler["1"]).EuclideanNorm()   # konnektor pin adimi (XH 2,5 mm)
    if yon == "alt":  k0, k1 = cy.GetBottom() + mm(0.1), cy.GetBottom() + mm(0.1 + PE_KUTU)
    if yon == "ust":  k0, k1 = cy.GetTop() - mm(0.1 + PE_KUTU), cy.GetTop() - mm(0.1)
    if yon == "sag":  k0, k1 = cy.GetRight() + mm(0.1), cy.GetRight() + mm(0.1 + 2.6)
    if yon == "sol":  k0, k1 = cy.GetLeft() - mm(0.1 + 2.6), cy.GetLeft() - mm(0.1)
    for no, ad in adlar.items():
        p = pedler[no]
        if yatay:
            a0, a1 = p.x - adim // 2, p.x + adim // 2
            kose = [pcbnew.VECTOR2I(a0, k0), pcbnew.VECTOR2I(a1, k0), pcbnew.VECTOR2I(a1, k1), pcbnew.VECTOR2I(a0, k1)]
            orta = pcbnew.VECTOR2I(p.x, (k0 + k1) // 2)
        else:
            a0, a1 = p.y - adim // 2, p.y + adim // 2
            kose = [pcbnew.VECTOR2I(k0, a0), pcbnew.VECTOR2I(k1, a0), pcbnew.VECTOR2I(k1, a1), pcbnew.VECTOR2I(k0, a1)]
            orta = pcbnew.VECTOR2I((k0 + k1) // 2, p.y)
        for i in range(4):
            sk_cizgi(kose[i], kose[(i + 1) % 4])
        t = pcbnew.PCB_TEXT(board); t.SetText(ad); t.SetLayer(pcbnew.F_SilkS); t.SetPosition(orta)
        t.SetTextSize(pcbnew.VECTOR2I(mm(0.55 if len(ad) > 2 else 0.7), mm(PE_YAZI))); t.SetTextThickness(mm(PE_KAL))
        t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER); t.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_CENTER)
        board.Add(t)
    # konnektor adi: kutu seridinin otesinde, pinlerin ortasina hizali
    ps = [pedler[n] for n in adlar]
    ox, oy = sum(p.x for p in ps) // len(ps), sum(p.y for p in ps) // len(ps)
    t = pcbnew.PCB_TEXT(board); t.SetText(isim); t.SetLayer(pcbnew.F_SilkS)
    t.SetTextSize(pcbnew.VECTOR2I(mm(0.7), mm(0.9))); t.SetTextThickness(mm(0.15))
    t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER); t.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_CENTER)
    if yon == "alt": t.SetPosition(pcbnew.VECTOR2I(ox, k1 + mm(0.75)))
    if yon == "ust": t.SetPosition(pcbnew.VECTOR2I(ox, k0 - mm(0.75)))
    if yon in ("sag", "sol"):
        t.SetPosition(pcbnew.VECTOR2I(k1 + mm(0.75) if yon == "sag" else k0 - mm(0.75), oy)); t.SetTextAngleDegrees(90)
    board.Add(t)

# buton adlari (RESET / BOOT): referans yazisinin yerine, ayni konumda
for ref, ad in BUTON_ADI.items():
    fp = board.FindFootprintByReference(ref)
    r = fp.Reference(); r.SetVisible(False)
    t = pcbnew.PCB_TEXT(board); t.SetText(ad); t.SetLayer(pcbnew.F_SilkS); t.SetPosition(r.GetPosition())
    t.SetTextSize(pcbnew.VECTOR2I(mm(0.7), mm(0.9))); t.SetTextThickness(mm(0.15))
    t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER); t.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_CENTER)
    board.Add(t)

# M3 montaj delikleri
# sag ust delik anten bolgesinden cikmak icin 9 mm asagida (kasa bosu tarti.py ile ayni)
for (x, y) in DELIKLER:
    fp = fp_yukle("MountingHole:MountingHole_3.2mm_M3")
    fp.SetReference(f"H{len([1 for f in board.GetFootprints() if f.GetReference().startswith('H')]) + 1}")
    fp.Reference().SetVisible(False)
    fp.SetPosition(V(x, y)); board.Add(fp)
    c = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_CIRCLE)   # gorunum: beyaz cember (O6, kart kenarina 1 mm)
    c.SetLayer(pcbnew.F_SilkS); c.SetWidth(mm(0.2)); c.SetCenter(V(x, y)); c.SetEnd(V(x + 3.0, y)); board.Add(c)

# logo: kaynak/Novafab.png (kullanicinin resmi) -> F.Silkscreen dolu cokgen. Acik pikseller = serigrafi.
LOGO_PNG, LOGO_YER, LOGO_EN = os.path.join(D, "kaynak", "Novafab.png"), (19.5, 35.0), 14.0   # merkez, genislik (mm)
def logo_ekle():
    from PIL import Image
    im = Image.open(LOGO_PNG).convert("RGBA")
    zemin = Image.new("RGBA", im.size, (0, 0, 0, 255)); zemin.alpha_composite(im)
    g = zemin.convert("L")
    g = g.crop(g.point(lambda v: 255 if v > 128 else 0).getbbox())
    g = g.resize((g.width * 4, g.height * 4), Image.LANCZOS)    # kenarlar yumusak olsun
    w, h = g.size; px = g.load(); olc = LOGO_EN / w
    x0, y0 = LOGO_YER[0] - LOGO_EN / 2, LOGO_YER[1] - h * olc / 2
    ps = pcbnew.SHAPE_POLY_SET()
    for y in range(h):
        x = 0
        while x < w:
            if px[x, y] > 128:
                bas = x
                while x < w and px[x, y] > 128:
                    x += 1
                o = ps.NewOutline()
                for (a, b) in [(bas, y), (x, y), (x, y + 1), (bas, y + 1)]:
                    ps.Append(mm(OX + x0 + a * olc), mm(OY + y0 + b * olc), o)
            x += 1
    ps.Simplify(); ps.Fracture()
    for k in range(ps.OutlineCount()):
        tek = pcbnew.SHAPE_POLY_SET(); tek.AddOutline(ps.Outline(k))
        s_ = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_POLY); s_.SetLayer(pcbnew.F_SilkS)
        s_.SetPolyShape(tek); s_.SetFilled(True); s_.SetWidth(0); board.Add(s_)
logo_ekle()
# logonun altina kart adi + surum (logoyla orantili: yazi boyu logo yuksekliginin ~%35'i)
KART_ADI = "HASSAS TARTI v1"
_t = pcbnew.PCB_TEXT(board); _t.SetText(KART_ADI); _t.SetLayer(pcbnew.F_SilkS)
_t.SetTextSize(pcbnew.VECTOR2I(mm(1.0), mm(1.2))); _t.SetTextThickness(mm(0.18))
_t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER); _t.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_CENTER)
_t.SetPosition(V(LOGO_YER[0], LOGO_YER[1] + 2.9)); board.Add(_t)

# baslik yazisi (arka serigrafi)
t = pcbnew.PCB_TEXT(board)
t.SetText("HASSAS TARTI v1"); t.SetLayer(pcbnew.B_SilkS); t.SetPosition(V(W / 2, H / 2))
t.SetTextSize(pcbnew.VECTOR2I(mm(2), mm(2))); t.SetMirrored(True); board.Add(t)

cikti = os.path.join(D, "tarti.kicad_pcb")
pcbnew.SaveBoard(cikti, board)
print(f"{len(comps)} bilesen, {len(netler)} net -> tarti.kicad_pcb")
if eksik:
    print("UYARI:", "; ".join(eksik))
