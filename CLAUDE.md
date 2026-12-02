# Hassas Tartı — Claude için proje notları

Bu dosya, projeye başka bir bilgisayarda / yeni bir Claude oturumunda devam edebilmek için tutulur.
Yeni oturumda önce bunu oku; önemli bir karar alınınca **bu dosyayı güncelle** ve commit'le.

## Proje
Timemore Basic 2 boyutunda (152 × 130 × 26 mm) kendi tasarımımız masaüstü tartı. Kasa CadQuery ile
parametrik, elektronik KiCad 10 ile. Ürün adı **genel** tutulur: "Hassas Tartı" — "kahve" kelimesi
ürün/sayfa/yazılarda geçmesin (kullanıcı isteği; klasör adı tarihsel olarak `kahve-tarti`).
Kullanıcı Türkçe konuşur; kısa, öz cevap ve az token tercih eder. Shapr3D (ücretsiz) kullanıyor,
CAD'de zorlanıyor → modeli biz kodla üretiyoruz, o STEP'i Shapr3D'de açıyor.

## Dosyalar
| Yol | Ne |
|---|---|
| `tarti.py` | CadQuery modeli → `*.step`, `*.stl`, `montaj.step`, `sahne.json` |
| `goruntule.py` + `viewer.html` | Proje sayfası (http://127.0.0.1:8765). `tarti.py` / `elektronik/sema_uret.py` değişince kendisi yeniden üretir |
| `Goruntule.bat` / `Kur.bat` | Sayfayı başlat / yeni PC'de kurulum (Python 3.12 + CadQuery) |
| `elektronik/sema_uret.py` | KiCad şemasını kodla üretir → `tarti.kicad_sch`, `sema.json` |
| `elektronik/pcb_uret.py` | KiCad python (`C:\Program Files\KiCad\10.0\bin\python.exe`) ile `tarti.net` → `tarti.kicad_pcb` yerleşim taslağı (YER sözlüğü); sunucu render PNG + GLB üretir (`elektronik/pcb/`). Yollar henüz çizilmedi. Sağ-arka M3 delik anten bölgesi yüzünden kenardan 9 mm (tarti.py ile eşleşik) |
| `elektronik/oto_yol.py` | KiCad python: DSN → Freerouting 2.5 (taşınabilir Java 25: `C:\Users\Monster\Tools\jdk-25.0.5.1+2-jre`, jar `C:\Users\Monster\Tools\freerouting`) → SES → GND/GNDA dökümü (analog bölge GNDA). Güç netleri 0,4 mm, pil 0,3 mm. pcb_uret.py yolları SİLER: yerleşim değişince bunu tekrar çalıştır |
| `elektronik/kontrol.py` | KiCad ERC + netlist'i tasarımla (`sema.json`) karşılaştırır — her şema değişikliğinden sonra çalıştır |
| `yazilim/yapilacaklar.json` | Yazılım yapılacaklar listesi; sayfadaki "Yazılım" sekmesinden işaretlenir/eklenir (POST /yazilim/kaydet). Yeni yazılım kararı çıkınca buraya madde ekle |
| `malzeme/fiyatlar.json` | Birim fiyatlar (USD, tahmini) + kur; sayfadaki Malzeme tablosundan düzenlenir (POST /malzeme/kaydet) |
| `elektronik/kaynak/AD7193.kicad_sym` | AD7193 sembolü (iş yeri kartından alınmış; iş yeri şeması repoda YOK) |

## Doğrulama alışkanlıkları
- Model değişince: tüm parçalar arası çakışma hacmi kontrolü (`intersect().Volume()`), `isValid()`.
- Şema değişince: `python elektronik/sema_uret.py && python elektronik/kontrol.py` → "0 hata" olmalı.
  ERC'deki `lib_symbol_issues` / `footprint_link_issues` uyarıları kicad-cli'nin kütüphane tablosu
  bulamamasından, gerçek hata değil.
- Sayfa JS'i değişince: `node --check` ile sözdizimi; mümkünse headless Edge ekran görüntüsü.

## Mekanik kararlar
- **Tek parça üst gövde** (üstü düz, ekran şeridi +2 mm) + **alt kapak**; ikisi YALNIZCA yük hücresi
  üzerinden bağlı (yanlarda 1 mm, altta 1,5 mm boşluk). Kullanıcı aşırı yük stopu / kapak vidası İSTEMEDİ.
- Ekran şeridi X=0 tarafı (ön), USB-C X=L duvarı (arka) tam ortada, yük hücresi ekseninde; dikeyde duvar ortası.
- Ekran GMT147-01M (üretici çizimi: PCB 20,96×44×1,2; cam 19,39×36,28×1,54; AA 17,39×32,35 kart merkezinde;
  cam 0,94 mm pin tarafına kayık; 2× Ø3,5 delik → gövdede hizalama pimleri). Pencere 17,6×32,55.
- Pleksi 24×39×**1 mm** R3, cebinde üst yüzeyle aynı hizada; altında 0,7 mm dudak.
- 2× TTP223 (15×11) ekranın iki yanında, tavanda 0,9 mm plastik kalacak cep; üstte eğimli kavisli kare oyuk.
- Pil **Power-Xtra PX603450 1170 mAh** (30 Kas kararı; eski PX505060 2000 mAh bırakıldı): 6,0×34×50 mm pil kodundan, üretici belgesi YOK → kumpasla ölçülüp tarti.py PIL_T/PIL_G/PIL_U/PIL_PCM'e yazılacak. 3 kablo + T (NTC). Vidalı tutucu (2× M3), ana bölmede ortalı (önde). Ana PCB 80×50 R3, yük hücresinin arkasında,
  4× M3 tavandan sarkan bos (üst yüz tavana bakar, 8 mm bileşen payı).
- USB-C: ayrı 12×15 mm 4P kart (robiz RBZ.100.026: V D− D+ G, **CC dirençleri yok**), raf + kelepçe 2× M3.
- Yük hücresi gövde bağlantısı (30 Kas güçlendirildi): ALT_TAKOZ 3→2 ile hücre 1 mm alçaldı, üst takoz 3,8 mm; somun altında 1,2 mm et, vida deliği tavanı delmez (M3x16, daha uzun KULLANMA); takozun etrafında hücreye değmeyen yaka (-X 4 mm, +X 6 mm hücreden 1 mm yukarıda) + tavana pah. Somun girişleri: uçtaki somun -Y'den (+Y'de PCB bosu engel), diğeri +Y'den; -Y yolunda parmak payı için pil tutucu vidaları yer değiştirdi: şerit tarafı pil_cy−16, karşı taraf pil_cy+16 (önü ~40 mm açık). Kapak altındaki M4 vidalar 1 mm kısaldı. Önceden: takoz yalnız 2,8 mm → sıcak gömme somun YOK; yandan sürülen normal M3 somun cebi, alttan M3×16 vida; kapakta vida başı cepleri (baş kapağa değmesin). Sıcak gömme somun: https://www.robotizmo.net/insert-cakma-somun-m3-yukseklik-3mm (İzmo3872, M3, dış Ø4,5, boy 3 mm, pirinç) → delik Ø4,0 (M3_INSERT), derinlik ≥ 4 mm; PCB bosları Ø8.
- **Karar: 2 kg yük hücresine geçilecek** (kullanıcı: "2 kg daha mantıklı"). Aynı 80×12,7×12,7 ölçü, model değişmez. 1 mV/V, 3,3 V → 1 g ≈ 1,65 µV; AD7193 ile 0,05 g kararlı, doğruluk ~±0,5 g (5 kg: ±1,5 g). Ekranda 0,1 g gösterilecek. Eldeki 5 kg geçici çalışır.
- Yük hücresi (eldeki) motorobit 5 kg 80×12,7×12,7, 1 mV/V — **delik ölçüleri doğrulanmadı** (M4, uçtan 5/20 mm varsayım).
- Alt kapak → yük hücresi: M4×10 havşa (DIN 7991, baş Ø8 × 2,48); delik Ø5,0 (4,5 baskıda dar geldi, 30 Kas test), havşa 90° Ø9. Gövde takozu M3 somun cebi testte cuk oturdu.
- Su: etek altında damlama oluğu, tartma yüzeyinde 0,5 mm silikon ped cebi; alt kapakta "HASSAS TARTI" yazısı.

