import tkinter as tk
import math
import random
import ctypes
import os
import winsound

# --- СИСТЕМНЫЕ НАСТРОЙКИ ---
SPI_SETDESKWALLPAPER = 20
WIDTH, HEIGHT = 600, 400
FOV = math.pi / 3
# Карта: 1-стена, 2-дверь, 0-пол
MAP = [
    [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
    [1,0,0,0,1,0,0,0,0,0,0,0,0,0,1],
    [1,0,1,0,2,0,1,1,1,0,1,1,1,0,1],
    [1,0,1,0,1,0,0,0,1,0,0,0,1,0,1],
    [1,0,0,0,1,1,1,0,1,1,1,0,1,0,1],
    [1,1,2,1,1,0,0,0,0,0,1,0,0,0,1],
    [1,0,0,0,0,0,1,1,1,0,1,1,1,2,1],
    [1,0,1,1,1,0,1,0,0,0,0,0,0,0,1],
    [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1]
]

class UltimateMadnessHorror:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("MADNESS: SYSTEM BREACH")
        
        # Центрирование
        sw, sh = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
        self.root.geometry(f"{WIDTH}x{HEIGHT}+{(sw-WIDTH)//2}+{(sh-HEIGHT)//2}")
        
        # --- РАБОТА С ОБОЯМИ ---
        self.original_wallpaper = self.get_current_wallpaper()
        self.scary_path = os.path.abspath("scary.jpg")
        self.set_wallpaper(self.scary_path)

        self.canvas = tk.Canvas(self.root, width=WIDTH, height=HEIGHT, bg="black", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)

        # Состояние игрока
        self.px, self.py, self.pa = 1.5, 1.5, 0.5
        self.hp, self.battery = 100, 100
        self.keys = {87: False, 83: False, 65: False, 68: False} # WASD
        
        # Сущности
        self.mx, self.my = 13.5, 7.5 # Маньяк
        self.m_anim = 0
        self.door_states = {} # (y,x): [current, target]
        for y, row in enumerate(MAP):
            for x, tile in enumerate(row):
                if tile == 2: self.door_states[(y,x)] = [0.0, 0.0]

        # События
        self.root.bind("<KeyPress>", self.k_press)
        self.root.bind("<KeyRelease>", self.k_release)
        self.root.bind("e", self.interact)
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)

        self.loop()
        self.root.mainloop()

    # --- СИСТЕМНЫЕ ФУНКЦИИ ---
    def get_current_wallpaper(self):
        ubuf = ctypes.create_unicode_buffer(512)
        ctypes.windll.user32.SystemParametersInfoW(115, 512, ubuf, 0)
        return ubuf.value

    def set_wallpaper(self, path):
        if os.path.exists(path):
            ctypes.windll.user32.SystemParametersInfoW(SPI_SETDESKWALLPAPER, 0, path, 3)

    def on_closing(self):
        self.set_wallpaper(self.original_wallpaper)
        self.root.destroy()

    # --- ЛОГИКА ИГРЫ ---
    def k_press(self, e):
        if e.keycode in self.keys: self.keys[e.keycode] = True
    def k_release(self, e):
        if e.keycode in self.keys: self.keys[e.keycode] = False

    def interact(self, e):
        for (y, x) in self.door_states:
            if math.sqrt((self.px - (x+0.5))**2 + (self.py - (y+0.5))**2) < 1.5:
                self.door_states[(y, x)][1] = 1.0 if self.door_states[(y, x)][1] == 0.0 else 0.0

    def loop(self):
        if self.hp <= 0: return

        # Анимация дверей
        for pos in self.door_states:
            s = self.door_states[pos]
            if s[0] < s[1]: s[0] = min(1.0, s[0] + 0.1)
            if s[0] > s[1]: s[0] = max(0.0, s[0] - 0.1)

        # Движение игрока
        sp, rs = 0.07, 0.1
        nx, ny = self.px, self.py
        if self.keys[87]: nx += math.cos(self.pa)*sp; ny += math.sin(self.pa)*sp
        if self.keys[83]: nx -= math.cos(self.pa)*sp; ny -= math.sin(self.pa)*sp
        if self.keys[65]: self.pa -= rs
        if self.keys[68]: self.pa += rs
        
        # Коллизия (стены и закрытые двери)
        tile = MAP[int(ny)][int(nx)]
        can_move = True
        if tile == 1: can_move = False
        if tile == 2 and self.door_states[(int(ny), int(nx))][0] < 0.7: can_move = False
        if can_move: self.px, self.py = nx, ny

        # ИИ Маньяка
        dx, dy = self.px - self.mx, self.py - self.my
        dist = math.sqrt(dx*dx + dy*dy)
        self.mx += (dx/dist)*0.04; self.my += (dy/dist)*0.04
        self.m_anim += 0.2
        if dist < 0.5: self.hp = 0; self.screamer()

        # Фонарик
        self.battery = max(0, self.battery - 0.03)
        
        self.render()
        self.root.after(30, self.loop)

    def render(self):
        self.canvas.delete("all")
        # Фон
        self.canvas.create_rectangle(0, HEIGHT/2, WIDTH, HEIGHT, fill="#050505")
        
        z_buf = []
        # Raycasting
        for i in range(0, WIDTH, 6):
            ra = (self.pa - FOV/2) + (i / WIDTH) * FOV
            d, s, c = 0, math.sin(ra), math.cos(ra)
            hit_door, door_pos = False, None
            while d < 10:
                d += 0.05
                tile = MAP[int(self.py + s*d)][int(self.px + c*d)]
                if tile == 1: break
                if tile == 2: hit_door = True; door_pos = (int(self.py+s*d), int(self.px+c*d)); break
            
            z_buf.append(d)
            h = HEIGHT / (d * math.cos(ra - self.pa) + 0.01)
            
            # Свет фонарика
            bright = max(0, (1.0 - d/8) * (1.0 - abs(i-WIDTH/2)/(WIDTH/2)))
            if self.battery <= 0: bright = 0
            
            shade = int(180 * bright)
            color = f'#{shade:02x}{int(shade*0.6):02x}{int(shade*0.3):02x}' if hit_door else f'#{shade:02x}{shade:02x}{shade:02x}'
            
            y_off = 0
            if hit_door: y_off = h * self.door_states[door_pos][0] # Анимация двери
            
            self.canvas.create_rectangle(i, HEIGHT/2-h/2+y_off, i+6, HEIGHT/2+h/2+y_off, fill=color, outline="")

        # Рисование Маньяка
        dx, dy = self.mx - self.px, self.my - self.py
        dist = math.sqrt(dx*dx + dy*dy)
        ang = math.atan2(dy, dx)
        diff = (ang - self.pa + math.pi) % (2*math.pi) - math.pi
        if abs(diff) < FOV/2 and self.battery > 0:
            sx = (0.5 * (diff / (FOV/2)) + 0.5) * WIDTH
            if z_buf[int(sx/6)] > dist:
                h = HEIGHT / (dist + 0.1)
                bob = math.sin(self.m_anim) * 10
                self.canvas.create_oval(sx-h/4, HEIGHT/2-h/2+bob, sx+h/4, HEIGHT/2+bob, fill="#111", outline="red")

        # HUD
        self.canvas.create_rectangle(10, 10, 110, 25, outline="white")
        self.canvas.create_rectangle(10, 10, 10 + self.battery, 25, fill="green" if self.battery > 20 else "red")

    def screamer(self):
        winsound.Beep(2000, 500)
        self.root.attributes("-fullscreen", True)
        self.canvas.delete("all")
        self.canvas.create_text(WIDTH*2, HEIGHT*2, text="ОНО ХОЧЕТ ТЕБЯ", fill="red", font=("Impact", 100))

UltimateMadnessHorror()
