"""Kahve tartisi kasasi - parametrik CadQuery modeli (tek parca ust govde + alt kapak).
Tartma mantigi: ust govdenin tamami tartma yuzeyi. Alt kapak (ayaklar) sabit.
Ikisi arasinda sadece yuk hucresi var; aralarinda her yerde bosluk kalir.
Cikti: ust_govde / alt_kapak / yuk_hucresi / montaj (.step + .stl)
Eksenler: X = uzunluk (152), Y = derinlik (130), Z = yukseklik. Ekran seridi X=0 tarafinda.
"""
import os
import cadquery as cq

OUT = os.path.dirname(os.path.abspath(__file__))

# ---- Ana olculer ----
L, W = 152.0, 130.0
H = 26.0                       # toplam yukseklik (seridin ustu)
SERIT_YUKSEK = 2.0             # ekran seridi ana yuzeyden bu kadar yuksek
SERIT = 34.95                  # ekran seridi genisligi (X)
R_KOSE = 10.0                  # dikey kose yaricapi
DUVAR = 2.4
TAVAN = 2.5                    # ust yuzey kalinligi
ETEK_Z = 1.5                   # ust govdenin alt kenari (masadan + ayak)
KAPAK_T = 3.0                  # alt kapak kalinligi
BOSLUK = 1.0                   # alt kapak <-> govde yan boslugu
AYAK_CAP = 12.0                # alt kapak koselerindeki ayak cebi capi (1 mm derin); 10 -> 12 (1 Ara)

# ---- Yuk hucresi (2 kg tek nokta, 80x12.7x12.7) - KENDI HUCRENI OLC ----
LC_L, LC_W, LC_H = 80.0, 12.7, 12.7
LC_DELIK_UC = (5.0, 20.0)      # delik merkezlerinin uca uzakligi
ALT_TAKOZ = 2.0               # 3 -> 2: hucre 1 mm alcaldi, ust takoz 2,8 -> 3,8 mm (somun altinda 1,2 mm et)
M4 = 5.0                       # kapak -> hucre (alttan M4 havsa, DIN 7991). 4,5 baskida dar geldi (30 Kas test) -> 5,0
M3_INSERT = 4.0                # M3 sicak gomme somun: robotizmo Izmo3872, dis cap 4,5 mm, boy 3 mm -> delik O4,0 (derinlik >= 4)

# ---- Ekran: ST7789 1.47" ----
# GMT147-01M uretici cizimi (goldenmorninglcd.com): PCB 20.96x44x1.2, LCM 19.39x36.28x1.54,
# AA 17.39x32.35 (kart merkezinde), VA 17.79x32.75, 2x O3.5 delik (aralik 16.54, uctan 2.07), 8 pin uc tarafta
PEN_X, PEN_Y = 17.6, 32.55     # pencere: AA < pencere < VA
EK_PCB_X, EK_PCB_Y, EK_PCB_T = 20.96, 44.0, 1.2
MOD_X, MOD_Y = EK_PCB_X + 0.4, EK_PCB_Y + 0.4   # kart cebi / cerceve ici
CAM_X, CAM_Y, CAM_T = 19.39, 36.28, 1.54        # ekran cami (LCM)
CAM_KAYMA = -0.94              # cam merkezi kart merkezinden pin ucuna dogru kayik (pinler -Y tarafinda)
EK_DELIK_ARA, EK_DELIK_UC = 16.54, 2.07         # montaj delikleri (pinlerin karsi ucunda)
EKRAN_DUDAK = 1.7              # cam ustunde kalan plastik (film cebi 0.5 dahil) -> film altinda 0.7 mm
FILM_X, FILM_Y, FILM_T, FILM_R = 24.0, 39.0, 1.0, 3.0   # pencere ustu seffaf PET/akrilik film cebi (su gecirmez, parlak)
PED_KENAR, PED_T, PED_R = 4.0, 0.5, 6.0                 # silikon ped cebi (ana yuzey)
DAMLA_G, DAMLA_D = 0.8, 0.8                             # etek altindaki damlama olugu (genislik, derinlik)
YAZI, YAZI_ALT = "HASSAS TARTI", "2 kg / 0.1 g   v1"         # alt kapak yazisi
EKRAN_Y = W / 2               # ekran ortada
TUS_ARA = 35.0                # ekran merkezi -> tus merkezi
TUS_Y = (EKRAN_Y - TUS_ARA, EKRAN_Y + TUS_ARA)  # bir sagda bir solda
TUS_A = 12.0                   # ustteki parmak cukuru: kavisli kare kenari
TUS_R = 3.0                    # kose yaricapi
TUS_CUKUR = 0.6
TTP_X, TTP_Y = 11.4, 15.4      # TTP223 modul cebi (15x11 + 0.4 tolerans)
TTP_CEP = 1.0                  # tavandan iceriden oyulan derinlik -> kalan plastik ~0.9 mm
TTP_CERCEVE = 3.0              # modulu tutan cerceve derinligi
# ---- USB-C kucuk kart (Type-C 4P DIP) - OLC VE DUZELT ----
UK_W, UK_L, UK_T = 12.0, 15.0, 1.6   # robiz RBZ.100.026: 12x15 mm   # kart eni (X), boyu (Y, duvara dik), kalinligi
UK_KON_W, UK_KON_H, UK_KON_L = 9.0, 3.3, 7.5  # soket govdesi (ustte), kart kenarina hizali
UK_TOL = 0.3
UK_UST = (ETEK_Z + (H - SERIT_YUKSEK)) / 2 - 3.3 / 2  # soket duvar yuksekliginin tam ortasinda

