"""Verifica que las fixtures aíslan rutas, schtasks, procesos externos e input()."""

import os
import subprocess
from pathlib import Path

import pytest
from conftest import RAIZ, RUTA_COMPLETA_ORIGINAL, modulos_del_proyecto, redirigir_ruta_completa

import things
import utilidades


def test_ruta_completa_apunta_a_tmp(app_dir):
    assert Path(utilidades.ruta_completa("rutas.json")) == app_dir / "rutas.json"
    assert RAIZ not in Path(utilidades.ruta_completa("x")).parents


def test_ninguna_referencia_a_ruta_completa_original_queda_sin_redirigir():
    """Cubre también referencias importadas con ``from utilidades import ruta_completa``."""
    sin_redirigir = [
        f"{modulo.__name__}.{nombre}"
        for modulo in modulos_del_proyecto()
        for nombre, valor in vars(modulo).items()
        if valor is RUTA_COMPLETA_ORIGINAL
    ]
    assert sin_redirigir == []


def test_referencia_importada_directamente_tambien_se_redirige(monkeypatch, app_dir):
    """Simula un módulo que hiciera ``from utilidades import ruta_completa``."""
    monkeypatch.setattr(things, "ruta_completa", RUTA_COMPLETA_ORIGINAL, raising=False)
    redirigidas = redirigir_ruta_completa(monkeypatch, app_dir)
    assert "things.ruta_completa" in redirigidas
    assert Path(things.ruta_completa("a.json")) == app_dir / "a.json"


def test_escribir_log_escribe_en_tmp(app_dir):
    things.utilidades.escribir_log("prueba")
    assert (app_dir / "log.txt").exists()


def test_schtasks_no_simulado_falla(subprocess_falso):
    with pytest.raises(AssertionError, match="no simulada"):
        things.tarea_existe()
    assert subprocess_falso.llamadas == [["schtasks", "/Query", "/TN", things.NOMBRE_TAREA]]


def test_things_usa_el_subprocess_falso(subprocess_falso):
    assert things.subprocess is subprocess_falso


# Se resuelven por nombre en tiempo de ejecución (ya parcheados); nunca al recolectar.
@pytest.mark.parametrize(("modulo", "nombre"), [(subprocess, "run"), (subprocess, "Popen"), (os, "system")])
def test_procesos_externos_bloqueados(modulo, nombre):
    with pytest.raises(AssertionError, match="bloqueada"):
        getattr(modulo, nombre)("cmd /c exit 0")


def test_input_no_configurado_falla():
    with pytest.raises(AssertionError, match="no simulado"):
        input("hola")
