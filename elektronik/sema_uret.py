"""Hassas Tarti - KiCad semasi ureteci.
Semboller KiCad kutuphanelerinden (AD7193 is yerindeki AmplifierBoard'dan) alinir,
her pine net etiketi konur. Cikti: tarti.kicad_sch (+ tarti.kicad_pro).
Calistir: python sema_uret.py
"""
import os, re, sys, uuid, json, copy

DIR = os.path.dirname(os.path.abspath(__file__))
def _kicad_bul():
    """KiCad kurulumunu bul (C:\\Program Files\\KiCad\\<surum>), en yeni surumu sec; KICAD_DIR ile ezilebilir."""
    import glob
    if os.environ.get("KICAD_DIR"):
        return os.environ["KICAD_DIR"]
    adaylar = sorted(glob.glob(r"C:\Program Files\KiCad\*\share\kicad\symbols"), key=lambda p: float(re.findall(r"KiCad\\([\d.]+)", p)[0]) if re.findall(r"KiCad\\([\d.]+)", p) else 0)
    if not adaylar:
        sys.exit("KiCad bulunamadi (C:\\Program Files\\KiCad\\...). KICAD_DIR ortam degiskeniyle yol verilebilir.")
    return os.path.dirname(os.path.dirname(os.path.dirname(adaylar[-1])))


KICAD = _kicad_bul()
KLIB = os.path.join(KICAD, "share", "kicad", "symbols")
AD7193_LIB = os.path.join(DIR, "kaynak", "AD7193.kicad_sym")   # AD7193 sembolu (kendi kutuphanemiz)
PROJE = "tarti"
VERSION = "20260306"


# ---------------- s-ifade ----------------
class Q(str):
    """tirnakli dize"""


TOK = re.compile(r'\(|\)|"(?:\\.|[^"\\])*"|[^\s()]+')


def parse(t):
    st = [[]]
    for m in TOK.finditer(t):
        x = m.group(0)
        if x == "(":
            st.append([])
        elif x == ")":
            v = st.pop()
            st[-1].append(v)
        elif x[0] == '"':
            st[-1].append(Q(x[1:-1].replace('\\"', '"').replace("\\\\", "\\")))
        else:
            st[-1].append(x)
    return st[0]


def esc(s):
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def ser(x, ind=0):
    if not isinstance(x, list):
        return esc(x) if isinstance(x, Q) else str(x)
    if not any(isinstance(c, list) for c in x):
        return "(" + " ".join(ser(c) for c in x) + ")"
    t = "\t" * (ind + 1)
    out = "("
    first = True
    for c in x:
        if isinstance(c, list):
            out += "\n" + t + ser(c, ind + 1)
        else:
            out += ("" if first else " ") + ser(c)
        first = False
    return out + "\n" + "\t" * ind + ")"


def find(lst, key):
    return [c for c in lst if isinstance(c, list) and c and c[0] == key]


def U():
    return Q(str(uuid.uuid4()))


# ---------------- semboller ----------------
_libcache = {}


def lib_load(lib):
    if lib not in _libcache:
        _libcache[lib] = parse(open(os.path.join(KLIB, lib + ".kicad_sym"), encoding="utf-8").read())[0]
    return _libcache[lib]


def lib_symbol(lib, name):
    root = lib_load(lib)
    for s in find(root, "symbol"):
        if s[1] == name:
            ext = find(s, "extends")
            if not ext:
                return copy.deepcopy(s)
            par = lib_symbol(lib, ext[0][1])
            out = [c for c in par if not (isinstance(c, list) and c[0] == "property")]
            out[1] = Q(name)
            props = {p[1]: p for p in find(par, "property")}
            for p in find(s, "property"):
                props[p[1]] = p
            # alt birimlerin adini cocuga gore degistir
            for c in out:
                if isinstance(c, list) and c[0] == "symbol":
                    c[1] = Q(re.sub("^" + re.escape(ext[0][1]) + "_", name + "_", c[1]))
            idx = 2
            while idx < len(out) and not (isinstance(out[idx], list) and out[idx][0] == "symbol"):
                idx += 1
            out[idx:idx] = list(props.values())
            return copy.deepcopy(out)
    raise KeyError(f"{lib}:{name}")


