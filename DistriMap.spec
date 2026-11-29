# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['UI/login.py'],
    pathex=[],
    binaries=[],
    datas=[
        ('Backend', 'Backend'),
        ('logo', 'logo'),
        ('DejaVuSans.ttf', '.'),
        ('DejaVuSans-Bold.ttf', '.'),
    ],
    hiddenimports=['psycopg2'],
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
    name='SANTELMO',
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
    version='C:/Users/USUARIO/AppData/Local/Temp/8d467ba7-717f-4c07-9035-bb44fdb162c2',
    icon=['logo/logo1.ico'],
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='DistriMap',
)
