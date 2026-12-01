# Decisión técnica de modelos — Lynox-spech

**Fecha:** 2026-12-01  
**Estado:** evaluación comparativa; modelo final aún no seleccionado.

## 1. Decisión ejecutiva

No se autoriza todavía el fine-tuning del dataset actual ni se declara un modelo ganador.

La investigación confirma dos rutas con ventajas distintas:

- **StyleTTS2 con checkpoint/base orientado a español:** mejor punto de partida documental para estudiar adaptación TTS en español. Su receta oficial de fine-tuning, sin embargo, usa alrededor de una hora de audio y 50 epochs. Nuestro TRAIN tiene solo 62.743 segundos (aprox. 1.05 minutos), por lo que esa receta no se puede trasladar directamente.
- **Kokoro-82M:** interesante por tamaño y por existir runtimes offline, incluido sherpa-onnx con soporte Android. La existencia de un runtime Android no demuestra que un voicepack personalizado entrenado con nuestros datos pueda exportarse y cargarse allí. Las voces españolas publicadas tampoco son nuestra identidad vocal.

**Conclusión:** StyleTTS2 queda como candidato principal para investigar adaptación en español; Kokoro queda como candidato de despliegue/contraste. Ninguno queda seleccionado para producción ni se inicia entrenamiento.

## 2. Matriz de decisión

| Criterio | StyleTTS2 | Kokoro-82M |
|---|---|---|
| Español | Hay checkpoint/experimentos publicados para español | Hay voces y frontend español; calidad y cobertura dependen de la voz/datos |
| Adaptación real de parámetros | Fine-tuning documentado | Hay receta comunitaria single-speaker que produce checkpoint y voicepack |
| Identidad fija sin WAV de referencia en cada inferencia | Posible mediante fine-tuning; debe probarse | Posible mediante voicepack; debe probarse con el artefacto personalizado |
| Evidencia con ~63 s TRAIN | No encontrada | No encontrada |
| Ruta Android local | No validada en este proyecto | sherpa-onnx ofrece TTS offline Android; compatibilidad con voicepack personalizado pendiente |
| Riesgo principal | Datos insuficientes y coste de entrenamiento | Transferencia de identidad, frontend español y exportación personalizada |
| Estado | Candidato principal de investigación | Candidato secundario / ruta runtime |

## 3. Evidencia y límites

### StyleTTS2

El README oficial describe un ejemplo de fine-tuning con aproximadamente una hora de audio, alrededor de 1,000 muestras y 50 epochs. El ejemplo publicado requirió cuatro NVIDIA A100 durante unas cuatro horas. Es una referencia de receta, no un mínimo universal; aun así, nuestro TRAIN es unas 57 veces menor en duración.

La publicación española de BSC-LT incluye experimentos de fine-tuning desde otros checkpoints. Es evidencia de que existe una ruta técnica hacia español, no evidencia de que 63 segundos basten para aprender una identidad nueva.

### Kokoro-82M

Kokoro dispone de voces españolas y de implementaciones de inferencia offline. sherpa-onnx documenta un runtime TTS offline para Kokoro y otras familias. Eso permite considerar una arquitectura local, pero el soporte de inferencia del modelo oficial no certifica automáticamente un voicepack adaptado externamente.

La receta de fine-tuning localizada es comunitaria y no acredita resultados con español latinoamericano ni con un minuto de audio. Debe verificarse el contrato exacto del voicepack, qué parámetros contiene y si la exportación se puede convertir sin perder la identidad aprendida.

### XTTS-v2

No se adopta como arquitectura objetivo: el flujo destacado depende de audio de referencia para la generación y no satisface el requisito de este proyecto de cargar un modelo de identidad adaptado y generar texto nuevo sin proporcionar una referencia en cada solicitud.

## 4. Estrategia experimental propuesta

La siguiente fase será un experimento de viabilidad, no un entrenamiento de producción.

1. Completar revisión auditiva de los diez WAV y confirmar que representan la identidad que se pretende modelar.
2. Ejecutar la auditoría local de integridad, duración, sample rate, canales, clipping y silencios.
3. Confirmar que las transcripciones canónicas coinciden con cada WAV. No corregirlas automáticamente.
4. Preparar una línea base del candidato con pesos originales, usando frases de evaluación separadas.
5. Verificar en la arquitectura elegida qué parámetros son realmente entrenables para fijar la identidad vocal.
6. Diseñar una prueba pequeña de adaptación con TRAIN únicamente. VAL no actualiza pesos.
7. Comparar modelo base y adaptado con las mismas frases, incluyendo frases que no estén en TRAIN.
8. Comprobar que el modelo adaptado sintetiza sin audio de referencia en la llamada de inferencia.
9. Solo después investigar exportación a ONNX/runtime local y medir Android.

## 5. Criterios para continuar o detener

Un experimento no se considera exitoso por producir un WAV.

Debe demostrar simultáneamente:

- identidad vocal reconocible y consistente entre frases;
- pronunciación española inteligible;
- mejora perceptual respecto al modelo base en la identidad objetivo;
- generalización a texto no visto, sin memorizar las diez transcripciones;
- ausencia de dependencia de un WAV de referencia durante inferencia;
- artefacto de modelo reproducible, con hashes y configuración;
- ruta de runtime local técnicamente viable.

Detener o replantear si el modelo memoriza frases, degrada pronunciación, no retiene identidad o solo funciona al recibir audio de referencia.

