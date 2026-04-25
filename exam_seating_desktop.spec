# PyInstaller spec for building the Windows desktop application.

from pathlib import Path

project_dir = Path.cwd()
backend_dir = project_dir / "backend"
icon_file = project_dir / "exam_seating.ico"
db_file = backend_dir / "exam_seating.db"

datas = [
    (str(backend_dir / "templates"), "backend/templates"),
    (str(backend_dir / "static"), "backend/static"),
    (str(project_dir / "sql"), "sql"),
    (str(icon_file), "."),
]
if db_file.exists():
    datas.append((str(db_file), "backend"))

a = Analysis(
    ["desktop_app_entry.pyw"],
    pathex=[str(project_dir), str(backend_dir)],
    binaries=[],
    datas=datas,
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
    name="ExamSeatingDesktopApp",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=str(icon_file),
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="ExamSeatingDesktopApp",
)
