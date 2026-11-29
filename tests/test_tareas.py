"""Tarea programada de Windows. TODAS las llamadas a schtasks están simuladas (SubprocessFalso)."""

import sys

import pytest
from conftest import proceso

import things

TN = things.NOMBRE_TAREA
XML_ENCENDIDA = "<Task><Settings><Enabled>true</Enabled></Settings></Task>"
XML_APAGADA = "<Task><Settings><Enabled>false</Enabled></Settings></Task>"


def schtasks_simulado(existe=True, encendida=True, change_ok=True, create_ok=True, delete_ok=True):
    def manejador(cmd):
        assert cmd[0] == "schtasks"
        verbo = cmd[1]
        if verbo == "/Query":
            if not existe:
                return 1, "", "ERROR: El sistema no puede encontrar el archivo especificado."
            return 0, (XML_ENCENDIDA if encendida else XML_APAGADA) if "/XML" in cmd else "", ""
        ok = {"/Change": change_ok, "/Create": create_ok, "/Delete": delete_ok}[verbo]
        return (0, "CORRECTO", "") if ok else (1, "", "ERROR: Acceso denegado.")

    return manejador


def _verbos(falso):
    return [cmd[1] + (" " + cmd[-1] if cmd[1] == "/Change" else "") for cmd in falso.llamadas]


@pytest.fixture
def no_congelado(monkeypatch, tmp_path):
    monkeypatch.delattr(sys, "frozen", raising=False)
    carpeta_python = tmp_path / "python"
    monkeypatch.setattr(sys, "executable", str(carpeta_python / "python.exe"))
    return carpeta_python


@pytest.fixture
def congelado(monkeypatch, tmp_path):
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    carpeta = tmp_path / "dist"
    carpeta.mkdir()
    monkeypatch.setattr(sys, "executable", str(carpeta / "FileOrganizer.exe"))
    return carpeta


# --------------------------------------------------------------------------- crear_tarea


def test_crear_tarea_desde_script(subprocess_falso, no_congelado, app_dir, leer_log):
    subprocess_falso.responder_siempre()
    assert things.crear_tarea() is True
    tr = f'"{no_congelado / "pythonw.exe"}" "{app_dir / "program.py"}" "autoejecutar"'
    assert subprocess_falso.llamadas == [
        ["schtasks", "/Create", "/TN", TN, "/TR", tr, "/SC", "MINUTE", "/MO", "2", "/F"]
    ]
    assert leer_log()[0].endswith(f"Tarea creada con éxito - nombre tarea: {TN}")


def test_crear_tarea_congelado_con_exe_auto(subprocess_falso, congelado):
    (congelado / things.NOMBRE_EXE_AUTO).write_bytes(b"")
    subprocess_falso.responder_siempre()
    assert things.crear_tarea(5) is True
    cmd = subprocess_falso.llamadas[0]
    assert cmd[cmd.index("/TR") + 1] == f'"{congelado / things.NOMBRE_EXE_AUTO}" "autoejecutar"'
    assert cmd[cmd.index("/MO") + 1] == "5"


def test_crear_tarea_congelado_sin_exe_auto_no_llama_a_schtasks(subprocess_falso, congelado, leer_log):
    assert things.crear_tarea() is False
    assert subprocess_falso.llamadas == []
    assert "No se encontro el archivo" in leer_log()[0]


def test_crear_tarea_fallida_registra_motivo(subprocess_falso, no_congelado, leer_log):
    subprocess_falso.responder(schtasks_simulado(create_ok=False))
    assert things.crear_tarea() is False
    assert leer_log()[0].endswith(f'Error, la tarea falló - motivo: "ERROR: Acceso denegado." - nombre tarea: {TN}')


# --------------------------------------------------------------------------- envoltorios


@pytest.mark.parametrize(
    ("funcion", "esperado"),
    [
        (things.apagar_tarea, ["schtasks", "/Change", "/TN", TN, "/DISABLE"]),
        (things.encender_tarea, ["schtasks", "/Change", "/TN", TN, "/ENABLE"]),
        (things.eliminar_tarea, ["schtasks", "/Delete", "/TN", TN, "/F"]),
    ],
)
@pytest.mark.parametrize("ok", [True, False])
def test_envoltorios_de_schtasks(subprocess_falso, funcion, esperado, ok, leer_log):
    subprocess_falso.responder(schtasks_simulado(change_ok=ok, delete_ok=ok))
    assert funcion() is ok
    assert subprocess_falso.llamadas == [esperado]
    assert leer_log()[0].endswith(f"nombre tarea: {TN}")


@pytest.mark.parametrize("existe", [True, False])
def test_tarea_existe(subprocess_falso, existe):
    subprocess_falso.responder(schtasks_simulado(existe=existe))
    assert things.tarea_existe() is existe


