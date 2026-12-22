# RattleScope — estado y relevo

**Actualizado:** 22 de diciembre de 2026.  
**Fase vigente:** 3 — MVP `v0.1.0` aprobado técnicamente; cierre local en `main`.  
**Autorización:** el usuario eligió GPL-3.0 con copyright `2026 trrr` y autorizó configurar la identidad local, crear el primer commit y el tag anotado `v0.1.0`. La publicación no está autorizada.

## Verificado en 2A

- En Ubuntu bajo WSL2, `python3 --version` devolvió `Python 3.12.3`. `python3 -m pip --version` devolvió `No module named pip`. No se instaló software ni se descargaron dependencias. El paquete tiene cero dependencias de ejecución; `setuptools` solo figura como herramienta de empaquetado. No se probó la instalación editable.
- `pyproject.toml` declara `rattlescope = "rattlescope.cli:main"`. Se verificó la misma entrada mediante `python3 -m rattlescope`. El modelo de `FILE` y el de `DIR` son distintos; se comprobaron estados ausente, nulo y valor, incluidas métricas con valor cero.
- `unittest`: **18 pruebas superadas** en WSL2. Leen los seis JSON originales y contrastan clasificación, totales, caché y límite, además de cubrir casos sintéticos identificados en `tests/fixtures/synthetic/`.
- `import` produjo texto y JSON con `schema_version: 1`. Las tres muestras de texto (`archivo-base`, `proyecto-cache-poblada` y `archivo-limite`) devolvieron `0`. El JSON inválido devolvió `2`, diagnóstico en stderr y stdout vacío. El informe de límite `FILE` no se rellenó con un código de salida del productor. Los seis SHA-256 de los informes originales coinciden con los registrados al capturarlos.

## Verificado en 2B

