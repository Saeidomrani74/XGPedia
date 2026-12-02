@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"

set "PY_CMD=python"
if exist ".venv\Scripts\python.exe" set "PY_CMD=.venv\Scripts\python.exe"
if exist "venv\Scripts\python.exe" set "PY_CMD=venv\Scripts\python.exe"

echo ==================================================
echo   XGPedia - Building Versioned Handoff ZIP...
echo ==================================================

"%PY_CMD%" -c "import re, zipfile; from pathlib import Path; root=Path('.'); pt=root/'pyproject.toml'; m=re.search(r'^\s*version\s*=\s*\"([^\"]+)\"', pt.read_text(encoding='utf-8'), re.M) if pt.exists() else None; ver=(m.group(1).strip() if m else 'dev'); out=root/f'XGPedia_v{ver}_handoff.zip'; skip_dirs={'.git','.venv','venv','__pycache__','.pytest_cache','.pytest_tmp_run','.ruff_cache','.idea','.zcode','dist','build','design_masters','data','output','player_photos','crests','backgrounds','fonts','node_modules'}; skip_exts={'.pyc','.pyo','.sqlite','.sqlite-wal','.sqlite-shm','.db','.mp4','.zip','.log'}; skip_files={'.env','XGPedia_handoff.zip',out.name,'ig_session.json','x_tokens.json'}; n=0; zf=zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED); [zf.write(p,p.as_posix()) or (n:=n+1) for p in sorted(root.rglob('*')) if p.is_file() and p.name not in skip_files and p.suffix.lower() not in skip_exts and not any((part in skip_dirs or part.endswith('.egg-info')) for part in p.parts)]; zf.close(); print(f'OK -> {out.resolve()} (v{ver} | {n} files | {out.stat().st_size/1024/1024:.2f} MB)')"

if errorlevel 1 (
    echo.
    echo [ERROR] Failed to build versioned handoff zip. Make sure Python is installed.
) else (
    echo.
    echo Done! Versioned XGPedia handoff ZIP is ready in project root.
)
echo.
pause