# ---- Turetilen ----
ANA_Z = H - SERIT_YUKSEK                     # ana (duz) yuzey
ic_x, ic_y = L - 2 * DUVAR, W - 2 * DUVAR
LC_KAYMA = -8.0               # yuk hucresini seride dogru kaydir (arkada USB karti icin yer)
lc_cx, lc_cy = (SERIT + L) / 2 + LC_KAYMA, W / 2
USB_Y = lc_cy                  # arka duvarin tam ortasi = yuk hucresi ekseni
USB_Z = UK_UST + UK_KON_H / 2
lc_x0 = lc_cx - LC_L / 2
lc_z0 = KAPAK_T + ALT_TAKOZ
ust_takoz_z0 = lc_z0 + LC_H
ust_takoz_h = (ANA_Z - TAVAN) - ust_takoz_z0


def rrect(x, y, h, r, cx, cy, z0):
    return (cq.Workplane("XY").workplane(offset=z0).center(cx, cy)
            .rect(x, y).extrude(h).edges("|Z").fillet(r))


def kutu(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


# ================= UST GOVDE (tek parca) =================
govde = rrect(L, W, H - ETEK_Z, R_KOSE, L / 2, W / 2, ETEK_Z)
govde = govde.cut(kutu(SERIT, L + 1, -1, W + 1, ANA_Z, H + 1))      # ana yuzeyi 2 mm indir
try:
    govde = govde.edges(">Z or (|Y and >Z[1])").fillet(1.0)
except Exception:
    pass
# ic bosluk (alttan acik)
govde = govde.cut(rrect(ic_x, ic_y, ANA_Z - TAVAN - ETEK_Z + 0.01, R_KOSE - DUVAR, L / 2, W / 2, ETEK_Z - 0.01))
govde = govde.cut(kutu(DUVAR, SERIT, DUVAR + 8, W - DUVAR - 8, ANA_Z - TAVAN - 0.01, H - TAVAN))  # serit alti
# ekran penceresi + pah
govde = govde.cut(rrect(PEN_X, PEN_Y, TAVAN + 2, 2.0, SERIT / 2, EKRAN_Y, H - TAVAN - 1))
# pencere ustu film cebi (pah yerine): film yapistirilinca pencere kapanir, su girmez
govde = govde.cut(rrect(FILM_X, FILM_Y, FILM_T + 1, FILM_R, SERIT / 2, EKRAN_Y, H - FILM_T))
# silikon ped cebi: ana (tartma) yuzeyde
govde = govde.cut(rrect(L - SERIT - 2 * PED_KENAR, W - 2 * PED_KENAR, PED_T + 1, PED_R,
                        (SERIT + L) / 2, W / 2, ANA_Z - PED_T))
# damlama olugu: etegin alt yuzunde cevre boyunca; dis yuzden akan su icerideki bosluga ilerlemez
_dis = 0.8
govde = govde.cut(rrect(L - 2 * _dis, W - 2 * _dis, DAMLA_D + 0.01, R_KOSE - _dis, L / 2, W / 2, ETEK_Z - 0.01)
                  .cut(rrect(L - 2 * (_dis + DAMLA_G), W - 2 * (_dis + DAMLA_G), DAMLA_D + 0.2,
                             R_KOSE - _dis - DAMLA_G, L / 2, W / 2, ETEK_Z - 0.1)))
# cam ve modul karti icin tavana iceriden cep: cam ustu yuzeyin EKRAN_DUDAK altinda
govde = govde.cut(rrect(CAM_X + 0.3, CAM_Y + 0.3, (H - EKRAN_DUDAK) - (H - TAVAN) + 0.1, 0.5,
                        SERIT / 2, EKRAN_Y + CAM_KAYMA, H - TAVAN - 0.1))
govde = govde.cut(rrect(MOD_X, MOD_Y, (H - EKRAN_DUDAK - CAM_T) - (H - TAVAN) + 0.2, 0.5,
                        SERIT / 2, EKRAN_Y, H - TAVAN - 0.1))
# ekran modul cercevesi
govde = govde.union(rrect(MOD_X + 2.4, MOD_Y + 2.4, 4, 1, SERIT / 2, EKRAN_Y, H - TAVAN - 4)
                    .cut(rrect(MOD_X, MOD_Y, 4.2, 0.5, SERIT / 2, EKRAN_Y, H - TAVAN - 4.1)))
# hizalama pimleri: modulun O3.5 deliklerine girer, pencereyi tam ortalar
_ek_kart_ust = H - EKRAN_DUDAK - CAM_T
for _sx in (-EK_DELIK_ARA / 2, EK_DELIK_ARA / 2):
    govde = govde.union(cq.Workplane("XY").workplane(offset=_ek_kart_ust - EK_PCB_T - 0.6)
                        .center(SERIT / 2 + _sx, EKRAN_Y + EK_PCB_Y / 2 - EK_DELIK_UC)
                        .circle(3.1 / 2).extrude(EK_PCB_T + 0.6 + 0.2))
# dokunmatik tuslar: ustte sig parmak cukuru, altta TTP223 cebi + cerceve (kablo cikisi ekrana bakar)
tavan_alt = H - TAVAN
for ty in TUS_Y:
    _t1 = cq.Sketch().rect(TUS_A - 1.6, TUS_A - 1.6).vertices().fillet(TUS_R - 0.8)
    _t2 = (cq.Sketch().rect(TUS_A, TUS_A).vertices().fillet(TUS_R)
           .moved(cq.Location(cq.Vector(0, 0, TUS_CUKUR + 0.01))))
    govde = govde.cut(cq.Workplane("XY").workplane(offset=H - TUS_CUKUR)
                      .center(SERIT / 2, ty).placeSketch(_t1, _t2).loft())  # egimli, yumusak kenar
    cer = (rrect(TTP_X + 2.4, TTP_Y + 2.4, TTP_CERCEVE, 1, SERIT / 2, ty, tavan_alt - TTP_CERCEVE)
           .cut(rrect(TTP_X, TTP_Y, TTP_CERCEVE + 0.2, 0.5, SERIT / 2, ty, tavan_alt - TTP_CERCEVE - 0.1)))
    yon = 1 if ty < EKRAN_Y else -1
    cer = cer.cut(kutu(SERIT / 2 - 3.5, SERIT / 2 + 3.5, ty + yon * TTP_Y / 2 - 2, ty + yon * TTP_Y / 2 + 2,
                       tavan_alt - TTP_CERCEVE - 0.1, tavan_alt + 0.1))  # kablo/pin cikisi
    govde = govde.union(cer)
    govde = govde.cut(rrect(TTP_X, TTP_Y, TTP_CEP + 0.01, 0.5, SERIT / 2, ty, tavan_alt - 0.01))
# yuk hucresi hareketli uc takozu (tavandan sarkar) + GOMULU M3 SOMUN (yandan surulur)
# Normal M3 somun (2,4 mm) yandan kanala surulur: uctaki somun -Y'den (+Y'de PCB bosu engel), digeri +Y'den.
# Vida alttan (M3x16) hucrenin deliginden gecip somuna girer.
# Guclendirme (30 Kas): takoz 3,8 mm (somun tamamen takozda, altinda 1,2 mm et, tavan saglam);
# hucreye degen yuz ayni (25 mm), etrafinda hucreye DEGMEYEN yaka: -X ucunda tam boy, +X'te hucreden 1 mm yukarida
# -> somun kanallarinin uclarinda 1,1 / 2,1 mm olan duvarlar 5+ mm oldu; kenarlar tavana pahli.
SOMUN_AA, SOMUN_T = 5.5 + 0.25, 2.4 + 0.2
SOMUN_TABAN = 1.2
TK_YAKA_X0, TK_YAKA_X1 = 4.0, 6.0          # yakanin hucre ucunun disina / temas yuzunun otesine tasmasi
_tk_y0, _tk_y1 = lc_cy - LC_W / 2 - 2, lc_cy + LC_W / 2 + 2
_tav = ANA_Z - TAVAN
govde = govde.union(kutu(lc_x0, lc_x0 + 25, _tk_y0, _tk_y1, ust_takoz_z0, _tav + 0.1))            # temas yuzu
govde = govde.union(kutu(lc_x0 - TK_YAKA_X0, lc_x0, _tk_y0, _tk_y1, ust_takoz_z0, _tav + 0.1))     # -X yaka (hucre disi)
govde = govde.union(kutu(lc_x0 + 25, lc_x0 + 25 + TK_YAKA_X1, _tk_y0, _tk_y1, ust_takoz_z0 + 1.0, _tav + 0.1))  # +X yaka, hucreye degmez
for _x0, _x1, _z0 in [(lc_x0 - TK_YAKA_X0, lc_x0 + 25 + TK_YAKA_X1, ust_takoz_z0 + 1.0)]:
    for _yy, _sg in ((_tk_y0, -1), (_tk_y1, 1)):   # 45 derece pah (dikme ucu kok guclendirme), -Y'de pil, +Y'de PCB payi icinde
        _pah = min(1.2, _tav - _z0)
        govde = govde.union(cq.Workplane("YZ").workplane(offset=_x0)
                            .polyline([(_yy, _tav + 0.1), (_yy + _sg * _pah, _tav + 0.1), (_yy, _tav - _pah)]).close()
                            .extrude(_x1 - _x0))
for d in LC_DELIK_UC:
    hx = lc_x0 + d
    _sz0 = ust_takoz_z0 + SOMUN_TABAN
    govde = govde.cut(cq.Workplane("XY").workplane(offset=ust_takoz_z0 - 0.1).center(hx, lc_cy)
                      .circle(3.4 / 2).extrude(_sz0 + SOMUN_T + 0.2 - ust_takoz_z0))   # vida ucu somun ustunde biter, tavan delinmez
    govde = govde.cut(cq.Workplane("XY").workplane(offset=_sz0).center(hx, lc_cy)
                      .transformed(rotate=(0, 0, 90)).polygon(6, SOMUN_AA / 0.8660254).extrude(SOMUN_T))
    if d == min(LC_DELIK_UC):   # surme kanali: uctaki -Y'den, digeri +Y'den
        govde = govde.cut(kutu(hx - SOMUN_AA / 2, hx + SOMUN_AA / 2, _tk_y0 - 2, lc_cy, _sz0, _sz0 + SOMUN_T))
    else:
        govde = govde.cut(kutu(hx - SOMUN_AA / 2, hx + SOMUN_AA / 2, lc_cy, _tk_y1 + 2, _sz0, _sz0 + SOMUN_T))
# USB-C: arka duvar (X=L, seridin karsisi), tam ortada = yuk hucresi ekseninde
govde = govde.cut(cq.Workplane("YZ").workplane(offset=L - DUVAR - 1).center(USB_Y, USB_Z)
                  .rect(9.5, 3.8).extrude(DUVAR + 2).edges("|X").fillet(1.5))
# disaridan fis havsasi: soket agzi dis yuzeye 0.8 mm kalsin, fis tam otursun
govde = govde.cut(cq.Workplane("YZ").workplane(offset=L - (DUVAR - 0.8)).center(USB_Y, USB_Z)
                  .rect(12.6, 7.0).extrude(DUVAR + 1).edges("|X").fillet(3.0))
# kart rafi (kart ust yuzu buna dayanir; soket bolgesi bos) + 2x M3 bos (kelepce icin)
uk_x1 = L - DUVAR                          # kart on kenari ic duvar yuzunde
uk_x0 = uk_x1 - UK_L
tavan_ana = ANA_Z - TAVAN
govde = govde.union(kutu(uk_x0, uk_x1 - UK_KON_L - 0.5, USB_Y - UK_W / 2, USB_Y + UK_W / 2,
                         UK_UST, tavan_ana + 0.1))
UK_VIDA = [(uk_x0 + UK_L / 2, USB_Y - UK_W / 2 - 4.5), (uk_x0 + UK_L / 2, USB_Y + UK_W / 2 + 4.5)]
KEL_T = 2.0
for vx, vy in UK_VIDA:
    govde = govde.union(cq.Workplane("XY").workplane(offset=UK_UST - UK_T).center(vx, vy)
                        .circle(4.0).extrude(tavan_ana - (UK_UST - UK_T) + 0.1))
    govde = govde.cut(cq.Workplane("XY").workplane(offset=UK_UST - UK_T - 0.1).center(vx, vy)
                      .circle(M3_INSERT / 2).extrude(5.5))
# kelepce: kartin altindan bastirir (ayri parca)
kelepce = (kutu(uk_x0 + UK_L / 2 - 4, uk_x0 + UK_L / 2 + 4, UK_VIDA[0][1] - 4, UK_VIDA[1][1] + 4,
                UK_UST - UK_T - KEL_T, UK_UST - UK_T).edges("|Z").fillet(3.5))
for vx, vy in UK_VIDA:
    kelepce = kelepce.cut(cq.Workplane("XY").workplane(offset=UK_UST - UK_T - KEL_T - 0.1).center(vx, vy)
                          .circle(3.4 / 2).extrude(KEL_T + 0.2))
# referans: kart + soket
usb_kart = (kutu(uk_x0, uk_x1, USB_Y - UK_W / 2, USB_Y + UK_W / 2, UK_UST - UK_T, UK_UST)
            .union(kutu(uk_x1 - UK_KON_L, uk_x1, USB_Y - UK_KON_W / 2, USB_Y + UK_KON_W / 2,
                        UK_UST, UK_UST + UK_KON_H)))

# ================= ALT KAPAK (sabit, ayakli) =================
kapak = rrect(ic_x - 2 * BOSLUK, ic_y - 2 * BOSLUK, KAPAK_T, R_KOSE - DUVAR - BOSLUK, L / 2, W / 2, 0)
kapak = kapak.union(kutu(lc_x0 + LC_L - 25, lc_x0 + LC_L, lc_cy - LC_W / 2 - 2, lc_cy + LC_W / 2 + 2,
                         KAPAK_T - 0.1, lc_z0))
for d in LC_DELIK_UC:
    hx = lc_x0 + LC_L - d
    kapak = kapak.cut(cq.Workplane("XY").center(hx, lc_cy).circle(M4 / 2).extrude(lc_z0 + 1))
    kapak = kapak.cut(cq.Workplane("XY").workplane(offset=-0.01).center(hx, lc_cy).circle(4.5)
                      .workplane(offset=(9.0 - M4) / 2).circle(M4 / 2).loft())  # havsa 90 derece, O9 -> M4 deligi (bas O8)
for fx, fy in [(14, 14), (L - 14, 14), (14, W - 14), (L - 14, W - 14)]:
    kapak = kapak.cut(cq.Workplane("XY").workplane(offset=-0.01).center(fx, fy).circle(AYAK_CAP / 2).extrude(1.0))
# hareketli uctaki M3 vida baslari icin kapakta cep (bas kapaga degmesin -> tarti yanlis olcmesin)
for d in LC_DELIK_UC:
    kapak = kapak.cut(cq.Workplane("XY").workplane(offset=KAPAK_T - 1.8).center(lc_x0 + d, lc_cy).circle(7.5 / 2).extrude(2))
# alt yuz yazisi (alttan bakinca duz okunur), 0.6 mm gomme
_alt = cq.Plane(origin=(L / 2, 0, 0), xDir=(-1, 0, 0), normal=(0, 0, -1))
# tarti one (ekran tarafina) dogru devrilince duz okunur: yazi Y boyunca, ust tarafi ekrana bakar
for _txt, _boy, _x in [(YAZI, 9.0, 50.0), (YAZI_ALT, 5.0, 62.0)]:
    _p = cq.Plane(origin=(_x, W / 2, 0), xDir=(0, -1, 0), normal=(0, 0, -1))
    kapak = kapak.cut(cq.Workplane(_p).text(_txt, _boy, -0.6, combine=False, halign="center", valign="center"))

# ================= PIL YUVASI (Power-Xtra PX603450 1170 mAh: 6,0 x 34 x 50 mm, 3 kablo + - T) =================
# Olculer pil kodundan (603450 = kalinlik 6,0 / en 34 / boy 50); uretici belgesi bulunamadi -> KUMPASLA OLC, buraya yaz.
# Pil govdeye (tartilan tarafa) baglanir; boylece kapak ile govde arasinda kablo gecmez.
PIL_T, PIL_G, PIL_U = 6.0, 34.0, 50.0
PIL_PCM = 3.0                   # koruma karti / kablo cikisi payi: 50 mm PCM'yi icermiyorsa (olc)
PIL_TOL = 0.8
pil_x, pil_y = PIL_U + PIL_PCM + PIL_TOL, PIL_G + PIL_TOL
pil_cx = (SERIT + L - DUVAR) / 2  # ana bolmede ortali
pil_cy = (DUVAR + (lc_cy - LC_W / 2 - 2)) / 2
pil_z1 = ANA_Z - TAVAN
pil_cer = (kutu(pil_cx - pil_x / 2 - 1.2, pil_cx + pil_x / 2 + 1.2, pil_cy - pil_y / 2 - 1.2, pil_cy + pil_y / 2 + 1.2,
                pil_z1 - PIL_T, pil_z1 + 0.1)
           .cut(kutu(pil_cx - pil_x / 2, pil_cx + pil_x / 2, pil_cy - pil_y / 2, pil_cy + pil_y / 2,
                     pil_z1 - PIL_T - 0.1, pil_z1 + 0.2))
           .cut(kutu(pil_cx - pil_x / 2 - 2, pil_cx - pil_x / 2 + 0.1, pil_cy - 8, pil_cy + 8,
                     pil_z1 - PIL_T - 0.1, pil_z1 + 0.2)))   # kablo cikisi (serit tarafi)
govde = govde.union(pil_cer)

# pil tutucu plaka: pili tavana sikistirir, 2x M3 vida (govdede sicak gomme somun)
TUT_T = 2.0
pil_x0, pil_x1 = pil_cx - pil_x / 2 - 1.2, pil_cx + pil_x / 2 + 1.2
pil_y0, pil_y1 = pil_cy - pil_y / 2 - 1.2, pil_cy + pil_y / 2 + 1.2
pil_alt = pil_z1 - PIL_T
TUT_VIDA = [(pil_x0 - 4.5, pil_cy - 16), (pil_x1 + 4.5, pil_cy + 16)]  # capraz; kablo cikisini bos birakir; serit tarafi asagida: yuk hucresi uc somununun -Y girisinde parmak payi
for vx, vy in TUT_VIDA:
    govde = govde.union(cq.Workplane("XY").workplane(offset=pil_alt).center(vx, vy)
                        .circle(4.5).extrude((ANA_Z - TAVAN) - pil_alt + 0.1))  # ana tavanin altinda biter
    govde = govde.cut(cq.Workplane("XY").workplane(offset=pil_alt - 0.1).center(vx, vy)
                      .circle(M3_INSERT / 2).extrude(5.0))  # ust yuzeye 2 mm et kalir
tutucu = (kutu(pil_x0, pil_x1, pil_y0, pil_y1, pil_alt - TUT_T, pil_alt)
          .edges("|Z").fillet(2)
          .cut(rrect(pil_x - 14, pil_y - 14, TUT_T + 1, 3, pil_cx, pil_cy, pil_alt - TUT_T - 0.5)))
for vx, vy in TUT_VIDA:
    kulak = (cq.Workplane("XY").workplane(offset=pil_alt - TUT_T).center(vx, vy).circle(4.5).extrude(TUT_T)
             .union(kutu(min(vx, pil_cx), max(vx, pil_cx), vy - 4.5, vy + 4.5, pil_alt - TUT_T, pil_alt)
                    .intersect(kutu(vx - 4.5 if vx < pil_cx else pil_x1 - 1, pil_x0 + 1 if vx < pil_cx else vx + 4.5,
                                    vy - 4.5, vy + 4.5, pil_alt - TUT_T, pil_alt))))
    tutucu = tutucu.union(kulak)
    tutucu = tutucu.cut(cq.Workplane("XY").workplane(offset=pil_alt - TUT_T - 0.1).center(vx, vy)
                        .circle(3.4 / 2).extrude(TUT_T + 0.2))
pil = kutu(pil_cx - pil_x / 2 + PIL_TOL / 2, pil_cx + pil_x / 2 - PIL_TOL / 2,
           pil_cy - PIL_G / 2, pil_cy + PIL_G / 2, pil_z1 - PIL_T, pil_z1)

# ================= PCB ALANI (referans, basilmaz) =================
# ana PCB; USB-C kucuk kart ve kelepce vidalarinin altinda centik var
PCB_T = 1.6
PCB_PAY = 10.5                 # PCB ust yuzu ile tavan arasi: en uzun bilesen O12x9,5 buzzer (1 Ara: 8 -> 10,5)
PCB_UST = (ANA_Z - TAVAN) - PCB_PAY
PCB_EN, PCB_BOY = 80.0, 50.0   # ana PCB (X x Y) - ESP32-S3 + ADC + sarj + LDO icin yeterli
PCB_X0, PCB_X1 = lc_cx - PCB_EN / 2, lc_cx + PCB_EN / 2  # yuk hucresinin arkasinda, ortali
PCB_Y0 = lc_cy + LC_W / 2 + 2 + 1.5            # yuk hucresinin arkasi (pilin karsisi)
PCB_Y1 = PCB_Y0 + PCB_BOY
pcb = (kutu(PCB_X0, PCB_X1, PCB_Y0, PCB_Y1, PCB_UST - PCB_T, PCB_UST)
       .edges("|Z").fillet(3.0))
pcb = pcb.cut(kutu(uk_x0 - 3, L, UK_VIDA[0][1] - 7, UK_VIDA[1][1] + 7, 0, 30))  # USB karti icin centik
# PCB montaji: 4x M3, kart tavandan sarkan boslara alttan vidalanir (govdede sicak gomme somun)
PCB_DELIK_KENAR = 4.0
PCB_BOS_D = 8.0   # sicak gomme somun etrafinda >= 1,9 mm duvar
PCB_DELIKLER = [(PCB_X0 + PCB_DELIK_KENAR, PCB_Y0 + PCB_DELIK_KENAR), (PCB_X1 - PCB_DELIK_KENAR, PCB_Y0 + PCB_DELIK_KENAR),
                (PCB_X0 + PCB_DELIK_KENAR, PCB_Y1 - PCB_DELIK_KENAR), (PCB_X1 - PCB_DELIK_KENAR, PCB_Y1 - 9.0)]  # sag-arka delik ESP32 anten bolgesi disinda (pcb_uret.py)
for px, py_ in PCB_DELIKLER:
    govde = govde.union(cq.Workplane("XY").workplane(offset=PCB_UST).center(px, py_)
                        .circle(PCB_BOS_D / 2).extrude((ANA_Z - TAVAN) - PCB_UST + 0.1))
    govde = govde.cut(cq.Workplane("XY").workplane(offset=PCB_UST - 0.1).center(px, py_)
                      .circle(M3_INSERT / 2).extrude(6.0))
    pcb = pcb.cut(cq.Workplane("XY").workplane(offset=PCB_UST - PCB_T - 0.1).center(px, py_)
                  .circle(3.2 / 2).extrude(PCB_T + 0.2))

# ================= EKRAN MODULU (referans): ST7789 1.47" =================
# cam ust yuzu tavana dayanir, pencereden gorunur; altinda modul karti + pin header
GOR_X, GOR_Y = 17.39, 32.35             # aktif alan (AA)
ek_z_cam = H - EKRAN_DUDAK               # cam ust yuzu
_cy = EKRAN_Y + CAM_KAYMA
ekran_cam = kutu(SERIT / 2 - CAM_X / 2, SERIT / 2 + CAM_X / 2, _cy - CAM_Y / 2, _cy + CAM_Y / 2,
                 ek_z_cam - CAM_T, ek_z_cam)
_kz1 = ek_z_cam - CAM_T
_kz0 = _kz1 - EK_PCB_T
_pin_y = EKRAN_Y - EK_PCB_Y / 2 + 1.5
ekran_kart = (kutu(SERIT / 2 - EK_PCB_X / 2, SERIT / 2 + EK_PCB_X / 2,
                   EKRAN_Y - EK_PCB_Y / 2, EKRAN_Y + EK_PCB_Y / 2, _kz0, _kz1)
              .union(kutu(SERIT / 2 - 10.16, SERIT / 2 + 10.16, _pin_y - 1.27, _pin_y + 1.27,
                          _kz0 - 8.5, _kz0)))  # 8 pin header (asagi)
for _sx in (-EK_DELIK_ARA / 2, EK_DELIK_ARA / 2):
    ekran_kart = ekran_kart.cut(cq.Workplane("XY").workplane(offset=_kz0 - 0.1)
                                .center(SERIT / 2 + _sx, EKRAN_Y + EK_PCB_Y / 2 - EK_DELIK_UC)
                                .circle(3.5 / 2).extrude(EK_PCB_T + 0.2))
# pencere ustu pleksi (film cebine oturur, ust yuzeyle ayni hizada)
pleksi = rrect(FILM_X - 0.2, FILM_Y - 0.2, FILM_T, FILM_R - 0.1, SERIT / 2, EKRAN_Y, H - FILM_T)
import json
json.dump({"ekran": {"x": SERIT / 2, "y": EKRAN_Y, "z": ek_z_cam, "gx": GOR_X, "gy": GOR_Y}},
          open(os.path.join(OUT, "sahne.json"), "w"))

# ================= YUK HUCRESI (referans) =================
hucre = kutu(lc_x0, lc_x0 + LC_L, lc_cy - LC_W / 2, lc_cy + LC_W / 2, lc_z0, lc_z0 + LC_H)
# montaj delikleri (dikey, M4 disli): sol uc govdeye (M3 vida + somun), sag uc kapaga (M4 havsa)
for d in LC_DELIK_UC:
    for hx in (lc_x0 + d, lc_x0 + LC_L - d):
        hucre = hucre.cut(cq.Workplane("XY").workplane(offset=lc_z0 - 0.1).center(hx, lc_cy)
                          .circle(4.0 / 2).extrude(LC_H + 0.2))
# ortadaki esneme boslugu (yandan, cift delik + yarik) - gorunum icin
_bx = lc_x0 + LC_L / 2
_bz = lc_z0 + LC_H / 2
hucre = hucre.cut(cq.Workplane("XZ").workplane(offset=-(lc_cy + LC_W / 2 + 1)).center(_bx, _bz)
                  .pushPoints([(-8, 0), (8, 0)]).circle(4.5).extrude(LC_W + 2))
hucre = hucre.cut(cq.Workplane("XZ").workplane(offset=-(lc_cy + LC_W / 2 + 1)).center(_bx, _bz)
                  .rect(16, 2.0).extrude(LC_W + 2))

# ================= CIKTI =================
for ad, obj in [("ust_govde", govde), ("alt_kapak", kapak), ("yuk_hucresi", hucre), ("pil", pil), ("pil_tutucu", tutucu), ("pcb_alani", pcb), ("usb_kart", usb_kart), ("usb_kelepce", kelepce), ("ekran_cam", ekran_cam), ("ekran_kart", ekran_kart), ("pleksi", pleksi)]:
    cq.exporters.export(obj, os.path.join(OUT, f"{ad}.step"))
    cq.exporters.export(obj, os.path.join(OUT, f"{ad}.stl"), tolerance=0.01, angularTolerance=0.1)

asm = (cq.Assembly()
       .add(govde, name="ust_govde", color=cq.Color(0.25, 0.25, 0.27))
       .add(kapak, name="alt_kapak", color=cq.Color(0.75, 0.75, 0.78))
       .add(hucre, name="yuk_hucresi", color=cq.Color(0.8, 0.6, 0.2))
       .add(pil, name="pil", color=cq.Color(0.3, 0.5, 0.85))
       .add(tutucu, name="pil_tutucu", color=cq.Color(0.9, 0.9, 0.92))
       .add(pcb, name="pcb_alani", color=cq.Color(0.2, 0.7, 0.3))
       .add(usb_kart, name="usb_kart", color=cq.Color(0.15, 0.3, 0.7))
       .add(kelepce, name="usb_kelepce", color=cq.Color(0.9, 0.9, 0.92))
       .add(ekran_cam, name="ekran_cam", color=cq.Color(0.05, 0.05, 0.06))
       .add(ekran_kart, name="ekran_kart", color=cq.Color(0.1, 0.3, 0.65))
       .add(pleksi, name="pleksi", color=cq.Color(0.85, 0.92, 1.0, 0.3)))
asm.save(os.path.join(OUT, "montaj.step"))
print(f"PCB alani {PCB_X1-PCB_X0:.1f} x {PCB_Y1-PCB_Y0:.1f} mm, ust yuz Z={PCB_UST:.1f} | govde {L}x{W}x{H}, serit +{SERIT_YUKSEK} mm, ust takoz {ust_takoz_h:.1f} mm")
