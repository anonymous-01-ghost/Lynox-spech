# Avances del proyecto — Lynox-spech

**Última actualización:** 2026-12-02  
**Rama:** `main`  
**Estado general:** documentación, auditoría documental inicial y comparación preliminar de modelos. Sin entrenamiento ni modelo elegido.

## 1. Objetivo confirmado

Lynox-spech partirá de un modelo TTS preentrenado de terceros y lo adaptará a las características de la voz presente en las grabaciones propias.

El objetivo es obtener un **modelo de voz adaptado**, con parámetros resultantes del entrenamiento adicional, que genere frases nuevas sin necesitar una muestra de referencia en cada solicitud.

No se desarrollará un TTS completo desde cero y el enfoque del proyecto no será clonación de voz bajo demanda.

## 2. Repositorios y separación

- **Repositorio de trabajo:** `anonymous-01-ghost/Lynox-spech`, rama `main`.
- **Repositorio original:** `anonymous-01-ghost/LYKENOX-Voice-Engine`, rama `master`.

El repositorio original se conserva intacto. No se deben modificar sus archivos, ramas, commits, políticas, grabaciones ni workflows como parte del desarrollo de Lynox-spech.

## 3. Dataset: auditoría documental inicial

Carpeta raíz identificada:

`datasets/lykenox/identity_voice/recording_v2/nuevos_audios/`

- Confirmados diez WAV raíz: `rec_01.wav` a `rec_10.wav`.
- La subcarpeta `continuacion_20261016/` se excluye; no se mezcla con los diez WAV.
- Los diez Git blob SHA y tamaños coinciden entre `nuevos_audios/` y `batches/recapture_20261015_text_v2_20261017/raw/`.
- Duración declarada total: **96.765 segundos**.
- TRAIN: **62.743 segundos** (6 archivos).
- VAL: **34.023 segundos** (4 archivos).
- El manifiesto marca las diez tomas con `auditory_status=PENDING_REVIEW`.
- El estado del lote original indica `training_authorized=false` y `production_approved=false`.
- Se encontraron variantes de transcripción entre el manifiesto principal y el snapshot de procedencia; deben reconciliarse antes de entrenar.

**Conclusión:** el conjunto sirve para investigar modelos y métodos, pero no está aprobado todavía para iniciar entrenamiento. El volumen de entrenamiento de aproximadamente 63 segundos es muy reducido para fine-tuning convencional de TTS.

Informe detallado: [docs/DATASET_AUDIT.md](DATASET_AUDIT.md).

## 4. Decisiones confirmadas

- [x] Utilizar un modelo TTS preentrenado de terceros como punto de partida.
- [x] Adaptar el modelo con las grabaciones propias.
- [x] Orientar el resultado a un modelo de voz con parámetros adaptados.
- [x] No entrenar un TTS completo desde cero.
- [x] No diseñar el producto como clonación de voz bajo demanda.
- [x] Mantener separado el repositorio original.
- [x] Restringir el conjunto a los diez WAV aprobados, sin sumar grabaciones históricas o de la subcarpeta de continuación.

## 5. Investigación preliminar de modelos

No hay modelo seleccionado. Se identificaron líneas que merecen evaluación:

- **StyleTTS2 / modelo español BSC-LT:** existe un checkpoint TTS entrenado para español con licencia Apache-2.0 declarada. Debe verificarse si la receta y el checkpoint concreto permiten la adaptación de identidad que necesitamos, sin depender de una muestra de referencia en inferencia.
- **Kokoro-82M:** existen guías comunitarias de fine-tuning; hay que verificar la reproducibilidad de la receta, el soporte real para español y si los parámetros de voz pueden adaptarse con este volumen de datos.
- **XTTS-v2:** queda fuera del enfoque de producto porque su propuesta principal es clonación de voz mediante audio de referencia; no se adopta como arquitectura objetivo.

La documentación general de fine-tuning de Coqui indica que los resultados con datasets pequeños dependen mucho de la calidad y de los hiperparámetros, y menciona datasets del orden de horas como referencia. Por tanto, no se debe asumir que aproximadamente un minuto de TRAIN sea suficiente.

Fuentes preliminares:
- https://huggingface.co/BSC-LT/styletts2-spanish-multispeaker
- https://github.com/manhcuong17072002/kokoro-finetune
- https://docs.coqui.ai/en/stable/finetuning.html
- https://docs.coqui.ai/en/stable/models/xtts.html

Estos enlaces son pistas de investigación, no aprobación de licencias ni selección de modelo.

## 6. Trabajo todavía no realizado

- [ ] Escuchar/revisar las diez grabaciones.
- [ ] Recalcular SHA-256 de los bytes WAV.
- [ ] Decodificar y verificar sample rate, canales, duración real, clipping y silencios.
- [ ] Resolver discrepancias entre manifiestos y fijar transcripciones canónicas.
- [ ] Confirmar número de identidades vocales.
- [ ] Comparar métodos de adaptación de parámetros que no requieran audio de referencia en inferencia.
- [ ] Revisar licencias de código, pesos y artefactos derivados.
- [ ] Seleccionar modelo base y método de adaptación.
- [ ] Preparar pipeline reproducible.
- [ ] Ejecutar línea base y experimento controlado, solo cuando los datos estén aprobados.
- [ ] Evaluar calidad y sobreajuste.
- [ ] Medir viabilidad del runtime local y Android.