## Elektronik kararlar
- **DEPO ÖNCELİĞİ (kullanıcı kuralı, 30 Kas):** parça seçerken önce depodaki malzemeyi kullan (LabStock envanter dışa aktarımı, ör. `Downloads\labstock-envanter-2026-11-30.xlsx`); yoksa satın alma. Sayfadaki Malzeme tablosunda `ELDE` listesi = depoda olanlar. **Dirençler (0603) depoda tam set** — envanterde kaydı olmasa da her değer var, direnç değerini depoya göre değiştirme.
  Depoda YOK (satın alınacak): ESP32-S3-WROOM-1, Ø12×9,5 aktif buzzer TMB12A05 (Robotistan), 10 nF 0603 (C17), JST-XH 2,5 mm konnektörler (pil soketi hariç), USB-C kart.
  **TP4056 modülünden sökülecek** (kullanıcıda çok var): TP4056 (ESOP-8). HUZZAH32/MCP73831 planı bırakıldı (NTC girişi yok). **INA219 modülünden sökülecek**: INA219 çipi (SOT-23-8) + R100 shunt (2512). HUZZAH32'nin pil monitörü sadece 100k/100k bölücü (IO35) — bizde 1M/1M zaten var. HUZZAH32'nin ESP32-WROOM-32'si S3 değil, kullanılmaz; 4,9152 MHz kristal 1 adet (kılıfı doğrula, şemada HC49-SD).
