# El ile Bilgisayar Kontrolü

MediaPipe + OpenCV + Windows API (ctypes/SendInput) kullanarak elinizle fare imlecinizi kontrol edin.

## Dosyalar

| Dosya | Açıklama |
|---|---|
| `hand_controller.py` | **Ana uygulama** — el jestleriyle fare kontrolü |
| `test.py` | Zoom demosu (eski proje, referans) |
| `debug_mp.py` | MediaPipe kurulum testi |
| `hand_landmarker.task` | MediaPipe el modeli |

## Kurulum

```bash
pip install -r requirements.txt
```

> **Not:** `pyautogui` gerekmez. Windows fare kontrolü doğrudan `ctypes` (SendInput / SetCursorPos) üzerinden yapılır.

## Çalıştırma

```bash
python hand_controller.py
```

## Jest Tablosu

| Jest | Eylem |
|---|---|
| ☝️ İşaret parmağını hareket ettir | Fare imlecini taşı |
| 👌 Başparmak + İşaret kapat | **Sol tık** |
| 👌 Başparmak + İşaret 1.5 sn tutma | **Çift tık** |
| 🤙 Başparmak + Orta kapat | **Sağ tık** |
| ✊ Tüm parmaklar kapalı (yumruk) | **Sürükle** (tuş basılı) |
| ✊ → ✋ Yumruktan aç | **Bırak** (tuş serbest) |
| `ESC` tuşu | Çıkış |

## Koordinat Dönüşümü

Kamera alanının tamamı değil, **yeşil çerçeve içindeki aktif bölge** ekrana oranlanır.  
Bu sayede parmağınızı büyük hareketler yapmadan tam ekranı kontrol edebilirsiniz.

```
Kamera (640x480)                Ekran (1920x1080)
┌──────────────────┐             ┌──────────────────┐
│  [Yeşil alan]    │  →  map  →  │  Tam ekran       │
│  %15-%85 yatay   │             │                  │
│  %10-%90 dikey   │             │                  │
└──────────────────┘             └──────────────────┘
```

## Bağımlılıklar

- Python 3.8+
- opencv-python
- mediapipe
- numpy
- Windows (SetCursorPos / SendInput için)