## 7. Estado de implementación

- Repositorio Lynox-spech confirmado en GitHub, rama `main`.
- Documentos creados: `docs/PLAN.md`, `docs/AVANCES.md`, `docs/DATASET_AUDIT.md`.
- No hay código de entrenamiento ni runtime implementado.
- No hay modelo base seleccionado ni checkpoint Lynox-spech.
- No se han transferido grabaciones.
- No se ha ejecutado entrenamiento en este repositorio.

## 8. Próximo paso

Completar una comparación técnica controlada de StyleTTS2 español y Kokoro, centrada en adaptación de parámetros y no en clonación de referencia. En paralelo, completar la revisión auditiva y de integridad de los diez WAV antes de cualquier entrenamiento.


## 9. Investigación técnica ampliada (2026-12-01)

Se revisó la receta oficial de fine-tuning de StyleTTS2: su ejemplo publicado utiliza aproximadamente una hora de audio y 50 epochs. Nuestro split TRAIN tiene aproximadamente 63 segundos, por lo que la receta convencional no se puede trasladar directamente ni se debe prometer que funcionará.

También se confirmó que Kokoro tiene una receta comunitaria de adaptación single-speaker de dos etapas que exporta checkpoint .pth y voicepack .pt, pero el ejemplo es alemán y no demuestra español latinoamericano ni adaptación fiable con nuestro volumen de datos. Por separado, hay implementaciones públicas de Kokoro ejecutándose localmente en Android mediante sherpa-onnx; esto acredita una posible ruta de runtime, no la compatibilidad del voicepack personalizado de Lynox-spech.

**Conclusión:** se mantienen StyleTTS2 y Kokoro como candidatos de investigación, sin selección final. Debemos demostrar por separado (a) aprendizaje de identidad vocal fija con el dataset disponible y (b) exportación/ejecución local Android del artefacto personalizado.

Fuentes y detalles: [docs/MODEL_RESEARCH.md](MODEL_RESEARCH.md).

## 10. Estado actualizado

- [x] Ampliar revisión documental de la receta de fine-tuning StyleTTS2.
- [x] Revisar pipeline comunitario Kokoro y su salida de checkpoint/voicepack.
- [x] Encontrar evidencia de inferencia Kokoro local en Android.
- [ ] Validar físicamente los diez WAV (sigue pendiente recibir el ZIP).
- [ ] Confirmar transcripciones canónicas e identidades vocales.
- [ ] Probar compatibilidad del artefacto personalizado con un runtime Android.
- [ ] Seleccionar modelo y método de adaptación.

El repositorio original continúa en modo solo lectura y no se han copiado grabaciones ni iniciado entrenamiento.


## 11. Herramienta de auditoría local añadida (2026-12-01)

Se añadió `tools/audit_source_dataset.py` para el siguiente paso verificable: auditar los diez WAV directamente en el entorno local donde está clonado el repositorio original.

La herramienta:
- exige el inventario exacto `rec_01.wav`…`rec_10.wav`;
- conserva el split documentado de 6 TRAIN y 4 VAL;
- calcula SHA-256 de cada archivo y lee metadatos básicos WAV (canales, frecuencia, profundidad, frames y duración);
- genera un informe JSON opcional;
- no copia, renombra, modifica ni elimina audios;
- marca explícitamente `training_authorized=false`.

Uso desde la raíz del repositorio original:

```bash
python ../Lynox-spech/tools/audit_source_dataset.py datasets/lykenox/identity_voice/recording_v2/nuevos_audios --output audit_report.json
```

Ajustar la ruta al clon local real de Lynox-spech si los repositorios no están en carpetas hermanas.

**Estado:** script incorporado en Lynox-spech (commit `55c817b`). No se ha ejecutado contra los WAV desde GitHub porque la integración de repositorios permite inspeccionar listados y texto, pero no descargar/decodificar los binarios WAV. La auditoría real debe ejecutarse en el equipo local con ambos repositorios disponibles.

**Bloqueo antes de entrenar:** el manifiesto del repositorio original marca `auditory_status=PENDING_REVIEW`, `training_authorized=false` y `production_approved=false`. Por tanto, esta fase es de verificación, no de entrenamiento. Los diez audios siguen siendo el conjunto completo de referencia; no se descarta ninguno ni se agregan otros.


## 12. Manifiesto canónico y pruebas de contrato (2026-12-01)

Se incorporó `data/manifests/approved_recordings.json` con metadatos de los diez WAV, hashes SHA-256 reportados por la inspección técnica del repositorio original, formato PCM 24-bit/48 kHz/mono, duraciones, transcripciones confirmadas por el propietario y el split 6 TRAIN / 4 VAL.

También se incorporaron:
- `tools/validate_dataset_manifest.py`: valida en local los WAV originales contra hashes y metadatos del manifiesto; es de solo lectura.
- `tests/test_manifest_contract.py`: comprueba el contrato del manifiesto, el inventario exacto de diez grabaciones, el split, las duraciones y las barreras de autorización.
- `data/manifests/README.md`: documenta la verificación local.

**Control importante:** los diez audios se mantienen en el repositorio original. Solo se copió metadata al nuevo proyecto. Las transcripciones se preservan literalmente según el archivo `transcripciones_confirmadas.json`; no se sustituyen por la transcripción automática ni se corrigen por intuición.

