# Lynox-spech

Proyecto de investigación y desarrollo para obtener un **modelo TTS adaptado a una identidad vocal propia** a partir de un modelo preentrenado.

## Objetivo

El resultado buscado es un modelo con parámetros adaptados que pueda generar texto nuevo sin recibir un WAV de referencia en cada inferencia. El proyecto no entrena un TTS completo desde cero y no se plantea como clonación bajo demanda.

## Estado actual

- Auditoría documental inicial de los diez audios de referencia.
- Manifiesto con diez grabaciones: 6 TRAIN y 4 VAL.
- Validadores locales de hashes/metadatos y pruebas de contrato.
- CI del manifiesto ejecutada correctamente.
- Comparación técnica de StyleTTS2, Kokoro y MeloTTS-Spanish.
- Prueba de concepto diseñada: adaptación de un embedding persistente de hablante en MeloTTS-Spanish, con el resto del modelo congelado.
- Exportador de metadata que preserva el split 6 TRAIN / 4 VAL y verifica hashes de los WAV.
- Gate automatizado que bloquea entrenamiento mientras falten permisos, revisiones y hashes del modelo base.
- **MeloTTS-Spanish es candidato de investigación, no modelo aprobado; todavía no hay entrenamiento ni checkpoint Lynox-spech.**

Consulta:
- [Plan de desarrollo](docs/PLAN.md)
- [Avances](docs/AVANCES.md)
- [Auditoría del dataset](docs/DATASET_AUDIT.md)
- [Reconciliación de transcripciones](docs/TRANSCRIPT_RECONCILIATION.md)
- [Investigación de modelos](docs/MODEL_RESEARCH.md)
- [Decisión técnica de modelos](docs/MODEL_SELECTION.md)
- [Diseño del entrenamiento del adaptador](docs/ADAPTER_TRAINING_DESIGN.md)
- [Auditoría del grafo de entrenamiento MeloTTS](docs/MELOTTS_TRAINING_GRAPH_AUDIT.md)
- [Baseline del runtime local MeloTTS](docs/LOCAL_RUNTIME_BASELINE.md)
- [Experimento de embedding MeloTTS](experiments/melotts_es_speaker_embedding_poc.json)
- [Frases de evaluación no vistas](evaluation/prompts_es_unseen.json)


### Descarga y verificación del modelo base

El descargador obtiene el checkpoint y el config desde la revisión inmutable fijada en el experimento. El checkpoint se acepta únicamente si coinciden su tamaño y SHA-256 publicados; el config se valida por sus parámetros críticos y se calcula su hash local.

```bash
python tools/download_melotts_base.py
```

La salida predeterminada es `workspace/base/melotts_es/`. El proceso descarga aproximadamente 208 MB, no lee los WAV y no inicia entrenamiento. Revisa `download_report.json` y copia el SHA-256 observado de `config.json` a `base_model.config_sha256` del experimento solo después de confirmar que corresponde a la revisión fijada.

Antes de cargar los 208 MB del checkpoint, comprueba el entorno Python y la API MeloTTS:

```bash
python tools/verify_melotts_runtime.py --output workspace/melotts_runtime_preflight.json
```

El comando no descarga pesos ni usa grabaciones. Solo si informa `RUNTIME_READY_FOR_BASE_SMOKE_TEST` se continúa con la síntesis.

Después de instalar el runtime oficial en una versión fijada y completar el preflight, se puede comprobar la síntesis base en CPU:

```bash
python tools/smoke_test_melotts_base.py --checkpoint workspace/base/melotts_es/checkpoint.pth --config workspace/base/melotts_es/config.json --output-dir workspace/base_smoke_test --device cpu
```

Esta prueba usa la voz española preentrenada (ID 0), no la identidad objetivo. Genera un WAV de prueba y mide carga, síntesis y RTF. No usa grabaciones propias ni modifica pesos.

### Verificación del checkpoint y evaluación pareada

Después de descargar `checkpoint.pth` y `config.json` desde la revisión fijada en el experimento:

