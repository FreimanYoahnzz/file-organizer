"""Validación de rutas: pedir_ruta."""

import os

import pytest

import things


def test_acepta_carpeta_existente(entradas, tmp_path, capsys):
    entradas(tmp_path)
    assert things.pedir_ruta("ruta: ") == str(tmp_path)
    assert "Ruta encontrada con éxito." in capsys.readouterr().out


def test_reintenta_si_no_existe(entradas, tmp_path, capsys):
    faltante = tmp_path / "no_existe"
    entradas(faltante, tmp_path)
    assert things.pedir_ruta("ruta: ") == str(tmp_path)
    assert f"No se logro encontrar la ruta({faltante})" in capsys.readouterr().out


def test_caracterizacion_acepta_un_archivo(entradas, tmp_path):
    archivo = tmp_path / "a.txt"
    archivo.write_text("x", encoding="utf-8")
    entradas(archivo)
    assert things.pedir_ruta("ruta: ") == str(archivo)


def test_caracterizacion_guarda_ruta_relativa_tal_cual(entradas, tmp_path, monkeypatch):
    (tmp_path / "Descargas").mkdir()
    monkeypatch.chdir(tmp_path)
    entradas("Descargas")
    assert things.pedir_ruta("ruta: ") == "Descargas"


# --------------------------------------------------------------------------- errores conocidos


@pytest.mark.xfail(strict=True, raises=AssertionError, reason="Etapa 1: pedir_ruta usa exists en vez de isdir")
def test_rechaza_un_archivo(entradas, tmp_path):
    archivo = tmp_path / "a.txt"
    archivo.write_text("x", encoding="utf-8")
    entradas(archivo, tmp_path)
    assert things.pedir_ruta("ruta: ") == str(tmp_path)


@pytest.mark.xfail(strict=True, raises=AssertionError, reason="Etapa 1: rutas relativas no se convierten")
def test_convierte_ruta_relativa_en_absoluta(entradas, tmp_path, monkeypatch):
    (tmp_path / "Descargas").mkdir()
    monkeypatch.chdir(tmp_path)
    entradas("Descargas")
    assert os.path.isabs(things.pedir_ruta("ruta: "))


@pytest.mark.xfail(strict=True, raises=AssertionError, reason="Etapa 1: no acepta rutas entre comillas")
def test_acepta_ruta_entre_comillas(entradas, tmp_path):
    entradas(f'"{tmp_path}"')  # Windows añade comillas al arrastrar una carpeta a la consola
    assert things.pedir_ruta("ruta: ") == str(tmp_path)