**No se ha ejecutado la validación contra los WAV locales ni los tests en un checkout local**, porque esta integración de GitHub no permite ejecutar el proyecto ni decodificar directamente los binarios del repositorio remoto. Los scripts quedan preparados para ejecutarse desde el equipo local.

**Estado técnico:** manifiesto y pruebas incorporados; integridad binaria pendiente de ejecutar localmente; escucha humana pendiente; autorización de entrenamiento sigue desactivada.


## 13. Conflicto de transcripciones documentado (2026-12-01)

Al cotejar la fuente vigente `nuevos_audios/transcripciones_confirmadas.json` con el `manifest.csv` del lote de recaptura, se detectaron variantes textuales en rec_01, rec_05, rec_06, rec_07, rec_08 y rec_10.

Se fijó como fuente de texto para Lynox-spech el JSON confirmado por el propietario, porque el archivo original `revision_frases_y_orden.md` lo identifica expresamente como referencia vigente. El manifiesto conserva esos textos literalmente. No se aplicaron correcciones automáticas ni se mezclaron versiones.

Se creó `docs/TRANSCRIPT_RECONCILIATION.md` con las diferencias y el procedimiento de resolución. La revisión auditiva de las diez grabaciones sigue pendiente; por tanto, el texto está confirmado por el propietario, pero aún no se ha cotejado auditivamente en este proyecto.


## 14. Decisión técnica de modelos (2026-12-01)

Se añadió `docs/MODEL_SELECTION.md` con una matriz comparativa y una decisión técnica explícita:

- StyleTTS2 queda como candidato principal de investigación por la evidencia de adaptación orientada a español.
- Kokoro-82M queda como candidato secundario por su ruta de inferencia offline y la posibilidad de Android mediante sherpa-onnx.
- Ninguno se declara modelo final ni se inicia entrenamiento.

La receta oficial de fine-tuning StyleTTS2 describe un ejemplo de aproximadamente una hora de audio; el TRAIN disponible tiene 62.743 segundos. La receta comunitaria Kokoro no demuestra adaptación de español latinoamericano con este volumen ni compatibilidad Android del voicepack personalizado.

**Decisión:** primero completar auditoría auditiva/técnica y luego ejecutar una prueba controlada de viabilidad. El modelo adaptado deberá sintetizar texto nuevo sin recibir WAV de referencia en cada inferencia. La ruta Android se medirá separadamente; no se añadirá el stack de entrenamiento a la APK.

Fuentes técnicas y criterios completos: [MODEL_SELECTION.md](MODEL_SELECTION.md).


## 15. README y verificación CI confirmada (2026-12-01)

Se añadió el `README.md` raíz con objetivo, estado real, reglas del dataset y comandos de verificación local.

Se consultó el historial de GitHub Actions: el workflow **Dataset manifest contract**, ejecución #1 (commit `1199682`), terminó con conclusión **success**. Los pasos `Validate manifest JSON` y `Run manifest contract tests` aparecen completados correctamente.

Esta evidencia confirma el contrato del manifiesto y sus pruebas automatizadas en CI. **No** valida los bytes de los diez WAV, no equivale a una revisión auditiva y no autoriza entrenamiento.


## 16. Diagnóstico acústico PCM24 (2026-12-01)

Se implementó `tools/analyze_audio_quality.py`, un analizador local y de solo lectura para los diez WAV canónicos. Calcula por archivo:

- duración, frecuencia de muestreo, canales y formato;
- pico y RMS en dBFS;
- muestras cercanas a clipping;
- offset DC;
- proporción de bloques de 20 ms por debajo de -60 dBFS.

Se añadió `tests/test_audio_quality.py` para comprobar la decodificación PCM24 little-endian y el umbral de clipping. El workflow de CI ahora se activa cuando cambian `tools/**` o `tests/**`, no solo cuando cambia el manifiesto.

**Límite:** este análisis aún no se ha ejecutado contra los WAV originales, porque no se han descargado ni copiado a Lynox-spech. Las métricas no sustituyen la escucha humana, no recortan ni normalizan audio y no abren la autorización de entrenamiento.

Ejecución local desde la raíz del repositorio, apuntando a la carpeta original:

```bash
python tools/analyze_audio_quality.py "RUTA/LYKENOX-Voice-Engine/datasets/lykenox/identity_voice/recording_v2/nuevos_audios" --output reports/audio_quality_screening.json
python -m unittest discover -s tests -v
```


## 17. Experimento de adaptación definido y bloqueado por gates (2026-12-01)

Se añadió `experiments/melotts_es_speaker_embedding_poc.json`. Define una prueba acotada con MeloTTS-Spanish: inicializar desde un checkpoint español preentrenado, copiar el embedding del hablante base a una fila de destino y adaptar solo ese vector; el resto de los pesos permanece congelado. La inferencia final deberá cargar ese parámetro persistente y no recibir audio de referencia.

Se añadió `tools/validate_experiment_contract.py` y `tests/test_experiment_contract.py`:
- verifica que las seis grabaciones TRAIN y las cuatro VAL coincidan exactamente con el manifiesto;
- impide fuga de VAL hacia entrenamiento;
- rechaza el contrato si la inferencia requiere WAV de referencia;
- diferencia validación estructural del diseño y autorización real de entrenamiento;
- el modo `--for-training` falla mientras sigan pendientes la autorización, la escucha humana, la auditoría audio-texto y los hashes inmutables del modelo base.