def ad7193_symbol():
    root = parse(open(AD7193_LIB, encoding="utf-8").read())[0]
    return copy.deepcopy(find(root, "symbol")[0])


LIBSYM = {}   # lib_id -> sembol


def sym(lib_id):
    if lib_id not in LIBSYM:
        lib, name = lib_id.split(":")
        s = ad7193_symbol() if lib_id == "Tarti:AD7193" else lib_symbol(lib, name)
        s[1] = Q(lib_id)
        if lib_id == "Tarti:AD7193":   # is yeri sembolunde pin tipleri bidirectional; ERC icin duzelt
            tip = {"AVDD": "power_in", "DVDD": "power_in", "AGND": "power_in", "DGND": "power_in",
                   "REFIN1+": "input", "REFIN1-": "input", "BPDSW": "passive", "SYNC": "input",
                   "P0/REFIN2-": "input", "P1/REFIN2+": "input", "NC": "passive", "AINCOM": "passive"}
            for sub in find(s, "symbol"):
                for p in find(sub, "pin"):
                    n = str(find(p, "name")[0][1])
                    if n in tip:
                        p[1] = tip[n]
        LIBSYM[lib_id] = s
    return LIBSYM[lib_id]


def pins(lib_id):
    s = sym(lib_id)
    out = []
    for sub in find(s, "symbol"):
        m = re.search(r"_(\d+)_(\d+)$", sub[1])
        if m and m.group(2) == "2":
            continue
        for p in find(sub, "pin"):
            at = find(p, "at")[0]
            out.append(dict(type=p[1], x=float(at[1]), y=float(at[2]), a=int(float(at[3])) if len(at) > 3 else 0,
                            name=str(find(p, "name")[0][1]), num=str(find(p, "number")[0][1])))
    return out


# ---------------- devre ----------------
R_FP = "Resistor_SMD:R_0603_1608Metric"
C_FP = "Capacitor_SMD:C_0603_1608Metric"
# JST XH 2,5 mm (2 Ara kullanici: kablolar/soketler 2,5 mm; PH 2,0 mm yanlisti)
PH = lambda n: f"Connector_JST:JST_XH_B{n}B-XH-A_1x{n:02d}_P2.50mm_Vertical"

parcalar = []   # (ref, lib_id, deger, footprint, {pin: net}, (x, y))
yazilar = []    # (metin, x, y, boyut)
kutular = []    # (baslik, x0, y0, x1, y1, (r, g, b))


def P(ref, lib_id, val, fp, nets, xy):
    parcalar.append((ref, lib_id, val, fp, nets, xy))


def R(ref, val, a, b, xy, fp=R_FP):
    P(ref, "Device:R_Small", val, fp, {"1": a, "2": b}, xy)


def C(ref, val, a, b, xy, fp=C_FP):
    P(ref, "Device:C_Small", val, fp, {"1": a, "2": b}, xy)


def sira(x0, y, dx=12.7):
    i = [0]

    def nxt():
        p = (x0 + i[0] * dx, y)
        i[0] += 1
        return p
    return nxt


# ===== 1) GUC: USB, sarj, yuk paylasimi, 3V3 =====
kutular.append(("GÜÇ KATI  ·  USB-C, LiPo şarj, yük paylaşımı, 3,3 V", 14, 16, 152, 158, (255, 244, 230)))
P("J1", "Connector_Generic:Conn_01x04", "USB-C kart (V D- D+ G)", PH(4),
  {"1": "VBUS", "2": "USB_DN", "3": "USB_DP", "4": "GND"}, (27.94, 45.72))
P("U1", "Power_Protection:USBLC6-2SC6", "USBLC6-2SC6", "Package_TO_SOT_SMD:SOT-23-6",
  {"1": "USB_DN", "6": "USB_DN", "3": "USB_DP", "4": "USB_DP", "2": "GND", "5": "VBUS"}, (60.96, 45.72))
