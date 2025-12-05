# -*- mode: python ; coding: utf-8 -*-

import os
import sys
from PyInstaller.utils.hooks import collect_all

# Add src directory to path so we can import gpx_processor
sys.path.insert(0, os.path.join(SPECPATH, '..', 'src'))

a = Analysis(
    ['gpx_app_simple.py'],
    pathex=[os.path.join(SPECPATH, '..', 'src')],
    binaries=[],
    datas=[
        (os.path.join(SPECPATH, '..', 'src', 'gui', 'settings.json'), '.'),
        (os.path.join(SPECPATH, '..', 'src', 'gui', 'tile_sources.json'), '.'),
        (os.path.join(SPECPATH, '..', 'src', 'core', 'gpx_processor.py'), '.'),
    ],
    hiddenimports=['core.gpx_processor', 'gpxpy', 'yaml', 'requests', 'sqlite3', 'threading'],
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
    name='GPXTool',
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
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='GPXTool',
)