La configuración está deliberadamente en `design_only`: no se ha descargado el checkpoint, no se ha creado ningún peso, y no se ha iniciado entrenamiento.

### Hallazgo técnico importante

La configuración oficial de MeloTTS-Spanish declara 44.1 kHz, `disable_bert=true`, encoder condicionado por hablante y mapa `ES:0` dentro de una capacidad configurada de 256 IDs. La API oficial documenta inferencia CPU. Sin embargo, el trainer oficial no ofrece directamente la receta exacta de adaptación de este checkpoint español y su preprocesador divide los datos aleatoriamente por hablante; por eso Lynox-spech necesita un trainer propio para respetar 6/4 y mantener todos los cachés fuera de los WAV originales.

La investigación documental y la decisión provisional se actualizaron en `docs/MODEL_RESEARCH.md` y `docs/MODEL_SELECTION.md`.


## 18. Puente de datos para MeloTTS implementado (2026-12-01)

Se añadió `tools/prepare_melotts_metadata.py` y su suite `tests/test_melotts_metadata_export.py`.

El preparador:
- verifica SHA-256 y cabeceras WAV de los diez archivos contra el manifiesto canónico;
- genera listas MeloTTS separadas para las seis grabaciones TRAIN y las cuatro VAL;
- conserva las transcripciones confirmadas y usa una etiqueta de hablante estable;
- apunta a los WAV originales por ruta absoluta: no los copia, remuestrea ni modifica;
- deja constancia de que hace falta una conversión derivada a 44.1 kHz antes del modelo MeloTTS;
- advierte que no se puede usar directamente el split aleatorio del preprocesador original de MeloTTS ni permitir que sus cachés escriban junto a los WAV de origen.

Comando previsto cuando ambos repositorios estén clonados en el equipo local:

```bash
python tools/prepare_melotts_metadata.py "RUTA/LYKENOX-Voice-Engine/datasets/lykenox/identity_voice/recording_v2/nuevos_audios" --output-dir "RUTA/Lynox-spech/workspace/melotts_es"
```

El script exige que los diez hashes y metadatos coincidan exactamente; si uno cambia o falta, no escribe las listas. La salida es solo metadata de preparación, no un dataset entrenado.


## 19. Adaptador persistente de embedding MeloTTS (2026-12-01)

Se implementó `tools/melotts_embedding_adapter.py` como componente de entrenamiento acotado, todavía sin ejecutar entrenamiento.

La inspección del código oficial de `SynthesizerTrn` confirmó que el embedding está en `emb_g.weight`; se corrigió el contrato experimental para señalar exactamente `emb_g.weight[1]`.

El módulo ahora:
- inicializa la fila de destino copiando la fila española base;
- congela todos los parámetros del modelo;
- deja habilitada la matriz `emb_g.weight`, pero aplica una máscara de gradiente que permite cambios solo en la fila destino;
- construye un optimizador Adam sin weight decay para evitar que regularización altere otras filas;
- exporta únicamente el vector de identidad y metadatos de compatibilidad, no duplica el checkpoint base;
- valida hashes y revisión del modelo al cargar el adaptador.

Se añadieron pruebas con un modelo sintético para comprobar que las demás filas y capas permanecen intactas, y que un adaptador no se carga sobre una base con hashes/revisión diferentes. Las pruebas requieren PyTorch; en CI sin PyTorch quedan omitidas explícitamente.

**Importante:** esto resuelve el aislamiento del parámetro, no el objetivo de entrenamiento. Aún falta implementar y validar el bucle de optimización VITS/MeloTTS con pérdidas acústicas/adversariales apropiadas y evaluación en VAL. No se debe entrenar el embedding usando una pérdida inventada ni una comparación directa de WAV que ignore el alineamiento. La ejecución permanece bloqueada por las autorizaciones y revisiones del dataset.


## 20. Auditoría del trainer oficial y ajuste de alcance (2026-12-01)

Se revisó `melo/models.py` y `melo/train.py` del proyecto oficial. Se confirmó `SynthesizerTrn.emb_g.weight` como matriz real de embeddings. También se comprobó que la receta VITS2 usa varias pérdidas de generador (adversarial, feature matching, mel L1, duración y KL) y discriminadores separados; el script oficial está orientado a CUDA/DDP y no es una receta directa para entrenar solo una fila del embedding del checkpoint español.

Por ello, el estado queda delimitado con precisión:
- **Implementado:** aislamiento de la fila de embedding, congelación de los demás pesos, máscara de gradientes, optimizador sin weight decay y exportación/carga de un pequeño adaptador con comprobación de hashes.
- **No implementado todavía:** bucle VITS2 de optimización, política de discriminadores, evaluación acústica automática y comparación de identidad contra el modelo base.
- **No ejecutado:** entrenamiento y generación de una voz Lynox.

Se añadió un job CI específico que instala PyTorch CPU y ejecuta las pruebas reales del adaptador; el job de contrato general mantiene la suite ligera sin instalar PyTorch.


## 21. Preflight del checkpoint español añadido (2026-12-01)

Se añadió `tools/inspect_melotts_base.py` y `tests/test_melotts_base_preflight.py`.

El preflight local:
- comprueba los valores críticos de `config.json` (44.1 kHz, ES:0, 256 hablantes, 256 canales de condición y BERT desactivado);
- calcula SHA-256 del checkpoint y del config;
- carga el checkpoint con `torch.load(weights_only=True)`;
- verifica que exista `model.emb_g.weight` y comprueba sus dimensiones;
- compara el hash del checkpoint con el publicado en el experimento;
- no altera archivos ni inicia entrenamiento.

