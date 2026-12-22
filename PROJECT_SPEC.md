# RattleScope — propuesta de proyecto

**Estado:** investigación inicial, validación técnica de AnTT, diseño de fase 1 e implementación de fases 2A y 2B aprobados. MVP `v0.1.0` aprobado técnicamente para el cierre local en Git. Véase [PROJECT_STATUS.md](PROJECT_STATUS.md).

**Límites de la evidencia:** Rattle/Bazel no está validado. La prueba de caché es una sola pareja de mediciones (`n = 1`, vacía frente a poblada). Entre los seis JSON reales no hay un caso de error distinto de `step-limit`.

## Conclusión

Hay una necesidad concreta: cuando una comprobación se encarece o alcanza un límite, localizar el módulo o declaración responsable y distinguir el cambio de coste del efecto de la caché, la configuración o el entorno. La documentación oficial de AnTT dedica una [guía de diagnóstico][slow] a este problema; hoy propone guardar informes y consultarlos con `jq` y otras herramientas de consola. La oportunidad de RattleScope es convertir ese procedimiento en una **comparación local, visual y auditable entre dos ejecuciones**, que sirva tanto al autor de una prueba como a quien revisa un cambio.

**Viabilidad:** seis informes locales confirman que es posible comparar el coste por declaración y distinguir el trabajo realizado del reutilizado a nivel de módulo. La utilidad del visor frente a `jq` queda pendiente de evaluación. Para Rattle es razonable probar una integración por acción de Bazel; el detalle por función u obligación del compilador sigue sin confirmarse.

## Qué existe

La búsqueda del 21 de diciembre cubrió documentación, código y discusiones de `anthropics/rattle`, búsquedas web y de repositorios públicos (nombre `RattleScope` y combinaciones de `Rattle`, `AnTT`, `profiler`, `dashboard`, `benchmark` y `verification`), y los índices comunitarios [rattlelang/awesome-rattle][awesome] y [mikamika06/awesome-rattle][awesome2]. No identifiqué un visor público que compare el coste de comprobaciones de Rattle y AnTT y haga explícita su procedencia y comparabilidad. La búsqueda no descarta proyectos privados, recientes o no indexados.

| Referencia | Qué aporta y qué solapa con RattleScope |
|---|---|
| AnTT oficial: [diagnóstico de comprobaciones lentas][slow] y [benchmarks][bench] | Es la alternativa directa para investigar una ejecución. Ya existen informes, consultas `jq`, casos de prueba y cargas para medir paralelismo e incrementalidad. Sus cifras publicadas son preliminares. RattleScope debe aportar una comparación más rápida de revisar y reproducir. |
| Rattle oficial: [tracer][tracer] y [perfiles de Bazel][bazel] | El tracer instrumenta una copia del ejecutable, también puede perfilar el compilador y exporta trazas JSON; la copia instrumentada queda fuera de lo cubierto por el teorema. Bazel ofrece perfiles de invocación y acciones visualizables. Ambos resuelven parte del diagnóstico temporal; sus trazas no establecen por sí solas el coste de cada obligación. |
| [RattleProof][rattleproof] y [rattle-doctor][doctor] | RattleProof publica un kit reproducible y benchmarks que incluyen tiempos de compilaciones con y sin pruebas. `rattle-doctor` comprueba la preparación del entorno y publica mediciones de referencia. Se solapan en la captura y la reproducibilidad; lo revisado se centra en sus cargas de referencia o en la instalación. |
| [stellarfirm-rattle-lab][lab] y [ProofBench][proofbench] | El primero ofrece una acción de CI para AnTT y tareas de prueba; el segundo mide la capacidad de modelos para reparar pruebas usando el verificador. Son proyectos cercanos, con un objetivo distinto al seguimiento del coste de un proyecto entre revisiones. |
| [leanprof (Lean 4)][leanprof], [Dafny ReportGenerator][dafny] y [Verus][verus] | Precedentes directos de visualización por declaración, comparación y estadísticas procesables. Dafny y Verus separan tiempo y contadores de trabajo del verificador. Los contadores de esos sistemas no son intercambiables con los pasos de AnTT. |

