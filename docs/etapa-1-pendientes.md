# Pendientes para la Etapa 1

Generado en la Etapa 0. El código heredado (`program.py`, `things.py`, `utilidades.py`) **no se modificó**.

## Errores funcionales documentados con `xfail(strict=True)`

Al corregir cada uno, la prueba pasará a XPASS y fallará: hay que quitar la marca `xfail`.

| Prueba | Función | Problema |
|---|---|---|
| `test_busqueda.py::test_no_incluye_carpetas_con_nombre_de_extension` | `things.buscar_archivos` | Mueve carpetas cuyo nombre termina en una extensión |
| `test_busqueda.py::test_extension_en_mayusculas_en_config_coincide` | `things.buscar_archivos` | Las extensiones de `config.json` no se normalizan |
| `test_busqueda.py::test_extension_compuesta_coincide` | `things.buscar_archivos` / `crear_categoria` | `.tar.gz` se acepta pero nunca coincide |
| `test_categorias.py::test_crear_categoria_rechaza_duplicado_con_otras_mayusculas` | `things.crear_categoria` | "imagenes" y "Imagenes" pueden coexistir |
| `test_movimiento.py::test_origen_igual_a_destino_no_renombra` | `things.mover_archivo` | Origen == destino renombra el archivo en cada ejecución |
| `test_rutas.py::test_rechaza_un_archivo` | `things.pedir_ruta` | Acepta un archivo como carpeta |
| `test_rutas.py::test_convierte_ruta_relativa_en_absoluta` | `things.pedir_ruta` | Guarda rutas relativas (fallan en la tarea programada) |
| `test_rutas.py::test_acepta_ruta_entre_comillas` | `things.pedir_ruta` | Rechaza `"C:\ruta"` (comillas al arrastrar carpetas) |

Comportamientos actuales fijados por pruebas de caracterización (cambiarán a propósito en la Etapa 1):
`estado_tarea()` devuelve `None` si la consulta falla; `crear_categoria` no deduplica extensiones;
una categoría inexistente no se registra en el log; `program.py autoejecutar` sin procesos ejecuta `schtasks /DISABLE`.

## Ruff en código heredado

Con la configuración actual, las reglas de errores reales (`F`, `B`) **no reportan nada**.
Informe completo sin exclusiones (`E,W,F,I,B,UP,SIM,N,PT`, línea 120): 195 avisos.

| Regla | Cantidad | Descripción | Corrección automática |
|---|---|---|---|
| E501 | 49 | Línea > 120 caracteres | No |
| N806 | 47 | Variables en camelCase dentro de funciones | No |
| W293 | 27 | Línea en blanco con espacios | Sí |
| E712 | 27 | Comparación `== True` / `== False` | No (insegura) |
| W291 | 15 | Espacios al final de línea | Sí |
| E711 | 8 | Comparación `== None` / `!= None` | No (insegura) |
| UP015 | 8 | Modo `"r"` redundante en `open()` | Sí |
| N803 | 5 | Argumentos en camelCase | No |
| N816 | 4 | Variables globales en mixedCase | No |
| I001 | 3 | Imports sin ordenar | Sí |
| N802 | 1 | Nombre de función no minúscula (`intLea`) | No |
| SIM103 | 1 | Retorno booleano innecesario (`tarea_existe`) | No |

Para reproducir: `ruff check --isolated --target-version py312 --line-length 120 --select E,W,F,I,B,UP,SIM,N,PT --statistics program.py things.py utilidades.py`

Al refactorizar cada archivo, retirar su entrada de `[tool.ruff.lint.per-file-ignores]` y de `[tool.ruff.format] exclude` en `pyproject.toml`.

## Líneas de `things.py` sin cobertura

Solo menús interactivos que se sustituirán por la GUI: `menu_modo_automatico` (opciones 1-3), `menu_categorias`, `menu_historial` (opción 1) y algunas ramas de `mostrar_categorias`.
