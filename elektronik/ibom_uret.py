"""Interactive HTML BOM (iBOM) uretir -> ibom/tarti_ibom.html.  KiCad'in Python'u ile:  python ibom_uret.py
iBOM (pip InteractiveHtmlBom) KiCad 10'da iki eski cagri yapar ve wxWidgets uyari penceresi acar:
eklenti kaydi (ActionPlugin) ve katmansiz PCB_VIA.GetWidth(). Ikisi de burada susturulur.
"""
import os, sys
import pcbnew

try:
    import wx
    wx.DisableAsserts()
except Exception:
    pass
pcbnew.ActionPlugin.register = lambda self: None          # komut satirinda eklenti kaydi yok
_gw = pcbnew.PCB_VIA.GetWidth
pcbnew.PCB_VIA.GetWidth = lambda self, *a: _gw(self, *a) if a else _gw(self, pcbnew.F_Cu)

D = os.path.dirname(os.path.abspath(__file__))
sys.argv = ["generate_interactive_bom", os.path.join(D, "tarti.kicad_pcb"), "--no-browser",
            "--dest-dir", os.path.join(D, "ibom"), "--name-format", "tarti_ibom",
            "--include-tracks", "--include-nets", "--checkboxes", "Hazir,Lehimlendi",
            "--show-fields", "Value,Footprint"]
from InteractiveHtmlBom.generate_interactive_bom import main
main()
