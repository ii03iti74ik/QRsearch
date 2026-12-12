import tkinter as tk
from tkinter import filedialog
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageTk
from qrcodegen import QrCode, QrSegment


class ToggleSwitch(tk.Label):
  """Чёткий прямоугольный тумблер со сглаживанием."""

  def __init__(self, parent, variable, command=None, bg="#141414"):
    super().__init__(parent, bg=bg, bd=0, cursor="hand2")
    self.variable = variable
    self.command = command
    self.bind("<Button-1>", self.toggle)
    self.draw()

  def toggle(self, event=None):
    self.variable.set(not self.variable.get())
    self.draw()
    if self.command:
      self.command()

  def set_state(self, val):
    self.variable.set(bool(val))
    self.draw()

  def draw(self):
    scale = 4
    w, h = 36 * scale, 18 * scale
    img = Image.new("RGB", (w, h), "#141414")
    draw = ImageDraw.Draw(img)

    if self.variable.get():
      draw.rounded_rectangle(
          [1 * scale, 1 * scale, w - 1 * scale - 1, h - 1 * scale - 1],
          radius=3 * scale,
          fill="#e0e0e0",
          outline="#e0e0e0",
      )
      draw.rounded_rectangle(
          [20 * scale, 3 * scale, 33 * scale, 15 * scale],
          radius=2 * scale,
          fill="#141414",
      )
    else:
      draw.rounded_rectangle(
          [1 * scale, 1 * scale, w - 1 * scale - 1, h - 1 * scale - 1],
          radius=3 * scale,
          fill="#1e1e1e",
          outline="#3d3d3d",
          width=1 * scale,
      )
      draw.rounded_rectangle(
          [3 * scale, 3 * scale, 16 * scale, 15 * scale],
          radius=2 * scale,
          fill="#888888",
      )

    img = img.resize((36, 18), Image.Resampling.LANCZOS)
    self.tk_img = ImageTk.PhotoImage(img)
    self.configure(image=self.tk_img)


