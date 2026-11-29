import os
import sys
import subprocess
import tempfile
import urllib.request


def get_current_exe_path() -> str:
    """Devuelve la ruta del .exe actual (o del script en modo desarrollo)."""
    if getattr(sys, "frozen", False):
        return os.path.abspath(sys.executable)
    return os.path.abspath(sys.argv[0])


def download_and_apply_update(download_url: str, on_progress=None):
    """
    Descarga el nuevo ejecutable y lanza un .bat para reemplazarlo tras cerrar la app.
    `on_progress(porcentaje_0_a_100)` es opcional.
    """
    if not getattr(sys, "frozen", False):
        raise RuntimeError("La auto-actualización de reemplazo de .exe aplica en la versión compilada (.exe).")

    current_exe = get_current_exe_path()
    exe_dir = os.path.dirname(current_exe)
    exe_name = os.path.basename(current_exe)

    temp_dir = tempfile.gettempdir()
    downloaded_exe = os.path.join(temp_dir, f"update_{exe_name}")
    bat_path = os.path.join(temp_dir, "distrimap_update.bat")

    req = urllib.request.Request(
        download_url,
        headers={"User-Agent": "DistriMap-Updater"}
    )

    with urllib.request.urlopen(req, timeout=60) as response:
        total_size = int(response.headers.get("Content-Length") or 0)
        downloaded = 0
        chunk_size = 65536

        with open(downloaded_exe, "wb") as out_file:
            while True:
                chunk = response.read(chunk_size)
                if not chunk:
                    break
                out_file.write(chunk)
                downloaded += len(chunk)
                if on_progress and total_size > 0:
                    pct = min(100, int((downloaded * 100) / total_size))
                    on_progress(pct)

    if on_progress and total_size <= 0:
        on_progress(100)

    bat_script = f"""@echo off
timeout /t 2 /nobreak >nul
:retry
copy /y "{downloaded_exe}" "{current_exe}" >nul 2>&1
if errorlevel 1 (
    timeout /t 1 /nobreak >nul
    goto retry
)
del "{downloaded_exe}" >nul 2>&1
start "" /d "{exe_dir}" "{current_exe}"
del "%~f0" >nul 2>&1
"""

    with open(bat_path, "w", encoding="utf-8") as bat_file:
        bat_file.write(bat_script)

    subprocess.Popen(
        ["cmd.exe", "/c", bat_path],
        cwd=temp_dir,
        creationflags=subprocess.CREATE_NO_WINDOW
    )

    os._exit(0)