# Ejemplos de informes AnTT

Estos seis informes provienen de la salida stdout de AnTT. Cinco se conservan tal cual; la copia para publicar de `proyecto-cache-poblada.json` se describe abajo. Se capturaron el 21 de diciembre de 2026 en Ubuntu 24.04.5 LTS x86-64 bajo WSL2, con un i9-13900H y 15 GiB de RAM en el invitado. La entrada base viene de [`anthropics/rattle` en `3237c1496bb7566637d2bacf51c67d8c984d4e56`](https://github.com/anthropics/rattle/tree/3237c1496bb7566637d2bacf51c67d8c984d4e56/antt/bench/surface). El binario `antt 0.0.0` se construyó desde ese commit con `cargo build --release --locked -p antt -j 4` y el nightly oficial `2026-08-15`.

El SHA-256 del ejecutable utilizado fue `905de0f2a137780edb0c36efb37ec5520f6339251781583478a3e03af7a4aeab`. Todos los informes incluyen el mismo `antt.kernel_build`.

El SHA-256 de `proyecto-cache-poblada.json` **antes de anonimizar** es `97e7287a46f13b38883c806715a03fb69a00c8424194b25032e98f3a39dfe45c`; el SHA-256 de la **copia anonimizada** es `efa15a990bcd2761515c334e4d4265261c45759950b2bfe60cf62e20bd524359`. La copia para publicar anonimiza únicamente los tres valores de `checked_file.read_at`: sustituye el prefijo del directorio por `<REDACTED_CACHE_DIR>/` y conserva los nombres de los archivos `.oantt`.

## Entradas y comandos

La entrada base es una copia de `antt/bench/surface/` en el sistema de archivos de Ubuntu. La variante es una segunda copia del directorio: conserva el nombre y la firma de `addE` y sustituye su cuerpo con eliminador por dos cláusulas recursivas. Se mantienen los nombres y los enunciados de las comprobaciones que usan `addE`.

```diff
 addE : ℕ → ℕ → ℕ
-addE m n = elim m [ zero ↦ n | suc (k → ih) ↦ suc ih ]
+addE zero n = n
+addE (suc m) n = suc (addE m n)
```

En cada comando se usó `target/release/antt` de la misma compilación, indicado como `antt` en la tabla. Los informes de archivo se capturaron desde el directorio de su propia copia, con el mismo nombre relativo de entrada; esta revisión reserva `-j` para informes de directorio. La pareja de proyecto se ejecutó dos veces desde la copia base, con `ANTT_CACHE_DIR` apuntando al mismo directorio privado, inicialmente vacío. Los seis comandos dejaron stderr vacío.

| Informe | Entrada | Comando | Código | Veredicto |
|---|---|---|---:|---|
| [archivo-base.json](archivo-base.json) | Base | `antt report --no-cache add-steps.antt` | 0 | `accepted` |
| [archivo-repeticion.json](archivo-repeticion.json) | Base | `antt report --no-cache add-steps.antt` | 0 | `accepted` |
| [archivo-variante.json](archivo-variante.json) | Variante | `antt report --no-cache add-steps.antt` | 0 | `accepted` |
| [proyecto-cache-vacia.json](proyecto-cache-vacia.json) | Base | `antt report -j 1 .` | 0 | `accepted` |
| [proyecto-cache-poblada.json](proyecto-cache-poblada.json) | Base | `antt report -j 1 .` | 0 | `accepted` |
| [archivo-limite.json](archivo-limite.json) | Base | `antt report --no-cache --step-limit 1000 add-steps.antt` | 3 | `step-limit` |

El experimento compara por separado el coste de comprobación de la variante y la reutilización del proyecto. La pareja de caché es una observación ilustrativa; para estimar una mejora temporal harían falta repeticiones controladas. Véanse los [resultados en la especificación](../../PROJECT_SPEC.md#validación-técnica-de-antt).
