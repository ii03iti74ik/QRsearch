import cv2
import numpy as np
from PIL import Image, ImageDraw

# 1. Укажите путь к размытому оригиналу из инструкции
input_path = r"C:\Projects\image.png"
output_png = r"C:\Projects\exact_copy.png"
output_svg = r"C:\Projects\exact_copy.svg"

# Читаем картинку и выпрямляем матрицу QR-кода
img = cv2.imdecode(np.fromfile(input_path, dtype=np.uint8), cv2.IMREAD_COLOR)
detector = cv2.QRCodeDetector()
text, points, straight_qr = detector.detectAndDecode(img)

if straight_qr is None or straight_qr.size == 0:
  print("Не удалось распознать матрицу — обрежьте картинку поближе к коду.")
else:
  # Превращаем выпрямленную сетку в строгие 0 и 1 (1 = чёрный, 0 = белый)
  matrix = (straight_qr < 128).astype(np.uint8)
  size = matrix.shape[0]
  border = 2  # белая рамка по краям

  # 2. Сохраняем идеальный чёткий PNG (без размытия, 20 пикселей на клетку)
  scale = 20
  img_size = (size + border * 2) * scale
  out_img = Image.new("RGB", (img_size, img_size), "white")
  draw = ImageDraw.Draw(out_img)

  svg_paths = []
  for y in range(size):
    for x in range(size):
      if matrix[y, x] == 1:
        x0 = (x + border) * scale
        y0 = (y + border) * scale
        draw.rectangle([x0, y0, x0 + scale - 1, y0 + scale - 1], fill="black")
        svg_paths.append(f"M{x + border},{y + border}h1v1h-1z")

  out_img.save(output_png)

  # 3. Сохраняем идеальный векторный SVG для типографии / Word / PDF
  full_svg = size + border * 2
  svg_code = (
      f'<svg xmlns="http://w3.org" viewBox="0 0 {full_svg}'
      f' {full_svg}" shape-rendering="crispEdges">\n  <rect'
      f' width="{full_svg}" height="{full_svg}" fill="#ffffff"/>\n  <path'
      f' d="{"".join(svg_paths)}" fill="#000000"/>\n</svg>'
  )
  with open(output_svg, "w", encoding="utf-8") as f:
    f.write(svg_code)

  print(f"Готово! Текст: {repr(text)} | Сетка: {size}x{size}")
  print(f"Сохранено: {output_png} и {output_svg}")
