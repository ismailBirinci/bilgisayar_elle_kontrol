"""
El ile Bilgisayar Kontrolü — Sadece Takip ve Tıklama
======================================================
Kullanım:
  python hand_controller.py

Jestler:
  - Sadece İşaret parmağı açık            : Fare imlecini taşı
  - İşaret + Orta parmak açık (hareketsiz): Sol tık (1 sn tut)
  - Yumruk (1 sn tut)                     : Menüyü aç
  - Ctrl+C                                : Çıkış
"""

import os
import shutil
import time
import math
import ctypes
import ctypes.wintypes
import threading
import tkinter as tk

import cv2
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision

# ─── Windows API — fare kontrolü ──────────────────────────────────────────────
user32 = ctypes.windll.user32

PUL = ctypes.POINTER(ctypes.c_ulong)

class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx",          ctypes.c_long),
        ("dy",          ctypes.c_long),
        ("mouseData",   ctypes.c_ulong),
        ("dwFlags",     ctypes.c_ulong),
        ("time",        ctypes.c_ulong),
        ("dwExtraInfo", PUL),
    ]

class KEYBDINPUT(ctypes.Structure):
    _fields_ = [
        ("wVk",         ctypes.c_ushort),
        ("wScan",       ctypes.c_ushort),
        ("dwFlags",     ctypes.c_ulong),
        ("time",        ctypes.c_ulong),
        ("dwExtraInfo", PUL),
    ]

class INPUT(ctypes.Structure):
    class _INPUT(ctypes.Union):
        _fields_ = [("mi", MOUSEINPUT), ("ki", KEYBDINPUT)]
    _anonymous_ = ("_input",)
    _fields_  = [("type", ctypes.c_ulong), ("_input", _INPUT)]

MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP   = 0x0004
INPUT_MOUSE          = 0
INPUT_KEYBOARD       = 1
KEYEVENTF_KEYUP      = 0x0002

VK_VOLUME_MUTE = 0xAD
VK_VOLUME_DOWN = 0xAE
VK_VOLUME_UP   = 0xAF

def _send_mouse(flags):
    extra = ctypes.c_ulong(0)
    mi    = MOUSEINPUT(0, 0, 0, flags, 0, ctypes.pointer(extra))
    inp   = INPUT(INPUT_MOUSE, INPUT._INPUT(mi=mi))
    ctypes.windll.user32.SendInput(1, ctypes.pointer(inp), ctypes.sizeof(inp))

def _send_key(vk):
    extra = ctypes.c_ulong(0)
    ki_dn = KEYBDINPUT(wVk=vk, wScan=0, dwFlags=0, time=0, dwExtraInfo=ctypes.pointer(extra))
    inp_dn = INPUT(type=INPUT_KEYBOARD, _input=INPUT._INPUT(ki=ki_dn))
    user32.SendInput(1, ctypes.pointer(inp_dn), ctypes.sizeof(inp_dn))
    ki_up = KEYBDINPUT(wVk=vk, wScan=0, dwFlags=KEYEVENTF_KEYUP, time=0, dwExtraInfo=ctypes.pointer(extra))
    inp_up = INPUT(type=INPUT_KEYBOARD, _input=INPUT._INPUT(ki=ki_up))
    user32.SendInput(1, ctypes.pointer(inp_up), ctypes.sizeof(inp_up))

MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP   = 0x0004
INPUT_MOUSE          = 0

def _send_mouse(flags):
    extra = ctypes.c_ulong(0)
    mi    = MOUSEINPUT(0, 0, 0, flags, 0, ctypes.pointer(extra))
    inp   = INPUT(INPUT_MOUSE, INPUT._INPUT(mi=mi))
    ctypes.windll.user32.SendInput(1, ctypes.pointer(inp), ctypes.sizeof(inp))

def move_cursor(x: int, y: int):
    user32.SetCursorPos(x, y)

def left_click():
    _send_mouse(MOUSEEVENTF_LEFTDOWN)
    time.sleep(0.02)
    _send_mouse(MOUSEEVENTF_LEFTUP)

# ─── Ekran boyutu ─────────────────────────────────────────────────────────────
SCREEN_W = user32.GetSystemMetrics(0)
SCREEN_H = user32.GetSystemMetrics(1)

