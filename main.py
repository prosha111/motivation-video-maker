import math
import os
import random
import subprocess
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 480, 854, 24

def font(size, bold=False):
    candidates = [
        r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()

def centered(draw, text, y, fnt, fill, max_width=420, spacing=8):
    words, lines, line = text.split(), [], ""
    for word in words:
        test = (line + " " + word).strip()
        if draw.textbbox((0, 0), test, font=fnt)[2] <= max_width:
            line = test
        else:
            if line:
                lines.append(line)
            line = word
    if line:
        lines.append(line)
    for line in lines:
        box = draw.textbbox((0, 0), line, font=fnt, stroke_width=1)
        x = (W - (box[2] - box[0])) // 2
        draw.text((x, y), line, font=fnt, fill=fill, stroke_width=1, stroke_fill=(5, 5, 8))
        y += box[3] - box[1] + spacing
    return y

def make_frame(t, duration, headline, message, landscape=False):
    global W, H
    if landscape:
        w, h = 854, 480
    else:
        w, h = 480, 854
    # Draw at portrait canvas, then resize for landscape composition if requested.
    img = Image.new("RGB", (W, H), (7, 9, 17))
    pix = np.zeros((H, W, 3), dtype=np.uint8)
    for y in range(H):
        k = y / H
        pix[y, :, 0] = int(8 + 15 * k)
        pix[y, :, 1] = int(10 + 12 * k)
        pix[y, :, 2] = int(20 + 20 * k)
    img = Image.fromarray(pix)
    d = ImageDraw.Draw(img, "RGBA")

    # Distant city lights and low horizon glow
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    for i in range(18):
        x = (i * 83 + 17) % W
        bh = 35 + (i * 29) % 115
        gd.rectangle((x, 470 - bh, x + 24, 470), fill=(20, 25, 38, 210))
        for j in range(2):
            gd.rectangle((x + 5 + j * 9, 470 - bh + 10, x + 8 + j * 9, 470 - bh + 15), fill=(210, 80, 55, 110))
    glow = glow.filter(ImageFilter.GaussianBlur(2))
    img = Image.alpha_composite(img.convert("RGBA"), glow)
    d = ImageDraw.Draw(img, "RGBA")

    # Ground / road perspective
    d.polygon([(0, 485), (480, 485), (480, 854), (0, 854)], fill=(9, 11, 18, 255))
    d.polygon([(205, 485), (275, 485), (470, 854), (10, 854)], fill=(17, 20, 29, 255))
    d.line((240, 490, 240, 854), fill=(105, 45, 43, 95), width=2)
    for j in range(9):
        yy = 510 + j * j * 3.2
        d.line((0, yy, 480, yy), fill=(110, 125, 150, 15), width=1)

    # Rain streaks, consistent moving pattern
    for i in range(65):
        x = (i * 71 + int(t * (85 + i % 4 * 13))) % W
        y = (i * 113 + int(t * 190)) % H
        d.line((x, y, x - 5, y + 15), fill=(125, 150, 190, 75), width=1)

    # Hooded character seen from behind, with a gentle walking cycle
    bob = math.sin(t * 7) * 4
    swing = math.sin(t * 7) * 17
    cx, cy = 240, 610 + bob
    # shadow
    d.ellipse((cx - 80, 785, cx + 80, 814), fill=(0, 0, 0, 135))
    # legs
    d.line((cx - 22, cy + 90, cx - 30 + swing, cy + 176), fill=(5, 6, 10, 255), width=30)
    d.line((cx + 22, cy + 90, cx + 30 - swing, cy + 176), fill=(5, 6, 10, 255), width=30)
    d.ellipse((cx - 63 + swing, cy + 160, cx - 15 + swing, cy + 184), fill=(3, 4, 8, 255))
    d.ellipse((cx + 15 - swing, cy + 160, cx + 63 - swing, cy + 184), fill=(3, 4, 8, 255))
    # body / coat
    d.polygon([(cx - 47, cy + 5), (cx + 47, cy + 5), (cx + 68, cy + 115), (cx - 68, cy + 115)], fill=(5, 7, 12, 255))
    d.polygon([(cx - 47, cy + 15), (cx, cy + 40), (cx + 47, cy + 15), (cx + 30, cy + 125), (cx - 30, cy + 125)], fill=(12, 14, 22, 255))
    # arms swing slightly
    d.line((cx - 43, cy + 24, cx - 63 - swing * .35, cy + 95), fill=(7, 9, 15, 255), width=22)
    d.line((cx + 43, cy + 24, cx + 63 + swing * .35, cy + 95), fill=(7, 9, 15, 255), width=22)
    # hood, back view
    d.ellipse((cx - 43, cy - 55, cx + 43, cy + 35), fill=(3, 5, 10, 255), outline=(55, 58, 72, 180), width=3)
    d.arc((cx - 31, cy - 43, cx + 31, cy + 30), 5, 175, fill=(90, 35, 38, 180), width=3)

    # Cinematic red light accent behind character
    d.line((cx, 485, cx, 530), fill=(180, 45, 45, 100), width=3)

    # Text overlays
    title_font = font(29, True)
    body_font = font(21, True)
    small_font = font(14, True)
    centered(d, headline.upper(), 82, title_font, (245, 242, 240, 255), 430, 10)
    if t > duration * .18:
        centered(d, message, 160, body_font, (224, 225, 232, 255), 410, 10)
    d.text((W // 2, 818), "KEEP MOVING FORWARD", font=small_font, fill=(190, 70, 65, 230), anchor="mm")

    # Gentle cinematic fade at start and end
    fade = min(1.0, t / 1.0, (duration - t) / 1.0)
    if fade < 1:
        img = Image.blend(Image.new("RGBA", img.size, (0, 0, 0, 255)), img, max(0, fade))
    if landscape:
        img = img.resize((w, h), Image.Resampling.LANCZOS)
    return np.asarray(img.convert("RGB"))

def render_video(headline, message, seconds, output, audio=None, landscape=False):
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    w, h = (854, 480) if landscape else (480, 854)
    cmd = [ffmpeg, "-y", "-f", "rawvideo", "-vcodec", "rawvideo",
           "-s", f"{w}x{h}", "-pix_fmt", "rgb24", "-r", str(FPS),
           "-i", "-", "-an", "-c:v", "libx264", "-preset", "ultrafast",
           "-pix_fmt", "yuv420p", "-movflags", "+faststart", output]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    try:
        for frame_no in range(int(seconds * FPS)):
            frame = make_frame(frame_no / FPS, seconds, headline, message, landscape)
            proc.stdin.write(frame.tobytes())
        proc.stdin.close()
        err = proc.stderr.read().decode("utf-8", "ignore")
        code = proc.wait()
        if code:
            raise RuntimeError(err[-1800:])
    except Exception:
        proc.kill()
        raise
    if audio:
        temp = output + ".tmp.mp4"
        mux = [ffmpeg, "-y", "-i", output, "-stream_loop", "-1", "-i", audio,
               "-t", str(seconds), "-map", "0:v:0", "-map", "1:a:0",
               "-c:v", "copy", "-c:a", "aac", "-shortest", temp]
        subprocess.run(mux, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        os.replace(temp, output)

class App:
    def __init__(self, root):
        self.root = root
        root.title("Motivation Video Maker — первая версия")
        root.geometry("560x510")
        root.resizable(False, False)
        pad = {"padx": 18, "pady": 7}
        ttk.Label(root, text="MOTIVATION VIDEO MAKER", font=("Arial", 17, "bold")).pack(pady=(18, 4))
        ttk.Label(root, text="Создай короткое мотивационное видео с анимированным персонажем").pack(pady=(0, 12))
        form = ttk.Frame(root)
        form.pack(fill="x", **pad)
        ttk.Label(form, text="Заголовок (например, NEVER GIVE UP)").pack(anchor="w")
        self.title = tk.StringVar(value="NEVER GIVE UP")
        ttk.Entry(form, textvariable=self.title, width=65).pack(fill="x", pady=(3, 10))
        ttk.Label(form, text="Главная фраза").pack(anchor="w")
        self.message = tk.StringVar(value="Your future is built by what you do today.")
        ttk.Entry(form, textvariable=self.message, width=65).pack(fill="x", pady=(3, 10))
        row = ttk.Frame(form); row.pack(fill="x")
        ttk.Label(row, text="Длительность").pack(side="left")
        self.duration = tk.StringVar(value="15")
        ttk.Combobox(row, textvariable=self.duration, values=["10", "15", "30", "60"], width=8, state="readonly").pack(side="left", padx=8)
        ttk.Label(row, text="Формат").pack(side="left", padx=(22, 4))
        self.format = tk.StringVar(value="Вертикальный 9:16")
        ttk.Combobox(row, textvariable=self.format, values=["Вертикальный 9:16", "Горизонтальный 16:9"], width=22, state="readonly").pack(side="left")
        audio_row = ttk.Frame(form); audio_row.pack(fill="x", pady=(14, 4))
        self.audio = tk.StringVar()
        ttk.Label(audio_row, text="Музыка (необязательно):").pack(side="left")
        ttk.Button(audio_row, text="Выбрать файл", command=self.pick_audio).pack(side="left", padx=8)
        self.audio_label = ttk.Label(audio_row, text="не выбрана")
        self.audio_label.pack(side="left")
        self.status = tk.StringVar(value="Готово к созданию видео.")
        ttk.Label(root, textvariable=self.status, wraplength=500).pack(pady=12)
        self.button = ttk.Button(root, text="СОЗДАТЬ MP4", command=self.start)
        self.button.pack(ipadx=24, ipady=9, pady=8)
        ttk.Label(root, text="Персонаж и сцена пока анимируются программно; AI-видеогенерация — следующий этап.",
                  wraplength=500, foreground="#666").pack(pady=10)

    def pick_audio(self):
        path = filedialog.askopenfilename(filetypes=[("Аудио", "*.mp3 *.wav *.m4a *.aac"), ("Все файлы", "*.*")])
        if path:
            self.audio.set(path)
            self.audio_label.config(text=os.path.basename(path)[:22])

    def start(self):
        headline, message = self.title.get().strip(), self.message.get().strip()
        if not headline or not message:
            messagebox.showwarning("Не хватает текста", "Заполни заголовок и главную фразу.")
            return
        output = filedialog.asksaveasfilename(defaultextension=".mp4", initialfile="motivation_video.mp4",
                                              filetypes=[("MP4 video", "*.mp4")])
        if not output:
            return
        seconds = int(self.duration.get())
        audio = self.audio.get() or None
        landscape = self.format.get().startswith("Горизонтальный")
        self.button.config(state="disabled")
        self.status.set("Создаю кадры и собираю MP4. Это может занять несколько минут…")
        def job():
            try:
                render_video(headline, message, seconds, output, audio, landscape)
                self.root.after(0, lambda: self.done(output))
            except Exception as e:
                self.root.after(0, lambda: self.failed(str(e)))
        threading.Thread(target=job, daemon=True).start()

    def done(self, output):
        self.button.config(state="normal")
        self.status.set("Готово! Видео сохранено: " + output)
        messagebox.showinfo("Готово", "Видео создано и сохранено в MP4.")

    def failed(self, error):
        self.button.config(state="normal")
        self.status.set("Не удалось создать видео.")
        messagebox.showerror("Ошибка", error)

if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()
