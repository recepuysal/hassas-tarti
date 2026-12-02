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
    "J2": (46.0, 3.0, 0.0),         # pil (2 pin): VBAT_PIL 46, GND 48
    "J3": (29.0, 3.0, 0.0),         # yuk hucresi: GNDA 29, SP 31, SN 33, EXC 35
    "J4": (3.5, 32.5, 90.0),        # ekran (XH 2,5): GND 32.5, 3V3 30, SCK 27.5 ... BL 15
    "J5": (14.5, 3.0, 0.0),         # dokunmatik 1: 3V3 14.5, T 16.5, GND 18.5
    "J6": (19.0, 46.0, 180.0),      # dokunmatik 2: 3V3 19, T 17, GND 15
    # ===== ESP ust sira cebi (USB hattinin dogusu): 3V3 / EN =====
    "C9": (77.9, 15.0, 0), "C8": (66.5, 38.6, 0),          # C9 3V3 pinine yakin; C8 10u toplu kapasite ESP alti
    "R6": (75.3, 14.4, 90), "C7": (72.3, 14.4, 90),        # EN RC
    "U1": (64.0, 12.0, 270), "C21": (68.2, 12.0, 90),      # USB ESD, J1 ile ESP arasinda
    "C1": (61.3, 14.8, 270),                                 # TP4056 VBUS girisi
    # ===== sarj: TP4056 (J1-J2 arasi) =====
    "U2": (56.0, 12.0, 0), "C2": (55.0, 7.5, 0), "R1": (56.0, 17.0, 0),
    # ===== pil olcumu: shunt + INA219 (J2 alti) =====
    "RS1": (46.5, 12.8, 0), "U7": (47.0, 18.0, 0), "C19": (47.0, 22.0, 0), "TP4": (42.0, 19.0, 0),
    # ===== ESP sol sutun yaninda: VBUS_DET, I2C pull-up, AD_CS pull-up =====
    "R14": (56.0, 20.0, 0), "R15": (52.5, 20.0, 0),
    "R18": (56.0, 23.0, 0), "R19": (56.0, 26.0, 0), "R10": (56.0, 29.0, 0),
    # ===== yuk paylasimi + 3V3 LDO (orta) =====
    "D1": (46.0, 26.0, 0), "Q1": (52.0, 24.0, 0), "R3": (51.5, 29.0, 0),
    "U3": (46.0, 31.0, 0), "C3": (42.0, 31.0, 90), "C4": (49.5, 32.5, 270), "C5": (46.0, 35.0, 0), "TP3": (41.0, 35.0, 0),
    # ===== analog: AD7193 + giris filtresi + kopru anahtari (J3 alti) =====
    "U5": (24.0, 17.0, 180),
    "FB2": (31.0, 11.5, 90), "R8": (31.0, 16.0, 90),         # S+ -> AIN_P
    "FB3": (34.0, 11.5, 90), "R9": (34.0, 16.0, 90),         # S- -> AIN_N
    "C10": (32.5, 19.5, 0),
    "Q2": (40.0, 10.5, 0), "R11": (40.0, 14.0, 0),          # kopru anahtari (EXC -> J3 pin4)
    "Y1": (26.86, 25.5, 0), "C11": (23.4, 29.9, 0), "C12": (31.88, 29.9, 0),   # kristal U5 XTAL pinlerinin hizasinda (yollar ~6 mm)
    # ===== analog besleme: LP2985 (U5 solu) =====
    "U6": (13.5, 15.0, 0), "C17": (10.5, 11.8, 90), "C18": (13.5, 19.0, 0),
    "C16": (17.8, 14.0, 90), "C15": (17.8, 18.5, 90), "R13": (10.5, 9.0, 0),
    "NT1": (16.0, 19.0, 0), "FB1": (17.0, 22.5, 0), "C13": (17.0, 25.5, 0), "C14": (17.0, 28.0, 0),
    "TP5": (12.0, 31.0, 0),
    # ===== guney serit: buzzer, RESET, BOOT, LED, test noktalari =====
    "BZ1": (29.2, 42.5, 0), "Q3": (43.5, 41.0, 0), "D3": (43.5, 45.0, 0), "R17": (47.5, 41.0, 90),
    "SW1": (53.0, 44.0, 0), "SW2": (62.0, 44.0, 0),     # ayni hizada
    "D2": (70.0, 41.0, 0), "R7": (70.0, 44.0, 0),
    "TP1": (75.0, 40.0, 0), "TP2": (10.0, 40.0, 0),
    "R23": (47.5, 45.0, 90),                               # buzzer seri direnci (VSYS)
    # ===== ekran arka isik anahtari: J4 BL pininin (y15) ustu, GNDA disi =====
    "Q4": (4.5, 9.8, 0), "R24": (62.0, 38.6, 0),   # R24 BL_EN pull-up ESP IO38 yaninda
}

# etiket (referans) konumu, kart koordinati: ust kenardaki konnektorlerin etiketi kenara tasmasin diye solunda
ETIKET = {"Q4": (7.3, 9.8), "RS1": (41.3, 12.8), "R11": (40.0, 15.4), "U4": (65.5, 30.5), "Y1": (35.4, 25.5), "U5": (24.0, 11.0), "C11": (23.4, 31.4), "C12": (31.88, 31.4), "U1": (64.0, 14.4), "J6": (23.2, 46.0), "J4": (3.5, 36.4), "J5": (10.8, 3.0), "J3": (24.8, 3.0), "J2": (42.3, 3.0), "J1": (58.6, 3.0)}

# pin etiketleri (serigrafi): konnektorun onunde, her pinin hizasinda kutu icinde pin adi (kullanici ornegi BME688 karti)
# (yon, pin adlari, konnektor adi); konnektor adi kutularin hemen otesine yazilir
# yon: etiket seridinin konnektore gore tarafi (alt = +y, ust = -y, sag = +x, sol = -x)
PIN_ETIKET = {
    "J1": ("alt", {"1": "5V", "2": "D-", "3": "D+", "4": "GND"}, "USB-C"),          # USB-C kart (V D- D+ G)
    "J2": ("alt", {"1": "B+", "2": "B-"}, "BATARYA"),                                    # pil (+ -)
    "J3": ("alt", {"1": "E-", "2": "S+", "3": "S-", "4": "E+"}, "LOADCELL"),           # yuk hucresi
    "J4": ("sag", {"1": "GND", "2": "3V3", "3": "SCL", "4": "SDA", "5": "RST", "6": "DC", "7": "CS", "8": "BL"}, "EKRAN"),  # ekran (modul yazilari)
    "J5": ("alt", {"1": "VCC", "2": "I/O", "3": "GND"}, "SOL BUTON"),                   # TTP223 sol
    "J6": ("ust", {"1": "VCC", "2": "I/O", "3": "GND"}, "SAĞ BUTON"),                   # TTP223 sag
}

# buton adlari: referans (SW1/SW2) yerine butonun ustune yazilir
BUTON_ADI = {"SW1": "RESET", "SW2": "BOOT"}
