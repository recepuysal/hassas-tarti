# Hassas Tartı

0,1 g çözünürlüklü, dokunmatik kontrollü, şarj edilebilir masaüstü tartı — 152 × 130 × 26 mm.
Kasa CadQuery ile parametrik, elektronik KiCad 10 ile; ikisi de kodla üretilir.

## Yeni bilgisayarda başlamak
1. Depoyu klonla: `gh repo clone recepuysal/hassas-tarti` (ya da `git clone`).
2. **Kur.bat**'ı çalıştır → Python 3.12 + CadQuery kurulur.
3. (Şema için) [KiCad 10](https://www.kicad.org) kur.
4. **Goruntule.bat** → proje sayfası tarayıcıda açılır: http://127.0.0.1:8765

Claude Code ile devam ederken önce `CLAUDE.md`'yi okut — tüm kararlar ve sıradaki işler orada.

## Klasörler
- `tarti.py` — mekanik model (STL/STEP çıktıları köke yazılır)
- `viewer.html`, `goruntule.py` — proje sayfası ve canlı yenileyen yerel sunucu
- `elektronik/` — KiCad şeması (`tarti.kicad_sch`), üreteç (`sema_uret.py`), doğrulama (`kontrol.py`)

## Değişiklik yapınca
```bat
python tarti.py                       :: modeli yeniden üret
python elektronik\sema_uret.py        :: şemayı yeniden üret
python elektronik\kontrol.py          :: ERC + bağlantı kontrolü (0 hata olmalı)
```
Sayfa açıkken bunlara gerek yok; dosyayı kaydetmek yeterli, sayfa kendini günceller.