# ─── Sol Üst Köşe FPS Overlay ────────────────────────────────────────────────
class FpsOverlay:
    """Sol üst köşede yarı-saydam, click-through FPS göstergesi."""
    _CHROMA = "#010203"
    _TITLE  = "FpsOverlay"
    _PAD    = 12

    _R_RING = 32   # Halka yarıçapı (px)
    _W_RING = 8    # Halka kalınlığı (px)

    def __init__(self, sw: int, sh: int):
        self._sw            = sw
        self._sh            = sh
        self._fps           = 0.0
        self._hand_detected = False   # El tespit durumu
        # Ring
        self._ring_vis = False
        self._ring_x   = sw // 2
        self._ring_y   = sh // 2
        self._progress = 0.0
        self._root     = None
        self._canvas   = None
        self._ready    = threading.Event()
        threading.Thread(target=self._run, daemon=True).start()
        self._ready.wait(timeout=5)

    def _run(self):
        root = tk.Tk()
        root.title(self._TITLE)
        root.overrideredirect(True)
        root.geometry(f"{self._sw}x{self._sh}+0+0")
        root.wm_attributes("-topmost", True)
        root.wm_attributes("-transparentcolor", self._CHROMA)
        root.config(bg=self._CHROMA)

        # Gölge (siyah) + ön plan (yeşil) için iki label üst üste
        canvas = tk.Canvas(root, bg=self._CHROMA, highlightthickness=0)
        canvas.pack(fill="both", expand=True)
        self._canvas = canvas
        self._root   = root

        # Click-through uygula
        root.update()
        try:
            GWL_EXSTYLE       = -20
            WS_EX_LAYERED     = 0x00080000
            WS_EX_TRANSPARENT = 0x00000020
            hwnd = ctypes.windll.user32.FindWindowW(None, self._TITLE)
            if hwnd:
                style = ctypes.windll.user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
                ctypes.windll.user32.SetWindowLongW(
                    hwnd, GWL_EXSTYLE, style | WS_EX_LAYERED | WS_EX_TRANSPARENT
                )
        except Exception as e:
            print(f"FPS overlay click-through ayarlanamadı: {e}")

        self._ready.set()
        root.mainloop()

    def _draw(self):
        c = self._canvas
        c.delete("all")

        # ── FPS + durum noktası — sol üst köşe ─────────────────────
        txt = f"FPS: {self._fps:.1f}"
        x, y = self._PAD, self._PAD
        # Gölge
        c.create_text(x + 1, y + 1, text=txt, anchor="nw",
                      fill="#000000", font=("Consolas", 15, "bold"))
        # Yazı
        c.create_text(x, y, text=txt, anchor="nw",
                      fill="#00FF66", font=("Consolas", 15, "bold"))

        # Durum noktası (FPS yazısının sağında, aynı boyutta)
        # Yazının yaklaşık piksel geniliği: "FPS: XX.X" ≈ 100px (Consolas 15)
        dot_r  = 6                          # Nokta yarıçapı
        dot_x  = x + 115                    # FPS text geniliğinin biraz sağı
        dot_y  = y + 7                      # Orta hizalama
        dot_cl = "#00FF66" if self._hand_detected else "#FF3333"
        # Gölge
        c.create_oval(dot_x - dot_r + 1, dot_y - dot_r + 1,
                      dot_x + dot_r + 1, dot_y + dot_r + 1,
                      fill="#000000", outline="")
        # Nokta
        c.create_oval(dot_x - dot_r, dot_y - dot_r,
                      dot_x + dot_r, dot_y + dot_r,
                      fill=dot_cl, outline="")

        # ── Tıklama ilerleme halkası ──────────────────────────────────────
        if not self._ring_vis:
            return
        cx, cy = self._ring_x, self._ring_y
        R, W   = self._R_RING, self._W_RING
        # Arka plan halkası (gri)
        c.create_oval(cx - R, cy - R, cx + R, cy + R,
                      outline="#555555", width=W)
        # Dolma yay (mavi)
        if self._progress > 0:
            sweep = 360 * self._progress
            c.create_arc(cx - R, cy - R, cx + R, cy + R,
                         start=90, extent=-sweep,
                         style="arc", outline="#22CCFF", width=W)
        # Yüzde yazısı
        pct = f"{int(self._progress * 100)}%"
        c.create_text(cx + 1, cy + R + 19, text=pct,
                      fill="#000000", font=("Arial", 14, "bold"))
        c.create_text(cx, cy + R + 18, text=pct,
                      fill="#FFFFFF", font=("Arial", 14, "bold"))

    def update(self, fps: float):
        self._fps = fps
        if self._root:
            self._root.after(0, self._draw)

    def set_hand_detected(self, detected: bool):
        if self._hand_detected != detected:
            self._hand_detected = detected
            if self._root:
                self._root.after(0, self._draw)

    def update_ring(self, cx: int, cy: int, progress: float):
        self._ring_x   = cx
        self._ring_y   = cy
        self._progress = progress
        self._ring_vis = True
        if self._root:
            self._root.after(0, self._draw)

    def hide_ring(self):
        if self._ring_vis:
            self._ring_vis = False
            if self._root:
                self._root.after(0, self._draw)

