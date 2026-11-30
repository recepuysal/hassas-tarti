import cadquery as cq
g=cq.importers.importStep("ust_govde.step"); k=cq.importers.importStep("alt_kapak.step")
lc_x0=(34.95+152)/2-8-40; cy=65; H=26
t=g.intersect(cq.Workplane().box(46,30,9.5,centered=False).translate((lc_x0-6,cy-15,H-2-9.5)))
t=t.rotate((0,0,0),(1,0,0),180)  # tavan tabla uzerine
bb=t.val().BoundingBox(); t=t.translate((-bb.xmin,-bb.ymin,-bb.zmin))
x1=lc_x0+80
a=k.intersect(cq.Workplane().box(34,30,6.5,centered=False).translate((x1-29,cy-15,-0.5)))
bb2=a.val().BoundingBox(); a=a.translate((-bb2.xmin,-bb2.ymin,-bb2.zmin))
for n,o in (("test_takoz_govde",t),("test_takoz_kapak",a)):
    cq.exporters.export(o,f"test_baski/{n}.stl"); b=o.val().BoundingBox()
    print(n, f"{b.xlen:.1f} x {b.ylen:.1f} x {b.zlen:.1f} mm", round(o.val().Volume()/1000,1),"cm3", o.val().isValid())
