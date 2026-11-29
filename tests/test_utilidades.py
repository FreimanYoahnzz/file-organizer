"""utilidades.py e historial (ver_historial, limpiar_historial)."""

import os
import re
import sys
from pathlib import Path

import pytest

import things
import utilidades

# --------------------------------------------------------------------------- ruta_completa (función real)


@pytest.mark.ruta_real
def test_ruta_completa_desde_script(monkeypatch):
    monkeypatch.delattr(sys, "frozen", raising=False)
    esperado = Path(utilidades.__file__).resolve().parent / "rutas.json"
    assert Path(utilidades.ruta_completa("rutas.json")) == esperado


@pytest.mark.ruta_real
def test_ruta_completa_congelado_usa_carpeta_del_exe(monkeypatch, tmp_path):
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(tmp_path / "FileOrganizer.exe"))
    assert utilidades.ruta_completa("config.json") == str(tmp_path / "config.json")


# --------------------------------------------------------------------------- E/S


def test_escribir_log_formato_y_append(leer_log):
    utilidades.escribir_log("uno")
    utilidades.escribir_log("dos")
    log = leer_log()
    assert len(log) == 2
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} - uno", log[0])
    assert log[1].endswith(" - dos")


def test_intlea_reintenta_hasta_recibir_entero(entradas, capsys):
    entradas("abc", "", " 7 ")
    assert utilidades.intLea("n: ", "ERROR") == 7
    assert capsys.readouterr().out.count("ERROR") == 2


def test_lea_devuelve_texto(entradas):
    entradas("hola")
    assert utilidades.lea("> ") == "hola"


def test_imp_derecha_alinea_al_ancho_de_la_terminal(monkeypatch, capsys):
    monkeypatch.setattr(utilidades.shutil, "get_terminal_size", lambda: os.terminal_size((10, 5)))
    utilidades.imp_derecha("abc")
    assert capsys.readouterr().out == "       abc\n"


def test_salir_termina_el_programa(monkeypatch, capsys):
    monkeypatch.setattr(utilidades.time, "sleep", lambda s: None)
    with pytest.raises(SystemExit):
        utilidades.salir()
    assert "Fin del programa" in capsys.readouterr().out


# --------------------------------------------------------------------------- historial


def test_ver_historial_sin_archivo(capsys):
    things.ver_historial()
    assert "El archivo que contiene el historial NO existe" in capsys.readouterr().out


def test_ver_historial_vacio(app_dir, capsys):
    (app_dir / "log.txt").write_text("", encoding="utf-8")
    things.ver_historial()
    assert "El historial esta vacío" in capsys.readouterr().out


def test_ver_historial_muestra_lineas(capsys):
    utilidades.escribir_log("evento")
    things.ver_historial()
    assert " - evento" in capsys.readouterr().out


def test_limpiar_historial_confirmado(entradas, leer_log):
    utilidades.escribir_log("evento")
    entradas("1")
    things.limpiar_historial()
    assert leer_log() == []


def test_limpiar_historial_cancelado(entradas, leer_log):
    utilidades.escribir_log("evento")
    entradas("2")
    things.limpiar_historial()
    assert len(leer_log()) == 1


@pytest.mark.parametrize(("contenido", "texto"), [(None, "NO existe"), ("", "No es necesario limpiar")])
def test_limpiar_historial_sin_contenido(app_dir, capsys, contenido, texto):
    if contenido is not None:
        (app_dir / "log.txt").write_text(contenido, encoding="utf-8")
    things.limpiar_historial()
    assert texto in capsys.readouterr().out


def test_menu_historial_volver(entradas):
    entradas("9", "2")
    things.menu_historial()
