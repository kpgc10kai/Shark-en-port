from PIL import Image, ImageDraw
from pathlib import Path

OUT=Path(r"D:\Users\jntm1-2\Documents\deepseek-harness\default-workspace\Shark-en-port")
CREAM=(255,252,244,255)
ref=Image.open(OUT/"port/tools/reference-icon.png").convert("RGBA")
bbox=ref.getchannel("A").getbbox()
if bbox:
    ref=ref.crop(bbox)

def rounded(size=1024):
    S=size
    img=Image.new("RGBA",(S,S),(0,0,0,0))
    d=ImageDraw.Draw(img)
    d.rounded_rectangle([0,0,S-1,S-1], radius=int(S*0.23), fill=CREAM)
    art=ref.copy()
    target_w=int(S*0.92)
    target_h=int(art.height*target_w/art.width)
    art=art.resize((target_w,target_h), Image.LANCZOS)
    x=(S-target_w)//2
    y=(S-target_h)//2 + int(S*0.035)
    img.alpha_composite(art,(x,y))
    return img

def foreground(size=1024):
    S=size
    img=Image.new("RGBA",(S,S),(0,0,0,0))
    art=ref.copy()
    target_w=int(S*0.84)
    target_h=int(art.height*target_w/art.width)
    art=art.resize((target_w,target_h), Image.LANCZOS)
    img.alpha_composite(art,((S-target_w)//2,(S-target_h)//2))
    return img

full=rounded(); fg=foreground()
full.save(OUT/"docs/images/app-icon.png")
fg.save(OUT/"docs/images/app-icon-foreground.png")
sizes={"mdpi":(48,108),"hdpi":(72,162),"xhdpi":(96,216),"xxhdpi":(144,324),"xxxhdpi":(192,432)}
for name,(launcher,fore) in sizes.items():
    p=OUT/"app/app/src/main/res"/f"mipmap-{name}"; p.mkdir(parents=True,exist_ok=True)
    full.resize((launcher,launcher),Image.LANCZOS).save(p/"ic_launcher.png")
    fg.resize((fore,fore),Image.LANCZOS).save(p/"ic_launcher_foreground.png")
print("generated")
