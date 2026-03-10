# -*- mode: python ; coding: utf-8 -*-
import os
import sys
from pathlib import Path

# Proje kök dizini
PROJECT_DIR = Path(r"c:\bilgisayarmühendisliği\görüntü işleme\proje 1")

a = Analysis(
    [str(PROJECT_DIR / 'hand_controller.py')],
    pathex=[str(PROJECT_DIR)],
    binaries=[],
    datas=[
        # MediaPipe model dosyasını pakete göm
        (str(PROJECT_DIR / 'hand_landmarker.task'), '.'),
    ],
    hiddenimports=[
        'mediapipe',
        'mediapipe.tasks',
        'mediapipe.tasks.python',
        'mediapipe.tasks.python.vision',
        'mediapipe.python',
        'mediapipe.python.solutions',
        'cv2',
        'numpy',
        'comtypes',
        'comtypes.client',
        'comtypes.gen',
        'tkinter',
        'tkinter.ttk',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='ElKontrol',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=True,          # İlk derleme için True — hata varsa görmek için
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='ElKontrol',
)