Si el conjunto actual no alcanza el umbral, no se deben forzar epochs ni usar VAL para entrenar. Se documentará la cantidad y diversidad de datos adicionales autorizados que harían falta.

## 6. Separación de componentes

La arquitectura debe mantener separados:

- **Base TTS:** pesos preentrenados y frontend de español.
- **Adaptación Lynox:** parámetros aprendidos para la identidad vocal.
- **Artefacto exportado:** pesos/adaptadores y metadatos versionados.
- **Runtime:** librería local que carga el artefacto y sintetiza.
- **Aplicación Android:** cliente opcional, sin incluir herramientas de entrenamiento.

La meta es no depender de un servidor de síntesis permanente. El entrenamiento puede hacerse en PC; la inferencia local y su tamaño se validarán después. No se integrará el stack de entrenamiento completo en la APK.

## 7. Condiciones de autorización

En el estado actual:

- dataset: 10 WAV, 6 TRAIN / 4 VAL;
- revisión auditiva: pendiente;
- verificación local de bytes y hashes: pendiente;
- identidades vocales: pendiente de confirmar;
- autorización de entrenamiento: no concedida en el estado fuente;
- producción: no aprobada.

Por tanto, esta decisión no cambia las barreras del manifiesto y no autoriza entrenamiento.

## 8. Fuentes técnicas

- StyleTTS2, receta oficial de fine-tuning: https://github.com/yl4579/StyleTTS2
- Checkpoint y experimentos españoles BSC-LT: https://huggingface.co/BSC-LT/styletts2-spanish-multispeaker
- Kokoro, voces y documentación: https://huggingface.co/hexgrad/Kokoro-82M
- sherpa-onnx, TTS offline y configuración Kokoro: https://k2-fsa.github.io/sherpa/onnx/c-api/html/tts.html
- Demostración Android offline basada en sherpa-onnx: https://github.com/icommori/sherpa_tts_android_demo

Los repositorios comunitarios y demostraciones sirven como evidencia de investigación; no se consideran garantía de calidad, compatibilidad ni licencia de un artefacto personalizado.


## 9. Revisión ampliada y nuevo candidato prioritario de prueba (2026-12-01)

La revisión directa del código oficial y del checkpoint español de MeloTTS cambia el orden de investigación:

**Primera prueba propuesta: MeloTTS-Spanish, adaptando solo un embedding persistente de hablante.**

Datos verificables del checkpoint publicado:
- 44.1 kHz y `disable_bert=true`;
- encoder condicionado por hablante;
- capacidad configurada para 256 IDs, con el mapa español publicado `ES:0`;
- el repositorio oficial documenta inferencia CPU y licencia MIT;
- el repositorio incluye un trainer VITS2, aunque su receta predeterminada utiliza checkpoints genéricos y no es una adaptación lista para usar del checkpoint español específico.

La hipótesis experimental es copiar el embedding conocido `ES:0` a una fila nueva y entrenar solo esa fila con TRAIN, congelando el resto de los parámetros. Se obtendría un parámetro de identidad almacenado en el checkpoint, no un WAV de referencia requerido por solicitud. **Esto es una hipótesis de prueba, no una capacidad demostrada con nuestros audios.**

Antes de implementarlo como entrenamiento se debe construir un trainer acotado que:
1. inicialice desde el checkpoint español exacto;
2. actualice solamente el embedding de destino;
3. mantenga los seis audios TRAIN y los cuatro VAL sin división aleatoria;
4. almacene todos los derivados fuera de los archivos originales;
5. evalúe frases no vistas y comparación contra el checkpoint base.

Se añadió el contrato de experimento `experiments/melotts_es_speaker_embedding_poc.json` y el validador `tools/validate_experiment_contract.py`. El validador permite comprobar el diseño, pero su modo `--for-training` debe fallar mientras falte autorización, revisión auditiva, revisión de transcripciones o hashes inmutables de checkpoint/config.

**Orden actual:** MeloTTS-Spanish para primera prueba de identidad persistente; StyleTTS2 como alternativa de fine-tuning; Kokoro como línea secundaria de evaluación de runtime. No hay selección de producción ni entrenamiento iniciado.

Fuentes:
- https://github.com/myshell-ai/MeloTTS
- https://github.com/myshell-ai/MeloTTS/blob/main/docs/training.md
- https://github.com/myshell-ai/MeloTTS/blob/main/melo/preprocess_text.py
- https://github.com/myshell-ai/MeloTTS/blob/main/melo/train.py
- https://huggingface.co/myshell-ai/MeloTTS-Spanish
- https://huggingface.co/myshell-ai/MeloTTS-Spanish/resolve/main/config.json


## 10. Precisión de implementación MeloTTS (2026-12-01)

El punto real de identidad del modelo oficial es `SynthesizerTrn.emb_g.weight`. La prueba apunta a `emb_g.weight[1]`, inicializada desde la fila española `ES:0`. El código de aislamiento de parámetros ya existe, pero **no equivale a un trainer funcional**: el trainer VITS2 oficial combina pérdidas adversariales, feature matching, mel, duración y KL, y entrena discriminadores por separado. La adaptación requiere integrar ese objetivo de forma controlada y comprobar si el pequeño dataset puede sostenerlo.

La siguiente pieza de implementación debe ser el bucle de optimización y evaluación, no más cambios cosméticos al manifiesto. La prueba se mantiene sin ejecutar hasta que se cumplan las barreras de autorización y revisión.
