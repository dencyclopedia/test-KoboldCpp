"""Synthetic test image: two lines of black Liberation Sans on white, 1400x300 px, grey (L) PNG.
Usage: python3 make_clean_image.py out.png"""
import sys
from PIL import Image, ImageDraw, ImageFont
FONT = "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"
font = ImageFont.truetype(FONT, 40)
im = Image.new("L", (1400, 300), 255)
d = ImageDraw.Draw(im)
d.text((40, 40), "The quick brown fox jumps over the lazy dog.", font=font, fill=0)
d.text((40, 130), "Invoice 20481 total 1,234.56 EUR due 2026-12-31", font=font, fill=0)
im.save(sys.argv[1])
