"""Búsqueda y clasificación: buscar_archivos, cargar_extensiones, cargar_categorias."""

import pytest
from conftest import proceso

import things


def _crear(carpeta, *nombres):
    for nombre in nombres:
        (carpeta / nombre).write_text("x", encoding="utf-8")


# --------------------------------------------------------------------------- cargar_*


def test_cargar_categorias_predeterminadas_y_luego_personalizadas(crear_config):
    crear_config(personalizados={"Audio": [".mp3"]})
    assert things.cargar_categorias() == ["Imagenes", "Documentos", "Audio"]


@pytest.mark.parametrize(
    ("categoria", "esperado"),
    [
        ("Imagenes", [".jpg", ".jpeg", ".png", ".gif", ".webp"]),
        ("Audio", [".mp3", ".wav"]),
        ("NoExiste", []),
    ],
)
def test_cargar_extensiones(crear_config, categoria, esperado):
    crear_config(personalizados={"Audio": [".mp3", ".wav"]})
    assert things.cargar_extensiones(categoria) == esperado


# --------------------------------------------------------------------------- buscar_archivos


def test_devuelve_solo_archivos_de_la_categoria(crear_config, carpetas):
    origen, destino = carpetas
    crear_config()
    _crear(origen, "a.pdf", "b.txt", "c.jpg", "d.mp3", "sin_extension")
    assert set(things.buscar_archivos(proceso(origen, destino))) == {"a.pdf", "b.txt"}


def test_extension_del_archivo_en_mayusculas_coincide(crear_config, carpetas):
    origen, destino = carpetas
    crear_config()
    _crear(origen, "FOTO.JPG", "Informe.PDF")
    assert things.buscar_archivos(proceso(origen, destino, "Imagenes")) == ["FOTO.JPG"]


def test_categoria_personalizada(crear_config, carpetas):
    origen, destino = carpetas
    crear_config(personalizados={"Audio": [".mp3"]})
    _crear(origen, "tema.mp3", "a.pdf")
    assert things.buscar_archivos(proceso(origen, destino, "Audio")) == ["tema.mp3"]


def test_categoria_inexistente_no_encuentra_nada(crear_config, carpetas, leer_log):
    origen, destino = carpetas
    crear_config()
    _crear(origen, "a.pdf")
    assert things.buscar_archivos(proceso(origen, destino, "Borrada")) == []
    assert leer_log() == []  # comportamiento actual: no se registra nada


def test_no_es_recursivo(crear_config, carpetas):
    origen, destino = carpetas
    crear_config()
    (origen / "sub").mkdir()
    _crear(origen / "sub", "dentro.pdf")
    assert things.buscar_archivos(proceso(origen, destino)) == []


def test_origen_inexistente_devuelve_vacio_y_registra(crear_config, tmp_path, leer_log):
    crear_config()
    faltante = tmp_path / "no_existe"
    assert things.buscar_archivos(proceso(faltante, tmp_path)) == []
    log = leer_log()
    assert len(log) == 1
    assert log[0].endswith(f'No se pudo acceder a la ruta origen "{faltante}"')


# --------------------------------------------------------------------------- errores conocidos


@pytest.mark.xfail(strict=True, raises=AssertionError, reason="Etapa 1: buscar_archivos no filtra carpetas")
def test_no_incluye_carpetas_con_nombre_de_extension(crear_config, carpetas):
    origen, destino = carpetas
    crear_config()
    (origen / "album.png").mkdir()
    assert things.buscar_archivos(proceso(origen, destino, "Imagenes")) == []


@pytest.mark.xfail(strict=True, raises=AssertionError, reason="Etapa 1: extensiones de config no se normalizan")
def test_extension_en_mayusculas_en_config_coincide(crear_config, carpetas):
    origen, destino = carpetas
    crear_config(personalizados={"Raw": [".CR2"]})
    _crear(origen, "foto.cr2")
    assert things.buscar_archivos(proceso(origen, destino, "Raw")) == ["foto.cr2"]


@pytest.mark.xfail(strict=True, raises=AssertionError, reason="Etapa 1: extensiones compuestas nunca coinciden")
def test_extension_compuesta_coincide(crear_config, carpetas):
    origen, destino = carpetas
    crear_config(personalizados={"Comprimidos": [".tar.gz"]})
    _crear(origen, "copia.tar.gz")
    assert things.buscar_archivos(proceso(origen, destino, "Comprimidos")) == ["copia.tar.gz"]