# ─── MediaPipe Modeli ─────────────────────────────────────────────────────────
MODEL_PATH = os.path.join(os.path.dirname(__file__), "hand_landmarker.task")
SAFE_PATH  = os.path.join(os.getenv("TEMP", os.path.dirname(__file__)), "hand_landmarker.task")

if not os.path.exists(MODEL_PATH):
    raise FileNotFoundError(
        f"Model bulunamadı: {MODEL_PATH}\n"
        "Lütfen hand_landmarker.task dosyasını proje klasörüne koyun."
    )
shutil.copy(MODEL_PATH, SAFE_PATH)

base_options = python.BaseOptions(model_asset_path=SAFE_PATH)
options      = vision.HandLandmarkerOptions(
    base_options=base_options,
    num_hands=1,
    min_hand_detection_confidence=0.3,   # daha kolay algılaması için düşürüldü
    min_hand_presence_confidence=0.3,
    min_tracking_confidence=0.3,
)
detector = vision.HandLandmarker.create_from_options(options)

# ─── Kamera ───────────────────────────────────────────────────────────────────
# Kamera çözünürlüğünü FPS'i maksimuma çıkarmak için düşürüyoruz
CAM_W, CAM_H = 640, 480
cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
cap.set(cv2.CAP_PROP_FRAME_WIDTH,  CAM_W)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CAM_H)
cap.set(cv2.CAP_PROP_FPS, 60)
cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
# Kamera iç tamponunu minimize et → gecikmeyi azalt
cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

# ─── Ayarlar ──────────────────────────────────────────────────────────────────
SPEED_MULT   = 6.5
SMOOTHING    = 0.82   # Arttırıldı — anlık titremeleri yumuşatır
COOLDOWN     = 0.6
CLICK_HOLD   = 1.0

# ─── Yardımcı fonksiyonlar ────────────────────────────────────────────────────
def dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])

def landmark_px(lm, w, h):
    return int(lm.x * w), int(lm.y * h)

def map_to_screen(cam_x, cam_y):
    nx = 0.5 + ((cam_x / CAM_W) - 0.5) * SPEED_MULT
    ny = 0.5 + ((cam_y / CAM_H) - 0.5) * SPEED_MULT
    nx = max(0.0, min(1.0, nx))
    ny = max(0.0, min(1.0, ny))
    return int(nx * SCREEN_W), int(ny * SCREEN_H)

# ─── Landmark indeksleri ──────────────────────────────────────────────────────
WRIST      = 0
INDEX_TIP  = 8
INDEX_MCP  = 5
MIDDLE_TIP = 12
MIDDLE_MCP = 9
RING_TIP   = 16
PINKY_TIP  = 20

def finger_extended(lms, tip_idx, mcp_idx, h):
    return lms[tip_idx].y * h < lms[mcp_idx].y * h

def is_fist(lms, w, h) -> bool:
    """Tüm parmak uçlarının (8, 12, 16, 20) bileğe (0) olan Öklid uzaklığına dayalı yumruk kontrolü."""
    wrist_px = (lms[WRIST].x * w, lms[WRIST].y * h)
    THRESHOLD = w * 0.35  # Gevşek eşik
    tips = [INDEX_TIP, MIDDLE_TIP, RING_TIP, PINKY_TIP]
    for tip in tips:
        tip_px = (lms[tip].x * w, lms[tip].y * h)
        if dist(tip_px, wrist_px) > THRESHOLD:
            return False
    return True

# ─── Yumruk Menüsü (Fist Menu) ────────────────────────────────────────────────
import subprocess

