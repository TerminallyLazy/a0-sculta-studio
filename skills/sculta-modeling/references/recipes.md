# Starting shapes

Use a complete source and evaluate strictly. Extend cutters beyond both sides of a through-hole, overlap solids slightly when joining, and bevel before shelling. Dimensions below are millimetres.

## Flange
```sculta
units("mm")
flange = box(40,20,4)
  | mat("steel", color=(0.55,0.68,0.85), metallic=0.9, roughness=0.25)
  | cut(cyl(5,10))
  | cut(cyl(2.5,10), at=[(-14,-5,0),(-14,5,0),(14,-5,0),(14,5,0)])
section(flange,0)
```

## Hollow enclosure
```sculta
units("mm")
enclosure = box(60,40,25,z0=0) | bevel(vertical,3,segs=3) | shell(2,open_top=true)
  | mat("teal",color=(0.18,0.56,0.60),metallic=0.7,roughness=0.35)
```

## Threaded bolt
```sculta
units("mm")
_head = cyl(7,4,segs=6,z0=0)
_shank = thread(3.2,4.2,1.6,6) | align_z0(3.8)
bolt = _head | add(_shank)
```

## Mug
```sculta
units("mm")
_body = cyl(25,50,segs=32,z0=0) | shell(4,open_top=true)
_handle = arc_tube(center=(24,0,25),rx=13,rz=14,start=-85,end=85,r=3.25)
mug = _body | add(_handle) | mat("ceramic",color=(0.72,0.36,0.24),roughness=0.72)
```

## Separate gear assembly
```sculta
units("mm")
pinion = gear(12,module=2,h=8,bore=3,z0=0) | mat("steel",color=(0.62,0.68,0.76),metallic=0.9)
wheel = gear(24,module=2,h=8,bore=4,z0=0) | rot(0,0,7.5) | move(36,0,0)
  | mat("brass",color=(0.82,0.66,0.28),metallic=0.88)
```

These examples adapt the upstream Sculta skill. Rendering an assembly keeps separate named nodes; contact/intersection lint requires engineering interpretation.
