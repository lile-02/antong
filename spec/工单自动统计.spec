# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['tools\\工单自动统计\\gondan.py'],
    pathex=[],
    binaries=[],
    datas=[],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
                'pytest', 
                'IPython', 
                'jupyter_client',
                'notebook',
                'scipy',
                'PyQt5',
                'PySide2',
                'wx',
                'tk',
                'matplotlib.tests',
                'numpy.core.tests',
                'pandas.tests'
             ],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='工单自动统计',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
