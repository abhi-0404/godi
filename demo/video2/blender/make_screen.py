# Makes screen.png, the lock-screen notification texture for the phone. Run with Pillow.
import sys, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter
OUT = sys.argv[1]
W, H = 1080, 2250
F = 'C:/Windows/Fonts/'
def font(n, s): return ImageFont.truetype(F + n, s)
# background: deep navy vertical gradient
bg = Image.new('RGB', (W, H))
px = bg.load()
for y in range(H):
    k = y / H
    c = (int(8 + 10 * (1 - k)), int(12 + 16 * (1 - k)), int(24 + 30 * (1 - k)))
    for x in range(W): px[x, y] = c
d = ImageDraw.Draw(bg)
d.text((W // 2, 250), 'Friday, 18 December', font=font('segoeui.ttf', 54), fill=(190, 205, 225), anchor='mm')
d.text((W // 2, 470), '9:40', font=font('segoeuil.ttf', 360), fill=(240, 246, 255), anchor='mm')
# alert card with red glow
cx0, cy0, cx1, cy1 = 70, 900, W - 70, 1330
glow = Image.new('RGB', (W, H), (0, 0, 0))
ImageDraw.Draw(glow).rounded_rectangle((cx0, cy0, cx1, cy1), 56, fill=(150, 10, 20))
glow = glow.filter(ImageFilter.GaussianBlur(60))
from PIL import ImageChops
bg = ImageChops.add(bg, glow)
d = ImageDraw.Draw(bg)
d.rounded_rectangle((cx0, cy0, cx1, cy1), 56, fill=(196, 28, 40))
d.rounded_rectangle((cx0, cy0, cx1, cy1), 56, outline=(255, 120, 120), width=3)
# app icon + label
d.rounded_rectangle((cx0 + 36, cy0 + 34, cx0 + 112, cy0 + 110), 20, fill=(255, 255, 255))
d.text((cx0 + 74, cy0 + 72), 'G', font=font('segoeuib.ttf', 50), fill=(196, 28, 40), anchor='mm')
d.text((cx0 + 134, cy0 + 72), 'Godi', font=font('segoeuib.ttf', 46), fill=(255, 240, 240), anchor='lm')
d.text((cx1 - 40, cy0 + 72), 'now', font=font('segoeui.ttf', 42), fill=(255, 205, 205), anchor='rm')
d.text((cx0 + 40, cy0 + 170), 'RED: Sunita\u2019s daughter,', font=font('segoeuib.ttf', 64), fill=(255, 255, 255))
d.text((cx0 + 40, cy0 + 250), '9 days, 1.8 kg. Check now.', font=font('segoeuib.ttf', 64), fill=(255, 255, 255))
# bottom lock-screen buttons
for bx in (150, W - 150):
    d.ellipse((bx - 80, 2000 - 80, bx + 80, 2000 + 80), fill=(34, 44, 62))
d.rounded_rectangle((W // 2 - 150, 2160, W // 2 + 150, 2172), 6, fill=(220, 228, 240))
# round the screen corners to black
mask = Image.new('L', (W, H), 0)
ImageDraw.Draw(mask).rounded_rectangle((0, 0, W - 1, H - 1), 120, fill=255)
out = Image.new('RGB', (W, H), (0, 0, 0)); out.paste(bg, (0, 0), mask)
out.save(OUT)
print('saved', OUT, out.size)
