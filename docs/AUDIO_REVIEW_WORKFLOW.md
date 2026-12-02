# Revisión humana de los diez audios

Este procedimiento prepara y valida una hoja de revisión sin transferir los WAV al repositorio de trabajo.

## 1. Crear la hoja local

Desde la raíz del repositorio Lynox-spech:

~~~bash
python tools/audio_review_sheet.py --create-template workspace/audio_review.csv
~~~

La herramienta crea una fila por cada uno de los diez registros autorizados en el manifiesto. Incluye el nombre, split, SHA-256, duración y transcripción confirmada. Los campos de revisión empiezan en estado pendiente.

## 2. Escuchar y completar

Abre cada WAV directamente desde la carpeta original:

LYKENOX-Voice-Engine/datasets/lykenox/identity_voice/recording_v2/nuevos_audios/

No muevas, renombres, normalices, recortes ni reemplaces esos archivos. Completa la hoja CSV usando exactamente estos valores:

| Columna | Valores admitidos | Criterio |
|---|---|---|
| auditory_quality | APPROVED, REJECTED, PENDING | Calidad e identidad vocal aptas para evaluar |
| transcript_match | MATCH, MISMATCH, PENDING | El audio coincide con el texto de esa misma fila |
| owner_reviewed | YES, NO | La revisión humana fue realizada por el propietario |
| review_notes | Texto libre | Incidencias concretas, si existen |

No cambies las columnas de metadatos, especialmente la transcripción. El validador las compara literalmente con el manifiesto para evitar que la hoja modifique accidentalmente la fuente de verdad.

## 3. Validar y guardar el informe

~~~bash
python tools/audio_review_sheet.py --validate workspace/audio_review.csv --output workspace/audio_review_report.json
~~~

Resultados:
- APPROVED: los diez registros tienen revisión del propietario, calidad aprobada y texto coincidente.
- PENDING: faltan revisiones o hay filas todavía pendientes.
- REVIEW_REQUIRED: al menos un audio fue rechazado o no coincide con su transcripción.
- INVALID: hay metadatos alterados, filas duplicadas o valores no admitidos.

El comando devuelve código 0 únicamente con los diez registros aprobados; código 2 cuando la revisión sigue pendiente o requiere corrección; código 1 ante una hoja inválida.

## 4. Qué no hace esta herramienta

- No abre, reproduce, copia, modifica ni sube WAV.
- No concede permiso para entrenar.
- No sustituye la autorización expresa de entrenamiento.
- No demuestra calidad de síntesis ni compatibilidad del checkpoint MeloTTS.

El informe sirve como evidencia de revisión humana. La autorización de entrenamiento y el preflight de los artefactos del modelo siguen siendo barreras independientes.

## 5. Comprobar la barrera de entrenamiento

El contrato del experimento consume el informe JSON de revisión. La comprobación debe seguir bloqueada mientras falte autorización expresa, hashes fijados del modelo u otra condición:

~~~bash
python tools/inspect_melotts_base.py --checkpoint workspace/base/melotts_es/checkpoint.pth --config workspace/base/melotts_es/config.json --output workspace/melotts_base_preflight.json
python tools/validate_experiment_contract.py --for-training --audio-review-report workspace/audio_review_report.json --base-preflight-report workspace/melotts_base_preflight.json
~~~

Un informe APPROVED confirma únicamente que se completó la revisión humana de los diez registros. **No concede autorización de entrenamiento**. El contrato comprueba por separado la autorización del manifiesto y del experimento, el estado de revisión, los hashes inmutables del checkpoint y config, y la correspondencia del informe con el dataset.