El experimento quedó fijado a la revisión inmutable `21959a656dc219a1af015f8c9c1b2bdcee9022b5`. La ficha del repositorio publica para `checkpoint.pth` SHA-256 `9077a7e7e5fd8e42f3f922641c401f1936971c08465a3e7ccb19d57a659e72ae` y tamaño 207,860,748 bytes. El SHA-256 del config se obtendrá del archivo descargado localmente mediante el preflight; no se inventa ni se copia de un valor no verificado.

Comando una vez descargados ambos archivos de esa misma revisión:

```bash
python tools/inspect_melotts_base.py --checkpoint RUTA/checkpoint.pth --config RUTA/config.json --output reports/melotts_base_preflight.json
```

Fuente del artefacto y hashes publicados: https://huggingface.co/myshell-ai/MeloTTS-Spanish/tree/21959a656dc219a1af015f8c9c1b2bdcee9022b5


## 22. Prueba de inferencia pareada sin WAV de referencia (2026-12-01)

Se añadieron:
- `evaluation/prompts_es_unseen.json`: ocho frases españolas nuevas, separadas de los textos del dataset.
- `tools/synthesize_with_adapter.py`: carga el checkpoint español local y el adaptador persistente, y genera dos WAV por frase: hablante base ES:0 y hablante adaptado. No proporciona grabaciones de referencia a la inferencia.
- `tests/test_unseen_prompt_suite.py`: valida que el conjunto de frases sea único y no se declare como transcripciones de entrenamiento.

El generador verifica el SHA-256 del checkpoint y exige que el SHA-256 del config esté fijado en el contrato. El informe guarda hashes de cada WAV generado y declara explícitamente que no hubo entrenamiento ni audio de referencia.

Ejecución futura, una vez exista un adaptador entrenado y aprobado:

```bash
python tools/synthesize_with_adapter.py --checkpoint RUTA/checkpoint.pth --config RUTA/config.json --adapter RUTA/lynox_speaker_adapter.pt --output-dir workspace/paired_eval
```

Esto todavía no genera muestras en el repositorio remoto: necesita los artefactos locales y un adaptador realmente entrenado. Las frases sirven para comparar inteligibilidad, pronunciación, ritmo y consistencia en texto no visto.


## 23. Diseño del entrenamiento acotado del adaptador (2026-12-01)

Se añadió `docs/ADAPTER_TRAINING_DESIGN.md`, con un diseño técnico del bucle de adaptación antes de implementarlo. La documentación se basa en la inspección directa de `melo/api.py` y `melo/train.py` oficiales.