class QRFrameCloneApp:

  def __init__(self, root):
    self.root = root
    self.root.title("QR Generator")
    self.root.geometry("880x515")
    self.root.configure(bg="#141414")
    self.root.resizable(False, False)

    self.current_pil_image = None

    BG_MAIN = "#141414"
    BG_CARD = "#1e1e1e"
    BG_ACTIVE = "#2d2d2d"
    BORDER = "#333333"
    FG_TEXT = "#e0e0e0"
    FG_MUTED = "#999999"

    main_frame = tk.Frame(root, bg=BG_MAIN)
    main_frame.pack(fill="both", expand=True, padx=16, pady=16)

    left_panel = tk.Frame(main_frame, bg=BG_MAIN, width=480)
    left_panel.pack(side="left", fill="both", expand=True, padx=(0, 16))
    left_panel.pack_propagate(False)

    right_panel = tk.Frame(main_frame, bg=BG_MAIN, width=360)
    right_panel.pack(side="right", fill="y")
    right_panel.pack_propagate(False)

    # 1. Верхняя панель: поле текста + кнопки «Вставить» и «Загрузить QR»
    top_row = tk.Frame(left_panel, bg=BG_MAIN)
    top_row.pack(fill="x", pady=(0, 12))

    text_box = tk.Frame(
        top_row, bg=BG_CARD, highlightbackground=BORDER, highlightthickness=1
    )
    text_box.pack(side="left", fill="x", expand=True)

    self.text_var = tk.StringVar(value="")
    self.text_var.trace_add("write", lambda *args: self.update_qr())
    entry = tk.Entry(
        text_box,
        textvariable=self.text_var,
        bg=BG_CARD,
        fg=FG_TEXT,
        insertbackground=FG_TEXT,
        font=("Consolas", 11),
        relief="flat",
        bd=8,
    )
    entry.pack(fill="x")

    def paste_clipboard():
      try:
        clip = self.root.clipboard_get().strip()
        if clip:
          self.text_var.set(clip)
      except tk.TclError:
        pass

    paste_btn = tk.Button(
        top_row,
        text="Вставить",
        command=paste_clipboard,
        bg=BG_CARD,
        fg=FG_TEXT,
        activebackground=BG_ACTIVE,
        activeforeground=FG_TEXT,
        relief="flat",
        bd=0,
        padx=12,
        pady=9,
        font=("Segoe UI", 9),
        cursor="hand2",
        highlightbackground=BORDER,
        highlightthickness=1,
    )
    paste_btn.pack(side="left", padx=(8, 0))

    load_btn = tk.Button(
        top_row,
        text="Загрузить QR",
        command=self.load_and_analyze,
        bg=BG_CARD,
        fg=FG_TEXT,
        activebackground=BG_ACTIVE,
        activeforeground=FG_TEXT,
        relief="flat",
        bd=0,
        padx=12,
        pady=9,
        font=("Segoe UI", 9, "bold"),
        cursor="hand2",
        highlightbackground=BORDER,
        highlightthickness=1,
    )
    load_btn.pack(side="left", padx=(8, 0))

    # 2. Encoder
    tk.Label(
        left_panel,
        text="Encoder",
        bg=BG_MAIN,
        fg=FG_MUTED,
        font=("Segoe UI", 9),
        anchor="w",
    ).pack(fill="x", pady=(0, 4))

    row_enc_btns = tk.Frame(
        left_panel,
        bg=BG_CARD,
        highlightbackground=BORDER,
        highlightthickness=1,
    )
    row_enc_btns.pack(fill="x", pady=(0, 12))
    self.mode_var = tk.StringVar(value="Byte")
    for md in ["Byte", "Alphanumeric"]:
      tk.Radiobutton(
          row_enc_btns,
          text=md,
          variable=self.mode_var,
          value=md,
          indicatoron=False,
          command=self.update_qr,
          bg=BG_CARD,
          fg=FG_TEXT,
          selectcolor=BG_ACTIVE,
          activebackground=BG_ACTIVE,
          activeforeground=FG_TEXT,
          relief="flat",
          bd=0,
          pady=6,
          font=("Segoe UI", 9),
      ).pack(side="left", fill="x", expand=True)

    # 3. Min version
    tk.Label(
        left_panel,
        text="Min version",
        bg=BG_MAIN,
        fg=FG_MUTED,
        font=("Segoe UI", 9),
        anchor="w",
    ).pack(fill="x", pady=(0, 4))

    row_ver_btns = tk.Frame(
        left_panel,
        bg=BG_CARD,
        highlightbackground=BORDER,
        highlightthickness=1,
    )
    row_ver_btns.pack(fill="x", pady=(0, 12))
    self.ver_var = tk.IntVar(value=1)
    for v in range(1, 5):
      tk.Radiobutton(
          row_ver_btns,
          text=str(v),
          variable=self.ver_var,
          value=v,
          indicatoron=False,
          command=self.update_qr,
          bg=BG_CARD,
          fg=FG_TEXT,
          selectcolor=BG_ACTIVE,
          activebackground=BG_ACTIVE,
          activeforeground=FG_TEXT,
          relief="flat",
          bd=0,
          pady=6,
          font=("Segoe UI", 9),
      ).pack(side="left", fill="x", expand=True)

    # 4. Error tolerance / Min error tolerance + Exact
    row_ecc_top = tk.Frame(left_panel, bg=BG_MAIN)
    row_ecc_top.pack(fill="x", pady=(0, 4))

    self.ecc_title_label = tk.Label(
        row_ecc_top,
        text="Error tolerance",
        bg=BG_MAIN,
        fg=FG_MUTED,
        font=("Segoe UI", 9),
    )
    self.ecc_title_label.pack(side="left")

    self.exact_ecc_var = tk.BooleanVar(value=True)
    self.exact_switch = ToggleSwitch(
        row_ecc_top,
        variable=self.exact_ecc_var,
        command=self.on_exact_toggle,
        bg=BG_MAIN,
    )
    self.exact_switch.pack(side="right")

    exact_lbl = tk.Label(
        row_ecc_top,
        text="Exact",
        bg=BG_MAIN,
        fg=FG_TEXT,
        font=("Segoe UI", 9),
        cursor="hand2",
    )
    exact_lbl.pack(side="right", padx=(0, 6))
    exact_lbl.bind("<Button-1>", lambda e: self.exact_switch.toggle())

    row_ecc_btns = tk.Frame(
        left_panel,
        bg=BG_CARD,
        highlightbackground=BORDER,
        highlightthickness=1,
    )
    row_ecc_btns.pack(fill="x", pady=(0, 12))
    self.ecc_var = tk.StringVar(value="7%")
    for e in ["7%", "15%", "25%", "30%"]:
      tk.Radiobutton(
          row_ecc_btns,
          text=e,
          variable=self.ecc_var,
          value=e,
          indicatoron=False,
          command=self.update_qr,
          bg=BG_CARD,
          fg=FG_TEXT,
          selectcolor=BG_ACTIVE,
          activebackground=BG_ACTIVE,
          activeforeground=FG_TEXT,
          relief="flat",
          bd=0,
          pady=6,
          font=("Segoe UI", 9),
      ).pack(side="left", fill="x", expand=True)

    # 5. Mask pattern
    tk.Label(
        left_panel,
        text="Mask pattern",
        bg=BG_MAIN,
        fg=FG_MUTED,
        font=("Segoe UI", 9),
        anchor="w",
    ).pack(fill="x", pady=(0, 4))

    row_mask_btns = tk.Frame(
        left_panel,
        bg=BG_CARD,
        highlightbackground=BORDER,
        highlightthickness=1,
    )
    row_mask_btns.pack(fill="x", pady=(0, 14))
    self.mask_var = tk.StringVar(value="0")
    for m in range(8):
      tk.Radiobutton(
          row_mask_btns,
          text=str(m),
          variable=self.mask_var,
          value=str(m),
          indicatoron=False,
          command=self.update_qr,
          bg=BG_CARD,
          fg=FG_TEXT,
          selectcolor=BG_ACTIVE,
          activebackground=BG_ACTIVE,
          activeforeground=FG_TEXT,
          relief="flat",
          bd=0,
          pady=6,
          font=("Segoe UI", 9),
      ).pack(side="left", fill="x", expand=True)

    # 6. Нижний блок статуса анализатора
    status_box = tk.Frame(
        left_panel,
        bg=BG_CARD,
        highlightbackground=BORDER,
        highlightthickness=1,
    )
    status_box.pack(fill="x")
    self.status_label = tk.Label(
        status_box,
        text="Нажмите «Загрузить QR» для автоподбора параметров с фото",
        bg=BG_CARD,
        fg=FG_MUTED,
        font=("Segoe UI", 9),
        anchor="w",
        justify="left",
        padx=10,
        pady=8,
    )
    self.status_label.pack(fill="x")

    # Правая панель с QR-кодом
    qr_box = tk.Frame(right_panel, bg="#ffffff", width=360, height=360)
    qr_box.pack(side="top")
    qr_box.pack_propagate(False)

    self.qr_label = tk.Label(qr_box, bg="#ffffff", cursor="hand2")
    self.qr_label.pack(fill="both", expand=True)
    self.qr_label.bind("<Button-1>", lambda e: self.save_image())

    tk.Label(
        right_panel,
        text="Кликните по QR-коду, чтобы сохранить PNG",
        bg=BG_MAIN,
        fg=FG_MUTED,
        font=("Segoe UI", 8),
    ).pack(pady=(8, 0))

    self.update_qr()

  def on_exact_toggle(self):
    if self.exact_ecc_var.get():
      self.ecc_title_label.configure(text="Error tolerance")
    else:
      self.ecc_title_label.configure(text="Min error tolerance")
    self.update_qr()

  def load_and_analyze(self):
    file_path = filedialog.askopenfilename(
        filetypes=[("Изображения", "*.png;*.jpg;*.jpeg;*.bmp;*.webp")]
    )
    if not file_path:
      return

    img = cv2.imdecode(np.fromfile(file_path, dtype=np.uint8), cv2.IMREAD_COLOR)
    text, _, straight_qr = cv2.QRCodeDetector().detectAndDecode(img)

    if straight_qr is None or straight_qr.size == 0 or not text:
      self.status_label.configure(
          text=(
              "Не удалось распознать QR-код. Попробуйте обрезать фото ближе к"
              " квадрату."
          ),
          fg="#e57373",
      )
      return

    orig = (straight_qr < 128).astype(np.uint8)
    size = orig.shape[0]
    ver = (size - 17) // 4

    # Ставим распознанный текст в поле ввода
    self.text_var.set(text)

    seg_variants = [("Byte", [QrSegment.make_bytes(text.encode("utf-8"))])]
    try:
      seg_variants.append(("Alphanumeric", [QrSegment.make_alphanumeric(text)]))
    except ValueError:
      pass

    ecc_objs = [
        ("7%", QrCode.Ecc.LOW),
        ("15%", QrCode.Ecc.MEDIUM),
        ("25%", QrCode.Ecc.QUARTILE),
        ("30%", QrCode.Ecc.HIGH),
    ]

    best_match = None
    best_diff = 999

    for seg_name, segs in seg_variants:
      for ecc_label, ecl in ecc_objs:
        for m in range(8):
          try:
            qr = QrCode.encode_segments(
                segs,
                ecl,
                minversion=ver,
                maxversion=ver,
                mask=m,
                boostecl=False,
            )
            cand = np.array(
                [
                    [1 if qr.get_module(x, y) else 0 for x in range(size)]
                    for y in range(size)
                ],
                dtype=np.uint8,
            )
            diff = int(np.sum(cand != orig))
            if diff < best_diff:
              best_diff = diff
              best_match = (seg_name, ecc_label, m)
            if diff == 0:
              break
          except Exception:
            pass
        if best_diff == 0:
          break
      if best_diff == 0:
        break

    if best_match and best_diff <= 4:
      seg_name, ecc_label, m = best_match
      # Автоматически выставляем все кнопки в нужное положение
      self.mode_var.set(seg_name)
      if 1 <= ver <= 4:
        self.ver_var.set(ver)
      self.ecc_var.set(ecc_label)
      self.mask_var.set(str(m))
      self.exact_switch.set_state(True)
      self.on_exact_toggle()

      match_info = (
          "100% совпадение"
          if best_diff == 0
          else f"совпадение с поправкой на шум ({best_diff} пикс.)"
      )
      self.status_label.configure(
          text=(
              f"Найдено ({match_info}):\nEncoder: {seg_name} | Version: {ver}"
              f" | Error: {ecc_label} | Mask: {m}"
          ),
          fg="#81c784",
      )
    else:
      self.status_label.configure(
          text=(
              f"Текст считан: {repr(text)}, но точная комбинация не найдена"
              f" (отличие {best_diff} пикс.)."
          ),
          fg="#ffb74d",
      )

  def update_qr(self):
    text = self.text_var.get()
    if not text:
      return

    ecc_map = {
        "7%": QrCode.Ecc.LOW,
        "15%": QrCode.Ecc.MEDIUM,
        "25%": QrCode.Ecc.QUARTILE,
        "30%": QrCode.Ecc.HIGH,
    }
    ecl = ecc_map[self.ecc_var.get()]
    mask = int(self.mask_var.get())
    min_ver = self.ver_var.get()
    boost_ecl = not self.exact_ecc_var.get()

    try:
      if self.mode_var.get() == "Byte":
        segs = [QrSegment.make_bytes(text.encode("utf-8"))]
      else:
        segs = [QrSegment.make_alphanumeric(text)]

      qr = QrCode.encode_segments(
          segs,
          ecl,
          minversion=min_ver,
          maxversion=40,
          mask=mask,
          boostecl=boost_ecl,
      )

      size = qr.get_size()
      border = 2
      total_modules = size + border * 2
      scale = max(1, 360 // total_modules)
      img_size = total_modules * scale

      img = Image.new("RGB", (img_size, img_size), "white")
      draw = ImageDraw.Draw(img)

      for y in range(size):
        for x in range(size):
          if qr.get_module(x, y):
            x0 = (x + border) * scale
            y0 = (y + border) * scale
            draw.rectangle(
                [x0, y0, x0 + scale - 1, y0 + scale - 1], fill="black"
            )

      self.current_pil_image = img
      tk_img = ImageTk.PhotoImage(img)
      self.qr_label.configure(image=tk_img)
      self.qr_label.image = tk_img
    except Exception:
      pass

  def save_image(self):
    if not self.current_pil_image:
      return
    file_path = filedialog.asksaveasfilename(
        defaultextension=".png", filetypes=[("PNG images", "*.png")]
    )
    if file_path:
      self.current_pil_image.save(file_path)


if __name__ == "__main__":
  root = tk.Tk()
  app = QRFrameCloneApp(root)
  root.mainloop()
