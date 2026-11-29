"""Prueba de humo de program.py en modo ``autoejecutar``.

Se copian los tres módulos a una carpeta temporal y se ejecutan ahí: como ``ruta_completa`` usa
``__file__``, todos los datos (config.json, rutas.json, log.txt) quedan dentro de esa carpeta.
Un lanzador bloquea ``subprocess`` en el proceso hijo, de modo que schtasks nunca se ejecuta.
"""

import json
import shutil
import subprocess
import sys

import pytest
from conftest import RAIZ, proceso

pytestmark = pytest.mark.smoke

LANZADOR = """
import runpy, subprocess, sys

def _bloqueado(*args, **kwargs):
    raise RuntimeError(f"subprocess bloqueado en prueba de humo: {args!r}")

subprocess.run = subprocess.Popen = subprocess.call = _bloqueado
sys.path.insert(0, __CARPETA__)
sys.argv = ["program.py", "autoejecutar"]
runpy.run_path("program.py", run_name="__main__")
"""


@pytest.fixture
def copia_programa(tmp_path):
    carpeta = tmp_path / "copia"
    carpeta.mkdir()
    for nombre in ("program.py", "things.py", "utilidades.py"):
        shutil.copy2(RAIZ / nombre, carpeta / nombre)
    (carpeta / "_lanzador.py").write_text(LANZADOR.replace("__CARPETA__", repr(str(carpeta))), encoding="utf-8")
    return carpeta


def _ejecutar(carpeta):
    return subprocess.run(
        [sys.executable, "-I", "-B", str(carpeta / "_lanzador.py")],
        cwd=carpeta,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=30,
        check=False,
    )


def test_autoejecutar_mueve_archivos_y_registra(copia_programa, carpetas):
    origen, destino = carpetas
    (origen / "a.pdf").write_text("x", encoding="utf-8")
    (copia_programa / "rutas.json").write_text(json.dumps({"procesos": [proceso(origen, destino)]}), encoding="utf-8")

    resultado = _ejecutar(copia_programa)

    assert resultado.returncode == 0, resultado.stderr
    assert (destino / "a.pdf").exists()
    assert (copia_programa / "config.json").exists()  # creado por crear_archivos_por_defecto
    log = (copia_programa / "log.txt").read_text(encoding="utf-8")
    assert "'a.pdf' se movio" in log


def test_autoejecutar_sin_procesos_intenta_apagar_la_tarea_y_queda_bloqueado(copia_programa):
    """Caracteriza que, sin procesos, program.py llama a schtasks /DISABLE. El lanzador lo bloquea."""
    resultado = _ejecutar(copia_programa)
    assert resultado.returncode != 0
    assert "subprocess bloqueado en prueba de humo" in resultado.stderr
    assert "/DISABLE" in resultado.stderr
