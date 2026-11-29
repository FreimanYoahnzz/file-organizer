"""Categorías: crear_categoria, eliminar_categoria, mostrar_categorias, pedir_categorias."""

import pytest
from conftest import proceso

import things


def test_crear_categoria_normaliza_y_descarta_invalidas(crear_config, entradas, leer_json, leer_log):
    crear_config()
    entradas("  Audio  ", " .MP3 , .wav,mp4")
    things.crear_categoria()

    assert leer_json("config.json")["personalizados"] == {"Audio": [".mp3", ".wav"]}
    log = leer_log()
    assert log[0].endswith(
        'No se pudo agregar la extensión "mp4" a la categoria "Audio" ya que no cuenta con el formato indicado'
    )
    assert log[1].endswith('Se creo una categoria llamada "Audio"')


def test_crear_categoria_rechaza_nombre_duplicado(crear_config, entradas, leer_json, capsys):
    crear_config()
    entradas("Imagenes", "Nueva", ".x")
    things.crear_categoria()
    assert 'El nombre "Imagenes" ya se encuentra asignado' in capsys.readouterr().out
    assert list(leer_json("config.json")["personalizados"]) == ["Nueva"]


def test_crear_categoria_rechaza_nombre_vacio(crear_config, entradas, leer_json, capsys):
    crear_config()
    entradas("   ", "Nueva", ".x")
    things.crear_categoria()
    assert "NO se le puede asignar un nombre invisible" in capsys.readouterr().out
    assert list(leer_json("config.json")["personalizados"]) == ["Nueva"]


def test_crear_categoria_vuelve_a_pedir_si_todas_las_extensiones_son_invalidas(crear_config, entradas, leer_json):
    crear_config()
    entradas("Nueva", "abc, .", ".abc")
    things.crear_categoria()
    assert leer_json("config.json")["personalizados"] == {"Nueva": [".abc"]}


def test_caracterizacion_no_deduplica_extensiones(crear_config, entradas, leer_json):
    crear_config()
    entradas("Nueva", ".a, .A")
    things.crear_categoria()
    assert leer_json("config.json")["personalizados"]["Nueva"] == [".a", ".a"]


@pytest.mark.xfail(strict=True, raises=AssertionError, reason="Etapa 1: nombre duplicado distingue mayúsculas")
def test_crear_categoria_rechaza_duplicado_con_otras_mayusculas(crear_config, entradas, leer_json):
    crear_config()
    entradas("imagenes", ".x", "Otra", ".y")
    things.crear_categoria()
    assert "imagenes" not in leer_json("config.json")["personalizados"]


# --------------------------------------------------------------------------- eliminar_categoria


def test_eliminar_sin_personalizadas(crear_config, capsys):
    crear_config()
    things.eliminar_categoria({"procesos": []})
    assert "No hay categorias que se puedan eliminar" in capsys.readouterr().out


def test_eliminar_categoria_en_uso_se_bloquea(crear_config, entradas, leer_json, tmp_path, capsys):
    crear_config(personalizados={"Audio": [".mp3"]})
    datos = {"procesos": [proceso(tmp_path, tmp_path, "Audio")]}
    entradas("5", "1")  # número inválido y luego válido
    things.eliminar_categoria(datos)
    salida = capsys.readouterr().out
    assert 'No se puede eliminar la categoria "Audio"' in salida
    assert "Audio" in leer_json("config.json")["personalizados"]


def test_eliminar_categoria_confirmada(crear_config, entradas, leer_json, leer_log):
    crear_config(personalizados={"Audio": [".mp3"], "Video": [".mp4"]})
    entradas("2", "1")
    things.eliminar_categoria({"procesos": []})
    assert leer_json("config.json")["personalizados"] == {"Audio": [".mp3"]}
    assert leer_log()[0].endswith('La categoria "Video" fue eliminada')


def test_eliminar_categoria_cancelada(crear_config, entradas, leer_json, leer_log):
    crear_config(personalizados={"Audio": [".mp3"]})
    entradas("1", "2")
    things.eliminar_categoria({"procesos": []})
    assert "Audio" in leer_json("config.json")["personalizados"]
    assert leer_log() == []


# --------------------------------------------------------------------------- consulta


def test_mostrar_categorias_cuenta_procesos(crear_config, tmp_path, capsys):
    crear_config(personalizados={"Audio": [".mp3"]})
    datos = {
        "procesos": [
            proceso(tmp_path, tmp_path, "Documentos"),
            proceso(tmp_path, tmp_path, "Documentos"),
            proceso(tmp_path, tmp_path, "Audio"),
        ]
    }
    things.mostrar_categorias(datos)
    salida = capsys.readouterr().out
    assert "hay 2 procesos usando la categoria" in salida
    assert "hay 1 proceso usando la categoria" in salida
    assert "No hay procesos usando la categoria" in salida


def test_mostrar_categorias_sin_personalizadas(crear_config, capsys):
    crear_config()
    things.mostrar_categorias({"procesos": []})
    assert "No hay categorias personalizadas registradas" in capsys.readouterr().out


def test_pedir_categorias_reintenta_fuera_de_rango(crear_config, entradas):
    crear_config()
    entradas("0", "3", "2")
    assert things.pedir_categorias() == "Documentos"


@pytest.mark.parametrize(("respuestas", "esperado"), [(["2"], None), (["7", "1", "1"], "Imagenes")])
def test_modificar_categoria(crear_config, entradas, respuestas, esperado):
    crear_config()
    entradas(*respuestas)
    assert things.modificar_categoria("¿Modificar?") == esperado
