# 2x2 contact sheet of the check stills
import sys, os
from PIL import Image, ImageDraw, ImageFont
d = sys.argv[1]; names = [('0013.png', 't=0.5'), ('0051.png', 't=2'), ('0088.png', 't=3.5'), ('0138.png', 't=5.5')]
ims = [Image.open(os.path.join(d, n)).convert('RGB') for n, _ in names]; w, h = ims[0].size
sheet = Image.new('RGB', (w * 2, h * 2))
f = ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', 28)
for i, (im, (_, label)) in enumerate(zip(ims, names)):
    sheet.paste(im, ((i % 2) * w, (i // 2) * h)); ImageDraw.Draw(sheet).text(((i % 2) * w + 16, (i // 2) * h + 10), label, font=f, fill=(255, 255, 255))
sheet.save(os.path.join(d, 'sheet.jpg'), quality=90)
