# -*- mode: python ; coding: utf-8 -*-

import os

from PyInstaller.utils.hooks import collect_all, copy_metadata


datas = []
binaries = []
hiddenimports = []

for package in (
    "argostranslate",
    "av",
    "ctranslate2",
    "faster_whisper",
    "sacremoses",
    "sentencepiece",
    "soundcard",
    "tokenizers",
):
    package_datas, package_binaries, package_hiddenimports = collect_all(package)
    datas += package_datas
    binaries += package_binaries
    hiddenimports += package_hiddenimports

for distribution in (
    "argostranslate",
    "faster-whisper",
    "huggingface-hub",
    "tokenizers",
):
    datas += copy_metadata(distribution, recursive=True)

a = Analysis(
    [os.path.join(SPECPATH, "..", "live_subtitles.py")],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[os.path.join(SPECPATH, "runtime", "argos_minisbd.py")],
    excludes=["spacy", "stanza", "torch"],
    noarchive=False,
    optimize=1,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="LiveSubtitles",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name="LiveSubtitles",
)