class FistMenu:
    _TITLE = "FistMenu"
    _BG    = "#1A1A2E"
    _FG    = "#E0E0FF"
    W, H   = 380, 280

    def __init__(self, sw: int, sh: int):
        self._sw   = sw
        self._sh   = sh
        self._open = False
        self._lock = threading.Lock()
        self._root = None

    def show(self):
        with self._lock:
            if self._open: return
            self._open = True
        threading.Thread(target=self._run, daemon=True).start()

    def _close(self):
        with self._lock: self._open = False
        if self._root:
            try: self._root.destroy()
            except Exception: pass
            self._root = None

    def is_open(self) -> bool:
        with self._lock:
            return self._open

    def _run(self):
        root = tk.Tk()
        self._root = root
        root.title(self._TITLE)
        root.overrideredirect(True)
        root.wm_attributes("-topmost", True)
        root.configure(bg=self._BG)
        x = (self._sw - self.W) // 2
        y = (self._sh - self.H) // 2
        root.geometry(f"{self.W}x{self.H}+{x}+{y}")
        
        tk.Label(
            root, text="✊  Yumruk Menü\n(İmleci Getirip Tıklayın)", 
            font=("Segoe UI", 12, "bold"), fg=self._FG, bg=self._BG, pady=10
        ).pack(fill="x")
        tk.Frame(root, bg="#3A3A5E", height=1).pack(fill="x", padx=10)

        def _open_browser():
            subprocess.Popen("start https://www.google.com", shell=True)
            self._close()

        def _vol_up(): _send_key(VK_VOLUME_UP)
        def _vol_down(): _send_key(VK_VOLUME_DOWN)
        def _vol_mute(): _send_key(VK_VOLUME_MUTE)

        f1 = tk.Frame(root, bg=self._BG)
        f1.pack(pady=10)
        tk.Button(f1, text="🔉 Ses -", font=("Segoe UI", 12), bg="#4A4AFF", fg="#FFF", command=_vol_down, width=8).pack(side="left", padx=5)
        tk.Button(f1, text="🔇 Sessiz", font=("Segoe UI", 12), bg="#4A4AFF", fg="#FFF", command=_vol_mute, width=8).pack(side="left", padx=5)
        tk.Button(f1, text="🔊 Ses +", font=("Segoe UI", 12), bg="#4A4AFF", fg="#FFF", command=_vol_up, width=8).pack(side="left", padx=5)

        tk.Button(root, text="🌐 Tarayıcıyı Başlat", font=("Segoe UI", 12, "bold"), bg="#00C080", fg="#FFF", command=_open_browser).pack(fill="x", padx=20, pady=5)
        
        def _exit_app():
            global _running
            _running = False
            self._close()

        tk.Button(root, text="⏻ Uygulamayı Kapat", font=("Segoe UI", 11), bg="#FF6666", fg="#FFF", command=_exit_app).pack(fill="x", padx=20, pady=5)
        tk.Button(root, text="✕ Menüyü Kapat", font=("Segoe UI", 11), bg="#555", fg="#FFF", command=self._close).pack(fill="x", padx=20, pady=5)

        root.protocol("WM_DELETE_WINDOW", self._close)
        root.mainloop()
        with self._lock: self._open = False

fist_menu = FistMenu(SCREEN_W, SCREEN_H)

# ─── Asenkron detector: ayrı thread'de çalışır ────────────────────────────────
# Ana döngü kamerayı okurken, detector thread son kareyi işler.
# Bu sayede kamera okuma + cursor hareketi hiç bloklanmaz.
_latest_frame   = None          # Ana döngüden detector thread'e
_latest_result  = None          # Detector thread'den ana döngüye
_frame_lock     = threading.Lock()
_result_lock    = threading.Lock()
_detect_event   = threading.Event()
_running        = True

def _detector_thread():
    global _latest_result
    while _running:
        _detect_event.wait(timeout=0.05)
        _detect_event.clear()

        with _frame_lock:
            frame = _latest_frame

        if frame is None:
            continue

        rgb    = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        mp_img = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        result = detector.detect(mp_img)

        with _result_lock:
            _latest_result = result

threading.Thread(target=_detector_thread, daemon=True).start()

# ─── FPS Overlay başlat ────────────────────────────────────────────────────────────
fps_overlay = FpsOverlay(SCREEN_W, SCREEN_H)

