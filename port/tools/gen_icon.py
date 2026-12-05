from PIL import Image, ImageDraw
from pathlib import Path

OUT = Path(r"D:\Users\jntm1-2\Documents\deepseek-harness\default-workspace\Shark-en-port")
BG = (11, 27, 43, 255)
TEAL = (54, 214, 196, 255)
TEAL_DARK = (24, 130, 125, 255)
ORANGE = (255, 180, 84, 255)
WHITE = (232, 247, 245, 255)

def motif(draw, s, ox=0, oy=0):
    # shark fin
    fin = [(0.28,0.68),(0.50,0.28),(0.57,0.47),(0.69,0.40),(0.58,0.69)]
    pts = [(ox + x*s, oy + y*s) for x,y in fin]
    draw.polygon(pts, fill=TEAL)
    # fin inner shadow
    inner = [(0.36,0.64),(0.50,0.38),(0.54,0.48),(0.62,0.44),(0.56,0.64)]
    draw.polygon([(ox+x*s, oy+y*s) for x,y in inner], fill=TEAL_DARK)
    # port ring (C shape)
    cx, cy, r = ox+0.72*s, oy+0.62*s, 0.14*s
    box = [cx-r, cy-r, cx+r, cy+r]
    draw.arc(box, start=35, end=325, fill=ORANGE, width=max(3,int(s*0.045)))
    # pins
    for ang in (35, 90, 145):
        import math
        a = math.radians(ang)
        x1, y1 = cx + math.cos(a)*r, cy + math.sin(a)*r
        x2, y2 = cx + math.cos(a)*(r*1.22), cy + math.sin(a)*(r*1.22)
        draw.line([(x1,y1),(x2,y2)], fill=ORANGE, width=max(2,int(s*0.030)))
    # circuit nodes
    for x,y in [(0.34,0.73),(0.44,0.77),(0.62,0.75)]:
        rr = 0.018*s
        draw.ellipse([ox+x*s-rr, oy+y*s-rr, ox+x*s+rr, oy+y*s+rr], fill=WHITE)

# full icon 1024
S = 2048
img = Image.new("RGBA", (S,S), (0,0,0,0))
d = ImageDraw.Draw(img)
d.rounded_rectangle([0,0,S-1,S-1], radius=int(S*0.22), fill=BG)
motif(d, S)
img = img.resize((1024,1024), Image.LANCZOS)
img.save(OUT/"docs/images/app-icon.png")

# adaptive foreground: transparent, motif in safe zone
F = 2048
fg = Image.new("RGBA", (F,F), (0,0,0,0))
df = ImageDraw.Draw(fg)
motif(df, F*0.62, ox=F*0.19, oy=F*0.19)
fg = fg.resize((1024,1024), Image.LANCZOS)
fg.save(OUT/"docs/images/app-icon-foreground.png")

sizes = {"mdpi":(48,108),"hdpi":(72,162),"xhdpi":(96,216),"xxhdpi":(144,324),"xxxhdpi":(192,432)}
for name,(launcher,fore) in sizes.items():
    p = OUT/"app/app/src/main/res"/f"mipmap-{name}"
    p.mkdir(parents=True, exist_ok=True)
    img.resize((launcher,launcher), Image.LANCZOS).save(p/"ic_launcher.png")
    fg.resize((fore,fore), Image.LANCZOS).save(p/"ic_launcher_foreground.png")
print("generated", img.size, fg.size)
