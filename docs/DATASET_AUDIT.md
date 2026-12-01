# Auditoría inicial del dataset — Lynox-spech

**Fecha:** 2026-12-01  
**Fuente consultada:** `anonymous-01-ghost/LYKENOX-Voice-Engine`, rama `master`  
**Modo:** solo lectura. No se modificó el repositorio original ni sus grabaciones.

## 1. Ubicación exacta y contenido

Carpeta indicada:

`datasets/lykenox/identity_voice/recording_v2/nuevos_audios/`

En el nivel raíz se encontraron exactamente diez archivos WAV: `rec_01.wav` a `rec_10.wav`. También existe una subcarpeta `continuacion_20261016/`; su contenido no forma parte de los diez WAV raíz y no se incorpora a este conjunto.

Se compararon los diez elementos raíz con los archivos de:

`datasets/lykenox/identity_voice/recording_v2/batches/recapture_20261015_text_v2_20261017/raw/`

Los diez nombres, tamaños y Git blob SHA coinciden uno a uno entre ambas ubicaciones. Esto acredita que GitHub registra los mismos objetos binarios en ambas rutas; no equivale a recalcular SHA-256 de los bytes WAV descargados.

## 2. Inventario

| Archivo | Tamaño (bytes) | Duración declarada (s) | Split |
|---|---:|---:|---|
| rec_01.wav | 836,862 | 5.811229 | VAL |
| rec_02.wav | 991,538 | 6.885375 | TRAIN |
| rec_03.wav | 766,028 | 5.319333 | VAL |
| rec_04.wav | 822,140 | 5.709000 | TRAIN |
| rec_05.wav | 951,336 | 6.606187 | TRAIN |
| rec_06.wav | 954,554 | 6.628542 | TRAIN |
| rec_07.wav | 2,279,498 | 15.829542 | TRAIN |
| rec_08.wav | 3,036,122 | 21.083875 | TRAIN |
| rec_09.wav | 327,104 | 2.271250 | VAL |
| rec_10.wav | 2,969,426 | 20.620708 | VAL |

**Duración total declarada:** 96.765041 segundos (aprox. 1 min 37 s).  
**TRAIN:** 62.742521 segundos.  
**VAL:** 34.022520 segundos.

Las duraciones se tomaron del manifiesto; no se midieron directamente decodificando los WAV.

## 3. Manifiesto y transcripciones

El manifiesto principal de `recapture_20261015_text_v2_20261017` contiene diez filas, seis TRAIN y cuatro VAL. Los estados de transcripción aparecen como `CONFIRMED_BY_OWNER` o `CORRECTED_BY_OWNER_REQUEST`.

Sin embargo, los diez registros tienen `auditory_status=PENDING_REVIEW`. El estado del lote declara `training_authorized=false` y `production_approved=false`.

También existe un `provenance/source_manifest.csv` con variantes textuales anteriores en algunas frases (por ejemplo, diferencias en rec_01, rec_06, rec_07 y rec_08). No se deben combinar manifiestos ni elegir variantes por intuición. Para cualquier experimento habrá que establecer un manifiesto canónico, resolver esas diferencias contra las transcripciones corregidas y confirmar la revisión auditiva correspondiente.

El archivo `correspondencia_propuesta.json` marca los diez registros como `PENDING_HUMAN_REVIEW`; sus transcripciones automáticas no sustituyen las transcripciones corregidas por el propietario.

## 4. Limitación crítica de volumen

El conjunto suma aproximadamente 97 segundos de voz, de los cuales unos 63 segundos son TRAIN. Es un conjunto extremadamente pequeño para el fine-tuning convencional de un modelo TTS completo.

No se debe prometer que diez grabaciones bastarán para adaptar con estabilidad los pesos de un TTS. El resultado dependerá de la arquitectura, del método de adaptación, de la calidad real de las tomas y de la capacidad del modelo base para aprender una identidad vocal con pocos ejemplos.

La estrategia de investigación debe priorizar una adaptación acotada de parámetros (por ejemplo, un mecanismo de speaker-ID/adapter entrenable si el modelo lo soporta) y medir sobreajuste. Esto sigue siendo adaptación del modelo; no se debe sustituir por un flujo de referencia de audio en cada inferencia.

## 5. Lo que esta auditoría NO confirma

- No se ha escuchado ni evaluado perceptualmente ningún WAV.
- No se ha decodificado el audio para verificar sample rate, canales, clipping, silencios o calidad.
- No se ha recalculado SHA-256 sobre los bytes WAV; solo se cotejaron los Git blob SHA y tamaños entre rutas.
- No se ha determinado por escucha si las diez grabaciones corresponden a una única identidad vocal.
- No se ha aprobado el dataset para entrenamiento en Lynox-spech.
- No se ha transferido ningún WAV al repositorio nuevo.

## 6. Decisión de auditoría

**Resultado: APTO PARA INVESTIGACIÓN DE MODELOS; NO APROBADO PARA ENTRENAMIENTO.**

Se puede continuar la evaluación documental de modelos TTS y métodos de adaptación. Antes de entrenar, hace falta completar revisión auditiva, verificar hashes reales de los archivos, fijar transcripciones canónicas y determinar las identidades vocales.

## 7. Fuentes internas consultadas

- `lykenox_voice_engine/training/recording_source_policy.py`
- `datasets/lykenox/identity_voice/recording_v2/batches/recapture_20261015_text_v2_20261017/manifest.csv`
- `datasets/lykenox/identity_voice/recording_v2/batches/recapture_20261015_text_v2_20261017/provenance/source_manifest.csv`
- `datasets/lykenox/identity_voice/recording_v2/batches/recapture_20261015_text_v2_20261017/state.json`
- `datasets/lykenox/identity_voice/recording_v2/nuevos_audios/correspondencia_propuesta.json`
- `README.md` y `PROJECT_STATUS_AND_NEXT_STEPS.md`

El repositorio original permanece sin cambios.


## 8. Manifiesto canónico de Lynox-spech

Se creó `data/manifests/approved_recordings.json` en el repositorio nuevo como snapshot de metadata. Contiene exactamente los diez nombres, transcripciones confirmadas por el propietario, split 6 TRAIN / 4 VAL, formato reportado PCM_24/48 kHz/mono, duraciones y SHA-256 registrados en `revision_tecnica.json` del repositorio original.

La suma de duraciones redondeadas del manifiesto es 96.765 s (TRAIN 62.743 s; VAL 34.022 s). Los valores fuente de mayor precisión aparecen en la tabla de inventario de esta auditoría.

Se añadió `tools/validate_dataset_manifest.py` para contrastar los hashes y metadatos con los WAV originales en un checkout local. Hasta ejecutar esa herramienta, los hashes se consideran valores declarados por la inspección técnica del proyecto fuente, no una verificación binaria independiente realizada en Lynox-spech.

Se añadieron pruebas de contrato en `tests/test_manifest_contract.py` para evitar que cambios posteriores reduzcan el conjunto, alteren el split o abran accidentalmente las barreras de autorización.

**Aclaración de estado:** el manifiesto registra las transcripciones como confirmadas por el propietario, pero conserva `auditory_quality_status=PENDING_REVIEW`, `training_authorized=false` y `production_approved=false`. La metadata no acredita que los audios se hayan escuchado ni que pertenezcan a una sola identidad vocal.
