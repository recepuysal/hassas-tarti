"""Hassas Tarti - otomatik yol (Freerouting) + GND/GNDA dokumu.
KiCad'in kendi Python'u ile:  "C:\\Program Files\\KiCad\\10.0\\bin\\python.exe" oto_yol.py [--sadece-dsn]
Girdi: tarti.kicad_pcb (pcb_uret.py ciktisi, yolsuz). Cikti: ayni dosya, yollu + dokumlu.
Adimlar: DSN disa aktar -> guc netleri icin genis sinif ekle -> Freerouting (Java 25) -> SES ice aktar
-> iki katta dokum: analog bolgede GNDA, geri kalan GND (aralarinda bosluk) -> doldur -> kaydet.
Ortam: FREEROUTING_JAR, JAVA (yoksa asagidaki varsayilanlar).
"""
import os, re, subprocess, sys
import pcbnew

D = os.path.dirname(os.path.abspath(__file__))
PCB = os.path.join(D, "tarti.kicad_pcb")
DSN, SES = os.path.join(D, "tarti.dsn"), os.path.join(D, "tarti.ses")
JAVA = os.environ.get("JAVA", r"C:\Users\Monster\Tools\jdk-25.0.5.1+2-jre\bin\java.exe")
JAR = os.environ.get("FREEROUTING_JAR", r"C:\Users\Monster\Tools\freerouting\freerouting-2.5.0.jar")
OX, OY, W, H = 100.0, 100.0, 80.0, 50.0
mm = pcbnew.FromMM

# yol genislikleri (mm). Sinyal 0,2 (0,65 mm adimli pinlerde daralma olmasin); guc 0,4; pil hatti 0,3 (INA219 SOT-23-8 0,65 mm adim)
SINIFLAR = {
    "Guc": (0.40, ["VBUS", "VSYS", "+3V3", "+3V3A", "+3V3D", "GND", "GNDA", "EXC_P"]),
    "Pil": (0.30, ["VBAT", "VBAT_PIL"]),
}
# analog toprak bolgesi (kart koordinati): AD7193, LP2985, giris filtresi, kristal
GNDA_BOLGE = (7.5, 7.0, 41.0, 33.0)
ARALIK = 0.6

# her calismada yolsuz kartla basla: once pcb_uret.py (yerlesim) yeniden calisir
subprocess.run([sys.executable, os.path.join(D, "pcb_uret.py")], cwd=D, check=True)
board = pcbnew.LoadBoard(PCB)
import shutil
YOLSUZ = os.path.join(D, "tarti_yolsuz.kicad_pcb")
shutil.copy(PCB, YOLSUZ)          # her deneme yolsuz karttan baslar

ds = board.GetDesignSettings()
ds.SetCopperLayerCount(2)
nc = ds.m_NetSettings.GetDefaultNetclass()
ds.m_TrackMinWidth = mm(0.15)
nc.SetTrackWidth(mm(0.2)); nc.SetClearance(mm(0.2)); nc.SetViaDiameter(mm(0.6)); nc.SetViaDrill(mm(0.3))

# kart kenari boyunca yol/via yasagi (Freerouting kenar boslugunu bilmez; DRC kenar boslugu 0,5 mm)
V = lambda x, y: pcbnew.VECTOR2I(mm(OX + x), mm(OY + y))
KENAR = 0.6
yasaklar = []
for a, b, c, d in [(0, 0, W, KENAR), (0, H - KENAR, W, H), (0, 0, KENAR, H), (W - KENAR, 0, W, H),
                   (0, 0, 3.2, 3.2), (W - 3.2, 0, W, 3.2), (0, H - 3.2, 3.2, H), (W - 3.2, H - 3.2, W, H)]:
    z = pcbnew.ZONE(board); z.SetIsRuleArea(True); z.SetLayerSet(pcbnew.LSET.AllCuMask())
    z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True); z.SetDoNotAllowZoneFills(False); z.SetDoNotAllowPads(False)
    z.SetDoNotAllowFootprints(False)
    o = z.Outline(); o.NewOutline()
    for x, y in [(a, b), (c, b), (c, d), (a, d)]:
        o.Append(V(x, y))
    board.Add(z); yasaklar.append(z)

