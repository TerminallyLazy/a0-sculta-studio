export const recipes = {
  flange: {title:'Mounting flange',source:'units("mm")\nflange = box(40,20,4)\n  | mat("steel",color=(0.55,0.68,0.85),metallic=0.9,roughness=0.25)\n  | cut(cyl(5,10))\n  | cut(cyl(2.5,10),at=[(-14,-5,0),(-14,5,0),(14,-5,0),(14,5,0)])\nsection(flange,0)\n'},
  enclosure:{title:'Hollow enclosure',source:'units("mm")\nenclosure = box(60,40,25,z0=0) | bevel(vertical,3,segs=3) | shell(2,open_top=true)\n  | mat("teal",color=(0.18,0.56,0.60),metallic=0.7,roughness=0.35)\n'},
  bolt:{title:'Threaded bolt',source:'units("mm")\n_head = cyl(7,4,segs=6,z0=0)\n_shank = thread(3.2,4.2,1.6,6) | align_z0(3.8)\nbolt = _head | add(_shank)\n'},
  mug:{title:'Ceramic mug',source:'units("mm")\n_body = cyl(25,50,segs=32,z0=0) | shell(4,open_top=true)\n_handle = arc_tube(center=(24,0,25),rx=13,rz=14,start=-85,end=85,r=3.25)\nmug = _body | add(_handle) | mat("ceramic",color=(0.72,0.36,0.24),roughness=0.72)\n'},
  gears:{title:'Gear assembly',source:'units("mm")\npinion = gear(12,module=2,h=8,bore=3,z0=0) | mat("steel",color=(0.62,0.68,0.76),metallic=0.9)\nwheel = gear(24,module=2,h=8,bore=4,z0=0) | rot(0,0,7.5) | move(36,0,0)\n  | mat("brass",color=(0.82,0.66,0.28),metallic=0.88)\n'},
};
