# Instrucciones de trabajo — RattleScope

RattleScope es un proyecto independiente y de código abierto para analizar y visualizar cuánto cuesta comprobar pruebas en AnTT y, cuando haya datos suficientes, en Rattle. Lee primero [PROJECT_SPEC.md](PROJECT_SPEC.md) para el alcance y [PROJECT_STATUS.md](PROJECT_STATUS.md) para la fase vigente, su autorización y el relevo.

## Estado y autorización

- Una fase aprobada autoriza solo su alcance. Una recomendación técnica, el cierre de una fase, un cambio de modelo o un plan escrito no autorizan la siguiente. Presenta la evidencia al revisor y deja constancia de la decisión que comunique el usuario. Si no consta una autorización aplicable, detente antes de ejecutar la fase.
- El diseño de fase 1 y las fases 2A y 2B están aprobados. La fase 3 autoriza la auditoría e higiene de `v0.1.0`, sin funcionalidades nuevas ni cambios en el contrato JSON. No instales dependencias desde Internet para este flujo. La publicación y el piloto Rattle/Bazel quedan pendientes de decisión del usuario.
- Para futuras capturas autorizadas, consulta al usuario antes de instalar dependencias o iniciar compilaciones largas e informa de la estimación de recursos. Usa las fuentes oficiales; no uses binarios comunitarios sin permiso explícito.

## Fuentes y mediciones

- Para hechos sobre Rattle o AnTT, consulta primero el [repositorio oficial](https://github.com/anthropics/rattle); enlaza la ruta y el commit revisados. La referencia de fase 0 es `3237c1496bb7566637d2bacf51c67d8c984d4e56`. Si cambia, documenta qué cambió y qué compatibilidad se comprobó. Para sintaxis o pruebas, consulta además las instrucciones oficiales de `skills/rattle` y `skills/antt` de la revisión correspondiente.
- Distingue lo documentado, lo observado en código, lo medido por terceros, lo reproducido en una fase autorizada y lo propuesto. No inventes métricas, comandos, campos, resultados ni decisiones del revisor. Vincula cualquier resultado reproducido a sus artefactos y al comando y entorno que lo generaron.
- Rattle/Bazel no está validado. La prueba de caché solo cubre una pareja de mediciones (`n = 1`, vacía frente a poblada). Entre los seis informes reales no hay un fixture de error distinto de `step-limit`; marca explícitamente como sintéticos los casos fabricados para cubrir otros fallos.
- Separa el coste de elaboración, el del núcleo, el tiempo de pared y la memoria; etiqueta el alcance de cada métrica. Distingue datos nuevos, reutilizados, ausentes y parciales. Conserva veredictos y contexto; no interpretes `0` como prueba completa ni `--unproved` como verificación. Aplica los criterios de comparabilidad de la especificación antes de concluir que hay una regresión.
- Usa [examples/antt/README.md](examples/antt/README.md) como referencia para reproducir los informes locales. En la revisión validada, `antt report FILE.antt` rechaza `-j`; para fijar paralelismo en `report` usa `DIR`. Conserva los JSON originales y registra el código de salida independientemente de que exista un informe.
- Una vez autorizadas las capturas, usa ejemplos y cadenas de herramientas de procedencia conocida, y cachés bajo control del equipo. No publiques registros que expongan rutas privadas o secretos. Mantén la importación de datos separada de cualquier ejecución, y evita modificar el verificador para obtener datos mientras exista una salida oficial suficiente.

## Continuidad entre modelos y revisión

1. Al retomar, lee la especificación y el estado del proyecto y revisa el directorio o repositorio, si existe. Usa la última autorización registrada y los artefactos revisados; no dependas de la memoria de una sesión anterior.
2. Actualiza `PROJECT_STATUS.md` al cerrar una sesión con cambios o al preparar una revisión. Registra fase y alcance autorizado, cambios con rutas, resultados (también lo no ejecutado), evidencia, bloqueos, estado de revisión y próximo paso. Conserva en `PROJECT_SPEC.md` las decisiones de alcance y los resultados técnicos.
3. Trata los cambios previos como trabajo del usuario hasta comprobar su origen. Trabaja únicamente en el alcance autorizado. Cuando haya código, prioriza cambios pequeños, fáciles de revisar y verificados a través de su entrada habitual. Justifica cambios de alcance, arquitectura, dependencias o compatibilidad antes de incorporarlos.

Usa español para propuestas, estado y entregas; conserva los identificadores, flags, rutas y mensajes técnicos originales cuando sean necesarios para reproducir un resultado.