```bash
python tools/inspect_melotts_base.py --checkpoint workspace/base/melotts_es/checkpoint.pth --config workspace/base/melotts_es/config.json --output workspace/melotts_base_preflight.json
```

El primer resultado calcula el SHA-256 real del config. Copia ese valor en `base_model.config_sha256` del archivo del experimento y vuelve a ejecutar el preflight. Solo entonces el contrato podrá validar la pareja exacta de artefactos.

Cuando exista un adaptador entrenado y compatible, la comparación base/adaptador sobre ocho frases no vistas se ejecuta con:

```bash
python tools/synthesize_with_adapter.py --checkpoint RUTA/checkpoint.pth --config RUTA/config.json --adapter RUTA/lynox_speaker_adapter.pt --output-dir workspace/paired_eval
```


## Dataset

El manifiesto referencia exactamente los archivos `rec_01.wav` a `rec_10.wav` del repositorio original `LYKENOX-Voice-Engine`.

Los WAV no se copian a este repositorio. Los originales permanecen intactos en su repositorio de origen. No se deben añadir otras grabaciones, variantes procesadas o audios históricos al conjunto aprobado.

**Importante:** el conjunto tiene aproximadamente 96.765 segundos en total y 62.743 segundos TRAIN. La revisión auditiva, la verificación binaria local y la autorización de entrenamiento siguen pendientes. No entrenar hasta completar esas barreras.

## Verificación local

Desde la raíz de este repositorio, con una copia local del repositorio original disponible:

```bash
python tools/validate_dataset_manifest.py --help
python tools/audit_source_dataset.py --help
python tools/validate_experiment_contract.py
python -m unittest discover -s tests -v
```

### Revisión auditiva y de transcripciones

La hoja de revisión se crea localmente y conserva los diez registros del manifiesto. Escucha los WAV directamente desde el repositorio original; el script no los abre, copia ni modifica. Instrucciones: [flujo de revisión humana](docs/AUDIO_REVIEW_WORKFLOW.md).

~~~bash
python tools/audio_review_sheet.py --create-template workspace/audio_review.csv
python tools/audio_review_sheet.py --validate workspace/audio_review.csv --output workspace/audio_review_report.json
~~~

El informe no concede autorización de entrenamiento. La autorización expresa y el preflight del modelo siguen siendo controles independientes.

Para preparar listas de metadata de MeloTTS, preservando el split original y verificando hashes:

```bash
python tools/prepare_melotts_metadata.py "RUTA/LYKENOX-Voice-Engine/datasets/lykenox/identity_voice/recording_v2/nuevos_audios" --output-dir workspace/melotts_es
```

Para comprobar el contrato del experimento en modo de entrenamiento, el gate consume el informe de revisión humana (por defecto `workspace/audio_review_report.json`):

```bash
python tools/inspect_melotts_base.py --checkpoint workspace/base/melotts_es/checkpoint.pth --config workspace/base/melotts_es/config.json --output workspace/melotts_base_preflight.json
python tools/validate_experiment_contract.py --for-training --audio-review-report workspace/audio_review_report.json --base-preflight-report workspace/melotts_base_preflight.json
```

La revisión APPROVED no concede autorización: el comando debe seguir bloqueado mientras no estén aprobados por separado el permiso expreso, los hashes del checkpoint/config y las demás condiciones. Los argumentos pueden consultarse con `--help`. Las herramientas de auditoría y exportación son de solo lectura sobre los WAV; los metadatos de salida se guardan en el workspace.

## Principios técnicos

1. Mantener separados modelo base, parámetros adaptados, artefacto exportado y runtime.
2. Entrenar solo con TRAIN; VAL se reserva para evaluación.
3. No confundir un voice embedding/perfil de referencia con un modelo realmente adaptado.
4. No declarar éxito por generar un WAV: medir inteligibilidad, naturalidad, consistencia de identidad y generalización.
5. Evaluar inferencia local y Android por separado; no empaquetar herramientas de entrenamiento en una APK.
6. Registrar licencias de código, pesos, dependencias y artefactos derivados antes de distribuir.
