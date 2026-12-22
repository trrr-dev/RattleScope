# RattleScope

RattleScope `v0.1.0` es una CLI local de solo lectura para inspeccionar y comparar informes JSON de AnTT. Compara pasos de verificación por declaración (`FILE`) o por módulo (`DIR`) y señala qué resultados proceden de caché, están incompletos o alcanzaron un límite. No ejecuta AnTT ni modifica los informes.

## Uso desde el código fuente

Desde la raíz del proyecto, con **Python 3.12 o posterior**. No hace falta `pip`, instalar el paquete ni descargar dependencias de ejecución.

```bash
PYTHONPATH=src python3 -m rattlescope import examples/antt/archivo-base.json
PYTHONPATH=src python3 -m rattlescope compare examples/antt/archivo-base.json examples/antt/archivo-variante.json
PYTHONPATH=src python3 -m rattlescope compare examples/antt/archivo-base.json examples/antt/archivo-limite.json --metric elaboration --format json
```

`compare` recibe primero la base y luego la candidata. La métrica predeterminada es `kernel`; también acepta `elaboration` y `generated`. Ambos subcomandos ofrecen `--format text` (predeterminado) o `--format json` (`schema_version: 1`). En el ejemplo base/variante, el núcleo suma **593 pasos más**, de los cuales **396** corresponden a `same4kE`.

Cuando `reused` y `kernel_checked` son `false`, `import` muestra `no reutilizada (incompleta)` en texto; el JSON (`schema_version: 1`) conserva `provenance: "unknown"`.

Los pasos reutilizados y los costes parciales de filas limitadas no producen deltas. `compare --format json` conserva los tiempos y picos de memoria interna de AnTT como contexto, sin calcular deltas para ellos. Los picos, incluidos los imputados, no son RSS. El reloj por sí solo no demuestra una regresión.

## Códigos de salida

| Código de RattleScope | Significado |
|---|---|
| `0` | El resultado se presentó, incluso si la comparación es incompatible o el informe contiene `step-limit`. |
| `2` | Error de uso, lectura o formato. El diagnóstico se escribe en stderr. |

El `exit_status` de un informe `DIR` pertenece a AnTT (`exit_code` en los metadatos de `compare --format json`). El `3` que devolvió el proceso AnTT al capturar `archivo-limite.json` se registró por separado; el JSON `FILE` no lo contiene. Importar o comparar ese informe válido puede devolver `0` en RattleScope.

## Pruebas y alcance

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src python3 -m unittest discover -s tests
```

- Solo se ha validado AnTT; Rattle/Bazel sigue pendiente.
- La evidencia temporal sobre caché es una sola pareja de mediciones (`n = 1`).
- No hay un informe real de error distinto de `step-limit`. Los demás casos de error de las pruebas son sintéticos.
- La instalación editable no se probó en WSL2 porque allí no hay `pip`.

Los [informes de ejemplo](examples/antt/README.md) documentan los comandos de captura y la revisión de AnTT. El [estado del proyecto](PROJECT_STATUS.md) recoge los pendientes de publicación.

## Licencia

Copyright (C) 2026 trrr

RattleScope se distribuye bajo la GNU General Public License v3.0 (GPL-3.0-only). Véase [LICENSE](LICENSE).
