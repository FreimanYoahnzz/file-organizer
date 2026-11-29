"""Fixtures compartidas.

Garantías de aislamiento (todas automáticas):
- Toda referencia a ``ruta_completa`` en los módulos del proyecto se redirige a ``tmp_path/"app"``,
  incluidas las importadas directamente (``from utilidades import ruta_completa``).
- ``things.subprocess`` se sustituye por un falso: ninguna prueba puede ejecutar ``schtasks``.
- ``subprocess.run``/``Popen`` y ``os.system`` quedan bloqueados en el proceso de pruebas (salvo ``smoke``).
- ``input()`` falla si una prueba no definió sus respuestas (evita bucles infinitos).
- Al final de la sesión se verifica que los archivos reales del proyecto no cambiaron.
"""

import builtins
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

import things
import utilidades

RAIZ = Path(__file__).resolve().parent.parent
RUTA_COMPLETA_ORIGINAL = utilidades.ruta_completa

ARCHIVOS_PROTEGIDOS = [
    "config.json",
    "rutas.json",
    "log.txt",
    "program.py",
    "things.py",
    "utilidades.py",
    "dist/FileOrganizer.exe",
    "dist/FileOrganizerAuto.exe",
    "dist/FileOrganizer-v1.0.zip",
]

CONFIG_POR_DEFECTO = {
    "predeterminados": {
        "Imagenes": [".jpg", ".jpeg", ".png", ".gif", ".webp"],
        "Documentos": [".pdf", ".docx", ".txt", ".xlsx"],
    },
    "personalizados": {},
}


# --------------------------------------------------------------------------- centinela


def _huellas() -> dict[str, str | None]:
    huellas = {}
    for nombre in ARCHIVOS_PROTEGIDOS:
        ruta = RAIZ / nombre
        huellas[nombre] = hashlib.sha256(ruta.read_bytes()).hexdigest() if ruta.exists() else None
    return huellas


@pytest.fixture(scope="session", autouse=True)
def centinela_archivos_reales():
    """Falla la sesión si algún archivo real del proyecto cambió durante las pruebas."""
    antes = _huellas()
    yield
    despues = _huellas()
    cambiados = [n for n in antes if antes[n] != despues[n]]
    assert not cambiados, f"Las pruebas modificaron archivos reales: {cambiados}"


# --------------------------------------------------------------------------- aislamiento


def modulos_del_proyecto():
    """Módulos cargados cuyo código vive en la raíz del proyecto (no en tests/ ni .venv/)."""
    for modulo in list(sys.modules.values()):
        archivo = getattr(modulo, "__file__", None)
        if archivo and Path(archivo).resolve().parent == RAIZ:
            yield modulo


class SubprocessFalso:
    """Sustituto de ``subprocess`` para ``things``. Registra comandos; responde con un manejador."""

    def __init__(self):
        self.llamadas: list[list[str]] = []
        self._manejador = None

    def responder(self, manejador):
        """``manejador(cmd) -> (returncode, stdout, stderr)``."""
        self._manejador = manejador

    def responder_siempre(self, returncode=0, stdout="", stderr=""):
        self.responder(lambda cmd: (returncode, stdout, stderr))

    def run(self, cmd, *args, **kwargs):
        cmd = list(cmd)
        self.llamadas.append(cmd)
        if self._manejador is None:
            raise AssertionError(f"Llamada a subprocess no simulada desde things: {cmd}")
        returncode, stdout, stderr = self._manejador(cmd)
        return subprocess.CompletedProcess(cmd, returncode, stdout, stderr)


def _bloqueado(*args, **kwargs):
    raise AssertionError(f"Ejecución de procesos externos bloqueada en pruebas: {args!r}")


@pytest.fixture
def app_dir(tmp_path) -> Path:
    carpeta = tmp_path / "app"
    carpeta.mkdir()
    return carpeta


def redirigir_ruta_completa(monkeypatch, app_dir: Path) -> list[str]:
    """Sustituye toda referencia a la ``ruta_completa`` original en los módulos del proyecto."""

    def ruta_completa_aislada(archivo):
        return str(app_dir / archivo)

    redirigidas = []
    for modulo in modulos_del_proyecto():
        for nombre, valor in list(vars(modulo).items()):
            if valor is RUTA_COMPLETA_ORIGINAL:
                monkeypatch.setattr(modulo, nombre, ruta_completa_aislada)
                redirigidas.append(f"{modulo.__name__}.{nombre}")
    return redirigidas


@pytest.fixture(autouse=True)
def aislamiento(request, monkeypatch, app_dir):
    # 1. Rutas de datos -> carpeta temporal (todas las referencias, incluso importadas directamente).
    if "ruta_real" not in request.keywords:
        redirigir_ruta_completa(monkeypatch, app_dir)

    # 2. schtasks simulado.
    falso = SubprocessFalso()
    monkeypatch.setattr(things, "subprocess", falso)

    # 3. Bloqueo global de procesos externos (la prueba de humo necesita el subprocess real).
    if "smoke" not in request.keywords:
        monkeypatch.setattr(subprocess, "run", _bloqueado)
        monkeypatch.setattr(subprocess, "Popen", _bloqueado)
        monkeypatch.setattr(os, "system", _bloqueado)

    # 4. input() bloqueado por defecto.
    def input_no_configurado(mensaje=""):
        raise AssertionError(f"input() no simulado: {mensaje!r}")

    monkeypatch.setattr(builtins, "input", input_no_configurado)

    return falso


@pytest.fixture
def subprocess_falso(aislamiento) -> SubprocessFalso:
    return aislamiento


# --------------------------------------------------------------------------- utilidades de prueba


@pytest.fixture
def entradas(monkeypatch):
    """Define las respuestas de ``input()``. Si se agotan, la prueba falla (no se queda colgada)."""

    def configurar(*respuestas):
        cola = [str(r) for r in respuestas]

        def input_falso(mensaje=""):
            if not cola:
                raise AssertionError(f"input() inesperado (respuestas agotadas): {mensaje!r}")
            return cola.pop(0)

        monkeypatch.setattr(builtins, "input", input_falso)
        return cola

    return configurar


@pytest.fixture
def crear_config(app_dir):
    def crear(personalizados=None, predeterminados=None):
        datos = {
            "predeterminados": predeterminados
            if predeterminados is not None
            else CONFIG_POR_DEFECTO["predeterminados"],
            "personalizados": personalizados or {},
        }
        (app_dir / "config.json").write_text(json.dumps(datos, indent=2), encoding="utf-8")
        return datos

    return crear


@pytest.fixture
def crear_rutas(app_dir):
    def crear(procesos):
        datos = {"procesos": procesos}
        (app_dir / "rutas.json").write_text(json.dumps(datos), encoding="utf-8")
        return datos

    return crear


@pytest.fixture
def leer_json(app_dir):
    def leer(nombre):
        return json.loads((app_dir / nombre).read_text(encoding="utf-8"))

    return leer


@pytest.fixture
def leer_log(app_dir):
    def leer() -> list[str]:
        ruta = app_dir / "log.txt"
        return ruta.read_text(encoding="utf-8").splitlines() if ruta.exists() else []

    return leer


@pytest.fixture
def carpetas(tmp_path):
    """Crea carpetas origen/destino vacías dentro de tmp_path."""
    origen = tmp_path / "origen"
    destino = tmp_path / "destino"
    origen.mkdir()
    destino.mkdir()
    return origen, destino


def proceso(origen, destino, categoria="Documentos") -> dict:
    return {"origen": str(origen), "destino": str(destino), "categoria": categoria}