# ---- DSN ----
if not pcbnew.ExportSpecctraDSN(board, DSN):
    sys.exit("DSN disa aktarilamadi")
s = open(DSN, encoding="utf-8").read()
um = lambda v: f"{v * 1000:.0f}"   # DSN birimi um (resolution um)
for ad, (gen, netler) in SINIFLAR.items():
    var = [n for n in netler if re.search(r'\(net "?%s"?\s' % re.escape(n), s)]
    for n in var:   # varsayilan siniftan cikar
        s = re.sub(r'(\(class kicad_default[^()]*?)\s"?%s"?(?=[\s)])' % re.escape(n), r"\1", s, count=1)
    blok = (f'    (class {ad} ' + " ".join(f'"{n}"' for n in var) +
            f'\n      (circuit (use_via "Via[0-1]_600:300_um"))\n      (rule (width {um(gen)}) (clearance 200))\n    )\n')
    s = s.replace("  (wiring", blok + "  (wiring", 1) if "(class kicad_default" not in s else \
        re.sub(r"(\n\s*\(class kicad_default)", "\n" + blok.rstrip("\n") + r"\1", s, count=1)
open(DSN, "w", encoding="utf-8").write(s)
print("DSN:", DSN)
if "--sadece-dsn" in sys.argv:
    sys.exit(0)

# ---- Freerouting ----
# Sonuc her calismada degisir ve Freerouting'in "0 unrouted" raporu her zaman dogru degil:
# SES'i yolsuz karta aktarip KiCad'in kendi baglanti sayimiyla say; eksik varsa 3 kereye kadar tekrar, en iyisini tut.
def yol_dene():
    if os.path.exists(SES):
        os.remove(SES)
    subprocess.run([JAVA, "-jar", JAR, "-de", DSN, "-do", SES, "-mp", "100", "--gui.enabled=false"],
                   capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=1800)
    if not os.path.exists(SES):
        return None, 10 ** 6
    b = pcbnew.LoadBoard(YOLSUZ)
    if not pcbnew.ImportSpecctraSES(b, SES):
        return None, 10 ** 6
    b.BuildConnectivity()
    return b, b.GetConnectivity().GetUnconnectedCount(False)
en_iyi = (None, 10 ** 6)
for deneme in range(3):
    b, acik = yol_dene()
    print(f"Freerouting deneme {deneme + 1}: {acik} acik baglanti")
    if acik < en_iyi[1]:
        en_iyi = (b, acik)
    if acik == 0:
        break
if en_iyi[0] is None:
    sys.exit("Freerouting sonucu alinamadi")
board = en_iyi[0]
os.remove(YOLSUZ)
ds = board.GetDesignSettings(); ds.m_TrackMinWidth = mm(0.15)
# Freerouting pin yakininda yolu 0,1-0,15 mm'ye daraltir -> 0,2'ye genislet (DRC sonra kontrol eder)
DAR = []
for t in board.GetTracks():
    if t.GetClass() == "PCB_TRACK" and t.GetWidth() < mm(0.2):
        DAR.append((t, t.GetWidth())); t.SetWidth(mm(0.2))
# kullanici stili: koseler yay (R 1,5 mm'ye kadar, bosluk denetimli) - dokumden once
sys.path.insert(0, D)
from yuvarlat import yuvarlat
print("yay: %d kose yuvarlatildi, %d kose bosluk icin atlandi" % yuvarlat(board))

# termal ped + ped alti vialari olan entegreler dokume tam baglansin (TP4056 EP, ESP32 GND ped)
for ref in ("U2", "U4", "J6"):   # J6 GND pini: termal kollari yollarla tikaniyordu
    board.FindFootprintByReference(ref).SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
# ---- dokum: GNDA bolgesi + geri kalani GND, iki katta ----
def bolge(net, kat, dis, delik=None, oncelik=0):
    z = pcbnew.ZONE(board)
    z.SetLayer(kat); z.SetNet(board.FindNet(net)); z.SetAssignedPriority(oncelik)
    z.SetLocalClearance(mm(0.3)); z.SetMinThickness(mm(0.25))
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THT_THERMAL)   # SMD ped tam, THT termal
    z.SetThermalReliefGap(mm(0.3)); z.SetThermalReliefSpokeWidth(mm(0.4))
    o = z.Outline(); o.NewOutline()
    for x, y in dis:
        o.Append(V(x, y))
    if delik:
        o.NewHole()
        for x, y in delik:
            o.Append(mm(OX + x), mm(OY + y), 0, 0)
    board.Add(z)
