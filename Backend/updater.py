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


def _build_bat_script(downloaded_exe: str, current_exe: str, exe_dir: str, exe_name: str, log_path: str) -> str:
    return f"""@echo off
setlocal EnableDelayedExpansion
set "LOG={log_path}"

echo [%date% %time%] Iniciando actualizacion de {exe_name} > "%LOG%"
echo [%date% %time%] Origen: "{downloaded_exe}" >> "%LOG%"
echo [%date% %time%] Destino: "{current_exe}" >> "%LOG%"

REM Dar margen para que el bootloader de PyInstaller cierre y libere _MEI*
timeout /t 4 /nobreak >nul

set /a tries=0
:retry
set /a tries+=1
copy /y "{downloaded_exe}" "{current_exe}" >nul 2>&1
if errorlevel 1 (
    if !tries! GEQ 30 (
        echo [%date% %time%] ERROR: no se pudo sobrescribir "{current_exe}" tras !tries! intentos. >> "%LOG%"
        goto end
    )
    timeout /t 1 /nobreak >nul
    goto retry
)

echo [%date% %time%] Copia completada en !tries! intento(s). >> "%LOG%"
del /f /q "{downloaded_exe}" >nul 2>&1

REM Limpiar variables de PyInstaller para evitar conflictos en el nuevo proceso
set "PYINSTALLER_RESET_ENVIRONMENT=1"
set "_MEIPASS2="

timeout /t 1 /nobreak >nul
start "" /d "{exe_dir}" "{current_exe}"
echo [%date% %time%] Lanzamiento solicitado. >> "%LOG%"

:end
del /f /q "%~f0" >nul 2>&1
"""


def download_and_apply_update(download_url: str, on_progress=None, on_before_exit=None):
    """
    Descarga el nuevo ejecutable y lanza un .bat para reemplazarlo tras cerrar la app.
    `on_progress(porcentaje_0_a_100)` es opcional.
    `on_before_exit()` es opcional (útil para cerrar/ocultar la ventana de Flet antes de salir).
    """
    if not getattr(sys, "frozen", False):
        raise RuntimeError(
            "La auto-actualización de reemplazo de .exe aplica en la versión compilada (.exe)."
        )

    current_exe = get_current_exe_path()
    exe_dir = os.path.dirname(current_exe)
    exe_name = os.path.basename(current_exe)

    temp_dir = tempfile.gettempdir()
    downloaded_exe = os.path.join(temp_dir, f"update_{exe_name}")
    bat_path = os.path.join(temp_dir, "distrimap_update.bat")
    log_path = os.path.join(temp_dir, "distrimap_update.log")

    if os.path.exists(downloaded_exe):
        try:
            os.remove(downloaded_exe)
        except OSError:
            pass

    req = urllib.request.Request(
        download_url,
        headers={"User-Agent": "DistriMap-Updater"},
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

    bat_script = _build_bat_script(
        downloaded_exe=downloaded_exe,
        current_exe=current_exe,
        exe_dir=exe_dir,
        exe_name=exe_name,
        log_path=log_path,
    )

    with open(bat_path, "w", encoding="utf-8") as bat_file:
        bat_file.write(bat_script)

    clean_env = os.environ.copy()
    clean_env.pop("_MEIPASS2", None)

    creation_flags = (
        subprocess.CREATE_NO_WINDOW
        | subprocess.DETACHED_PROCESS
        | subprocess.CREATE_NEW_PROCESS_GROUP
    )

    subprocess.Popen(
        ["cmd.exe", "/c", bat_path],
        cwd=temp_dir,
        env=clean_env,
        creationflags=creation_flags,
        close_fds=True,
    )

    if callable(on_before_exit):
        try:
            on_before_exit()
        except Exception:
            pass

    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(0)