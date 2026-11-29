"""Procesos y archivos por defecto: agg_proceso, eliminar_procesos, crear_archivos_por_defecto, utilidades de menú."""

import pytest
from conftest import CONFIG_POR_DEFECTO, proceso

import things

# --------------------------------------------------------------------------- crear_archivos_por_defecto


def test_crea_archivos_por_defecto(app_dir, leer_json):
    things.crear_archivos_por_defecto()
    assert leer_json("config.json") == CONFIG_POR_DEFECTO
    assert leer_json("rutas.json") == {"procesos": []}
    assert not (app_dir / "log.txt").exists()


def test_no_sobrescribe_archivos_existentes(app_dir, crear_config, crear_rutas, tmp_path):
    crear_config(personalizados={"Audio": [".mp3"]})
    crear_rutas([proceso(tmp_path, tmp_path)])
    antes = {n: (app_dir / n).read_bytes() for n in ("config.json", "rutas.json")}
    things.crear_archivos_por_defecto()
    assert {n: (app_dir / n).read_bytes() for n in antes} == antes


# --------------------------------------------------------------------------- agg_proceso


def test_agg_proceso_guarda_en_rutas(crear_config, crear_rutas, entradas, leer_json, carpetas):
    origen, destino = carpetas
    crear_config()
    datos = crear_rutas([])
    entradas(origen, destino, "9", "2")  # 9 fuera de rango
    things.agg_proceso(datos)

    esperado = {"procesos": [proceso(origen, destino, "Documentos")]}
    assert datos == esperado
    assert leer_json("rutas.json") == esperado


# --------------------------------------------------------------------------- eliminar_procesos


def test_eliminar_proceso_y_continuar(crear_rutas, entradas, leer_json, leer_log, tmp_path):
    p1, p2 = proceso(tmp_path / "a", tmp_path / "b"), proceso(tmp_path / "c", tmp_path / "d")
    datos = crear_rutas([p1, p2])
    entradas("1", "1", "2")  # eliminar el 1, confirmar, no eliminar otro
    things.eliminar_procesos(datos)
    assert leer_json("rutas.json") == {"procesos": [p2]}
    assert "Se elimino el proceso" in leer_log()[0]


def test_eliminar_ultimo_proceso_termina(crear_rutas, entradas, leer_json, capsys, tmp_path):
    datos = crear_rutas([proceso(tmp_path, tmp_path)])
    entradas("3", "1", "1")  # número inválido, luego el 1, confirmar
    things.eliminar_procesos(datos)
    assert leer_json("rutas.json") == {"procesos": []}
    assert "Ya no quedan procesos por eliminar" in capsys.readouterr().out


def test_eliminar_proceso_cancelado_no_escribe(app_dir, crear_rutas, entradas, tmp_path):
    datos = crear_rutas([proceso(tmp_path, tmp_path)])
    antes = (app_dir / "rutas.json").read_bytes()
    entradas("1", "2")
    things.eliminar_procesos(datos)
    assert (app_dir / "rutas.json").read_bytes() == antes
    assert len(datos["procesos"]) == 1


# --------------------------------------------------------------------------- utilidades de procesos


def test_procesos_con_categoria_usandose_devuelve_indices_desde_1(tmp_path):
    datos = {
        "procesos": [
            proceso(tmp_path, tmp_path, "Imagenes"),
            proceso(tmp_path, tmp_path, "Documentos"),
            proceso(tmp_path, tmp_path, "Imagenes"),
        ]
    }
    assert things.procesos_con_categoria_usandose(datos, "Imagenes") == [1, 3]
    assert things.procesos_con_categoria_usandose(datos, "Audio") == []


def test_lista_procesos(capsys):
    things.lista_procesos({"procesos": [proceso("C:\\o", "C:\\d", "Imagenes")]})
    salida = capsys.readouterr().out
    assert "1.\n Ruta origen: C:\\o | Ruta destino: C:\\d | Categoria: Imagenes" in salida


@pytest.mark.parametrize(("respuestas", "esperado"), [(["1"], True), (["2"], False), (["5", "x", "1"], True)])
def test_preguntar_si_no(entradas, respuestas, esperado):
    entradas(*respuestas)
    assert things.preguntar_si_no("¿Seguro?") is esperado


@pytest.mark.parametrize(("respuestas", "esperado"), [(["1"], True), (["3", "2"], False)])
def test_mod_otro_proceso(entradas, respuestas, esperado):
    entradas(*respuestas)
    assert things.mod_otro_proceso() is esperado
