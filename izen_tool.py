"""
Thành Izen x 3666 - Heavyweight Fishing macro (Windows)
Cài thư viện:  pip install pynput pillow
Chạy:          python izen_tool.py
Phím tắt:      F2 = Bắt đầu / Dừng      F3 = Chọn điểm cho Auto Strike
"""
import ctypes
import math
import threading
import time
import tkinter as tk

from pynput import keyboard, mouse

try:
    from PIL import ImageGrab
except ImportError:
    ImageGrab = None

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    pass

BRAND = "Thành Izen x 3666"
BG = "#0f1115"
CARD = "#181b21"
FG = "#e8eaed"
MUTED = "#8b9099"
GREEN = "#2ecc71"
RED = "#e74c3c"


class App:
    def __init__(self, root):
        self.root = root
        root.title(BRAND)
        root.geometry("480x720")
        root.configure(bg=BG)
        root.attributes("-topmost", True)

        self.kb = keyboard.Controller()
        self.ms = mouse.Controller()
        self.running = False
        self.stop_flag = threading.Event()
        self.strike_pos = None     # (x, y)
        self.strike_color = None   # (r, g, b)

        self.opt = {}              # tên tính năng -> BooleanVar
        self.num = {}              # thông số -> StringVar
        self.cfg = {}              # bản sao an toàn cho luồng chạy

        self.build_ui()

        self.listener = keyboard.Listener(on_press=self.on_key)
        self.listener.start()
        root.protocol("WM_DELETE_WINDOW", self.on_close)

    # ---------- Giao diện ----------
    def build_ui(self):
        r = self.root
        head = tk.Frame(r, bg=BG)
        head.pack(fill="x", padx=16, pady=(14, 6))
        tk.Label(head, text="N", bg="#222", fg=FG, font=("Segoe UI", 16, "bold"),
                 width=2).pack(side="left")
        titles = tk.Frame(head, bg=BG)
        titles.pack(side="left", padx=10)
        tk.Label(titles, text=BRAND, bg=BG, fg=FG, font=("Segoe UI", 13, "bold")).pack(anchor="w")
        tk.Label(titles, text="Heavyweight Fishing", bg=BG, fg=MUTED, font=("Segoe UI", 9)).pack(anchor="w")
        self.badge = tk.Label(head, text="● STANDBY", bg=CARD, fg=MUTED, font=("Segoe UI", 9, "bold"), padx=10, pady=4)
        self.badge.pack(side="right")

        self.start_btn = tk.Button(r, text="START MACRO  [F2]", bg=GREEN, fg="white",
                                   font=("Segoe UI", 12, "bold"), relief="flat", pady=10,
                                   command=self.toggle)
        self.start_btn.pack(fill="x", padx=16, pady=10)

        tk.Label(r, text="AUTOMATION  FISHING", bg=BG, fg=MUTED, font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=16)

        self.add_option("sway", "Anchor Lock", "Rê chuột trái-phải nhẹ khi kéo cá", False)
        self.add_option("cast", "Auto Cast", "Tự quăng cần theo chu kỳ", True)
        self.add_option("skills", "Auto Skills (Z, X, C, V)", "Luân phiên dùng kỹ năng khi đấu cá", True)
        self.add_option("strike", "Auto Strike / Perfect", "Tự click khi điểm đã chọn (F3) đổi sang đúng màu", False)
        self.add_option("afk", "Anti-AFK", "Chống bị out vì treo máy 20 phút", True)

        tk.Label(r, text="THÔNG SỐ", bg=BG, fg=MUTED, font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=16, pady=(12, 2))
        box = tk.Frame(r, bg=CARD)
        box.pack(fill="x", padx=16)
        self.add_num(box, 0, "cast_s", "Chu kỳ quăng cần (giây)", "8")
        self.add_num(box, 1, "skill_s", "Chu kỳ dùng kỹ năng (giây)", "1.5")
        self.add_num(box, 2, "amp", "Biên độ rê chuột (px)", "12")
        self.add_num(box, 3, "afk_m", "Anti-AFK mỗi (phút)", "10")
        self.add_num(box, 4, "tol", "Dung sai màu Strike (0-255)", "40")

        tk.Button(r, text="Chọn điểm Strike  [F3]  (rê chuột vào đúng chỗ rồi bấm)", bg="#2a2f38", fg=FG,
                  relief="flat", pady=6, command=self.pick_point).pack(fill="x", padx=16, pady=(10, 2))
        self.strike_lbl = tk.Label(r, text="Chưa chọn điểm Strike.", bg=BG, fg=MUTED, font=("Segoe UI", 9))
        self.strike_lbl.pack(anchor="w", padx=16)

        self.status = tk.Label(r, text="Sẵn sàng.", bg=BG, fg=GREEN, wraplength=440, justify="left")
        self.status.pack(anchor="w", padx=16, pady=10)

    def add_option(self, key, title, desc, default):
        var = tk.BooleanVar(value=default)
        self.opt[key] = var
        self.cfg[key] = default
        var.trace_add("write", lambda *a, k=key, v=var: self.cfg.__setitem__(k, v.get()))
        row = tk.Frame(self.root, bg=CARD)
        row.pack(fill="x", padx=16, pady=3)
        tk.Checkbutton(row, variable=var, bg=CARD, activebackground=CARD, selectcolor="#222",
                       fg=FG, highlightthickness=0).pack(side="left", padx=(8, 0))
        txt = tk.Frame(row, bg=CARD)
        txt.pack(side="left", pady=6)
        tk.Label(txt, text=title, bg=CARD, fg=FG, font=("Segoe UI", 10, "bold")).pack(anchor="w")
        tk.Label(txt, text=desc, bg=CARD, fg=MUTED, font=("Segoe UI", 8)).pack(anchor="w")

    def add_num(self, parent, row, key, label, default):
        var = tk.StringVar(value=default)
        self.num[key] = var
        tk.Label(parent, text=label, bg=CARD, fg=FG).grid(row=row, column=0, sticky="w", padx=10, pady=4)
        tk.Entry(parent, textvariable=var, width=8, bg="#222", fg=FG, insertbackground=FG,
                 relief="flat").grid(row=row, column=1, padx=10)
        parent.grid_columnconfigure(0, weight=1)

    def set_status(self, text, color=GREEN):
        self.root.after(0, lambda: self.status.config(text=text, fg=color))

    def set_running_ui(self, on):
        if on:
            self.badge.config(text="● RUNNING", fg=GREEN)
            self.start_btn.config(text="STOP MACRO  [F2]", bg=RED)
        else:
            self.badge.config(text="● STANDBY", fg=MUTED)
            self.start_btn.config(text="START MACRO  [F2]", bg=GREEN)

    # ---------- Phím tắt ----------
    def on_key(self, key):
        if key == keyboard.Key.f2:
            self.root.after(0, self.toggle)
        elif key == keyboard.Key.f3:
            self.root.after(0, self.pick_point)

    def pick_point(self):
        if ImageGrab is None:
            self.set_status("Thiếu thư viện Pillow: chạy  pip install pillow", RED)
            return
        x, y = self.ms.position
        try:
            px = ImageGrab.grab(bbox=(x, y, x + 1, y + 1)).convert("RGB").getpixel((0, 0))
        except Exception as e:
            self.set_status("Không đọc được màu: %s" % e, RED)
            return
        self.strike_pos, self.strike_color = (int(x), int(y)), px
        self.strike_lbl.config(text="Điểm Strike: (%d, %d)  màu RGB %s" % (x, y, px), fg=FG)

    # ---------- Chạy / dừng ----------
    def toggle(self):
        if self.running:
            self.stop_flag.set()
            return
        try:
            self.p = {
                "cast_s": float(self.num["cast_s"].get()),
                "skill_s": float(self.num["skill_s"].get()),
                "amp": float(self.num["amp"].get()),
                "afk_s": float(self.num["afk_m"].get()) * 60,
                "tol": int(self.num["tol"].get()),
            }
        except ValueError:
            self.set_status("Các thông số phải là số.", RED)
            return
        if self.cfg["strike"] and (self.strike_pos is None or ImageGrab is None):
            self.set_status("Auto Strike cần Pillow và điểm đã chọn (F3).", RED)
            return
        self.stop_flag.clear()
        self.running = True
        self.set_running_ui(True)
        self.set_status("Đang chạy... bấm F2 để dừng.")
        threading.Thread(target=self.worker, daemon=True).start()

    def worker(self):
        p = self.p
        skills = ["z", "x", "c", "v"]
        si = 0
        t0 = time.perf_counter()
        last_cast = last_skill = last_afk = last_strike = t0
        last_off = 0.0
        try:
            while not self.stop_flag.wait(0.02):
                now = time.perf_counter()
                cfg = self.cfg

                if cfg["cast"] and now - last_cast >= p["cast_s"]:
                    self.click()
                    last_cast = now

                if cfg["skills"] and now - last_skill >= p["skill_s"]:
                    self.tap(skills[si % 4])
                    si += 1
                    last_skill = now

                if cfg["strike"] and now - last_strike >= 0.25:
                    x, y = self.strike_pos
                    try:
                        px = ImageGrab.grab(bbox=(x, y, x + 1, y + 1)).convert("RGB").getpixel((0, 0))
                    except Exception:
                        px = None
                    if px and all(abs(a - b) <= p["tol"] for a, b in zip(px, self.strike_color)):
                        self.click()
                        last_strike = now

                if cfg["sway"]:
                    off = p["amp"] * math.sin(2 * math.pi * (now - t0) / 1.6)
                    d = int(round(off - last_off))
                    if d:
                        self.ms.move(d, 0)
                        last_off += d

                if cfg["afk"] and now - last_afk >= p["afk_s"]:
                    self.tap(keyboard.Key.shift)
                    last_afk = now
        finally:
            self.running = False
            self.root.after(0, lambda: self.set_running_ui(False))
            self.set_status("Đã dừng.", MUTED)

    def click(self):
        self.ms.press(mouse.Button.left)
        time.sleep(0.03)
        self.ms.release(mouse.Button.left)

    def tap(self, k):
        self.kb.press(k)
        time.sleep(0.03)
        self.kb.release(k)

    def on_close(self):
        self.stop_flag.set()
        self.listener.stop()
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()
