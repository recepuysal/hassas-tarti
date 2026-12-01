"""Basit canli goruntuleyici.
- Tarayicida 3B gorunum acar (STL'ler).
- tarti.py degisince modeli yeniden uretir, STL degisince sayfa kendini yeniler.
Calistir: Goruntule.bat (ya da python goruntule.py)
"""
import http.server, json, os, subprocess, sys, threading, time, webbrowser

DIR = os.path.dirname(os.path.abspath(__file__))
PORT = 8765
STLS = ["ust_govde.stl", "alt_kapak.stl", "yuk_hucresi.stl", "pil.stl", "pil_tutucu.stl", "pcb_alani.stl", "usb_kart.stl", "usb_kelepce.stl", "ekran_cam.stl", "ekran_kart.stl", "pleksi.stl"]
durum = {"surum": 0, "mesaj": "hazir", "elk": 0}
def kicad_cli():
    """En yeni KiCad kurulumundaki kicad-cli.exe (KICAD_DIR ile ezilebilir)."""
    import glob, re as _re
    if os.environ.get("KICAD_DIR"):
        return os.path.join(os.environ["KICAD_DIR"], "bin", "kicad-cli.exe")
    l = glob.glob(r"C:\Program Files\KiCad\*\bin\kicad-cli.exe")
    l.sort(key=lambda p: [int(x) for x in _re.findall(r"KiCad\\(\d+)\.?(\d*)", p)[0] if x] if _re.findall(r"KiCad\\(\d+)", p) else [0])
    return l[-1] if l else "kicad-cli"


KCLI = kicad_cli()
ELK = os.path.join(DIR, "elektronik")


def elk_uret():
    """sema_uret.py -> kicad_sch, sonra PDF + SVG (web sayfasi icin)"""
    durum["mesaj"] = "sema uretiliyor..."
    r = subprocess.run([sys.executable, os.path.join(ELK, "sema_uret.py")], cwd=ELK, capture_output=True, text=True)
    if r.returncode != 0:
        durum["mesaj"] = "HATA (sema): " + (r.stdout + r.stderr).strip().splitlines()[-1]
        return
    sch = os.path.join(ELK, "tarti.kicad_sch")
    subprocess.run([KCLI, "sch", "export", "pdf", "-o", os.path.join(ELK, "tarti_sema.pdf"), sch], capture_output=True)
    subprocess.run([KCLI, "sch", "export", "svg", "-o", os.path.join(ELK, "svg"), sch], capture_output=True)
    subprocess.run([KCLI, "sch", "export", "netlist", "--format", "kicadsexpr", "-o", os.path.join(ELK, "tarti.net"), sch],
                   capture_output=True)
    durum["mesaj"] = "sema: " + r.stdout.strip()
    durum["elk"] += 1
    pcb_uret()


