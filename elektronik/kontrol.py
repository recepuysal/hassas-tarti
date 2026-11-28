"""Semayi KiCad ile dogrular: ERC + netlist, tasarimdaki (sema.json) baglantilarla karsilastirir."""
import json, re, os, subprocess, collections, sys

D = os.path.dirname(os.path.abspath(__file__))
def kicad_cli():
    """En yeni KiCad kurulumundaki kicad-cli.exe (KICAD_DIR ile ezilebilir)."""
    import glob, re as _re
    if os.environ.get("KICAD_DIR"):
        return os.path.join(os.environ["KICAD_DIR"], "bin", "kicad-cli.exe")
    l = glob.glob(r"C:\Program Files\KiCad\*\bin\kicad-cli.exe")
    l.sort(key=lambda p: [int(x) for x in _re.findall(r"KiCad\\(\d+)\.?(\d*)", p)[0] if x] if _re.findall(r"KiCad\\(\d+)", p) else [0])
    return l[-1] if l else "kicad-cli"


K = kicad_cli()
sch = os.path.join(D, "tarti.kicad_sch")
subprocess.run([K, "sch", "erc", "--format", "json", "-o", os.path.join(D, "erc.json"), sch], capture_output=True)
subprocess.run([K, "sch", "export", "netlist", "--format", "kicadsexpr", "-o", os.path.join(D, "tarti.net"), sch],
               capture_output=True)

e = json.load(open(os.path.join(D, "erc.json"), encoding="utf-8"))
c = collections.Counter((v["severity"], v["type"]) for s in e["sheets"] for v in s["violations"])
print("ERC:", dict(c))
for s in e["sheets"]:
    for v in s["violations"]:
        if v["type"] not in ("lib_symbol_issues", "footprint_link_issues"):
            print("  ", v["severity"], v["description"], [i["description"] for i in v["items"]])

s = open(os.path.join(D, "tarti.net"), encoding="utf-8").read()
s = s[s.find("(nets"):]
gercek, fn = {}, collections.defaultdict(list)
for blk in re.split(r"\(net\s*\(code", s)[1:]:
    name = re.search(r'\(name "([^"]*)"\)', blk).group(1).lstrip("/")
    for r_, p_, f_ in re.findall(r'\(ref "([^"]+)"\)\s*\(pin "([^"]+)"\)(?:\s*\(pinfunction "([^"]*)"\))?', blk):
        gercek[(r_, p_)] = name
        fn[(r_, re.sub(r"_" + re.escape(p_) + "$", "", f_))].append(p_)   # pinfunction = "AD_NUMARA"
oz = json.load(open(os.path.join(D, "sema.json"), encoding="utf-8"))
hata = toplam = 0
for net, uclar in oz["netler"].items():
    for u in uclar:
        ref, key = u.split(".", 1)
        toplam += 1
        nums = [key] if (ref, key) in gercek else fn.get((ref, key), [])
        if not nums:
            print("BULUNAMADI", u, net); hata += 1; continue
        for n in nums:
            if gercek.get((ref, n)) != net:
                print("YANLIS", u, "->", gercek.get((ref, n)), "beklenen", net); hata += 1
print(f"netlist kontrol: {toplam} uc, {hata} hata")
sys.exit(1 if hata else 0)
