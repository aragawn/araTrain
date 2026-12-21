# Renders the araTrain app icons from the same shunter drawing the app uses (LOCO in build_app.py),
# on a blue tile with a short length of track. Uses headless Chromium (Playwright) to draw the SVG.
# Output: icon-192.png, icon-512.png, icon-maskable-512.png, apple-touch-icon.png (180), favicon-32.png
import sys, os, re
from playwright.sync_api import sync_playwright

OUT = sys.argv[1] if len(sys.argv) > 1 else "."
src = open(os.path.join(os.path.dirname(__file__), "build_app.py")).read()
loco = re.search(r'LOCO = """(.*?)"""', src, re.S).group(1)
loco = loco.replace('id="loco" ', '')
loco = re.sub(r'(<circle id="hlF"[^>]*?)fill="#555"', r'\1fill="#ffd65a"', loco)        # headlight on in the icon
loco = re.sub(r'(<ellipse id="beamF"[^>]*?)opacity="0"', r'\1opacity=".7"', loco)

vb = [float(v) for v in re.search(r'viewBox="([^"]+)"', loco).group(1).split()]
RATIO = vb[3] / vb[2]                      # drawing height / width

def page(size, maskable):
    # the loco and track fill 82% of a plain tile, or 64% of a maskable one (Android crops it to a circle or squircle)
    scale = 0.64 if maskable else 0.82
    w = size * scale
    radius = 0 if maskable else size * 0.22
    return f"""<html><body style="margin:0;background:transparent">
<div style="width:{size}px;height:{size}px;border-radius:{radius}px;background:#1d4e89;position:relative;overflow:hidden">
  <div style="position:absolute;left:{(size - w) / 2}px;top:{size * 0.5 - w * (RATIO + 0.07) / 2}px;width:{w}px">
    <div style="width:{w}px;height:{w * RATIO}px">{loco.replace('<svg ', f'<svg style="display:block" width="{w}" height="{w * RATIO}" ')}</div>
    <div style="height:{max(2, w * 0.035)}px;background:#b9c0ca;border-radius:2px;margin-top:{-w * 0.005}px"></div>
    <div style="height:{max(2, w * 0.03)}px;background:repeating-linear-gradient(90deg,#8a6a4a 0 {w * 0.05}px,transparent {w * 0.05}px {w * 0.12}px)"></div>
  </div>
</div></body></html>"""

os.makedirs(OUT, exist_ok=True)
with sync_playwright() as p:
    b = p.chromium.launch()
    for name, size, mask in [("icon-512.png", 512, False), ("icon-192.png", 192, False), ("icon-maskable-512.png", 512, True),
                             ("apple-touch-icon.png", 180, True), ("favicon-32.png", 32, False)]:
        pg = b.new_page(viewport={"width": size, "height": size}, device_scale_factor=1)
        pg.set_content(page(size, mask))
        pg.screenshot(path=os.path.join(OUT, name), omit_background=not mask, clip={"x": 0, "y": 0, "width": size, "height": size})
        pg.close()
    b.close()
print("icons done")