@pytest.mark.parametrize(
    ("existe", "encendida", "esperado"),
    [(True, True, True), (True, False, False), (False, False, None)],  # None: comportamiento actual
)
def test_estado_tarea(subprocess_falso, existe, encendida, esperado):
    subprocess_falso.responder(schtasks_simulado(existe=existe, encendida=encendida))
    assert things.estado_tarea() is esperado
    assert subprocess_falso.llamadas == [["schtasks", "/Query", "/TN", TN, "/XML"]]


# --------------------------------------------------------------------------- modo_automatico


def test_modo_automatico_sin_procesos_apaga_la_tarea(subprocess_falso, leer_log):
    subprocess_falso.responder(schtasks_simulado())
    things.modo_automatico({"procesos": []})
    assert _verbos(subprocess_falso) == ["/Change /DISABLE"]
    assert leer_log()[-1].endswith("El modo automático fue apagado ya que NO hay procesos para ejecutar")


def test_modo_automatico_sin_procesos_y_fallo_al_apagar(subprocess_falso, leer_log):
    subprocess_falso.responder(schtasks_simulado(change_ok=False))
    things.modo_automatico({"procesos": []})
    assert len(leer_log()) == 1
    assert "No se pudo apagar" in leer_log()[0]


def test_modo_automatico_con_procesos_mueve_sin_tocar_schtasks(subprocess_falso, crear_config, carpetas):
    origen, destino = carpetas
    crear_config()
    (origen / "a.pdf").write_text("x", encoding="utf-8")
    things.modo_automatico({"procesos": [proceso(origen, destino)]})
    assert (destino / "a.pdf").exists()
    assert subprocess_falso.llamadas == []


# --------------------------------------------------------------------------- flujos de menú (decisiones)


@pytest.mark.parametrize(
    ("estado", "texto"),
    [
        ({"existe": True, "encendida": True}, "Estado: ENCENDIDA"),
        ({"existe": True, "encendida": False}, "Estado: APAGADA"),
        ({"existe": False}, "Estado: No se ha creado aún"),
    ],
)
def test_mostrar_estado_autoejecucion(subprocess_falso, capsys, estado, texto):
    subprocess_falso.responder(schtasks_simulado(**estado))
    things.mostrar_estado_autoejecucion()
    assert texto in capsys.readouterr().out


@pytest.mark.parametrize(
    ("estado", "respuestas", "verbos_esperados"),
    [
        ({"encendida": True}, [], []),
        ({"encendida": False}, [], ["/Change /ENABLE"]),
        ({"encendida": False, "change_ok": False}, [], ["/Change /ENABLE"]),
        ({"existe": False}, ["2"], []),
        ({"existe": False}, ["1", "1"], ["/Create"]),
        ({"existe": False}, ["1", "2"], ["/Create", "/Change /DISABLE"]),
        ({"existe": False, "change_ok": False}, ["1", "2"], ["/Create", "/Change /DISABLE"]),
        ({"existe": False, "create_ok": False}, ["1"], ["/Create"]),
    ],
)
def test_activar_autoejecucion(subprocess_falso, entradas, no_congelado, estado, respuestas, verbos_esperados):
    subprocess_falso.responder(schtasks_simulado(**estado))
    entradas(*respuestas)
    things.activar_autoejecucion()
    assert [v for v in _verbos(subprocess_falso) if v != "/Query"] == verbos_esperados


@pytest.mark.parametrize(
    ("estado", "verbos_esperados"),
    [
        ({"encendida": True}, ["/Change /DISABLE"]),
        ({"encendida": True, "change_ok": False}, ["/Change /DISABLE"]),
        ({"encendida": False}, []),
        ({"existe": False}, []),
    ],
)
def test_desactivar_autoejecucion(subprocess_falso, estado, verbos_esperados):
    subprocess_falso.responder(schtasks_simulado(**estado))
    things.desactivar_autoejecucion()
    assert [v for v in _verbos(subprocess_falso) if v != "/Query"] == verbos_esperados


@pytest.mark.parametrize(
    ("estado", "respuestas", "verbos_esperados"),
    [
        ({}, ["1"], ["/Delete"]),
        ({"delete_ok": False}, ["1"], ["/Delete"]),
        ({}, ["2"], []),
        ({"existe": False}, [], []),
    ],
)
def test_eliminar_autoejecucion(subprocess_falso, entradas, estado, respuestas, verbos_esperados):
    subprocess_falso.responder(schtasks_simulado(**estado))
    entradas(*respuestas)
    things.eliminar_autoejecucion()
    assert [v for v in _verbos(subprocess_falso) if v != "/Query"] == verbos_esperados


def test_menu_modo_automatico_volver(subprocess_falso, entradas):
    subprocess_falso.responder(schtasks_simulado(existe=False))
    entradas("9", "4")
    things.menu_modo_automatico()
    assert all(cmd[1] == "/Query" for cmd in subprocess_falso.llamadas)
