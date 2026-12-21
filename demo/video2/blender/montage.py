# montage.py <dir> <out.jpg> <cols>: contact sheet of every PNG in a folder, labelled with the file name
import sys, os, glob
from PIL import Image, ImageDraw, ImageFont
d, out, cols = sys.argv[1], sys.argv[2], int(sys.argv[3]); fs = sorted(glob.glob(os.path.join(d, '*.png')))
ims = [Image.open(f).convert('RGB').resize((960, 540)) for f in fs]; rows = (len(ims) + cols - 1) // cols
sh = Image.new('RGB', (960 * cols, 540 * rows)); f = ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', 26)
for i, (im, p) in enumerate(zip(ims, fs)):
    sh.paste(im, ((i % cols) * 960, (i // cols) * 540)); ImageDraw.Draw(sh).text(((i % cols) * 960 + 12, (i // cols) * 540 + 8), os.path.basename(p), font=f, fill=(255, 255, 255))
sh.save(out, quality=88)