# Sarj: TP4056 (kullanicida modul olarak cok var, sokulecek). Pil NTC'si KULLANILMIYOR (2 Ara kullanici karari, NTC tipi
# belirsiz): TEMP = GND -> sicaklik denetimi kapali (datasheet). Pilin T kablosu bos kalir (yalitilir). CHRG/STDBY acik drenaj -> dogrudan GPIO, pull-up ESP dahili ve
# YALNIZ USB varken (harici pull-up USB yokken TP4056'yi besler). CHRG=0 sarj, STDBY=0 doldu, ikisi 1 = sicaklik/pil hatasi.
P("U2", "Battery_Management:TP4056-42-ESOP8", "TP4056 (333 mA)", "Package_SO:SOIC-8-1EP_3.9x4.9mm_P1.27mm_EP2.41x3.3mm_ThermalVias",
  {"V_{CC}": "VBUS", "CE": "VBUS", "GND": "GND", "EPAD": "GND", "TEMP": "GND", "BAT": "VBAT", "PROG": "CHG_PROG",
   "~{CHRG}": "CHG_STAT", "~{STDBY}": "CHG_STDBY"}, (104.14, 45.72))
# Pil: Power-Xtra PX603450 1170 mAh, 2 pinli soket (+ -); pilin T (NTC) kablosu baglanmaz. Pilin kendi PCM'i olmali.
P("J2", "Connector_Generic:Conn_01x02", "PX603450 (+ -)", PH(2), {"1": "VBAT_PIL", "2": "GND"}, (139.7, 45.72))
P("D1", "Device:D_Schottky", "SS14", "Diode_SMD:D_SMA", {"A": "VBUS", "K": "VSYS"}, (40.64, 76.2))
P("Q1", "Transistor_FET:AO3401A", "AO3401A (yük paylaşımı)", "Package_TO_SOT_SMD:SOT-23",
  {"G": "VBUS", "S": "VSYS", "D": "VBAT"}, (71.12, 78.74))
# DEPO ONCELIGI: XC6220 (Iq 8 uA) yerine depodaki AP2112K-3.3 (Iq ~55 uA). 1170 mAh pilde uyku yine ~2 yil
# mertebesi; LiPo kendi kendine bosalmasi (~%2-3/ay) zaten bu mertebede. Uyku omru kritikse XC6220'ye don.
P("U3", "Regulator_Linear:AP2112K-3.3", "AP2112K-3.3 (600 mA)", "Package_TO_SOT_SMD:SOT-23-5",
  {"VIN": "VSYS", "EN": "VSYS", "GND": "GND", "VOUT": "+3V3"}, (111.76, 78.74))
s = sira(25.4, 106.68, 11.43)
C("C1", "4.7u", "VBUS", "GND", s())
C("C2", "4.7u", "VBAT", "GND", s())
R("R1", "3.6k", "CHG_PROG", "GND", s())   # TP4056: 1200/R = 333 mA (0,28C @1170 mAh)
R("R3", "100k", "VBUS", "GND", s())
C("C3", "1u", "VSYS", "GND", s())
C("C4", "1u", "+3V3", "GND", s())
C("C5", "10u", "+3V3", "GND", s())
s = sira(25.4, 140.97, 11.43)
R("R14", "100k", "VBUS", "VBUS_DET", s())     # USB algilama: 5 V -> 2,5 V
R("R15", "100k", "VBUS_DET", "GND", s())
# Pil akim/gerilim olcer (gercek coulomb sayaci): INA219, kullanicinin modulunden sokulecek (cip + R100 shunt).
# Shunt pil (+) ile VBAT arasinda: sarj (pile giren, negatif) ve tuketim (pilden cikan, pozitif) ikisi de gecer.
# Ayar: PGA /2 (+-80 mV -> +-800 mA), 12 bit x 16 ortalama, I2C 0x40 (A0=A1=GND). Uykuda power-down (~6 uA).
R("RS1", "0R1", "VBAT_PIL", "VBAT", s(), fp="Resistor_SMD:R_2512_6332Metric")
C("C19", "100n", "+3V3", "GND", s())
R("R18", "4.7k", "+3V3", "I2C_SDA", s())
R("R19", "4.7k", "+3V3", "I2C_SCL", s())
C("C21", "100n", "VBUS", "GND", s())   # USBLC6 VBUS pini dekuplaji (U1 dibinde)
P("U7", "Sensor_Energy:INA219AxDCN", "INA219A (pil akımı, 0x40)", "Package_TO_SOT_SMD:SOT-23-8",
  {"IN+": "VBAT_PIL", "IN-": "VBAT", "GND": "GND", "VS": "+3V3", "SCL": "I2C_SCL", "SDA": "I2C_SDA", "A0": "GND", "A1": "GND"},
  (127.0, 137.16))

