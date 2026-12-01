# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['src\\nim_studio\\app.py'],
    pathex=['.\\src'],
    binaries=[],
    datas=[
    (
        '.\\src\\nim_studio\\assets',
        'nim_studio\\assets'
    ),
    (
        '.\\src\\nim_studio\\legal',
        'nim_studio\\legal'
    ),
    ],
    hiddenimports=[],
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
    name='NIM Studio',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=['src\\nim_studio\\assets\\NIMicon.png'],
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='NIM Studio',
)