- [`src/rattlescope/compare.py`](src/rattlescope/compare.py) compara los informes tipados; [`src/rattlescope/render.py`](src/rattlescope/render.py) presenta `import` y `compare`. [`src/rattlescope/cli.py`](src/rattlescope/cli.py) admite `--metric kernel|elaboration|generated` y `--format text|json`. `0` incluye comparaciones incompatibles y `2` se reserva para uso, lectura y formato. El [contrato JSON](PROJECT_SPEC.md#contrato-de-la-cli) quedó fijado con `schema_version: 1`.
- **37 pruebas de `unittest`**, superadas en Ubuntu bajo WSL2 con `Python 3.12.3`. Las 18 verificaciones de importación se mantienen; las pruebas de `compare` cubren los seis informes reales y datos explícitamente sintéticos en [`tests/fixtures/synthetic/`](tests/fixtures/synthetic/). Los seis JSON originales coinciden byte a byte con `reports-confirmed` de la captura previa.
- Base frente a variante: núcleo `+593` (`same4kE +396`, `same2kE +183`, `addE +14`), elaboración `+83` (`addE`), generados `0`. La repetición conserva pasos y picos internos; sus tiempos difieren. Caché vacía frente a poblada: tres módulos reutilizados, sin deltas. Base frente al límite: cuatro `new-step-limit` sin deltas, siete filas admitidas sin cambio en las tres métricas y total sin delta. El cruce `FILE`/`DIR` devuelve `incompatible` y código `0`.
- El `DIR` con caché poblada trae `exit_status: 0`. En el `FILE` limitado, `same4kE` trae `reused: false`, `kernel_checked: false`, `status: "rejected"`; `import` conserva la procedencia como `unknown`. El JSON de `import` distingue `state: "value", value: 0`, `state: "null", value: null` y `state: "missing", value: null`.
- Cero dependencias externas de ejecución en `pyproject.toml`; no se instaló software. `python3 -m pip --version` sigue devolviendo `No module named pip`.

## Verificado en fase 3

- En WSL2 con Python 3.12.3, `compare` entre base y repetición devolvió `0`: 11 declaraciones y total sin cambios en pasos del núcleo. Se guardaron dos salidas JSON en `dist/auditoria-v0.1.0/`, reduciendo solo `entries` a `same4kE`: `increased` (`+396`) frente a variante y `new-step-limit` (`delta: null`) frente a límite. Se cotejaron los demás campos con la salida completa de la CLI.
- `compare` en texto omite los picos internos; en JSON conserva `*_peak_bytes` y `*_peak_charged_bytes` en `base/candidate.totals.value.memory` y en cada declaración `entries[].base/candidate.memory`, cuando existen, junto con los contadores de tiempo. `import` en texto muestra los picos totales de `FILE`. No son RSS y quedan fuera del cálculo de deltas.
- `import` en texto muestra `no reutilizada (incompleta)` cuando `reused` y `kernel_checked` son `false`. El JSON mantiene `provenance: "unknown"` para esas filas y `schema_version: 1`. **37 pruebas de `unittest`** pasaron tras el ajuste. No se añadieron dependencias.
- Se añadió [`README.md`](README.md) con uso sin `pip`, ejemplos, códigos, pruebas y límites, y [`.gitignore`](.gitignore) para Python, cachés AnTT y artefactos de compilación. La copia para publicar de [`proyecto-cache-poblada.json`](examples/antt/proyecto-cache-poblada.json) anonimiza los tres valores de `checked_file.read_at`. El [índice de ejemplos](examples/antt/README.md) registra ambos SHA-256; el original se conserva fuera del proyecto.
- La comparación byte a byte con la captura confirmó que solo cambiaron esos tres prefijos; los otros cinco informes siguen idénticos a los originales. La búsqueda del prefijo local de WSL2 no encontró coincidencias en los ejemplos, el código, las pruebas ni la documentación revisada. `python3 -m unittest` desde la raíz no descubrió pruebas; con `discover -s tests` pasaron las 37.
- El repositorio local se inicializó en `main`. El primer `git init` desde WSL2 falló al ajustar permisos en la unidad de Windows; se completó con metadatos generados por Git en el sistema de archivos de WSL2. Antes del primer commit, `git rev-parse --git-dir` devolvió `.git` y `git fsck --full` terminó sin errores; solo informó de que `main` aún no tenía commits. `core.filemode` ya estaba en `false`. Las comprobaciones desde WSL2 usaron `git -c safe.directory="$(pwd)"`, sin modificar la configuración global.
- [`LICENSE`](LICENSE) incluye el aviso `Copyright (C) 2026 trrr` y el texto completo de la GPL-3.0, cotejado con GNU. `pyproject.toml` referencia el archivo de licencia sin cambiar las dependencias, el código, las pruebas ni el contrato JSON.

Desde la raíz del proyecto en WSL2, usar:

```bash
PYTHONPATH=src python3 -m rattlescope import examples/antt/archivo-base.json
PYTHONPATH=src python3 -m rattlescope compare examples/antt/archivo-base.json examples/antt/archivo-repeticion.json
PYTHONPATH=src python3 -m rattlescope compare examples/antt/archivo-base.json examples/antt/archivo-variante.json --metric kernel
PYTHONPATH=src python3 -m rattlescope compare examples/antt/archivo-base.json examples/antt/archivo-limite.json
PYTHONPATH=src python3 -m rattlescope compare examples/antt/proyecto-cache-vacia.json examples/antt/proyecto-cache-poblada.json
PYTHONPATH=src python3 -m rattlescope compare examples/antt/archivo-base.json examples/antt/proyecto-cache-vacia.json
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src python3 -m unittest discover -s tests
```

## Pendiente

- **Publicación:** no hay remotos configurados. No se ha evaluado la utilidad frente al flujo oficial de `jq`.
- **Entornos:** instalación editable no probada por falta de `pip` en WSL2; no se ejecutó la CLI con Python nativo de Windows.
- **Alcance de las evidencias:** Rattle/Bazel no está validado. La prueba previa del efecto de caché sigue siendo una sola pareja (`n = 1`). Entre los seis informes reales no hay un caso de error distinto de `step-limit`; los demás casos de error probados aquí son sintéticos.
- Las instrucciones y cifras de captura del hito previo permanecen en [Validación técnica de AnTT](PROJECT_SPEC.md#validación-técnica-de-antt) y [examples/antt/README.md](examples/antt/README.md).