# ===== 2) MCU: ESP32-S3 =====
kutular.append(("İŞLEMCİ KATI  ·  ESP32-S3, USB, reset/boot, buzzer", 158, 16, 272, 191, (232, 242, 255)))
P("U4", "RF_Module:ESP32-S3-WROOM-1", "ESP32-S3-WROOM-1 (N16R8)", "RF_Module:ESP32-S3-WROOM-1",
  {"3V3": "+3V3", "GND": "GND", "EN": "EN", "IO0": "BOOT",
   "USB_D-": "USB_DN", "USB_D+": "USB_DP",
   # Pin atamasi PCB yerlesimine gore (30 Kas, kullanicinin ESP konumu: 90 derece, anten sagda).
   # Sol sutun (bati) -> guc + analog + dokunmatik1; alt sira (guney) -> ekran + LED + dokunmatik2 + buzzer.
   # Uyandirma: IO2 (dokunmatik2, RTC) + IO3 (USB, RTC). IO46 strap: CHG_STDBY (acik drenaj, pull-up yok).
   "IO3": "VBUS_DET", "IO46": "CHG_STDBY", "IO9": "CHG_STAT", "IO10": "I2C_SDA", "IO11": "I2C_SCL",
   "IO12": "AD_CS", "IO13": "AD_SCK", "IO14": "AD_DIN", "IO21": "AD_DOUT", "IO47": "AREG_EN", "IO48": "TOUCH1",
   "IO38": "BL_EN", "IO39": "LCD_CS", "IO40": "LCD_DC", "IO41": "LCD_RST", "IO42": "LCD_MOSI", "RXD0": "LCD_SCK",
   "TXD0": "LED", "IO2": "TOUCH2", "IO1": "BUZ"}, (213.36, 83.82))
s = sira(180.34, 137.16, 15.24)
R("R6", "10k", "+3V3", "EN", s())
C("C7", "1u", "EN", "GND", s())
C("C8", "10u", "+3V3", "GND", s())
C("C9", "100n", "+3V3", "GND", s())
R("R7", "1k", "LED", "LED_A", s())
s = sira(180.34, 157.48, 27.94)
P("SW1", "Switch:SW_Push", "RESET (tact 5,1x5,1)", "Button_Switch_SMD:SW_SPST_TL3342", {"1": "EN", "2": "GND"}, s())
P("SW2", "Switch:SW_Push", "BOOT (tact 5,1x5,1)", "Button_Switch_SMD:SW_SPST_TL3342", {"1": "BOOT", "2": "GND"}, s())
P("D2", "Device:LED", "LED kırmızı", "LED_SMD:LED_0603_1608Metric", {"A": "LED_A", "K": "GND"}, s())
# buzzer: dokunmatik tuslara sesli geri bildirim (dara, hedef, mod, dusuk pil). AKTIF (dahili osilator, 2,4 kHz):
# IO1 = 1 ses, 0 sessiz (PWM GEREKMEZ). Huaneng TMB12A05 (Robotistan 23977): 3-7 V, <=30 mA, O12x9,5, RM 7,6, bacak O0,6.
P("BZ1", "Device:Buzzer", "TMB12A05 aktif 5 V (3-7 V)", "Buzzer_Beeper:Buzzer_12x9.5RM7.6",
  {"+": "BUZ_V", "-": "BUZ_N"}, (182.88, 177.8))
