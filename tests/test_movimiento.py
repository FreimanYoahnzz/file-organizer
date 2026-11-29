"""Colisiones y movimiento: mover_archivo, ejecutar_proceso, ejecutar_todos_los_procesos."""

import re

import pytest
from conftest import proceso

import things

FORMATO_LOG = re.compile(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} - ")


def _escribir(ruta, contenido="x"):
    ruta.write_text(contenido, encoding="utf-8")


# --------------------------------------------------------------------------- mover_archivo


def test_mueve_sin_colision(carpetas):
    origen, destino = carpetas
    _escribir(origen / "a.txt", "contenido")
    assert things.mover_archivo("a.txt", proceso(origen, destino)) == (True, "")
    assert not (origen / "a.txt").exists()
    assert (destino / "a.txt").read_text(encoding="utf-8") == "contenido"


def test_colision_renombra_con_contador_y_conserva_el_existente(carpetas):
    origen, destino = carpetas
    _escribir(origen / "a.txt", "nuevo")
    _escribir(destino / "a.txt", "viejo")
    assert things.mover_archivo("a.txt", proceso(origen, destino)) == (True, "a1.txt")
    assert (destino / "a.txt").read_text(encoding="utf-8") == "viejo"
    assert (destino / "a1.txt").read_text(encoding="utf-8") == "nuevo"


def test_colisiones_encadenadas(carpetas):
    origen, destino = carpetas
    _escribir(origen / "a.txt", "nuevo")
    _escribir(destino / "a.txt")
    _escribir(destino / "a1.txt")
    assert things.mover_archivo("a.txt", proceso(origen, destino)) == (True, "a2.txt")
    assert (destino / "a2.txt").read_text(encoding="utf-8") == "nuevo"


def test_colision_archivo_sin_extension(carpetas):
    origen, destino = carpetas
    _escribir(origen / "LEEME")
    _escribir(destino / "LEEME")
    assert things.mover_archivo("LEEME", proceso(origen, destino)) == (True, "LEEME1")


def test_origen_inexistente_devuelve_false(carpetas):
    origen, destino = carpetas
    se_movio, _ = things.mover_archivo("fantasma.txt", proceso(origen, destino))
    assert se_movio is False
    assert list(destino.iterdir()) == []


@pytest.mark.xfail(strict=True, raises=AssertionError, reason="Etapa 1: origen == destino renombra sin fin")
def test_origen_igual_a_destino_no_renombra(tmp_path):
    carpeta = tmp_path / "misma"
    carpeta.mkdir()
    _escribir(carpeta / "a.txt")
    things.mover_archivo("a.txt", proceso(carpeta, carpeta))
    assert sorted(p.name for p in carpeta.iterdir()) == ["a.txt"]


# --------------------------------------------------------------------------- ejecutar_proceso


def test_ejecutar_proceso_mueve_y_registra(crear_config, carpetas, leer_log):
    origen, destino = carpetas
    crear_config()
    _escribir(origen / "a.pdf")
    _escribir(origen / "foto.jpg")
    things.ejecutar_proceso(proceso(origen, destino))

    assert [p.name for p in destino.iterdir()] == ["a.pdf"]
    assert (origen / "foto.jpg").exists()
    log = leer_log()
    assert len(log) == 1
    assert FORMATO_LOG.match(log[0])
    assert log[0].endswith(f"El archivo 'a.pdf' se movio de {origen} a {destino} correctamente.")


def test_ejecutar_proceso_registra_renombrado(crear_config, carpetas, leer_log):
    origen, destino = carpetas
    crear_config()
    _escribir(origen / "a.pdf")
    _escribir(destino / "a.pdf")
    things.ejecutar_proceso(proceso(origen, destino))
    assert leer_log()[0].endswith("correctamente, y fue renombrado 'a1.pdf'.")


def test_ejecutar_proceso_registra_fallo(crear_config, carpetas, leer_log):
    origen, destino = carpetas
    crear_config()
    _escribir(origen / "a.pdf")
    destino_inexistente = destino / "no_existe"
    things.ejecutar_proceso(proceso(origen, destino_inexistente))
    assert (origen / "a.pdf").exists()
    assert leer_log()[0].endswith(f"No se pudo mover el archivo 'a.pdf' de {origen} a {destino_inexistente}")


def test_ejecutar_todos_los_procesos_en_orden(crear_config, tmp_path, leer_log):
    crear_config()
    o1, d1, o2, d2 = (tmp_path / n for n in ("o1", "d1", "o2", "d2"))
    for carpeta in (o1, d1, o2, d2):
        carpeta.mkdir()
    _escribir(o1 / "a.pdf")
    _escribir(o2 / "b.jpg")
    datos = {"procesos": [proceso(o1, d1), proceso(o2, d2, "Imagenes")]}

    things.ejecutar_todos_los_procesos(datos)

    assert (d1 / "a.pdf").exists()
    assert (d2 / "b.jpg").exists()
    log = leer_log()
    assert "'a.pdf'" in log[0]
    assert "'b.jpg'" in log[1]
