import os
import subprocess
import json
import html
import tempfile
from PIL import Image, ImageChops

THESIS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIAGRAMS_DIR = os.path.join(THESIS_DIR, "diagrams")

def get_browser_bin():
    candidates = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    ]
    for c in candidates:
        if os.path.exists(c):
            return c
    raise RuntimeError("Neither Chrome nor Edge was found on system.")

def render_drawio_file(drawio_path, png_path, browser_bin):
    with open(drawio_path, "r", encoding="utf-8") as f:
        xml_content = f.read()

    config = {
        "highlight": "none",
        "nav": False,
        "resize": True,
        "toolbar": "",
        "xml": xml_content
    }

    html_page = f"""<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <style>
    body {{
      margin: 20px;
      padding: 0;
      background: #ffffff;
      overflow: hidden;
    }}
    .mxgraph {{
      background: #ffffff;
      border: none !important;
    }}
  </style>
</head>
<body>
  <div class="mxgraph" style="max-width:100%;border:none;" data-mxgraph="{html.escape(json.dumps(config))}"></div>
  <script type="text/javascript" src="https://viewer.diagrams.net/js/viewer-static.min.js"></script>
</body>
</html>
"""

    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as tf:
        tf.write(html_page)
        temp_html = tf.name

    with tempfile.NamedTemporaryFile("w", suffix=".png", delete=False) as tf_png:
        temp_png = tf_png.name

    try:
        file_url = f"file:///{temp_html.replace(os.sep, '/')}"
        cmd = [
            browser_bin,
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            "--run-all-compositor-stages-before-draw",
            "--virtual-time-budget=6000",
            "--force-device-scale-factor=2",
            f"--screenshot={temp_png}",
            "--window-size=2400,1800",
            "--hide-scrollbars",
            file_url
        ]

        res = subprocess.run(cmd, capture_output=True, text=True)
        if not os.path.exists(temp_png) or os.path.getsize(temp_png) == 0:
            raise RuntimeError(f"Screenshot failed: {res.stderr}")

        # Crop the screenshot to diagram bounding box
        with Image.open(temp_png) as im:
            rgb_im = im.convert("RGB")
            bg = Image.new("RGB", im.size, (255, 255, 255))
            diff = ImageChops.difference(rgb_im, bg)
            bbox = diff.getbbox()

            if bbox:
                # Без полів: зображення обрізається точно по межах діаграми,
                # щоб у записці ширина сторінки не витрачалася на порожню рамку.
                pad = 0
                crop_box = (
                    max(0, bbox[0] - pad),
                    max(0, bbox[1] - pad),
                    min(im.size[0], bbox[2] + pad),
                    min(im.size[1], bbox[3] + pad)
                )
                cropped = im.crop(crop_box)
            else:
                cropped = im

            cropped.save(png_path, "PNG")
            return cropped.size

    finally:
        if os.path.exists(temp_html):
            try: os.remove(temp_html)
            except: pass
        if os.path.exists(temp_png):
            try: os.remove(temp_png)
            except: pass


def main():
    browser = get_browser_bin()
    print(f"Using browser: {browser}")
    diagram_files = [
        "Use-case-діаграма.drawio",
        "ER-діаграма-бази-даних.drawio",
        "Структурна-схема.drawio",
        "Діаграма-пакетів.drawio",
        "Діаграма-послідовності-завантаження-та-структурування-вимог.drawio",
        "Діаграма-діяльності-структурування-вимог.drawio",
        "Діаграма-діяльності-гібридного-трасування.drawio",
        "Діаграма-діяльності-моделювання-впливу-змін.drawio",
        "Діаграма-діяльності-панелі-налаштувань.drawio",
        "Діаграма-діяльності-інтерактивного-аналізу-та-статистики.drawio",
        "Діаграма-діяльності-процесу-трасування.drawio",
        "Діаграма-ORM-моделей-бази-даних.drawio",
        "Модель-обробки-AOC.drawio",
        "Модель-гібридного-трасування.drawio",
        "Модель-оцінки-впливу.drawio",
        "Концептуальна-модель-дослідження.drawio",
        "Макет-сторінки-вимог.drawio",
        "Схема-навігації.drawio",
        "Макет-сторінки-трасування.drawio",
        "Макет-сторінки-змін-вимог.drawio",
        "Макет-робочого-простору-проєкту.drawio",
    ]
    print(f"Rendering all {len(diagram_files)} .drawio diagrams directly to .png...")

    for df in diagram_files:
        drawio_path = os.path.join(DIAGRAMS_DIR, df)
        png_name = df.replace(".drawio", ".png")
        png_path = os.path.join(DIAGRAMS_DIR, png_name)

        if not os.path.exists(drawio_path):
            print(f"[SKIP] Not found: {df}")
            continue

        try:
            size = render_drawio_file(drawio_path, png_path, browser)
            print(f"[OK] {png_name}: {size[0]}x{size[1]}")
        except Exception as e:
            print(f"[ERROR] {df}: {e}")

    print("All diagrams rendered directly from .drawio!")

if __name__ == "__main__":
    main()