# buzzer 3V3 LDO'dan degil VSYS'ten (3,4..4,8 V) beslenir: ~100 mA darbeler ESP/AD7193 rayina binmesin.
# VSYS 3,4..4,8 V, TMB12A05 calisma araligi 3-7 V icinde -> R23 0R (kopru; ses ayari gerekirse direnc takilir). D3 flyback.
R("R23", "0", "VSYS", "BUZ_V", (167.64, 177.8))
P("D3", "Device:D_Small", "1N4148WS", "Diode_SMD:D_SOD-323", {"A": "BUZ_N", "K": "BUZ_V"}, (213.36, 177.8))
P("Q3", "Transistor_FET:2N7002", "2N7002", "Package_TO_SOT_SMD:SOT-23", {"G": "BUZ", "S": "GND", "D": "BUZ_N"}, (236.22, 177.8))
R("R17", "100k", "BUZ", "GND", (256.54, 177.8))
# ekran arka isigi: modulun BL pininde surucu olup olmadigi bilinmiyor -> P-MOSFET ust taraf anahtar (3V3 -> BL).
# IO38 = BL_EN AKTIF DUSUK (0 = isik acik, PWM ters). R24 acilista/uykuda isigi kapali tutar.
P("Q4", "Transistor_FET:AO3401A", "AO3401A (ekran arka ışık)", "Package_TO_SOT_SMD:SOT-23",
  {"G": "BL_EN", "S": "+3V3", "D": "LCD_BL"}, (236.22, 165.1))
R("R24", "10k", "+3V3", "BL_EN", (256.54, 165.1))

# ===== 3) AD7193 olcum =====
kutular.append(("ÖLÇÜM KATI  ·  AD7193, kristal, analog 3,3 V", 278, 16, 408, 204, (234, 248, 236)))
P("U5", "Tarti:AD7193", "AD7193", "Package_SO:TSSOP-28_4.4x9.7mm_P0.65mm",
  {"MCLK1": "XTAL1", "MCLK2": "XTAL2", "SCLK": "AD_SCK", "CS": "AD_CS", "DIN": "AD_DIN", "DOUT/RDY": "AD_DOUT",
   "DVDD": "+3V3D", "DGND": "GND", "AVDD": "+3V3A", "AGND": "GNDA",
   "REFIN1+": "GNDA", "REFIN1-": "GNDA", "BPDSW": "GNDA", "SYNC": "+3V3D",
   # datasheet Tablo 5: pin 9 NC "Tie this pin to AGND"; AINCOM kullanilmiyor (tam diferansiyel) -> GNDA
   "NC": "GNDA", "AINCOM": "GNDA",
   # REFIN2 (P1/P0) kullanilir: kopru tarafinda (PCB yerlesimi). Kopru anahtari P3. AIN_P -> AIN2 (yazilimda isaret).
   "P1/REFIN2+": "EXC_P", "P0/REFIN2-": "GNDA", "P3": "EXC_EN",
   "AIN1": "AIN_N", "AIN2": "AIN_P"}, (337.82, 76.2))
P("Y1", "Device:Crystal", "4.9152MHz", "Crystal:Crystal_SMD_HC49-SD", {"1": "XTAL1", "2": "XTAL2"}, (297.18, 121.92))
P("U6", "Regulator_Linear:LP2985-3.3", "LP2985-3.3 (analog)", "Package_TO_SOT_SMD:SOT-23-5",
  {"VIN": "VSYS", "ON/~{OFF}": "AREG_EN", "GND": "GNDA", "BP": "AREG_BP", "VOUT": "+3V3A"}, (383.54, 121.92))
P("Q2", "Transistor_FET:AO3401A", "AO3401A (köprü besleme)", "Package_TO_SOT_SMD:SOT-23",
  {"G": "EXC_EN", "S": "+3V3A", "D": "EXC_P"}, (342.9, 124.46))
