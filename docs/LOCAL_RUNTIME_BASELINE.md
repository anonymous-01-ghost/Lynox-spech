# Runtime local de MeloTTS-Spanish

**Estado: referencia fijada; entorno local aún no instalado ni probado.**

## Separación de componentes

- **Modelo base:** artefactos checkpoint.pth y config.json de myshell-ai/MeloTTS-Spanish, fijados por revisión y hashes en el experimento.
- **Runtime de síntesis:** código MeloTTS que carga esos artefactos y ejecuta TTS.tts_to_file.
- **Adaptador Lynox:** vector persistente de la fila de hablante objetivo que se integrará después de una prueba de viabilidad real.
- **Herramientas de entrenamiento:** permanecen en este proyecto y no se deben incluir en una APK de Android.

## Código upstream fijado

Repositorio oficial: https://github.com/myshell-ai/MeloTTS

Revisión de código inspeccionada: 209145371cff8fc3bd60d7be902ea69cbdb7965a (commit del 24-12-2024).

En esa revisión se verificó que la API melo.api.TTS admite config_path y ckpt_path, junto con use_hf=False, para cargar artefactos locales sin descargar otro checkpoint durante la inicialización. La inferencia se realiza mediante tts_to_file(text, speaker_id, output_path, ...).

Para reproducir esa versión:

```bash
git clone https://github.com/myshell-ai/MeloTTS.git
cd MeloTTS
git checkout 209145371cff8fc3bd60d7be902ea69cbdb7965a
```

No instalar dentro del Python global ni del entorno que usa Android Studio. El upstream documenta Ubuntu 20.04 y Python 3.9 como entorno desarrollado/probado; para Windows/macOS recomienda Docker por problemas de compatibilidad. No se ha certificado aquí una instalación nativa de Windows ni WSL2.

**Detalle de instalación:** el setup.py de esa revisión llama a python -m unidic download desde sus hooks de instalación. Hay que tenerlo en cuenta antes de instalar porque puede desencadenar otra descarga de datos, aunque la configuración de la voz española indique disable_bert=true.

## Procedimiento de validación local

1. Descargar los artefactos fijados desde la raíz de Lynox-spech:

```bash
python tools/download_melotts_base.py
```

2. Revisar workspace/base/melotts_es/download_report.json. Copiar el SHA-256 observado del config a base_model.config_sha256 dentro de experiments/melotts_es_speaker_embedding_poc.json después de confirmar la revisión de origen.

3. Ejecutar el preflight de pesos/config:

```bash
python tools/inspect_melotts_base.py --checkpoint workspace/base/melotts_es/checkpoint.pth --config workspace/base/melotts_es/config.json --output workspace/melotts_base_preflight.json
```

4. Instalar el runtime en un entorno aislado con la revisión indicada arriba. Después, desde la raíz de Lynox-spech, ejecutar la prueba de síntesis base:

```bash
python tools/smoke_test_melotts_base.py --checkpoint workspace/base/melotts_es/checkpoint.pth --config workspace/base/melotts_es/config.json --output-dir workspace/base_smoke_test --device cpu
```

La prueba debe generar base_es_smoke_test.wav y base_smoke_test_report.json. El reporte mide carga, inferencia, duración de audio y factor de tiempo real (RTF). Usa solo el hablante español preentrenado ID 0; **no es todavía la voz objetivo**.

## Qué demuestra y qué no

Un resultado BASE_MODEL_INFERENCE_OK demuestra que el runtime puede cargar la pareja de artefactos fijada y sintetizar texto de prueba sin un WAV de referencia. No demuestra adaptación de identidad, calidad equivalente a Google TTS, ni que el entrenamiento vaya a funcionar.

El model card oficial describe la inferencia CPU como viable en tiempo real, pero el RTF real depende del procesador y del entorno local. Debe medirse en el equipo, no asumirse.

La suite de CI de Lynox-spech usa PyTorch CPU para probar utilidades y guardas sintéticas. Eso **no** equivale a ejecutar MeloTTS ni valida la compatibilidad completa del runtime.

## Bloqueos vigentes

- No hay instalación local del runtime verificada todavía.
- No hay descarga local del checkpoint verificada todavía.
- Falta fijar el SHA-256 del config en el contrato.
- La revisión auditiva y la correspondencia audio-texto de los diez WAV siguen pendientes.
- training_authorized=false: no iniciar entrenamiento ni exportar un adaptador final.

## Fuentes oficiales

- Instalación MeloTTS: https://github.com/myshell-ai/MeloTTS/blob/209145371cff8fc3bd60d7be902ea69cbdb7965a/docs/install.md
- API local MeloTTS: https://github.com/myshell-ai/MeloTTS/blob/209145371cff8fc3bd60d7be902ea69cbdb7965a/melo/api.py
- Model card español: https://huggingface.co/myshell-ai/MeloTTS-Spanish
