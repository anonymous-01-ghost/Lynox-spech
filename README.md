# Lynox-spech

Proyecto de investigación y desarrollo para obtener un **modelo TTS adaptado a una identidad vocal propia** a partir de un modelo preentrenado.

## Objetivo

El resultado buscado es un modelo con parámetros adaptados que pueda generar texto nuevo sin recibir un WAV de referencia en cada inferencia. El proyecto no entrena un TTS completo desde cero y no se plantea como clonación bajo demanda.

## Estado actual

- Auditoría documental inicial de los diez audios de referencia.
- Manifiesto con diez grabaciones: 6 TRAIN y 4 VAL.
- Validadores locales de hashes/metadatos y pruebas de contrato.
- CI del manifiesto ejecutada correctamente.
- Comparación técnica inicial de StyleTTS2 y Kokoro.
- **Sin modelo base seleccionado, sin entrenamiento y sin checkpoint Lynox-spech.**

Consulta:
- [Plan de desarrollo](docs/PLAN.md)
- [Avances](docs/AVANCES.md)
- [Auditoría del dataset](docs/DATASET_AUDIT.md)
- [Reconciliación de transcripciones](docs/TRANSCRIPT_RECONCILIATION.md)
- [Investigación de modelos](docs/MODEL_RESEARCH.md)
- [Decisión técnica de modelos](docs/MODEL_SELECTION.md)

## Dataset

El manifiesto referencia exactamente los archivos `rec_01.wav` a `rec_10.wav` del repositorio original `LYKENOX-Voice-Engine`.

Los WAV no se copian a este repositorio. Los originales permanecen intactos en su repositorio de origen. No se deben añadir otras grabaciones, variantes procesadas o audios históricos al conjunto aprobado.

**Importante:** el conjunto tiene aproximadamente 96.765 segundos en total y 62.743 segundos TRAIN. La revisión auditiva, la verificación binaria local y la autorización de entrenamiento siguen pendientes. No entrenar hasta completar esas barreras.

## Verificación local

Desde la raíz de este repositorio, con una copia local del repositorio original disponible:

```bash
python tools/validate_dataset_manifest.py --help
python tools/audit_source_dataset.py --help
python -m unittest discover -s tests -v
```

Los argumentos concretos de los scripts pueden consultarse con `--help`. La auditoría es de solo lectura: no modifica ni copia los WAV.

## Principios técnicos

1. Mantener separados modelo base, parámetros adaptados, artefacto exportado y runtime.
2. Entrenar solo con TRAIN; VAL se reserva para evaluación.
3. No confundir un voice embedding/perfil de referencia con un modelo realmente adaptado.
4. No declarar éxito por generar un WAV: medir inteligibilidad, naturalidad, consistencia de identidad y generalización.
5. Evaluar inferencia local y Android por separado; no empaquetar herramientas de entrenamiento en una APK.
6. Registrar licencias de código, pesos, dependencias y artefactos derivados antes de distribuir.