P("FB1", "Device:FerriteBead_Small", "120R@100MHz", "Inductor_SMD:L_0805_2012Metric", {"1": "+3V3", "2": "+3V3D"}, (289.56, 147.32))
P("FB2", "Device:FerriteBead_Small", "120R@100MHz", "Inductor_SMD:L_0805_2012Metric", {"1": "LC_SP", "2": "LC_SP_F"}, (302.26, 147.32))
P("FB3", "Device:FerriteBead_Small", "120R@100MHz", "Inductor_SMD:L_0805_2012Metric", {"1": "LC_SN", "2": "LC_SN_F"}, (314.96, 147.32))
s = sira(292.1, 167.64, 15.24)
R("R8", "10k", "LC_SP_F", "AIN_P", s())
R("R9", "10k", "LC_SN_F", "AIN_N", s())
C("C10", "100n", "AIN_P", "AIN_N", s())
C("C11", "22p", "XTAL1", "GNDA", s())
C("C12", "22p", "XTAL2", "GNDA", s())
R("R10", "10k", "+3V3", "AD_CS", s())
R("R11", "10k", "+3V3A", "EXC_EN", s())
s = sira(292.1, 190.5, 15.24)
C("C13", "100n", "+3V3D", "GND", s())
C("C14", "1u", "+3V3D", "GND", s())
C("C15", "100n", "+3V3A", "GNDA", s())
C("C16", "4.7u", "+3V3A", "GNDA", s())   # LP2985 kararlilik: Cout >= 2,2 uF
C("C17", "10n", "AREG_BP", "GNDA", s())
C("C18", "1u", "VSYS", "GNDA", s())
P("NT1", "Device:NetTie_2", "GND-GNDA", "NetTie:NetTie-2_SMD_Pad0.5mm", {"1": "GND", "2": "GNDA"}, s())   # 0R yerine bakir kopru (parca yok)
R("R13", "100k", "AREG_EN", "GND", s())   # acilista analog besleme kapali kalsin

# ===== 4) Konnektorler =====
kutular.append(("KONNEKTÖRLER  ·  yük hücresi, ekran, dokunmatik", 14, 194, 272, 240, (243, 240, 250)))
kutular.append(("NOTLAR", 14, 246, 272, 282, (245, 245, 245)))
P("J3", "Connector_Generic:Conn_01x04", "Yük hücresi (E- S+ S- E+)", PH(4),
  {"1": "GNDA", "2": "LC_SP", "3": "LC_SN", "4": "EXC_P"}, (33.02, 215.9))
P("J4", "Connector_Generic:Conn_01x08", "GMT147-01M ekran", PH(8),
  {"1": "GND", "2": "+3V3", "3": "LCD_SCK", "4": "LCD_MOSI", "5": "LCD_RST", "6": "LCD_DC", "7": "LCD_CS", "8": "LCD_BL"},
  (88.9, 220.98))
P("J5", "Connector_Generic:Conn_01x03", "TTP223 sol", PH(3), {"1": "+3V3", "2": "TOUCH1", "3": "GND"}, (139.7, 215.9))
P("J6", "Connector_Generic:Conn_01x03", "TTP223 sağ", PH(3), {"1": "+3V3", "2": "TOUCH2", "3": "GND"}, (180.34, 215.9))

# test noktalari (ilk calistirma / olcum): kartta O1,5 mm ped
for i, net in enumerate(["GND", "+3V3", "VSYS", "VBAT", "+3V3A"]):
    P(f"TP{i + 1}", "Connector:TestPoint", "~", "TestPoint:TestPoint_Pad_D1.5mm", {"1": net}, (205.74 + i * 12.7, 226.06))

# guc bayraklari (ERC: bu netleri pasif parcalar suruyor)
for i, net in enumerate(["VBUS", "VSYS", "GND", "GNDA", "+3V3D", "VBAT_PIL"]):
    P(f"#FLG0{i + 1}", "power:PWR_FLAG", "PWR_FLAG", "", {"1": net}, (205.74 + i * 10.16, 205.74))