x0, y0, x1, y1 = GNDA_BOLGE
kare = lambda a, b, c, d: [(a, b), (c, b), (c, d), (a, d)]
for kat in (pcbnew.F_Cu, pcbnew.B_Cu):
    bolge("GNDA", kat, kare(x0, y0, x1, y1), oncelik=1)
    bolge("GND", kat, kare(0.3, 0.3, W - 0.3, H - 0.3),
          delik=kare(x0 - ARALIK, y0 - ARALIK, x1 + ARALIK, y1 + ARALIK))
pcbnew.ZONE_FILLER(board).Fill(board.Zones())

# dikis vialari: iki kattaki ayni net dokumunu baglar (GNDA alt kat yalniz bununla baglanir)
import math
def dikis(net, adim):
    zs = [z for z in board.Zones() if z.GetNetname() == net and not z.GetIsRuleArea()]
    dolu = {z.GetLayer(): z.GetFilledPolysList(z.GetLayer()) for z in zs}
    if len(dolu) < 2:
        return 0
    n, R = 0, 0.65   # via 0,6 -> yaricap 0,3 + 0,35 pay
    delikler = [p.GetPosition() for fp in board.GetFootprints() for p in fp.Pads() if p.HasHole()] +                [t.GetPosition() for t in board.GetTracks() if t.GetClass() == "PCB_VIA"]
    y = 1.5
    while y < H - 1.5:
        x = 1.5
        while x < W - 1.5:
            nok = [V(x, y)] + [V(x + R * math.cos(a * math.pi / 4), y + R * math.sin(a * math.pi / 4)) for a in range(8)]
            uzak = all((d.x - V(x, y).x) ** 2 + (d.y - V(x, y).y) ** 2 > mm(1.0) ** 2 for d in delikler)
            if uzak and all(all(pl.Contains(p) for p in nok) for pl in dolu.values()):
                v = pcbnew.PCB_VIA(board); v.SetPosition(V(x, y)); v.SetWidth(mm(0.6)); v.SetDrill(mm(0.3))
                v.SetNet(board.FindNet(net)); board.Add(v); n += 1
            x += adim
        y += adim
    return n
print("dikis via: GNDA", dikis("GNDA", 3.0), "GND", dikis("GND", 5.0))
pcbnew.ZONE_FILLER(board).Fill(board.Zones())
pcbnew.SaveBoard(PCB, board)

# genisletme komsu pine bosluk ihlali yaptiysa adim adim geri al: 0,2 -> 0,15 -> Freerouting'in genisligi
# (DRC raporundaki uuid ile yol eslesir). JLCPCB 2 kat min yol 0,127 mm; proje kurali min 0,15 mm.
import json, glob
kcli = sorted(glob.glob(os.path.join(os.environ.get("ProgramFiles", "C:/Program Files"), "KiCad", "*", "bin", "kicad-cli.exe")))[-1]
rapor = os.path.join(D, "drc_oto.json")
dar = {t.m_Uuid.AsString(): (t, w) for t, w in DAR}
geri = set()
for _ in range(3):
    subprocess.run([kcli, "pcb", "drc", "--format", "json", "-o", rapor, PCB], capture_output=True)
    ihlal = [it["uuid"] for v in json.load(open(rapor, encoding="utf-8"))["violations"]
             if v["type"] == "clearance" for it in v["items"] if it.get("uuid") in dar]
    if not ihlal:
        break
    for u in set(ihlal):
        t, w0 = dar[u]
        t.SetWidth(mm(0.15) if t.GetWidth() > mm(0.15) else w0); geri.add(u)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pcbnew.SaveBoard(PCB, board)
os.remove(rapor)
print(f"daraltilmis {len(DAR)} parca 0,2 mm'ye genisletildi, {len(geri)} tanesi bosluk icin inceltildi")
print(f"{len(board.GetTracks())} yol/via, {board.GetAreaCount()} dokum -> tarti.kicad_pcb")
