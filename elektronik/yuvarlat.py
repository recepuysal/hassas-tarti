"""Yol koselerini yay (arc) ile yuvarlatir - kullanici stili ("smooth" yollar).
oto_yol.py dokumden ONCE cagirir: yuvarlat(board). Tek basina deneme (KiCad Python):  python yuvarlat.py girdi.kicad_pcb cikti.kicad_pcb
Kural: ayni kat + ayni net, ucunda tam iki yol bulunan, ped/via olmayan kose. Kesim d = R*tan(teta/2) <= her parcanin
yarisi (komsu koseyle cakismaz). Yay baska nete bosluk birakmiyorsa eklenir; birakmiyorsa kose oldugu gibi kalir.
Hicbir yol silinmez (yuklu kartta Remove sorunlu): yalniz parca uclari kisaltilir ve yay eklenir.
"""
import math
import pcbnew

mm = pcbnew.FromMM
R_HEDEF = 1.5     # mm, hedef yay yaricapi
BOSLUK = 0.2      # mm, diger netlere en az bosluk (netclass ile ayni)


def _anahtar(p):
    return (int(round(p.x / 1000)), int(round(p.y / 1000)))   # 1 um izgara


def yuvarlat(board, r_hedef=R_HEDEF, bosluk=BOSLUK):
    yollar = [t for t in board.GetTracks() if t.GetClass() == "PCB_TRACK"]
    vialar = [t for t in board.GetTracks() if t.GetClass() == "PCB_VIA"]
    pedler = [p for fp in board.GetFootprints() for p in fp.Pads()]
    uclar = {}   # (kat, net, nokta) -> [(yol, hangi uc)]
    for t in yollar:
        for uc, p in ((0, t.GetStart()), (1, t.GetEnd())):
            uclar.setdefault((t.GetLayer(), t.GetNetCode(), _anahtar(p)), []).append((t, uc))
    via_nok = {_anahtar(v.GetPosition()) for v in vialar}
    kullanildi = set()   # bir yolun her ucu bir kez kisaltilir; uzunluk hesabi ilk (orijinal) boydan
    boy0 = {id(t): (t.GetStart() - t.GetEnd()).EuclideanNorm() for t in yollar}
    eklenen = atlanan = 0
    yaylar = []
    for (kat, net, nk), lst in uclar.items():
        if len(lst) != 2 or nk in via_nok:
            continue
        (a, ua), (b, ub) = lst
        if a is b or a.GetWidth() != b.GetWidth():
            continue
        P = a.GetStart() if ua == 0 else a.GetEnd()
        A = a.GetEnd() if ua == 0 else a.GetStart()     # a'nin uzak ucu
        B = b.GetEnd() if ub == 0 else b.GetStart()
        if any(p.IsOnLayer(kat) and p.HitTest(P) for p in pedler):
            continue
        # ucta baska yol ortasi (T birlesimi) varsa dokunma
        if any(t is not a and t is not b and t.GetLayer() == kat and t.GetNetCode() == net and t.HitTest(P, 0)
               for t in yollar):
            continue
        ax, ay = A.x - P.x, A.y - P.y; bx, by = B.x - P.x, B.y - P.y
        la, lb = math.hypot(ax, ay), math.hypot(bx, by)
        if la < 1 or lb < 1:
            continue
        u1 = (ax / la, ay / la); u2 = (bx / lb, by / lb)
        cosf = max(-1.0, min(1.0, u1[0] * u2[0] + u1[1] * u2[1]))
        fi = math.acos(cosf)                  # ic aci
        teta = math.pi - fi                   # sapma acisi
        if teta < math.radians(5) or fi < math.radians(60):   # neredeyse duz ya da dar aci: dokunma
            continue
        t2 = math.tan(teta / 2)
        dmax = 0.45 * min(boy0[id(a)], boy0[id(b)])   # her parcadan en az %10 kalsin (sifir boy yol olmasin)
        R = min(mm(r_hedef), dmax / t2)
        d = R * t2
        if d < mm(0.05):
            continue
        T1 = (P.x + u1[0] * d, P.y + u1[1] * d); T2 = (P.x + u2[0] * d, P.y + u2[1] * d)
        bis = (u1[0] + u2[0], u1[1] + u2[1]); lbis = math.hypot(*bis)
        bis = (bis[0] / lbis, bis[1] / lbis)
        k = R / math.cos(teta / 2) - R        # koseden yay ortasina
        M = (P.x + bis[0] * k, P.y + bis[1] * k)
        arc = pcbnew.PCB_ARC(board)
        arc.SetStart(pcbnew.VECTOR2I(int(T1[0]), int(T1[1])))
        arc.SetMid(pcbnew.VECTOR2I(int(M[0]), int(M[1])))
        arc.SetEnd(pcbnew.VECTOR2I(int(T2[0]), int(T2[1])))
        arc.SetWidth(a.GetWidth()); arc.SetLayer(kat); arc.SetNetCode(net)
        # bosluk denetimi: yay, koseyi olusturan parcalarin ic tarafinda; o bolgedeki diger net bakirina bak
        sekil = arc.GetEffectiveShape(kat)
        kutu = arc.GetBoundingBox(); kutu.Inflate(mm(1.0))
        cakisma = False
        for o in yollar + vialar + yaylar:
            if o.GetNetCode() == net or not o.IsOnLayer(kat) or not kutu.Intersects(o.GetBoundingBox()):
                continue
            if sekil.Collide(o.GetEffectiveShape(kat), mm(bosluk) - 1):
                cakisma = True; break
        if not cakisma:
            for p in pedler:
                if p.GetNetCode() == net or not p.IsOnLayer(kat) or not kutu.Intersects(p.GetBoundingBox()):
                    continue
                if sekil.Collide(p.GetEffectiveShape(kat), mm(bosluk) - 1):
                    cakisma = True; break
        if cakisma:
            atlanan += 1
            continue
        # parca uclarini teget noktalarina cek, yayi ekle
        for t, uc, T in ((a, ua, T1), (b, ub, T2)):
            v = pcbnew.VECTOR2I(int(T[0]), int(T[1]))
            t.SetStart(v) if uc == 0 else t.SetEnd(v)
        board.Add(arc)
        yaylar.append(arc)
        eklenen += 1
    return eklenen, atlanan


if __name__ == "__main__":
    import sys
    b = pcbnew.LoadBoard(sys.argv[1])
    e, a = yuvarlat(b)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    pcbnew.SaveBoard(sys.argv[2], b)
    print(f"{e} kose yuvarlatildi, {a} kose bosluk icin atlandi")