La [discusión pública #1468][issue1468] solicita revisiones, hardware, flags, estado de caché y muestras para interpretar cifras de rendimiento de Rattle. Es una señal adicional de que la procedencia importa; una discusión no demuestra adopción ni demanda del visor.

## Datos disponibles y límites

Se consultó la [versión inicial publicada de Anthropic][commit], `3237c1496bb7566637d2bacf51c67d8c984d4e56` (17 de diciembre de 2026). El [README oficial][upstream] describe Rattle como lenguaje con contratos y pruebas en AnTT y presenta el proyecto como una vista previa de investigación, sin mantenimiento ni aceptación de contribuciones. RattleScope debe poder funcionar como herramienta independiente.

| Fuente | Datos documentados | Alcance que podemos sostener |
|---|---|---|
| `antt report FILE.antt` ([documentación][tool-file], [formato][schema]) | JSON en stdout, con las declaraciones del archivo principal: nombre, ubicación cuando existe, estado, pasos de elaboración y del núcleo, pasos de definiciones generadas, mayor tarea, contadores de tiempo y picos de memoria interna. También informa del origen en caché, diagnósticos y supuestos. | Detalle del archivo solicitado. Los microsegundos de declaraciones reutilizadas no miden el trabajo actual; sus pasos pueden proceder de otra ejecución. Algunos costes se imputan al bloque `mutual` y algunas métricas detalladas no están disponibles en todas las filas. |
| `antt report DIR` ([documentación][tool-dir]) | JSON con veredicto, `exit_status`, `seconds`, límites, versión y `kernel_build`, y resúmenes por módulo con procedencia y pasos cuando se informan. | Clasificar módulos y bajar a un informe de archivo seleccionado. `declaration_reports` contiene incidencias, no un listado completo de rendimiento por declaración; `steps` puede ser nulo para un módulo cargado desde caché. Si la ejecución no produce JSON, el diagnóstico depende del código de salida y stderr. |
| `antt check --timings` y `antt-core` ([benchmarks][bench], [referencia][core]) | El primero informa tiempos y pasos por elemento de archivos de formato núcleo (`.core.antt`); el segundo recomprueba artefactos de núcleo sin repetir la elaboración del código fuente. | Son flujos distintos. Para `.antt` de superficie la fuente inicial será `antt report`; el tiempo de una recomprobación con `antt-core` no representa el coste total de la sesión original. |
| Compilación con pruebas de Rattle ([guía][rguide], [reglas de pruebas][rproofs]) | Las reglas distinguen acciones de contratos, teorema, tipado y veredicto según el objetivo. Un build correcto suele ser silencioso sobre las pruebas, salvo por axiomas. El flujo `NAME.dev` permite comprobar incrementalmente y `--only` acota la selección. | Candidato: asociar acciones ejecutadas y sus duraciones a objetivos o crates mediante el perfil JSON de Bazel (`--profile`); evaluar el [Build Event Protocol][bep] para resultados o identificación si hace falta. Los nombres de las acciones están en el código oficial; su presencia, duración, atribución al objetivo y comportamiento en caché deben confirmarse en trazas reales. Una acción puede incluir trabajo adicional al de AnTT. |

Una compilación `--unproved` omite las pruebas. Un `NAME.dev` acotado no sustituye la comprobación completa. El uso de AnTT dentro de Rattle no implica que `antt report` pueda comprobar directamente `proofs/` de un crate: el [manual de Rattle][rref] documenta módulos de objetivos generados por el compilador. No se encontró una interfaz oficial documentada que exporte métricas por obligación del flujo integrado; no se promete ese detalle ni se atribuye la diferencia entre dos tiempos de build al verificador.

El [README de AnTT][antt] cifra en unos 15 minutos y 9 GiB su compilación de referencia y dice que las pruebas extensivas se hicieron en Linux x86-64. El [README de Rattle][rattle] indica Linux x86-64 con AVX2 y estima entre 4 y 6 horas de bootstrap en 12 núcleos con 32 GiB. El experimento local compiló únicamente `antt` en Ubuntu x86-64 bajo WSL2.

## Validación técnica de AnTT

### Entorno y captura

- **Entorno comprobado:** se instaló y arrancó Ubuntu 24.04.5 LTS en WSL2 (`Ubuntu-24.04`, `x86_64`, kernel `6.6.87.2-microsoft-standard-WSL2`). El invitado dispone de 20 procesadores lógicos, 15 GiB de RAM y 4 GiB de intercambio. Tras preparar las fuentes, quedaban aproximadamente 62 GiB libres en el volumen del anfitrión que almacenaba el disco virtual.
- **Fuentes comprobadas:** checkout limpio y disperso de `antt/` desde `https://github.com/anthropics/rattle.git`, fijado a `3237c1496bb7566637d2bacf51c67d8c984d4e56`, con una cuenta sin privilegios de administración. Se verificaron `Cargo.lock`, el manifiesto del paquete `antt`, el de `antt-core` como paquete separado y el proyecto de benchmarks de superficie. El checkout ocupa alrededor de 616 MiB contando `antt/` y `.git`.
- **Compilación confirmada:** `cargo build --release --locked -p antt -j 4` se completó desde `antt/` del checkout oficial, con `build-essential` y el [toolchain oficial fijado][toolchain] `nightly-2026-08-15` (`rustc 1.99.0-nightly`, `d453bdd8f`). El comando sigue la selección de paquete de la [guía de AnTT][antt-skill]. No hizo falta compilar Rattle ni el ejecutable `antt-core`. El checkout, el lockfile y los controles del perfil `release` quedaron intactos.
- **Medición del build:** Cargo informó **11 min 29 s**; `/usr/bin/time -v` registró **12 min 24,74 s** de reloj para el comando completo, con un pico RSS reportado de **5,94 GiB** (`6 227 232 KiB`, no la memoria agregada de los cuatro trabajos). El binario ocupó **54 MiB** y `target/`, **582 MiB**; no incluyen la cadena Rust ni sus cachés. El registro íntegro se conserva fuera del proyecto en `antt-validation/build.log`.
- **Comprobación funcional:** el binario devolvió `antt 0.0.0` con identificador de build. `antt check --no-cache add-steps.antt` terminó con código `0` y **11 declaraciones admitidas, sin rechazos ni huecos**, tanto en la copia base como en la variante. Se usó el [proyecto oficial de benchmarks de superficie][surface-project].

La [CLI de la revisión fijada][cli-file-j] acepta `-j` en `antt report DIR`; en `antt report FILE.antt` el archivo y sus importaciones se elaboran secuencialmente. La primera llamada a `report FILE` con `-j 1` se rechazó con código `2` y stdout vacío. La captura se repitió retirando ese flag solo de los informes de archivo. Ejemplos de comandos desde `antt/`, con `antt` de esta compilación en el `PATH`:

```bash
antt report --no-cache bench/surface/add-steps.antt > archivo.json 2> archivo.stderr
echo "$?"
antt report --no-cache -j 1 bench/surface > proyecto.json 2> proyecto.stderr
echo "$?"
```

Registrar el código de salida inmediatamente, en un archivo aparte o en los metadatos de la sesión. Cada comando emite un documento JSON en stdout cuando hay informe. Para `DIR` el documento también lleva `exit_status`; para `FILE` el código se captura del proceso. Un rechazo o un límite puede producir JSON válido con salida distinta de cero; si el proceso termina antes de generar el documento, conservar stderr y el código, sin inventar un veredicto ni métricas.

### Métricas comprobadas en la documentación y el formato

| Nivel | Campos de interés | Lectura |
|---|---|---|
| Declaración (`FILE`) | `name`, `span`, `status`, `reused`, `kernel_checked`, `steps.elaboration`, `steps.kernel`, `steps.generated`, `steps.largest_task`, `steps.phases`, `steps.spent` | Contadores de trabajo separados; el desglose de fases es de elaboración y `steps.spent` puede ser nulo. |
| Declaración (`FILE`) | `counters.elab_micros`, `counters.kernel_micros`, `counters.metas_created`, `counters.metas_solved`, `memory.*_peak_bytes`, `memory.*_peak_charged_bytes` | Microsegundos de reloj de elaboración y de comprobación, metavariables y picos de memoria interna en bytes. El pico imputado permite interpretar el límite de la tarea; no es RSS. |
| Proyecto y módulo (`DIR`) | `seconds`, `verdict`, `exit_status`, `limits`, `modules[].steps`, `modules[].counts`, `modules[].came`, `modules[].reused_declarations` | `seconds` es tiempo de la sesión; los pasos se agregan por módulo cuando están disponibles. `declaration_reports` no sustituye al informe individual. |
| Procedencia y cobertura | `antt.version`, `antt.kernel_build`, `origin`, `trust`, veredictos y código del proceso | Comparar el mismo binario y configuración siempre que sea posible. Registrar aparte flags, entorno y revisión de la entrada para interpretar diferencias. |

### Comparación local de dos ejecuciones sin caché

Se compararon [archivo-base.json](examples/antt/archivo-base.json) y [archivo-variante.json](examples/antt/archivo-variante.json) con el mismo binario y las mismas opciones, sobre copias del mismo proyecto. La única edición sustituye el cuerpo con eliminador de `addE` por dos cláusulas recursivas. Los nombres, los enunciados de las comprobaciones y los `kernel.interface_hash` de las 11 declaraciones coinciden. El hash del cuerpo auxiliar de `addE` sí cambia. Se alinearon las filas por módulo y nombre, y se contrastaron veredictos y cifras leyendo los JSON con Python.

| Métrica del archivo | Base | Variante | Delta |
|---|---:|---:|---:|
| Pasos de elaboración | 920 | 1 003 | +83 |
| Pasos del núcleo | 21 535 | 22 128 | +593 (+2,75 %) |
| Pasos de definiciones generadas | 239 | 239 | 0 |
| Tiempo acumulado de elaboración | 1 057 µs | 1 040 µs | −17 µs |
| Tiempo acumulado del núcleo | 3 289 µs | 3 443 µs | +154 µs |
| Pico interno del núcleo | 648 672 B | 650 328 B | +1 656 B |

`same4kE` explicó **396** de los **593** pasos adicionales del núcleo (`6 910 → 7 306`); `same2kE` añadió **183** y `addE`, **14**. La [repetición sin cambios](examples/antt/archivo-repeticion.json) reprodujo todos los pasos y picos internos por declaración, pero el tiempo acumulado del núcleo pasó de `3 289` a `3 838 µs`. En este caso el delta de pasos localiza el coste del cambio; la diferencia de reloj de la variante es menor que la observada entre las dos ejecuciones idénticas.

### Caché y límites

| Proyecto base | Veredicto | Declaraciones admitidas | Módulos cargados de caché | Tiempo de sesión (`seconds`) |
|---|---|---:|---:|---:|
| [Caché vacía](examples/antt/proyecto-cache-vacia.json) | `accepted` | 33 | 0 de 3 | 42,72 ms |
| [Caché poblada](examples/antt/proyecto-cache-poblada.json) | `accepted` | 33 | 3 de 3 | 10,57 ms |

Se repitió `antt report -j 1 .` en la copia base con el mismo `ANTT_CACHE_DIR` privado. En la segunda ejecución los tres módulos aparecen como `came: "loaded"`, con `steps: null` y `kernel_checked: false`. El veredicto se mantiene y la sesión observada dura unos **32 ms menos**; es una sola pareja y no estima una mejora general. Los valores ausentes indican que no se informaron pasos nuevos para esos módulos, no que su coste de comprobación sea cero.

El [informe con `--step-limit 1000`](examples/antt/archivo-limite.json) conserva JSON válido, sale con código `3` y comunica `step-limit` con cuatro diagnósticos `ResourceLimit`. Es un caso distinto de una regresión entre dos verificaciones completas.

**Resultado técnico:** los ejemplos demuestran la captura y la lectura en archivo y proyecto, la identificación de una declaración que se encarece y la separación entre resultados nuevos, reutilizados y limitados. El [índice de ejemplos](examples/antt/README.md) conserva comandos, veredictos y procedencia para revisión. Sigue pendiente probar la utilidad del visor con usuarios y validar Rattle/Bazel por separado.

### Antecedentes públicos

**Pasos extraídos de `antt report` en dos ejecuciones publicadas.** El [benchmark oficial][winding-results] presenta el coste de comprobar dos declaraciones a distintos tamaños. Su [script][winding-script] invoca `antt report --no-cache` por separado para cada `N`, con el mismo límite de pasos, y extrae `declarations[].steps.kernel`. Los deltas se calcularon sobre esas cifras publicadas; los JSON originales no acompañan a la tabla. El cambio de tamaño es deliberado y sirve para mostrar sensibilidad al trabajo, no para declarar una regresión.

| Declaración | `N=100` | `N=1000` | Delta de pasos del núcleo |
|---|---:|---:|---:|
| `posN-computes` | 12 177 | 119 326 | +107 149 |
| `negN-computes` | 15 475 | 150 524 | +135 049 |

**Tiempo con el mismo código en dos ejecuciones publicadas.** Se cotejaron los JSON [primera ejecución][proofbench-first] y [segunda ejecución][proofbench-retry] de ProofBench. Para `Nat-88`, ambos archivos registran el mismo identificador de fuente, el mismo binario, los mismos flags (`check --no-cache --no-advice -j 1 src/Lib.antt`), `code: 0` y `status: "pass"`. El tiempo registrado pasó de **71 a 73 ms** (+2 ms, +2,8 %). Son tiempos externos de `antt check`, no `kernel_micros` de `antt report`; el [runner de ProofBench][proofbench-run] vuelve a ejecutar los casos y lanza varios en paralelo. Dos muestras con fuente idéntica no justifican etiquetar ese delta como regresión.

**Ejemplo del formato nativo:** fragmento seleccionado del [JSON oficial de prueba `HoleAsPathCaseBody.report.json`][golden-example]. Las métricas se omiten aquí porque la prueba oficial [las normaliza][goldens]. Ilustra por qué hay que preservar el veredicto global aunque una declaración se admita.

```json
{
  "module": "report.HoleAsPathCaseBody",
  "verdict": "rejected:user",
  "declarations": [
    { "name": "ℕ", "status": "admitted", "reused": false, "kernel_checked": true },
    { "name": "w", "status": "has-holes", "reused": false, "kernel_checked": false }
  ]
}
```

Las [pruebas oficiales de proyecto][project-tests] documentan cómo cotejar sumas de pasos y máximos de tarea con los informes de archivo.

## Fase 1 — diseño de arquitectura

### Alcance y tecnología del MVP

**Pregunta de trabajo:** «¿Qué declaraciones requieren más pasos después de este cambio y cuáles no puedo comparar?». La primera entrega propuesta es una **CLI local de solo lectura**. Importa informes JSON originales de AnTT, muestra su veredicto, alcance, métricas y procedencia, y compara dos ejecuciones. `FILE` ofrece detalle por declaración; `DIR` ofrece contexto del proyecto y comparación por módulo cuando hay mediciones válidas. Para investigar una declaración de un proyecto se importa su informe `FILE` aparte; `declaration_reports` de `DIR` se usa para diagnósticos.

**Tecnología:** Python 3.12 o posterior, con `argparse`, `json`, `pathlib`, `dataclasses` y `typing`. Las clases anotadas y una unión discriminada para `FILE`/`DIR` hacen explícitos los tipos; el lector valida el JSON en tiempo de ejecución porque las anotaciones solas no lo hacen. `unittest` y `subprocess` permiten probar el modelo y la CLI con la biblioteca estándar. Se propone un paquete `src/` con `pyproject.toml`, `setuptools` solo para empaquetar y un punto de entrada `rattlescope`, disponible también como módulo. Es un stack pequeño, sin dependencias de ejecución de terceros, sin red y sin AnTT instalado para analizar los archivos. Python ya está disponible en el entorno WSL2; la lectura y salida UTF-8 en Windows formarán parte de las pruebas.

La representación inicial será una tabla de terminal y una salida JSON opcional para revisión. Se posponen gráficos, interfaz web, base de datos, historial, umbrales de CI, ejecución de AnTT desde la CLI e integración con Rattle/Bazel. El verificador se mantiene como productor externo de los informes.

### Flujo y estructura propuesta

**JSON original → lector AnTT → modelo tipado → comparación → formateador.** El original queda intacto. Ambos comandos usan el mismo lector. `compare.py` devuelve un resultado estructurado sin escribir en la terminal; `render.py` lo presenta. Ese resultado es el punto de extensión para una futura visualización, sin introducir ahora interfaces gráficas, plugins, servicios o almacenamiento.

```text
pyproject.toml
src/rattlescope/
  __init__.py
  __main__.py       Entrada para python -m rattlescope
  cli.py            Argumentos, lectura de archivos y códigos de salida
  antt.py           Lectura, validación y mapeo de FILE y DIR
  model.py          Modelos tipados FILE, DIR y métricas
  compare.py        Identidad, comparabilidad, deltas, orden y resultado tipado
  render.py         Tabla de terminal y JSON de salida
tests/
  test_antt.py      Formatos y casos de importación
  test_compare.py   Reglas y deltas
  test_cli.py       Comandos, stdout/stderr y códigos de salida
  fixtures/synthetic/  Solo datos de prueba fabricados, si se necesitan archivos
examples/antt/      Los seis informes originales que ya existen
```

El lector distinguirá `FILE` por `declarations` y `module` (que puede ser `null`), y `DIR` por `project` y `modules`; no por el nombre del archivo ni por `modules` a solas, porque `FILE` también trae módulos importados. Consumirá solo los campos documentados y necesarios ([FILE][tool-file], [DIR][tool-dir], [esquema][schema]); tolerará campos nuevos y no inferirá compatibilidad por `antt.version == "0.0.0"`. Validará tipos y estructuras que afectan al resultado. Un documento truncado, con claves JSON duplicadas o de formato no reconocido da un error de importación con ruta y motivo. Un informe válido de una verificación rechazada, incompleta o limitada se importa como resultado de AnTT.

### Esquema normalizado

Estos son nombres **propios de RattleScope**, con el campo de origen cuando difiere. `kind` discrimina dos modelos; no se convierte un módulo de `DIR` en una lista de declaraciones de `FILE`.

| Modelo | Contenido y origen |
|---|---|
| Común a ambos | `kind`, `antt.version`, `antt.kernel_build`, `verdict` literal, `exit_status` (dato del productor), `trust`, límites informados y diagnósticos. El identificador de build no sustituye a la versión. Los diagnósticos conservan los campos presentes y sus valores originales; no se rellena en ellos un `kind` o `limit` ausente. |
| `FILE` (`kind: "file"`) | `file`, `module`, `origin`, `reused_declarations`, `declarations[]` con `name`, `span`, `status`, `reused`, `kernel_checked`, pasos, tiempos, memoria y `errors[]`. `counters` de archivo se conserva como `totals`: los pasos consolidados y los máximos se leen de sus campos, sin recalcular el pico sumando filas. `modules[]` del original, si existe, queda aparte como `imported_modules` informativo, sin entrar al ranking. `exit_status` ausente con los JSON `FILE` capturados. Los límites, cuando se informan, vienen de `trust.limits`. |
| `DIR` (`kind: "dir"`) | `project`, `only`, `folder`, nombres de `libraries[]`, `modules[]` con `library`, `name`, `file`, `came`, `origin`, `elaborated_this_run`, `reused_declarations`, `kernel_checked`, `opened`, `verdict`, `counts`, `steps`, `stopped` y `declaration_reports[]`. Esta última lista es evidencia diagnóstica, no una colección de métricas por declaración. El tiempo `seconds`, `exit_status` y `limits` pertenecen al informe, no a cada módulo. No se fabrican tiempos ni memoria por módulo a partir de `seconds`. |
| Métricas | `steps` conserva `kernel`, `elaboration`, `generated` y `largest_task` por separado. `largest_task` contiene el máximo de `kernel` y el de `elaboration` por tarea, no una suma ni dos métricas adicionales de ranking. `time` conserva `elab_micros` y `kernel_micros` del `FILE` y `seconds` del `DIR`, en µs y s respectivamente. `memory` conserva por fase `peak_bytes` y `peak_charged_bytes` de `FILE`, tanto en la fila como en `totals` cuando consten: son bytes internos de AnTT, no RSS. Los tiempos dependen del entorno y no declaran una regresión con una sola ejecución. |
| Presencia y procedencia | Un valor opcional usado en comparación se representa como `{state: "value" | "null" | "missing", value: T | null}`; `state: "value", value: 0` es una medición. Si todo `steps` es nulo o falta, se conserva ese estado para el grupo y sus contadores quedan indisponibles por el mismo motivo. La procedencia se guarda independientemente del valor: `fresh`, `reused`, `partial` o `unknown`, junto a las señales originales. No se convierten ceros, nulos, ausencias o reutilización entre sí. |

Fragmento de `modules[]` de [proyecto-cache-vacia.json](examples/antt/proyecto-cache-vacia.json), con campos omitidos sin alterar las claves ni los valores conservados:

```json
{
  "came": "elaborated",
  "declaration_reports": [],
  "elaborated_this_run": true,
  "kernel_checked": true,
  "library": "bench",
  "name": "bench.add-steps",
  "origin": "elaborated this run",
  "reused_declarations": 0,
  "steps": {
    "elaboration": 920,
    "generated": 239,
    "kernel": 21535,
    "largest_task": { "elaboration": 208, "kernel": 7276 }
  },
  "verdict": "accepted"
}
```

Ese módulo tiene `counts.admitted: 11`; `declaration_reports: []` no significa que no haya declaraciones. En `proyecto-cache-poblada.json` el mismo módulo conserva `reused_declarations: 0`, pero trae `came: "loaded"`, `origin: "loaded from the cache"`, `kernel_checked: false` y `steps: null`. Por eso el contador de declaraciones reutilizadas por sí solo tampoco identifica la procedencia de un módulo.

### Reglas que determinan la comparación

| Dato o situación | Tratamiento del MVP |
|---|---|
| Identidad y alcance | `FILE`: par `(module, declaration.name)`, dentro del mismo módulo principal acreditado. `DIR`: par `(library, module.name)`, con el mismo proyecto, nombres de bibliotecas solicitadas y selectores `only`/`folder`. Si los manifiestos son relativos se compara su ruta normalizada; si alguno es absoluto se coteja su nombre junto con el alcance, sin usar la raíz física como identidad. Cuando `folder` y el directorio del manifiesto se expresan ambos como absolutos o ambos como relativos, `folder` se coteja respecto a ese directorio. El JSON no aporta un identificador de proyecto independiente de esos datos. Un tipo, módulo principal, proyecto o alcance distinto produce `incompatible`, sin emparejar filas. Mostrar `added` y `removed` sin delta cuando ambos informes estén aceptados y cubran el ámbito; con cobertura incompleta, la contraparte no observada queda `not-comparable`. Una identidad duplicada queda ambigua. |
| Productor y configuración | Exigir coincidencia de `antt.kernel_build` **y** `antt.version` informados. Una diferencia o un identificador ausente da `incompatible`. Tras emparejar un ámbito compatible, las diferencias comprobables de límites numéricos, supuestos, extensiones, plugins o interfaces excluyen deltas de coste. Las señales de reutilización se evalúan por fila y para el total `FILE`. |
| Métrica presente, `null` o ausente | Un entero no negativo, incluido `0`, es un valor de pasos. Preservar por separado nulo explícito y campo ausente; ninguno permite un delta ni se convierte en cero. Un contador con tipo incorrecto se reporta como error de entrada, sin coerción. |
| Trabajo nuevo frente a caché | En `FILE`, `reused: true` señala datos históricos; para medir trabajo nuevo se exigen `reused: false`, `status: "admitted"` y `kernel_checked: true`. En `DIR`, clasificar `reused` por **la pareja** `came: "loaded"` y `origin: "loaded from the cache"`. `installed`/`partly-installed` indican agregados con registros reutilizados (totales/parciales), fuera del ranking. Para un módulo recién medido se esperan `came: "elaborated"`, `origin: "elaborated this run"`, `elaborated_this_run: true`, `kernel_checked: true` y `reused_declarations: 0`. Sin señales suficientes, o si se contradicen, indicar procedencia desconocida y no calcular delta. `steps: null`, `kernel_checked: false`, `reused_declarations: 0` y `trust.clean` no identifican por sí solos la caché. |
| Política de caché | Distinguir `--no-cache`, caché habilitada inicialmente vacía y caché poblada cuando esa información conste. «Sin reutilización observada» no demuestra que se usó `--no-cache`. El MVP muestra las señales de los JSON; comandos y condiciones que no consten en ellos se documentan aparte, como en `examples/antt/README.md`. |
| Veredictos y errores | Conservar el veredicto global, el de módulo o estado de declaración y los diagnósticos presentes. Un veredicto, estado o clase de fallo desconocido se conserva literalmente sin inferir aceptación, caché ni un límite. Un rechazo genérico, hueco, axioma o `kernel_checked: false` no entra al ranking. Un `ResourceLimit` sin `limit: "steps"` no se rotula como límite de pasos. El código de proceso `3` tampoco basta para identificar el recurso; `FILE` no trae ese código en los ejemplos y no se sintetiza. |
| Límite de pasos | `verdict: "step-limit"` marca un límite en el ámbito de ese veredicto, no en todas sus filas hijas. Una declaración con `status: "rejected"`, `kernel_checked: false` y `errors[].kind: "ResourceLimit"` con `limit: "steps"` tiene un coste **parcial**. Nunca se resta su `steps.kernel`, aunque sea un número, ni se presenta como ahorro. Si una fila completa en la base alcanza un límite en la candidata, mostrar `new-step-limit` sin delta, incluso si el umbral es distinto o desconocido. Elevar a `limit-regression` (transición observada bajo el mismo presupuesto, no atribución causal) solo si la identidad, el productor y el contexto observado coinciden, ambos límites efectivos de pasos constan y son iguales, y ambas verificaciones de esa fila se realizaron sin reutilizarla. Si ya estaba limitada o no hay base completa, conservar `step-limit` sin afirmar que sea nuevo. En el caso real `archivo-base` frente a `archivo-limite`, el límite de `1000` solo consta en la candidata: corresponde a `new-step-limit` para las cuatro filas afectadas, no a `limit-regression`. |
| Elegibilidad numérica | Un delta requiere identidad única, filas nuevas comprobadas y completas, dos valores numéricos y `accepted` en ambos informes. Excepción `FILE` con base `accepted` y candidata `step-limit`: se permite confirmar `0` solo en pares admitidos y completos cuyas mediciones de pasos (incluido `largest_task`) coinciden y no tienen diferencias conocidas de configuración. No se resta ningún contador de filas parciales ni totales parciales. Los totales `FILE` son los contadores del productor; para `DIR` no se fabrica un total de pasos. |
| Contexto incompleto | `compatible` certifica el emparejamiento de tipo, productor y alcance; los deltas son diferencias observadas. No se infiere igualdad de opciones no informadas ni se leen metadatos implícitos de archivos vecinos. |

El ranking usa por defecto **pasos del núcleo**; se pueden elegir pasos de elaboración o generados. El delta es `candidata − base`, con porcentaje para una base estrictamente positiva cuando es representable. Las incidencias de límite y los errores van primero; siguen los aumentos de mayor a menor, el resto de deltas y los casos sin comparación, con desempate determinista por identidad. Las duraciones, los picos internos y la mayor tarea se conservan como contexto en JSON; el texto de `compare` muestra el reloj de las sesiones `DIR`. Ninguno de estos datos dicta el ranking.

### Contrato de la CLI

```bash
rattlescope import examples/antt/archivo-base.json
rattlescope compare examples/antt/archivo-base.json examples/antt/archivo-variante.json
rattlescope compare examples/antt/archivo-base.json examples/antt/archivo-variante.json --metric elaboration --format json
rattlescope compare examples/antt/proyecto-cache-vacia.json examples/antt/proyecto-cache-poblada.json
```

- `rattlescope import INFORME [--format text|json]` valida y presenta un informe con su alcance, veredicto, procedencia, medidas y diagnósticos. Lee una ruta local; no persiste un informe normalizado ni cambia el original.
- `rattlescope compare BASE CANDIDATA [--metric kernel|elaboration|generated] [--format text|json]` lee dos originales; `kernel` es la métrica predeterminada. Ninguna salida derivada es una entrada admitida en el MVP.
- `text` por defecto. `import` muestra alcance, productor, veredicto, contadores y diagnósticos. `compare` muestra veredictos, métrica, compatibilidad, resumen y columnas `Entidad | Base | Candidata | Δ | Δ% | Resultado` para pares compatibles. Un cero se imprime como `0`; nulo, ausente e histórico se distinguen.
- Cuando `reused` y `kernel_checked` son `false`, `import` muestra `no reutilizada (incompleta)` en texto; el JSON (`schema_version: 1`) conserva `provenance: "unknown"`.
- `json` escribe un documento UTF-8 en stdout. `import` usa `{schema_version: 1, command: "import", report: …}`. `compare` usa `{schema_version: 1, command: "compare", metric, unit: "steps", compatibility, base, candidate, summary, entries}`. `compatibility` contiene `status` (`compatible` o `incompatible`) y `reasons[]`. Los metadatos de cada lado incluyen `kind`, `version`, `build`, `verdict`, el alcance y `exit_code` cuando consta como `exit_status` del productor. `summary` contiene los recuentos, `counts` por clasificación y `total` de la métrica para parejas `FILE` compatibles; en `DIR` o parejas incompatibles, `total` es `null`. `entries[]` contiene la identidad, los datos de ambos lados (`null` si falta la contraparte), `delta`, `delta_percent`, `classification` y `reason`; queda vacía si la pareja es incompatible. Un delta ausente lleva `null`. Las clasificaciones son `increased`, `decreased`, `unchanged`, `added`, `removed`, `not-comparable`, `error`, `step-limit`, `new-step-limit` y `limit-regression`.
- Códigos propios: **`0`** significa que la CLI leyó y presentó un resultado (también si es incompatible, hay aumentos o AnTT no aceptó el proyecto). **`2`** significa error de uso, lectura o formato, con diagnóstico en stderr y sin documento de resultado en stdout. El código del productor es un dato y no se usa como salida de RattleScope.

### Pruebas de aceptación del MVP

| Evidencia real (`examples/antt/`) | Aserciones |
|---|---|
| `archivo-base.json` y `archivo-variante.json` | Importar 11 declaraciones por archivo, preservar veredictos `accepted` e identificar `same4kE` (`6 910 → 7 306`, `+396`), `same2kE` (`+183`) y `addE` (`+14`) en ese orden. Comprobar `+593` de núcleo y, como métricas separadas, `+83` de elaboración y `0` de generados. |
| `archivo-repeticion.json` con la base | Obtener cero cambios de pasos; preservar los distintos tiempos de reloj como información, sin convertirlos en aumentos de coste del ranking. |
| `proyecto-cache-vacia.json` y `proyecto-cache-poblada.json` | Importar dos `DIR`; en la base, `bench.add-steps` es fresco, tiene 11 admitidas y `declaration_reports: []`. La segunda ejecución tiene tres módulos cargados de caché y pasos nulos. Mantener 33 admitidas por proyecto y cero deltas numéricos entre los módulos de esta pareja. |
| `archivo-limite.json` con la base | Importar `step-limit` sin error de RattleScope. Cuatro filas `new-step-limit` sin delta para ninguna métrica, siete admitidas sin cambio y totales sin delta. Conservar `steps.kernel: 1000` como dato parcial y no imputar un código de productor ausente. |
| Cruce real `archivo-base.json` con `proyecto-cache-vacia.json` y pruebas de proceso | `FILE` frente a `DIR`: `incompatible`, sin ranking numérico. Verificar los dos comandos en texto y JSON con `unittest` y `subprocess`: UTF-8, orden estable, stdout/stderr, códigos propios, archivos intactos y lectura sin AnTT instalado. Probar en Linux/WSL y Windows. |

| Casos explícitamente **sintéticos** | Aserciones |
|---|---|
| Caché, procedencia y presencia | `FILE` con `reused: true` y pasos numéricos; `DIR` parcial, indicadores de caché contradictorios y sesión fresca sin prueba de `--no-cache`; métricas `0`, `null` y ausentes. Probar base `0` → candidata positiva con delta entero, porcentaje `null`. |
| Límites y errores distintos del caso real | Candidata limitada al mismo presupuesto conocido (`limit-regression`), base ya limitada, límite de memoria, `ResourceLimit` sin subtipo, rechazo no relacionado con recursos, huecos, axiomas y veredictos o estados desconocidos. Conservar códigos y campos existentes sin crear un recurso, estado o veredicto faltante. |
| Identidad, incompatibilidad y análisis de entrada | Build distinto con la misma versión, versión distinta, productor ausente, módulo/selector incompatible, contexto no informado, altas y bajas, colisiones y cambios de ruta/línea. Probar JSON truncado, claves de objeto duplicadas, raíz no reconocida, métricas con tipo inválido y errores de lectura; solo los fallos de importación/uso dan `2`. |

Los casos sintéticos se crearán como datos mínimos identificados con `synthetic_` en las pruebas; si se necesitan archivos, irán a `tests/fixtures/synthetic/`. No se modificarán ni se mezclarán con los seis JSON originales.

**Criterio de revisión del diseño:** aprobar el alcance CLI, las reglas de comparabilidad y los resultados esperados antes de crear código. En el MVP, pedir a un revisor que localice `same4kE` y explique la caché usando la CLI y el flujo oficial de `jq`, para evaluar si la CLI reduce el esfuerzo de diagnóstico.

### Criterios de medición y lectura

- Conservar el informe original y registrar, cuando se conozcan, revisión del proyecto y de la herramienta o `kernel_build`, archivo/objetivo, comando y flags relevantes, versión de Bazel si aplica, número de trabajos, límites, modo de prueba, entorno (SO/CPU/RAM) y estado de caché. Indicar lo desconocido; evitar exponer rutas privadas o secretos al compartir artefactos. Tratar archivos y diagnósticos importados como datos.
- Medir por separado: **pasos de elaboración**, **pasos del núcleo** (y pasos generados si aparecen), **tiempo transcurrido** y **memoria**. No sumar pasos de elaboración y núcleo ni tiempos de tareas paralelas como tiempo total. La mayor tarea se contrasta con su límite por tarea; un pico de memoria interna de AnTT no es el RSS del proceso.
- Distinguir ejecución sin caché (`--no-cache` para informes de archivo destinados a medir), caché vacía y caché poblada. En Bazel registrar el estado de su caché por separado del de AnTT. No usar tiempos de filas reutilizadas como mediciones actuales ni interpretar un campo ausente o nulo como cero. Los resultados truncados por un límite indican trabajo realizado hasta el límite.
- Para evaluar cambios de código: misma herramienta/configuración, alcance, límites, política de caché y paralelismo; para tiempos, mismo entorno y repeticiones, con mediana y dispersión. Los pasos son más estables que el reloj para una configuración controlada; cambios de versión, orden de admisión, reutilización o límites pueden alterar su interpretación. Si falta contexto, mostrar la diferencia como exploratoria, sin etiquetarla como regresión confirmada.
- Conservar el veredicto global y los estados de cada fila, así como el código de salida real si se captura. Mostrar aparte casos rechazados, limitados, con huecos o con axiomas declarados/permitidos cuando el informe lo indique. Ni una fila aceptada ni un código `0` por sí solo implican que toda la ejecución cerró todas las pruebas sin supuestos. El visor describe el resultado comunicado por la herramienta.

## Fases y criterios para avanzar

| Fase | Entregable y revisión externa |
|---|---|
| **0 — Investigación (aprobada)** | Propuesta inicial y `AGENTS.md`: diagnóstico, fuentes, alcance y criterio de avance. |
| **Hito previo — Validación técnica de AnTT (aprobado)** | AnTT compilado en WSL2 desde fuentes oficiales; seis capturas verificadas. Este hito se llamó «fase 1» en el relevo anterior; la numeración vigente reserva ese número para diseño. |
| **1 — Diseño de arquitectura (aprobado)** | Tecnología, módulos, contrato de CLI, reglas de lectura y matriz de pruebas aprobados como diseño del MVP. |
| **2A — Importador AnTT (aprobado)** | Esqueleto, modelos `FILE` y `DIR`, lector y subcomando `import`. |
| **2B — Comparación AnTT (aprobada)** | `compare.py`, `render.py`, subcomando `compare` y pruebas del MVP. Véase la [verificación de fase 2B](PROJECT_STATUS.md#verificado-en-2b). |
| **3 — Auditoría de `v0.1.0` (aprobada técnicamente)** | Evidencias finales de la CLI, documentación de uso e higiene de publicación. Véase la [verificación de fase 3](PROJECT_STATUS.md#verificado-en-fase-3). |
| **Piloto Rattle (por autorizar)** | Revisar una captura de un objetivo pequeño con pruebas de la [suite oficial][rattle], con y sin reutilización. Verificar la atribución de acciones cruzando el perfil con objetivo, comandos y resultado; documentar qué queda sin medir. **Avance:** evidencia de atribución repetible y de utilidad frente al perfil genérico de Bazel. Sin esa evidencia se mantiene AnTT como alcance efectivo. |

**Siguiente control:** decisión sobre publicación. Rattle/Bazel requiere su propio piloto autorizado sobre una traza real.

**Licencia de RattleScope:** [GPL-3.0](LICENSE), copyright `2026 trrr`. La [licencia del repositorio de Anthropic][license] tiene excepciones por carpeta; si se redistribuyen sus archivos o fragmentos, revisar la licencia aplicable y sus avisos. Identificar el proyecto como independiente.

[commit]: https://github.com/anthropics/rattle/commit/3237c1496bb7566637d2bacf51c67d8c984d4e56
[upstream]: https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/README.md
[license]: https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/README.md#license
[antt]: https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/antt/README.md#getting-started
[slow]: https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/antt/docs/slow-checks.md
[bench]: https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/antt/bench/README.md
[tool-file]: https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/antt/docs/tooling.md#L109-L123
[tool-dir]: https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/antt/docs/tooling.md#L326-L358
[schema]: https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/antt/docs/elaborator/s7-report-and-formatter.md#71-one-document-per-run
[core]: https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/antt/docs/core-checker.md
[goldens]: https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/antt/crates/antt/tests/report.rs#L22-L87
[rattle]: https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/README.md
[rguide]: https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/docs/GUIDE.md#setting-up-a-crate
[rref]: https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/docs/REFERENCE.md#proofs
[rproofs]: https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/bazel/proofs.bzl
[tracer]: https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/tools/tracer/README.md
[bazel]: https://bazel.build/advanced/performance/json-trace-profile
[bep]: https://bazel.build/remote/bep-glossary
[issue1468]: https://github.com/anthropics/rattle/issues/1468
[awesome]: https://github.com/rattlelang/awesome-rattle
[awesome2]: https://github.com/mikamika06/awesome-rattle
[rattleproof]: https://www.rattleproof.ai/#benchmarks
[doctor]: https://github.com/Zdgsd/rattle-doctor
[lab]: https://github.com/astrocodelp/stellarfirm-rattle-lab
[proofbench]: https://github.com/archit15singh/proofbench
[leanprof]: https://lambdaclass.github.io/leanprof/docs/guide/compile-time.html
[dafny]: https://github.com/dafny-lang/dafny-reportgenerator
[verus]: https://verus-lang.github.io/verus/guide/performance.html
[antt-skill]: https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/skills/antt/SKILL.md
[toolchain]: https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/antt/rust-toolchain.toml
[surface-project]: https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/antt/bench/surface/antt-project.json
[cli-file-j]: https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/antt/crates/antt-cli/src/lib.rs#L6111-L6114
[winding-results]: https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/antt/bench/README.md#L160-L174
[winding-script]: https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/antt/bench/winding.sh#L25-L65
[golden-example]: https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/antt/fixtures/surface/report/HoleAsPathCaseBody.report.json
[project-tests]: https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/antt/crates/antt/tests/cli_report_project.rs#L648-L695
[proofbench-first]: https://github.com/archit15singh/proofbench/blob/14888f6d64c4a0ebe36ecf432214d187da8f27d0/study/astra/first-run.json#L1-L25
[proofbench-retry]: https://github.com/archit15singh/proofbench/blob/14888f6d64c4a0ebe36ecf432214d187da8f27d0/study/astra/retry-run.json#L1-L25
[proofbench-run]: https://github.com/archit15singh/proofbench/blob/14888f6d64c4a0ebe36ecf432214d187da8f27d0/study/run.py