yazilar.append(("Tüm bağlantılar net etiketleriyle yapılmıştır; aynı adı taşıyan etiketler birbirine bağlıdır.", 20, 280, 1.5))
yazilar.append(("Güç yönetimi (anahtarsız): Açma = TTP223 J6 (IO2, ext1 uyandırma). Kapama = uzun basma / zaman aşımı -> derin uyku.", 20, 259, 1.5))
yazilar.append(("Uykuda: AREG_EN (IO47) = 0 -> LP2985 kapalı (AD7193 + köprü susar; önce AD7193 power-down komutu). AP2112K Iq ~55 uA.", 20, 264, 1.5))
yazilar.append(("Şarj durumu: IO3 (VBUS_DET) USB var mı; TP4056: IO9 CHRG = 0 şarj, IO46 STDBY = 0 doldu, ikisi 1 = pil hatası (pull-up yalnız USB varken). Pil NTC'si kullanılmıyor (TEMP = GND). Pil: INA219 (I2C SDA IO10 / SCL IO11) akım + gerilim -> coulomb sayacı.", 20, 274, 1.5))
yazilar.append(("Uyku tüketimi ~65 uA (ESP32-S3 ~8 + 2x TTP223 + AP2112K ~55 + bölücü ~2) -> 1170 mAh pilde ~2 yıl. Parçalar depo önceliğiyle seçildi.", 20, 269, 1.5))


# ---------------- yazdir ----------------
def snap(v):
    return round(round(v / 0.635) * 0.635, 4)


def prop(name, val, x, y, hide=False, size=1.27):
    p = [ "property", Q(name), Q(val), ["at", round(x, 3), round(y, 3), 0]]
    if hide:
        p.append(["hide", "yes"])
    ef = ["effects", ["font", ["size", size, size]]]
    if size < 1.2:
        ef.append(["justify", "left"])
    p += [["show_name", "no"], ["do_not_autoplace", "no"], ef]
    return p


def ref_val(ref, val, X, Y, xs, ys, gizli):
    # iki pinli dikey parcalarda (R, C, FB) yazilar saga; digerlerinde ust/alt
    if len(set(round(x, 2) for x in xs)) == 1 and len(xs) == 2:
        return [prop("Reference", ref, X + 2.0, Y - 0.9, hide=gizli, size=1.1),
                prop("Value", val, X + 2.0, Y + 1.6, hide=gizli, size=1.1)]
    return [prop("Reference", ref, X, min(ys) - 3.2, hide=gizli), prop("Value", val, X, max(ys) + 3.2, hide=gizli)]


def etiket(net, x, y, a):
    la = {0: 180, 180: 0, 90: 270, 270: 90}[a % 360]
    j = ["justify", "left", "bottom"] if la in (0, 90) else ["justify", "right", "bottom"]
    return ["label", Q(net), ["at", snap(x), snap(y), la], ["effects", ["font", ["size", 1.27, 1.27]], j], ["uuid", U()]]


