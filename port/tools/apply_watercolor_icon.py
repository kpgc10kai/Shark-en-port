from PIL import Image, ImageDraw
from pathlib import Path
root=Path(r"D:\Users\jntm1-2\Documents\deepseek-harness\default-workspace\Shark-en-port")
art=Image.open(root/"docs/images/app-icon-watercolor.png").convert("RGBA")
# tighten transparent margin around the artwork
bbox=art.getbbox(); art=art.crop(bbox)
S=1024
full=Image.new("RGBA",(S,S),(0,0,0,0)); d=ImageDraw.Draw(full)
d.rounded_rectangle([0,0,S-1,S-1],radius=230,fill=(255,255,255,255))
a=art.copy(); a.thumbnail((900,900),Image.LANCZOS); full.alpha_composite(a,((S-a.width)//2,(S-a.height)//2))
full.save(root/"docs/images/app-icon.png")
fg=Image.new("RGBA",(S,S),(0,0,0,0)); a2=art.copy(); a2.thumbnail((820,820),Image.LANCZOS); fg.alpha_composite(a2,((S-a2.width)//2,(S-a2.height)//2)); fg.save(root/"docs/images/app-icon-foreground.png")
sizes={"mdpi":(48,108),"hdpi":(72,162),"xhdpi":(96,216),"xxhdpi":(144,324),"xxxhdpi":(192,432)}
for name,(launcher,fore) in sizes.items():
    p=root/"app/app/src/main/res"/f"mipmap-{name}"; p.mkdir(parents=True,exist_ok=True)
    full.resize((launcher,launcher),Image.LANCZOS).save(p/"ic_launcher.png")
    fg.resize((fore,fore),Image.LANCZOS).save(p/"ic_launcher_foreground.png")
print(art.size)
