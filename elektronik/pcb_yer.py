"""PCB yerlesimi (kart koordinati mm, sol ust = 0,0; aci derece, KiCad yonu).
Kart 80 x 50. Ust kenar = arka duvar (ESP anteni), alt kenar = yuk hucresi tarafi, sol = ekran seridi.
Delikler (tarti.py ile sabit): (4,4) (76,9) (4,46) (76,46).
Bloklar: ust orta ESP32-S3 (anten ust kenarda); sol: ekran J4 + 3V3 hatti + reset; sol alt: USB + sarj + pil + LDO;
alt orta: buzzer + INA219; sag: AD7193 + kristal + analog besleme + yuk hucresi J3; sag ust: dokunmatik J5/J6; BOOT SW2 ESP sag altinda.
"""
# KULLANICI KILITLI (30 Kas, KiCad'de elle konumlandi): U4 ve J1..J6 -> pcb_uret.py bunlari kilitler
KILITLI = {"U4", "J1", "J2", "J3", "J4", "J5", "J6"}
YER = {
    # ===== KULLANICI KILITLI (KiCad'de elle konumlandi, 30 Kas) =====
    "U4": (73.56, 26.4, -90.0),     # ESP32-S3, anten sag kenardan disari; ust sira y17.65, sol sutun x61.06, alt sira y35.15
    "J1": (62.5, 3.0, 0.0),         # USB: VBUS 62.5, D- 64.5, D+ 66.5, GND 68.5  (D+/D- sirasi ESP'ye gore ters -> D+ via ile)
    "J2": (46.0, 3.0, 0.0),         # pil: VBAT_PIL 46, NTC 48, GND 50
    "J3": (29.0, 3.0, 0.0),         # yuk hucresi: GNDA 29, SP 31, SN 33, EXC 35
    "J4": (3.5, 32.5, 90.0),        # ekran: BL 18.5 ... SCK 28.5, 3V3 30.5, GND 32.5
    "J5": (14.5, 3.0, 0.0),         # dokunmatik 1: 3V3 14.5, T 16.5, GND 18.5
    "J6": (19.0, 46.0, 180.0),      # dokunmatik 2: 3V3 19, T 17, GND 15
    # ===== ESP ust sira cebi (USB hattinin dogusu): 3V3 / EN =====
    "C9": (77.9, 15.0, 0), "C8": (77.9, 13.2, 0),          # 3V3 (77.55) + GND (78.82) pinlerinin hemen ustu
    "R6": (75.3, 14.4, 90), "C7": (73.6, 14.4, 90),        # EN RC (EN 76.28); EN ust kenardan SW1'e
    "U1": (64.0, 11.0, 270), "C21": (67.6, 11.0, 90),      # USB ESD, J1 ile ESP arasinda
    # ===== guc blogu (J2 ile J1 arasi ve alti) =====
    "RS1": (46.0, 10.8, 90), "U7": (50.2, 11.0, 0), "C19": (50.2, 13.6, 0),
    "U2": (58.3, 11.0, 0), "R1": (53.4, 10.4, 90), "R22": (57.8, 7.3, 0), "C1": (59.2, 15.4, 0), "C2": (55.6, 15.4, 0),
    "D1": (48.6, 16.8, 0), "Q1": (54.5, 18.2, 0), "R3": (58.6, 17.4, 0),
    "U3": (41.5, 13.0, 0), "C3": (41.5, 9.8, 0), "C4": (41.5, 16.3, 0), "C5": (41.5, 18.2, 0),
    "R14": (54.6, 21.2, 0), "R15": (51.4, 21.2, 0),       # VBUS_DET (IO3 y19.42)
    "R18": (45.0, 21.2, 0), "R19": (48.2, 21.2, 0),         # I2C pull-up
    "SW1": (10.0, 12.0, 90),                                # RESET (EN ust kenardan gelir)
    # ===== analog: AD7193 (J3 alti), REFIN2/P3 sag tarafta =====
    "U5": (25.5, 14.5, 180),
    "FB2": (32.0, 8.3, 90), "R8": (32.0, 11.7, 90),         # S+ zinciri -> AIN2 (y11.6)
    "FB3": (34.0, 8.3, 90), "R9": (34.0, 12.9, 90),         # S- zinciri -> AIN1 (y12.2)
    "C10": (30.4, 12.7, 90),
    "Q2": (37.0, 10.5, 0), "R11": (37.2, 7.3, 0),         # kopru anahtari (EXC -> J3 pin4)
    "Y1": (31.0, 25.4, 0), "C11": (26.2, 21.0, 0), "C12": (35.8, 21.0, 0),
    "U6": (16.5, 13.5, 0), "C15": (19.6, 15.8, 90), "C16": (19.6, 12.5, 90), "C17": (16.5, 10.2, 0), "C18": (16.5, 16.6, 0),
    "R13": (12.6, 17.9, 0),
    "FB1": (18.0, 19.6, 0), "C13": (20.8, 19.0, 90), "C14": (15.4, 20.6, 90), "R10": (40.5, 23.0, 90),
    "NT1": (20.8, 14.2, 90),
    # ===== guney: buzzer, LED, BOOT, test noktalari =====
    "BZ1": (31.5, 43.8, 0), "Q3": (40.0, 44.5, 0), "D3": (40.0, 48.0, 0), "R17": (43.5, 44.5, 90),
    "D2": (50.0, 44.5, 0), "R7": (50.0, 46.5, 0),
    "SW2": (60.0, 46.0, 0),
    "TP1": (68.0, 47.0, 0), "TP2": (8.5, 38.0, 0), "TP3": (52.5, 24.0, 0), "TP4": (44.0, 24.0, 0), "TP5": (12.5, 22.5, 0),
}
