# Hassas Tartı

2 kg kapasiteli, 0,1 g çözünürlüklü, dokunmatik kontrollü, şarj edilebilir masaüstü tartı — 152 × 130 × 26 mm.
Kasa CadQuery ile parametrik, elektronik KiCad 10 ile; ikisi de kodla üretilir.

**▶ Proje sayfası (3B model, kart, şema, malzeme): https://recepuysal.github.io/hassas-tarti/**

**Durum (2 Ara 2026):** PCB hazır (DRC 0 hata, açık bağlantı 0) · prototip sırada · yazılım başlamadı.

![Proje sayfası](docs/sayfa.png)

## Elektronik kart (80 × 50 mm, 2 katman)

![3B kart](elektronik/pcb/aci.png)

| Üst yüz | Alt yüz |
|---|---|
| ![Üst](elektronik/pcb/ust.png) | ![Alt](elektronik/pcb/alt.png) |

| Kat | Parçalar |
|---|---|
| İşlemci | ESP32-S3-WROOM-1-N16R8, yerel USB, RESET/BOOT, LED, TMB12A05 aktif buzzer (IO1 aç/kapa) |
| Ölçüm | AD7193 24-bit, oransal referans (REFIN2 = köprü beslemesi), 4,9152 MHz kristal, LP2985 analog 3,3 V, GND/GNDA ayrımı |
| Güç | USB-C kart → USBLC6 ESD → TP4056 şarj (333 mA) → yük paylaşımı (SS14 + AO3401A) → AP2112K-3.3 |
| Pil | PX603450 1170 mAh (kendi koruma devresi var), INA219 ile akım + gerilim (coulomb sayacı) |
| Ekran / tuşlar | 1,47" ST7789 SPI, arka ışık Q4 P-MOSFET (IO38 aktif düşük), 2× TTP223 dokunmatik |
| Konnektörler | JST XH 2,5 mm: USB-C 4p, batarya 2p, loadcell 4p, ekran 8p, sol/sağ buton 3p |

**Dosyalar:** [şema PDF](elektronik/tarti_sema.pdf) · [KiCad PCB](elektronik/tarti.kicad_pcb) · [KiCad şema](elektronik/tarti.kicad_sch) ·
[iBOM](elektronik/ibom/tarti_ibom.html) (indirip tarayıcıda aç) · [3B kart .glb](elektronik/pcb/tarti_pcb.glb)

<details><summary>Şema</summary>

![Şema](docs/sema.png)

</details>

## Yeni bilgisayarda başlamak
1. Depoyu klonla: `gh repo clone recepuysal/hassas-tarti` (ya da `git clone`).
2. **Kur.bat**'ı çalıştır → Python 3.12 + CadQuery kurulur.
3. (Şema/PCB için) [KiCad 10](https://www.kicad.org) kur. Otomatik yönlendirme için Freerouting 2.5 + Java 25 (`CLAUDE.md`).
4. **Goruntule.bat** → proje sayfası tarayıcıda açılır: http://127.0.0.1:8765

Claude Code ile devam ederken önce `CLAUDE.md`'yi okut — tüm kararlar ve sıradaki işler orada.

## Klasörler
- `tarti.py` — mekanik model (STL/STEP çıktıları köke yazılır)
- `viewer.html`, `goruntule.py` — proje sayfası ve canlı yenileyen yerel sunucu
- `elektronik/` — `sema_uret.py` şema, `pcb_uret.py` yerleşim (`pcb_yer.py`), `oto_yol.py` Freerouting + döküm,
  `yuvarlat.py` yay köşeli yollar, `ibom_uret.py` iBOM, `kontrol.py` ERC + bağlantı kontrolü
- `malzeme/` — fiyatlar · `yazilim/` — yazılım yapılacaklar listesi · `docs/` — README görselleri

## Değişiklik yapınca
```bat
python tarti.py                       :: modeli yeniden üret
python elektronik\sema_uret.py        :: şemayı yeniden üret
python elektronik\kontrol.py          :: ERC + bağlantı kontrolü (0 hata olmalı)
```
Sayfa açıkken bunlara gerek yok; dosyayı kaydetmek yeterli, sayfa kendini günceller (PCB de yeniden yönlendirilir).
