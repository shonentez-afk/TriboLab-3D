from PIL import Image,ImageDraw
from pathlib import Path
im=Image.new('RGBA',(256,256),(21,42,58,255));d=ImageDraw.Draw(im)
d.ellipse((35,35,221,221),outline=(60,183,177,255),width=17);d.ellipse((90,90,166,166),outline=(236,240,245,255),width=9)
for i in range(12):
    import math
    a=i*math.pi/6;x=128+69*math.cos(a);y=128+69*math.sin(a);d.ellipse((x-8,y-8,x+8,y+8),fill=(234,187,94,255))
p=Path('apps/desktop/src-tauri/icons/icon.ico');p.parent.mkdir(parents=True,exist_ok=True);im.save(p,format='ICO',sizes=[(16,16),(32,32),(48,48),(64,64),(128,128),(256,256)])