# ─── Durum değişkenleri ───────────────────────────────────────────────────────
smooth_x, smooth_y = SCREEN_W // 2, SCREEN_H // 2
last_action_time   = 0.0
split_start_time   = 0.0
fist_start_time    = 0.0
FIST_HOLD          = 0.4  # Yumruk için bekleme süresi (sn)

# FPS
fps_count    = 0
fps_ts       = time.time()
current_fps  = 0.0

# ─── Ana döngü ────────────────────────────────────────────────────────────────
print("El Kontrolü Başlatıldı.")
print(f"Kamera: {CAM_W}x{CAM_H}  |  Ekran: {SCREEN_W}x{SCREEN_H}")
print("Durdurmak için Ctrl+C tuşlarına basın.\n")

try:
    while cap.isOpened():
        if not _running:
            break
            
        ret, frame = cap.read()
        if not ret:
            print("Kamera çerçevesi alınamadı.")
            break

        now = time.time()

        # FPS hesapla + yazdır + overlay güncelle
        fps_count += 1
        elapsed = now - fps_ts
        if elapsed >= 0.5:
            current_fps = fps_count / elapsed
            fps_count   = 0
            fps_ts      = now
            fps_overlay.update(current_fps)
            print(f"\rFPS: {current_fps:.1f}   ", end="", flush=True)

        # Kareyi detector thread'e gönder
        frame = cv2.flip(frame, 1)
        h, w  = frame.shape[:2]
        with _frame_lock:
            _latest_frame = frame
        _detect_event.set()

        # En son detector sonucunu al
        with _result_lock:
            result = _latest_result

        if result is None or not result.hand_landmarks:
            split_start_time = 0.0
            fist_start_time  = 0.0
            fps_overlay.set_hand_detected(False)
            fps_overlay.hide_ring()
            continue

        fps_overlay.set_hand_detected(True)

        lms = result.hand_landmarks[0]

        index_open  = finger_extended(lms, INDEX_TIP,  INDEX_MCP,  h)
        middle_open = finger_extended(lms, MIDDLE_TIP, MIDDLE_MCP, h)

        index_px  = landmark_px(lms[INDEX_TIP],  w, h)
        
        on_cooldown   = (now - last_action_time) < COOLDOWN

        # ── HAREKET (Sadece işaret parmağı açık) ────────────────────────
        if index_open and not middle_open:
            ix_px, iy_px = index_px
            target_x, target_y = map_to_screen(ix_px, iy_px)
            new_x = int(SMOOTHING * smooth_x + (1 - SMOOTHING) * target_x)
            new_y = int(SMOOTHING * smooth_y + (1 - SMOOTHING) * target_y)
            # Dead zone: çok küçük hareket (gürültü) yoksay
            DEAD_ZONE = 8   # ekran pikseli
            if abs(new_x - smooth_x) > DEAD_ZONE or abs(new_y - smooth_y) > DEAD_ZONE:
                smooth_x, smooth_y = new_x, new_y
                move_cursor(smooth_x, smooth_y)
            
            split_start_time = 0.0
            fps_overlay.hide_ring()

        # ── SOL TIK (İşaret ve Orta parmak açık, hareket etmez) ─────────
        elif index_open and middle_open:
            if split_start_time == 0.0:
                split_start_time = now

            progress = min((now - split_start_time) / CLICK_HOLD, 1.0)
            fps_overlay.update_ring(smooth_x, smooth_y, progress)

            if progress >= 1.0 and not on_cooldown:
                left_click()
                print(f"\n[SOL TIK]  (FPS: {current_fps:.1f})", flush=True)
                last_action_time = now
                split_start_time = 0.0
                fps_overlay.hide_ring()
                
        else:
            split_start_time = 0.0
            fps_overlay.hide_ring()
            
            # --- YUMRUK KONTROLÜ (Euclidean) ---
            if not index_open and not middle_open and is_fist(lms, w, h):
                if not fist_menu.is_open():
                    if fist_start_time == 0.0:
                        fist_start_time = now
                    elif now - fist_start_time >= FIST_HOLD:
                        print("\n[YUMRUK MENÜSÜ AÇILDI]", flush=True)
                        fist_menu.show()
                        fist_start_time = 0.0
            else:
                fist_start_time = 0.0

except KeyboardInterrupt:
    print("\n\nKullanıcı tarafından durduruldu.")

finally:
    _running = False
    cap.release()
    print("Uygulama kapatıldı.")