- ESP32-S3-WROOM-1; AD7193 + 4,9152 MHz kristal (2×22 pF).
- Ayrı analog LDO LP2985-3.3 (+3V3A, Cout 4,7 µF — LP2985 ≥2,2 µF ister); oransal referans REFIN2 (P1/REFIN2+ = EXC_P, P0/REFIN2− = GNDA; REFIN1± GNDA'ya) — köprü tarafında olduğu için (PCB); köprü anahtarı AD7193 P3; AIN_P → AIN2, AIN_N → AIN1 (yazılımda işaret); AD7193 SYNC → +3V3D (boşta kalırsa filtre resetlenir); köprü AO3401A ile P0'dan anahtarlı. Giriş filtresi FB(120R 0805) + 10k + 100n. GND–GNDA NetTie (0R yerine).
  LP2985-4.5 pille çalışmadığı için kullanılmadı.
- Güç: USBLC6 ESD → TP4056 (modülden, Rprog 3,6k = 333 mA, TEMP = GND) → yük paylaşımı (SS14 + AO3401A, depodan) → AP2112K-3.3 (Iq ~55 µA; XC6220 Iq 8 µA'dan vazgeçildi, uyku ömrü kritikse geri dön).
- **Açma/kapama anahtarı YOK**: dokunmatik2 (J6, IO2) derin uykudan uyandırır; uyku öncesi AD7193 power-down,
  IO47 = AREG_EN ile LP2985 kapatılır. Uyku ~65 µA (AP2112K 55 + bölücü 1M/1M 2) → 1170 mAh'ta ~2 yıl; LiPo kendi boşalması bu mertebede.
- Pil/şarj: (yedek VBAT bölücü R4/R5/C6 kaldırıldı — pin yetmedi, VBAT'ı INA219 ölçüyor), IO3 = VBUS_DET (100k/100k), IO9 = TP4056 CHRG, IO46 = TP4056 STDBY (açık drenaj, harici
  pull-up YOK: USB yokken TP4056'yı besler; ESP dahili pull-up yalnız VBUS_DET=1 iken). USB yok → %, CHRG 0 → şarj, STDBY 0 → doldu, ikisi 1 → sıcaklık/pil hatası.
- **Pil ölçümü = INA219 coulomb sayacı** (MAX17048 yerine, kullanıcı kararı 30 Kas): shunt 0,1 Ω pil(+) J2 → VBAT arasında (şarj ve tüketim ikisi de geçer), U7 INA219A 0x40, I2C IO10 SDA / IO11 SCL, 4,7k pull-up +3V3. Ayar: CONFIG 0x0E67 (PGA/2 ±800 mA, 12 bit ×16), CAL 4096 (0,1 mA/LSB); uykuda 0x0E60 power-down. SOT-23-8 pedlerine PCB'de yerel 0,15 mm açıklık. Ayrıntı: yazilim/yapilacaklar.json "Pil ve şarj". IO1 1M/1M bölücü yedek.
- **Pil sıcaklığı KULLANILMIYOR** (2 Ara kullanıcı kararı, NTC tipi belirsiz): J2 2 pin (+, −), TP4056 TEMP = GND (sıcaklık denetimi kapalı), R22 kaldırıldı. Pilin T kablosu yalıtılıp boşta. Pilin kendi PCM'i olmalı.
- **Pinler (30 Kas, kullanıcının ESP konumuna göre — ESP 90° döndü, anten sağ kenardan dışarı):** ekran BL38 (BL_EN, aktif düşük, Q4) CS39 DC40 RST41 MOSI42 SCK RXD0 · AD7193 CS12 SCK13 DIN14 DOUT21 AREG_EN47 · dokunmatik1 IO48, dokunmatik2 IO2 · VBUS_DET3 STDBY46 CHRG9 · I2C SDA10 SCL11 · BUZ1 · LED TXD0 · BOOT0 · USB 19/20 · IO45 boş. Sol sütun (batı) → güç + analog + dokunmatik1; alt sıra (güney) → ekran + LED + dokunmatik2 + buzzer; üst sıra yalnız USB/EN/3V3. Uyandırma: IO2 (dokunmatik2) + IO3 (USB), RTC GPIO. IO46 = STDBY (açık drenaj, pull-up yok → BOOT çalışır).
- **Dil kararı AÇIK:** Rust (esp-idf-svc, std — no_std esp-hal değil) mi Arduino/C++ mı, kullanıcı kararsız. Karşılaştırma yazilim/yapilacaklar.json Kurulum'da.
- OTA güç kesintisi: A/B yuva + otadata çift kopya → eski sürüm korunur; brownout açık; USB-Serial-JTAG (OTG değil) ile her zaman USB kurtarma; isteğe bağlı factory bölümü; iki test maddesi var.
- **OTA zorunlu** (kullanıcı kararı): iki OTA yuvalı bölüm tablosu + rollback ilk günden; geliştirmede espota, kullanıcıda GitHub Releases + HTTPS; pil <%30 ve USB yoksa güncelleme yok.
- Buzzer: **Huaneng TMB12A05 aktif manyetik** (2 Ara kullanıcı: Robotistan 23977; datasheet 3–7 V, ≤30 mA, 2,4 kHz, Ø12×9,5, RM 7,6 → footprint Buzzer_12x9.5RM7.6 birebir) + 2N7002 + 1N4148WS. **IO1 = 1 ses / 0 sessiz, PWM yok.** Besleme VSYS (3,4–4,8 V, aralık içinde), R23 0R köprü.
- Ekran arka ışığı (2 Ara): modülde sürücü olup olmadığı bilinmediğinden Q4 AO3401A üst taraf anahtar (+3V3 → J4 BL), kapı IO38 = BL_EN **aktif düşük** (0 = açık, PWM ters), R24 10k pull-up açılışta/uykuda kapalı tutar. Q4/R24 J4'ün üstünde (GNDA dışı). Boyu 9,5 mm → tarti.py PCB_PAY 8 → 10,5 (kart üst yüzü Z=11, çakışma 0). Sıcaklık telafisi AD7193 dahili sensörüyle (yazılım).
- Proje sayfasında Kılavuz sekmesi (taslak) var; yazılım davranışı değişince orayı da güncelle.
- Tuşlar: sol = güç/dara (kısa dara, uzun kapat), sağ = sayaç/mod (kısa başlat/durdur, çift sıfırla, uzun mod).

## Son durum (2 Ara 2026)
- Mekanik model, şema (ERC temiz, 208 uç doğrulandı) ve proje sayfası hazır.
- **PCB yönlendirildi** (oto_yol.py: Freerouting + GND/GNDA dökümü + dikiş via). DRC: açık bağlantı 0, hata 0 (repo kuralı min yol 0,15);
  masaüstü kuralında (0,2) AD_DOUT'ta 2 kısa 0,15 mm parça hata verir. Termal via delikleri pcb_uret.py'de 0,2 → 0,3 mm (JLCPCB 2 katman en küçük delik).
- Yollar yay köşeli (kullanıcı stili): elektronik/yuvarlat.py, oto_yol.py dökümden önce çağırır (R ≤ 1,5 mm, boşluk denetimli).
  iBOM: KiCad Python ile `elektronik/ibom_uret.py` → elektronik/ibom/tarti_ibom.html (pip --user InteractiveHtmlBom; wx uyarıları susturulur).
- Serigrafi (kullanıcı stili): yalnız küçük referans; konnektör önünde pin hizasında kutulu pin adları + konnektör adı
  (pcb_yer.py PIN_ETIKET), RESET/BOOT yazılı aynı hizada butonlar (BUTON_ADI), montaj deliği beyaz çember,
  Novafab logosu kaynak/Novafab.png'den (sol alt) + altında "HASSAS TARTI v1".
- Kristal Y1 AD7193 XTAL pinlerinin hemen altında (1 Ara inceleme önerisi). U2 3B modeli: kütüphane yolu yanlış, pcb_uret.py MODEL_DUZELT.
- Kullanıcının KiCad'de açtığı kopya: `OneDrive…\Masaüstü\Hassas Tarti KiCad` (kendi .kicad_pro'su, kurallar orada) — üretimden sonra
  sch/pcb/pdf oraya kopyalanır, .kicad_pro'ya dokunulmaz.
- Modül kararı: **ESP32-S3-WROOM-1-N16R8 kalıyor** (WROOM-32D/ESP-12F değerlendirildi, vazgeçildi); kullanıcı Özdisan'dan alacak.
- Yük hücresi gövde bağlantısı yandan sürülen M3 somunla; sıcak gömme somun İzmo3872'ye göre Ø4,0.

- **Repo HERKESE AÇIK** (2 Ara kullanıcı kararı) + GitHub Pages: https://recepuysal.github.io/hassas-tarti/ (main kökünden; index.html → viewer.html). viewer.html 127.0.0.1/localhost dışında statik modda çalışır (dosyaları bir kez yükler, zip → GitHub arşivi, kaydetme yok). Push = site güncellenir; README görselleri docs/.

## Sıradaki işler
1. Deneme baskısı parçası: ekran şeridi kesiti (pleksi, ekran pimleri, TTP223 cepleri) + USB yuvası + sıcak gömme somun test delikleri
   Ø3,8 / 4,0 / 4,2 + yük hücresi M3 somun cebi. (Kullanıcıya önerildi, henüz yapılmadı.)
2. PCB inceleme (1 Ara) açık maddeleri: buzzer (VSYS + R23) ve ekran BL (Q4) 2 Ara'da çözüldü; 0,15 mm gerek kalmadı.
   AD7193 pinleri (2 Ara) datasheet Tablo 5 (Rev. A, üçüncü taraf kopya) ile 28/28 eşleşti; pin 9 NC ve AINCOM → GNDA yapıldı.
   Datasheet kristal kondansatöründen söz etmiyor → C11/C12 22 pF ilk kartta takılı denenir; salınmazsa yazılım iç 4,92 MHz saate
   geçer (MODE CLK1:0 = 10, açılış varsayılanı). Yazılım: BUF=1 (açılış varsayılanı) kalmalı, girişte 10k seri var.
   Pil PCM: pilin üstünde küçük koruma devresi var (2 Ara kullanıcı gözlemi; DW01+8205 tipi beklenir). Kalan: masaüstü .kicad_pro min yol 0,2 → 0,15 (AD_DOUT 1 mm boyun, kullanıcı KiCad'de yapacak);
   Datasheet/MPN yok → pin kontrolleri tutarlılık düzeyinde.
3. ESP32-S3 yazılımı — DİL KARARI AÇIK (Rust esp-idf-svc / Arduino C++). Notlar: yazilim/yapilacaklar.json (45+ madde).
4. 2 kg yük hücresi al; deliklerini ölç (M4, uçtan 5/20 mm varsayım), modele işle.
5. USB-C kartı şimdilik 4 pinli (CC direnci yok) — sadece USB-A → C kabloyla şarj/yükleme. İleride CC dirençli 6 pinli kart.