root_uuid = U()
govde = []
hatalar = []
kullanilan = set()
for ref, lib_id, val, fp, nets, (X, Y) in parcalar:
    kullanilan.add(lib_id)
    ps = pins(lib_id)
    eslesen = set()
    for key in nets:
        hit = [p for p in ps if p["num"] == key or p["name"] == key]
        if not hit:
            hatalar.append(f"{ref} ({lib_id}): '{key}' yok. Pinler: " + ", ".join(sorted({p['name'] for p in ps})))
        eslesen.update(id(p) for p in hit)
    xs = [X + p["x"] for p in ps]
    ys = [Y - p["y"] for p in ps]
    is_flag = lib_id.startswith("power:")
    inst = ["symbol", ["lib_id", Q(lib_id)], ["at", snap(X), snap(Y), 0], ["unit", 1], ["body_style", 1],
            ["exclude_from_sim", "no"], ["in_bom", "no" if is_flag else "yes"], ["on_board", "no" if is_flag else "yes"],
            ["in_pos_files", "yes"], ["dnp", "no"], ["uuid", U()],
            *ref_val(ref, val, X, Y, xs, ys, is_flag),
            prop("Footprint", fp, X, Y, hide=True),
            prop("Datasheet", "", X, Y, hide=True),
            prop("Description", "", X, Y, hide=True)]
    for p in {p["num"]: p for p in ps}.values():
        inst.append(["pin", Q(p["num"]), ["uuid", U()]])
    inst.append(["instances", ["project", Q(PROJE), ["path", Q("/" + root_uuid), ["reference", Q(ref)], ["unit", 1]]]])
    govde.append(inst)
    gor = set()
    for p in ps:
        px, py = snap(X + p["x"]), snap(Y - p["y"])
        if (px, py) in gor:
            continue
        gor.add((px, py))
        net = next((nets[k] for k in nets if k == p["num"] or k == p["name"]), None)
        if net:
            govde.append(etiket(net, px, py, p["a"]))
        elif p["type"] != "no_connect":
            govde.append(["no_connect", ["at", px, py], ["uuid", U()]])

for baslik, x0, y0, x1, y1, (cr, cg, cb) in kutular:
    govde.append(["rectangle", ["start", x0, y0], ["end", x1, y1],
                  ["stroke", ["width", 0.35], ["type", "solid"], ["color", 120, 120, 130, 1]],
                  ["fill", ["type", "color"], ["color", cr, cg, cb, 0.55]], ["uuid", U()]])
    govde.append(["text", Q(baslik), ["exclude_from_sim", "no"], ["at", x0 + 3, y0 + 6, 0],
                  ["effects", ["font", ["size", 2.4, 2.4], ["bold", "yes"], ["color", 40, 40, 60, 1]],
                   ["justify", "left", "bottom"]], ["uuid", U()]])
for metin, x, y, boy in yazilar:
    govde.append(["text", Q(metin), ["exclude_from_sim", "no"], ["at", snap(x), snap(y), 0],
                  ["effects", ["font", ["size", boy, boy], ["bold", "yes"] if boy > 2 else ["bold", "no"]],
                   ["justify", "left", "bottom"]], ["uuid", U()]])

if hatalar:
    print("\n".join(hatalar))
    sys.exit(1)

doc = ["kicad_sch", ["version", VERSION], ["generator", Q("eeschema")], ["generator_version", Q("10.0")],
       ["uuid", root_uuid], ["paper", Q("A3")],
       ["title_block", ["title", Q("Hassas Tartı - Ana Kart")], ["date", Q("2026-11-28")], ["rev", Q("v1")],
        ["company", Q("")], ["comment", 1, Q("ESP32-S3 + AD7193, 80 x 50 mm")]],
       ["lib_symbols"] + [LIBSYM[k] for k in sorted(kullanilan)]] + govde + \
      [["sheet_instances", ["path", Q("/"), ["page", Q("1")]]], ["embedded_fonts", "no"]]

with open(os.path.join(DIR, PROJE + ".kicad_sch"), "w", encoding="utf-8", newline="\n") as f:
    f.write(ser(doc) + "\n")

pro = os.path.join(DIR, PROJE + ".kicad_pro")
if not os.path.exists(pro):
    json.dump({"meta": {"filename": PROJE + ".kicad_pro", "version": 3}, "sheets": [[root_uuid, "Root"]]},
              open(pro, "w"), indent=2)

# net ozeti (web sayfasi icin)
ozet = {}
for ref, lib_id, val, fp, nets, xy in parcalar:
    if ref.startswith("#"):
        continue
    for k, n in nets.items():
        ozet.setdefault(n, []).append(f"{ref}.{k}")
json.dump({"parcalar": [dict(ref=r, deger=v, kilif=f.split(":")[-1], lib=l) for r, l, v, f, n, xy in parcalar if not r.startswith("#")],
           "netler": ozet}, open(os.path.join(DIR, "sema.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"{len([p for p in parcalar if not p[0].startswith('#')])} parca, {len(ozet)} net -> {PROJE}.kicad_sch")