def pcb_uret():
    """tarti.net -> pcb_uret.py (KiCad python) -> tarti.kicad_pcb, sonra goruntuler + GLB"""
    kpy = os.path.join(os.path.dirname(KCLI), "python.exe")
    if not os.path.exists(kpy):
        return
    durum["mesaj"] = "pcb uretiliyor..."
    # oto_yol.py = pcb_uret.py (yerlesim) + Freerouting + GND dokumu; jar/java yoksa yalniz yerlesim
    betik = "oto_yol.py" if os.path.exists(os.path.join(os.path.expanduser("~"), "Tools", "freerouting")) else "pcb_uret.py"
    durum["mesaj"] = "pcb uretiliyor (%s)..." % betik
    r = subprocess.run([kpy, os.path.join(ELK, betik)], cwd=ELK, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        durum["mesaj"] = "HATA (pcb): " + (r.stdout + r.stderr).strip().splitlines()[-1]
        return
    pcb, cik = os.path.join(ELK, "tarti.kicad_pcb"), os.path.join(ELK, "pcb")
    os.makedirs(cik, exist_ok=True)
    ortak = ["--width", "1600", "--height", "1000", "--quality", "high", "--background", "opaque"]
    subprocess.run([KCLI, "pcb", "render", "-o", os.path.join(cik, "ust.png"), "--side", "top", "--zoom", "0.95", *ortak, pcb], capture_output=True)
    subprocess.run([KCLI, "pcb", "render", "-o", os.path.join(cik, "alt.png"), "--side", "bottom", "--zoom", "0.95", *ortak, pcb], capture_output=True)
    subprocess.run([KCLI, "pcb", "render", "-o", os.path.join(cik, "aci.png"), "--side", "top", "--perspective", "--rotate", "-35,0,25",
                    "--zoom", "0.85", *ortak, pcb], capture_output=True)
    # hafif GLB: pedler haric (ucgen sayisi ~yariya iner), VRML modeller
    subprocess.run([KCLI, "pcb", "export", "glb", "-o", os.path.join(cik, "tarti_pcb.glb"),
                    "--include-silkscreen", "--include-soldermask", pcb], capture_output=True)
    # yerlesim cizimi: PDF -> PNG (SVG cok agir, kaydirirken donuyordu)
    import glob, shutil, tempfile
    gecici = tempfile.mkdtemp()
    subprocess.run([KCLI, "pcb", "export", "pdf", "-o", os.path.join(gecici, "y.pdf"), "--layers", "Edge.Cuts,F.Fab,F.Silkscreen,F.Cu",
                    "--mode-single", "--sketch-pads-on-fab-layers", pcb], capture_output=True)
    try:
        import fitz
        sayfa = fitz.open((glob.glob(os.path.join(gecici, "*.pdf")) + [os.path.join(gecici, "yok.pdf")])[0])[0]
        alan = fitz.Rect()
        for c in sayfa.get_drawings():
            alan |= c["rect"]
        alan = (alan + (-8, -8, 8, 8)) & sayfa.rect
        sayfa.get_pixmap(dpi=300, clip=alan).save(os.path.join(cik, "yerlesim.png"))
    except Exception as e:
        print("yerlesim png:", e)
    shutil.rmtree(gecici, ignore_errors=True)
    _son = [l for l in (r.stdout or "").splitlines() if "->" in l]
    durum["mesaj"] = "pcb: " + (_son[-1] if _son else "tamam")
    durum["elk"] += 1


def mtime(f):
    try:
        return os.path.getmtime(os.path.join(DIR, f))
    except OSError:
        return 0


def uret():
    durum["mesaj"] = "model uretiliyor..."
    r = subprocess.run([sys.executable, "-W", "ignore", os.path.join(DIR, "tarti.py")],
                       cwd=DIR, capture_output=True, text=True)
    durum["mesaj"] = r.stdout.strip() if r.returncode == 0 else "HATA: " + r.stderr.strip().splitlines()[-1]
    print(durum["mesaj"])


def pcb_mtime():
    """pcb_uret.py + yerlesim tablosu pcb_yer.py: hangisi degisirse PCB yeniden uretilir"""
    return max(mtime(os.path.join("elektronik", f)) for f in ("pcb_uret.py", "pcb_yer.py", "oto_yol.py"))


def izle():
    son_sema = mtime(os.path.join("elektronik", "sema_uret.py"))
    son_pcb = pcb_mtime()
    son_py = mtime("tarti.py")
    son_stl = [mtime(f) for f in STLS]
    if not all(son_stl):
        uret()
    while True:
        time.sleep(1)
        if mtime(os.path.join("elektronik", "sema_uret.py")) != son_sema:
            son_sema = mtime(os.path.join("elektronik", "sema_uret.py"))
            elk_uret()
            son_pcb = pcb_mtime()
        if pcb_mtime() != son_pcb:
            son_pcb = pcb_mtime()
            pcb_uret()
        if mtime("tarti.py") != son_py:
            son_py = mtime("tarti.py")
            uret()
        yeni = [mtime(f) for f in STLS]
        if yeni != son_stl:
            son_stl = yeni
            durum["surum"] += 1


class H(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=DIR, **k)

    def do_GET(self):
        if self.path.startswith("/durum"):
            b = json.dumps(durum).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(b)
            return
        if self.path.startswith("/indir/hepsi.zip"):
            import io, zipfile, glob
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
                for p in sorted(glob.glob(os.path.join(DIR, "*.st[el]p")) + glob.glob(os.path.join(DIR, "*.stl"))
                                + [os.path.join(DIR, "tarti.py")]):
                    klasor = "step" if p.endswith(".step") else "stl" if p.endswith(".stl") else "kaynak"
                    z.write(p, f"hassas-tarti/{klasor}/{os.path.basename(p)}")
            b = buf.getvalue()
            self.send_response(200)
            self.send_header("Content-Type", "application/zip")
            self.send_header("Content-Disposition", 'attachment; filename="hassas-tarti.zip"')
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)
            return
        if self.path.startswith("/indir/elektronik.zip"):
            import io, zipfile
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
                for ad in ["tarti.kicad_sch", "tarti.kicad_pcb", "tarti.kicad_pro", "tarti_sema.pdf", "tarti.net", "sema_uret.py", "pcb_uret.py",
                           "kontrol.py", "kaynak/AD7193.kicad_sym", "pcb/tarti_pcb.glb"]:
                    p = os.path.join(ELK, ad)
                    if os.path.exists(p):
                        z.write(p, f"hassas-tarti-elektronik/{ad}")
            b = buf.getvalue()
            self.send_response(200)
            self.send_header("Content-Type", "application/zip")
            self.send_header("Content-Disposition", 'attachment; filename="hassas-tarti-elektronik.zip"')
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)
            return
        if self.path.startswith("/boyut"):
            import glob
            b = json.dumps({os.path.basename(p): os.path.getsize(p)
                            for p in glob.glob(os.path.join(DIR, "*.st*"))}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(b)
            return
        if self.path == "/" or self.path.startswith("/?"):
            self.path = "/viewer.html"
        super().do_GET()

    def do_POST(self):
        # yazilim notlari: sayfadan isaretlenen / eklenen maddeler dosyaya yazilir (repo ile tasinir)
        hedefler = {"/yazilim/kaydet": ("yazilim", "yapilacaklar.json", "gruplar"),
                    "/malzeme/kaydet": ("malzeme", "fiyatlar.json", "fiyat")}
        hedef = next((v for k, v in hedefler.items() if self.path.startswith(k)), None)
        if hedef:
            try:
                n = int(self.headers.get("Content-Length", 0))
                veri = json.loads(self.rfile.read(n).decode("utf-8"))
                assert hedef[2] in veri
                veri["guncelleme"] = time.strftime("%Y-%m-%d")
                os.makedirs(os.path.join(DIR, hedef[0]), exist_ok=True)
                with open(os.path.join(DIR, hedef[0], hedef[1]), "w", encoding="utf-8") as f:
                    json.dump(veri, f, ensure_ascii=False, indent=2)
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b"ok")
            except Exception as e:
                self.send_response(400)
                self.end_headers()
                self.wfile.write(str(e).encode())
            return
        self.send_response(404)
        self.end_headers()

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    threading.Thread(target=izle, daemon=True).start()
    # Agda paylasmak icin: set TARTI_HOST=0.0.0.0 (varsayilan yalniz bu PC)
    host = os.environ.get("TARTI_HOST", "127.0.0.1")
    srv = http.server.ThreadingHTTPServer((host, PORT), H)
    url = f"http://127.0.0.1:{PORT}/"
    print("Goruntuleyici:", url, " (kapatmak icin bu pencereyi kapat)")
    if host == "0.0.0.0":
        import socket
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            s.connect(("10.255.255.255", 1))
            print("Agdaki adres: http://%s:%d/" % (s.getsockname()[0], PORT))
        finally:
            s.close()
    webbrowser.open(url)
    srv.serve_forever()