Se verificó que:
- la API `TTS` acepta rutas locales de config y checkpoint, carga `checkpoint_dict["model"]), y su método `tts_to_file` acepta un ID de hablante;
- el trainer oficial usa CUDA/DDP, optimiza generador y discriminadores por separado y no respeta automáticamente nuestro split congelado;
- congelar los discriminadores no debe cortar el gradiente que atraviesa sus operaciones hacia el audio generado; sus parámetros deben quedar congelados, pero el grafo hacia el embedding debe seguir activo.

El diseño define pérdidas acústicas/adversariales, preparación aislada de features, prueba de gradientes de un solo paso, protocolo de entrenamiento, criterios de evaluación y barreras de autorización. Se deja explícito que no se debe inventar una pérdida de identidad ni ejecutar el trainer oficial sin adaptarlo.

**Resultado de esta fase:** el camino técnico queda especificado con mayor precisión, pero el bucle ejecutable sigue pendiente. No se descargó el checkpoint, no se procesaron los WAV, no se entrenó y no existe todavía un adaptador Lynox final.

## 24. Guardas verificables para el paso de adaptación (2026-12-01)

Se añadieron `tools/embedding_step_guard.py` y `tests/test_embedding_step_guard.py` para reforzar la futura prueba real de forward/backward.

Las guardas permiten comprobar alrededor de un paso de optimizador que:
- la fila de embedding objetivo recibió gradiente finito y no nulo;
- las demás filas de `emb_g.weight` no recibieron gradiente;
- ningún otro parámetro recibió gradiente no nulo;
- después del paso, solo cambió la fila de embedding objetivo;
- cualquier cambio accidental en pesos congelados provoca un error.

Se incorporó la suite al job de CI que instala PyTorch CPU. Estas pruebas usan un modelo sintético pequeño: verifican la lógica de seguridad de las guardas, **no** demuestran todavía que el forward completo de MeloTTS propague un gradiente útil ni entrenan la voz.

**Siguiente integración:** envolver el forward real de `SynthesizerTrn` y sus pérdidas acústicas oficiales con estas guardas, después de tener los artefactos locales verificados y completar los gates humanos. No se ha iniciado entrenamiento.

## 25. Corrección de diagnóstico de guardas (2026-12-01)

La ejecución CI #28 reveló dos fallos en las pruebas de las guardas del paso de embedding. La investigación de logs mostró que la validación notificaba primero la ausencia de cambio en la fila objetivo, ocultando el error principal que la prueba había introducido deliberadamente: gradiente en una fila ajena o modificación de un peso congelado.

Se corrigió `tools/embedding_step_guard.py` para:
- comprobar primero gradientes en filas no objetivo;
- reportar cambios en filas ajenas o parámetros congelados antes de comprobar que la fila objetivo cambió;
- validar también la forma y el rango de la matriz de embedding antes de comparar filas.

El cambio no relaja ninguna regla: mantiene la exigencia de gradiente finito y no nulo en la fila destino, gradiente cero en las demás filas, y modificación exclusiva de la fila destino después del optimizador.

**CI:** la ejecución #28 continúa registrada como fallida porque corresponde al código anterior. Debe confirmarse una nueva ejecución posterior al commit `f677fe4` antes de marcar esta corrección como validada. La ejecución #27 sí había terminado correctamente, pero no incluía la versión más reciente de las guardas.

No se descargó el checkpoint, no se procesaron grabaciones, no se ejecutó el forward real de MeloTTS y no se inició entrenamiento.

## 26. Descargador verificado del modelo base (2026-12-01)

Se añadió `tools/download_melotts_base.py` para preparar localmente los artefactos oficiales de MeloTTS-Spanish sin depender de un servidor propio.

El script:
- descarga `checkpoint.pth` y `config.json` desde la revisión inmutable registrada en el experimento;
- transmite el checkpoint por bloques a un archivo temporal y lo publica de forma atómica;
- comprueba exactamente los 207,860,748 bytes y el SHA-256 fijado del checkpoint;
- valida los parámetros críticos del config español (44.1 kHz, 256 filas de hablante, ES:0, BERT desactivado y condición de hablante);
- calcula y registra el SHA-256 observado del config, todavía pendiente de fijar manualmente en el contrato del experimento;
- guarda el informe en el workspace y no accede al repositorio de audios.

Uso:

```bash
python tools/download_melotts_base.py
```

Destino predeterminado: `workspace/base/melotts_es/`. Se puede cambiar con `--output-dir`. La herramienta no instala dependencias, no carga el checkpoint, no construye el modelo y no inicia entrenamiento.

Se añadieron cinco pruebas para validar la descarga temporal/atómica, el rechazo de SHA incorrecto, el rechazo de tamaño incorrecto y la validación del config. La CI de estos cambios está en curso; no se declara aprobada hasta ver el resultado final.

**Siguiente paso técnico:** cuando el archivo descargado exista en el equipo local, ejecutar el preflight con PyTorch para inspeccionar `emb_g.weight` y fijar de forma revisada el SHA-256 del config. La descarga no elimina los bloqueos humanos: siguen pendientes la escucha de los diez WAV, la revisión audio-texto y la autorización expresa para entrenar.

## 27. Prueba de inferencia base y baseline de runtime (2026-12-01)

Se añadió `tools/smoke_test_melotts_base.py` para comprobar el runtime con el checkpoint español original antes de intentar adaptar la identidad.

La herramienta:
- verifica tamaño y SHA-256 del checkpoint, SHA-256 fijado del config y parámetros críticos de la configuración;
- carga MeloTTS desde rutas locales mediante `TTS(language="ES", device=..., use_hf=False, config_path=..., ckpt_path=...)`;
- sintetiza una frase de prueba con el hablante español base ID 0;
- inspecciona el WAV generado (frecuencia, canales, duración y SHA-256);
- mide carga, tiempo de síntesis y factor de tiempo real (RTF);
- registra explícitamente que no se usó audio de referencia, no se modificaron pesos y no se inició entrenamiento.

Comando:

```bash
python tools/smoke_test_melotts_base.py --checkpoint workspace/base/melotts_es/checkpoint.pth --config workspace/base/melotts_es/config.json --output-dir workspace/base_smoke_test --device cpu
```

Se añadió una prueba automatizada que usa un runtime simulado y verifica generación de WAV e informe. La ejecución real contra MeloTTS requiere que el modelo, el config y el runtime estén instalados localmente; no se ha afirmado que haya sido ejecutada.

También se creó `docs/LOCAL_RUNTIME_BASELINE.md` con una revisión del código MeloTTS fijada a `209145371cff8fc3bd60d7be902ea69cbdb7965a`, comandos reproducibles y restricciones de instalación. La documentación oficial consultada recomienda Docker para Windows/macOS y describe Ubuntu 20.04/Python 3.9 como entorno desarrollado y probado. No se declara compatibilidad nativa Windows ni WSL2.

**Importante:** esta prueba mide únicamente la voz española preentrenada del modelo base; no es el resultado de identidad Lynox. El siguiente paso depende de ejecutar la prueba local y revisar el RTF/resultado de audio. La escucha y autorización de las diez grabaciones continúan pendientes; el entrenamiento permanece bloqueado.

## 28. Protección de artefactos locales (2026-12-01)

Se añadió `.gitignore` para mantener fuera del repositorio:
- entornos Python y cachés;
- `workspace/`, `reports/`, pesos/checkpoints y archivos de entrenamiento;
- WAV, FLAC, MP3 y otros audios, incluidos los generados durante pruebas;
- descargas incompletas y temporales.

Esto evita que el checkpoint de aproximadamente 208 MB, audios de la voz y resultados de síntesis se suban por accidente a GitHub. Los únicos archivos de datos versionados siguen siendo manifiestos y metadata explícita del experimento, no los WAV privados.

## 29. CI final de la prueba de inferencia base (2026-12-01)

Se corrigieron los datos del runtime simulado que alimentan la prueba de integración y se ejecutó de nuevo la CI.

La ejecución **#36** (`46777806442`, commit `e4632ee`) terminó con resultado **success**:
- job `manifest-contract`: success;
- job `embedding-adapter-tests`: success.

La suite general ejecutó la nueva prueba de síntesis simulada, verificó el WAV de salida y el reporte. El job PyTorch volvió a validar el aislamiento del embedding y las guardas de actualización.

La CI no descarga el checkpoint real ni ejecuta MeloTTS: valida el código de preparación, contratos y harness con un runtime de prueba. La ejecución real del modelo base continúa pendiente en el equipo local.

## 30. Preflight del runtime antes de cargar el checkpoint (2026-12-01)

Se añadió `tools/verify_melotts_runtime.py` para revisar el entorno local antes de cargar el checkpoint:
- informa versión y plataforma de Python;
- comprueba que PyTorch puede importarse y registra CPU threads/CUDA/MPS disponibles;
- comprueba que existe `melo.api.TTS` y que su constructor expone `language`, `device`, `use_hf`, `config_path` y `ckpt_path`;
- verifica la firma de `tts_to_file` y que `soundfile` esté disponible;
- emite `RUNTIME_READY_FOR_BASE_SMOKE_TEST` o `RUNTIME_NOT_READY` con los motivos.

Uso:

```bash
python tools/verify_melotts_runtime.py --output reports/melotts_runtime_preflight.json
```

El chequeo es de solo lectura: no descarga el checkpoint, no abre WAV, no sintetiza ni entrena. Se añadieron pruebas de runtime ausente, API compatible y API incompatible. La CI general ejecuta estas pruebas mediante unittest discovery.

Este paso reduce el riesgo de intentar cargar el modelo de 208 MB con una instalación MeloTTS incompleta o incompatible. La compatibilidad efectiva del entorno local todavía debe comprobarse en el equipo.


## 31. Corrección del diagnóstico de compatibilidad MeloTTS (2026-12-02)

La ejecución CI #40 (`46786937383`) confirmó que la prueba de API incompatible fallaba porque el verificador devolvía el prefijo genérico `FAIL`, mientras que la prueba esperaba una clasificación explícita de incompatibilidad.

Se corrigió `tools/verify_melotts_runtime.py`:
- una firma de constructor o método que no coincide con el contrato requerido ahora se informa como `INCOMPATIBLE`;
- una dependencia/API que no puede importarse conserva la categoría `FAIL`;
- el estado general continúa siendo `RUNTIME_NOT_READY` en ambos casos;
- el preflight sigue siendo de solo lectura y no descarga pesos, accede a grabaciones, sintetiza ni entrena.

Cambio enviado a `main` en el commit `3f3ebf8cc90dc1948feff1599b6e6639a12b4c96`.

**Verificación CI:** ejecución #41 (`46868615881`) iniciada para este commit. Al redactar esta actualización todavía figura en cola; no se declara aprobada hasta consultar su resultado.

Este cambio corrige el diagnóstico y la prueba automatizada; no demuestra aún que MeloTTS se haya instalado ni que el checkpoint español haya sido cargado o sintetizado localmente.


## 32. CI completa aprobada tras la corrección del preflight (2026-12-02)

La ejecución **#42** (`46868706935`), sobre el commit `ddb75c9`, terminó con conclusión **success**.

- `manifest-contract`: success. Pasaron las pruebas del manifiesto, el contrato experimental y las tres pruebas del preflight del runtime.
- `embedding-adapter-tests`: success. Se instaló PyTorch CPU y pasaron las pruebas reales de aislamiento del embedding y guardas de gradiente/actualización.

La corrección finalizó con dos cambios:
- `tools/verify_melotts_runtime.py` ahora informa `INCOMPATIBLE` cuando la firma de la API no cumple el contrato y mantiene `FAIL` para dependencias/API no disponibles.
- `tests/test_verify_melotts_runtime.py` compara el diagnóstico sin distinguir mayúsculas y minúsculas.

**Alcance de esta aprobación:** CI valida el código, los contratos y las pruebas sintéticas del adaptador. No descarga ni carga el checkpoint MeloTTS real, no lee los diez WAV, no produce una voz Lynox y no autoriza entrenamiento.

Ejecución: https://github.com/anonymous-01-ghost/Lynox-spech/actions/runs/46868706935


## 33. Hoja local para revisión humana del dataset (2026-12-02)

Se añadió `tools/audio_review_sheet.py` y cinco pruebas en `tests/test_audio_review_sheet.py`.

La herramienta:
- genera una hoja CSV con los diez nombres, el split 6/4, SHA-256, duración y transcripción canónica;
- deja todos los estados inicialmente como PENDING;
- permite registrar calidad auditiva, coincidencia audio-texto y confirmación de revisión del propietario;
- valida que las columnas de metadatos, en especial la transcripción, permanezcan idénticas al manifiesto;
- produce un informe JSON sin conceder autorización de entrenamiento.

La revisión se realiza abriendo los WAV desde la carpeta del repositorio original. El script no abre, reproduce, copia, modifica ni sube ningún WAV. La hoja y el informe se guardan en `workspace/`, excluido de Git.

Comandos:

```bash
python tools/audio_review_sheet.py --create-template workspace/audio_review.csv
python tools/audio_review_sheet.py --validate workspace/audio_review.csv --output workspace/audio_review_report.json
```

Se añadió `docs/AUDIO_REVIEW_WORKFLOW.md` y se enlazó el procedimiento desde README.

**CI:** ejecución #43 (`46869220448`, commit `9a11582`) terminó con **success**:
- `manifest-contract`: success; 44 pruebas correctas, siete omitidas por ejecutarse en el job PyTorch separado.
- `embedding-adapter-tests`: success; PyTorch CPU instalado y las pruebas del adaptador/guardas pasaron.

**Estado después de esta fase:** ya existe el procedimiento verificable para escuchar y contrastar los diez audios, pero nadie ha rellenado ni aprobado la hoja todavía. La autorización de entrenamiento sigue desactivada y no se ha ejecutado entrenamiento.

Ejecución CI: https://github.com/anonymous-01-ghost/Lynox-spech/actions/runs/46869220448


## 34. El gate de entrenamiento ahora exige el informe de revisión humana (2026-12-02)

Se reforzó `tools/validate_experiment_contract.py`: en modo `--for-training` ya no basta con cambiar manualmente los estados de revisión del JSON del experimento. Ahora exige y valida el informe producido por `audio_review_sheet.py` (por defecto `workspace/audio_review_report.json`).

El gate verifica:
- que el informe corresponda al `dataset_id` del manifiesto;
- estado `APPROVED` y cobertura exacta de los diez registros;
- diez aprobados, cero pendientes y cero rechazados;
- confirmación de que los WAV no fueron modificados ni subidos;
- que el informe no se utilice como sustituto de la autorización de entrenamiento.

Se añadieron tres pruebas específicas:
- informe pendiente bloquea;
- informe aprobado no concede autorización;
- informe perteneciente a otro dataset bloquea.

Se actualizó `docs/AUDIO_REVIEW_WORKFLOW.md` y el README con el comando de comprobación:

```bash
python tools/validate_experiment_contract.py --for-training --audio-review-report workspace/audio_review_report.json
```

**CI:** ejecución #46 (`46894098861`, commit `5af8309`) terminó en **success**. El job de contrato ejecutó 47 pruebas correctamente (7 omitidas por corresponder al job PyTorch); el job PyTorch CPU también terminó correctamente.

**Estado:** la barrera es más estricta y verificable, pero sigue cerrada. El informe real de revisión humana todavía no existe, la autorización sigue desactivada y el hash del config MeloTTS aún no está fijado. No se ha iniciado entrenamiento ni se ha generado un adaptador de identidad.


## 35. El gate también exige inspección de los artefactos MeloTTS locales (2026-12-02)

Se amplió `tools/validate_experiment_contract.py` para que el modo `--for-training` exija dos evidencias locales independientes:

1. El informe de revisión humana de los diez audios.
2. El informe `PASS` de `tools/inspect_melotts_base.py`, generado tras inspeccionar el checkpoint y el config descargados.

El gate compara la revisión inmutable, SHA-256 del checkpoint y SHA-256 del config del informe de inspección contra los valores del experimento. También exige que el config esté fijado y coincida con el artefacto inspeccionado. Un informe ausente, fallido o con hashes/revisión diferentes mantiene el entrenamiento bloqueado.

Se añadieron dos pruebas:
- ausencia del informe de inspección local;
- SHA-256 de checkpoint distinto del fijado.

Se actualizaron README y `docs/AUDIO_REVIEW_WORKFLOW.md` con los dos comandos requeridos:

```bash
python tools/inspect_melotts_base.py --checkpoint workspace/base/melotts_es/checkpoint.pth --config workspace/base/melotts_es/config.json --output workspace/melotts_base_preflight.json
python tools/validate_experiment_contract.py --for-training --audio-review-report workspace/audio_review_report.json --base-preflight-report workspace/melotts_base_preflight.json
```

**CI:** ejecución #48 (`46894412770`, commit `6e4c771`) terminó en **success**. El job de contrato ejecutó 49 pruebas correctamente (7 omitidas por ejecutarse en el job PyTorch); el job de adaptador con PyTorch CPU también terminó correctamente.

**Estado actual:** el código del gate y sus pruebas están aprobados. La ejecución real del preflight sigue pendiente de descargar el modelo en el equipo local; el hash del config aún no está fijado. La revisión auditiva y la autorización continúan pendientes. No se ha entrenado ni exportado un modelo Lynox.



## 36. Secuencia local de preflight corregida (2026-12-02)

Se revisó la compatibilidad entre los comandos documentados y las rutas predeterminadas de los informes. Se corrigió `docs/LOCAL_RUNTIME_BASELINE.md` para que el informe de inspección del checkpoint se escriba en `workspace/melotts_base_preflight.json`, la misma ruta que consume el gate de entrenamiento por defecto.

También se incorporó el paso explícito de verificación del runtime antes de cargar el checkpoint:

```bash
python tools/verify_melotts_runtime.py --output workspace/melotts_runtime_preflight.json
```

La secuencia documentada ahora distingue descarga, fijación revisada del hash del config, inspección del checkpoint/config, verificación del runtime y síntesis base. Esto evita que los informes se guarden en `reports/` mientras el gate busca en `workspace/`.

**Alcance:** corrección documental; no se ejecutó ningún comando en el equipo local. No se descargó ni cargó el checkpoint, no se sintetizó audio y no se inició entrenamiento.

La misma alineación se aplicó al README: los informes de runtime y de inspección se guardan ahora bajo `workspace/`, y el comando de inspección usa las rutas reales del checkpoint y config descargados.
