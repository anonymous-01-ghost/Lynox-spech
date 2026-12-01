# Investigación de modelos base y adaptación — Lynox-spech

**Fecha:** 2026-12-01  
**Estado:** exploración documental; no hay modelo seleccionado ni pruebas ejecutadas.

## 1. Criterios obligatorios

Un candidato solo continúa si permite:

1. Partir de pesos TTS preentrenados.
2. Adaptar parámetros del modelo con grabaciones y transcripciones propias.
3. Guardar un artefacto de modelo adaptado que sintetice texto sin exigir audio de referencia en cada inferencia.
4. Trabajar con frontend fonético y pronunciación de español.
5. Tener código, pesos y dependencias con licencias compatibles con el uso previsto.
6. Tener una ruta razonable de inferencia local; la compatibilidad Android se medirá por separado.

No son candidatos los sistemas cuyo único método de identidad sea pasar un WAV de referencia en cada generación.

## 2. Candidato de investigación A: StyleTTS2

### Evidencia encontrada

El repositorio de BSC-LT publica un checkpoint StyleTTS2 orientado a español, con licencia Apache-2.0 declarada. Su model card documenta una versión española entrenada desde cero y dos experimentos de fine-tuning para comparación: uno desde StyleTTS2-LibriTTS y otro desde Kokoro-82M. El modelo español principal se entrenó con 7.9 horas TRAIN y 0.2 horas VAL. La evaluación publicada reporta WER 0.197 para el modelo español principal, 0.204 para el fine-tuning desde LibriTTS y 0.390 para el fine-tuning desde Kokoro. Estos resultados son del experimento publicado, no una predicción para nuestro dataset.

### Lectura para Lynox-spech

- La arquitectura tiene una ruta demostrada de fine-tuning hacia español.
- El checkpoint BSC principal fue entrenado desde cero, por lo que no es por sí mismo el punto de partida correcto para cumplir nuestro requisito de no entrenar desde cero.
- La línea fine-tuned desde StyleTTS2-LibriTTS es la referencia más interesante para investigar, pero debemos localizar y verificar el checkpoint realmente disponible, la receta exacta, el frontend español y sus licencias.
- No se debe usar el modo de audio de referencia como sustituto de adaptación de parámetros.

**Estado:** candidato de investigación, no seleccionado.

Fuente: https://huggingface.co/BSC-LT/styletts2-spanish-multispeaker

## 3. Candidato de investigación B: Kokoro-82M

### Evidencia encontrada

Existe una receta comunitaria de fine-tuning de Kokoro-82M basada en el código de entrenamiento StyleTTS2. Documenta entrenamiento en dos etapas y exportación de un checkpoint `.pth` más un voicepack `.pt` para el runtime Kokoro. La guía describe una configuración single-speaker y no cubre modelos multi-speaker. Indica GPU NVIDIA de 10 GB o más como recomendación; el entrenamiento solo con CPU se considera no práctico en esa receta. El ejemplo descrito es alemán, no nuestro caso español.

### Lectura para Lynox-spech

- Es una ruta concreta para investigar adaptación single-speaker de un modelo preentrenado.
- Falta validar compatibilidad del frontend y fonemas para español latinoamericano.
- La evaluación BSC publicada del fine-tuning desde Kokoro hacia español fue claramente inferior a los otros modelos comparados (WER 0.390 frente a 0.197 del modelo español entrenado desde cero y 0.204 del fine-tuning desde LibriTTS). No se debe asumir que el procedimiento transferirá bien.
- El voicepack no debe confundirse automáticamente con un modelo completo; hay que documentar qué pesos se actualizan y qué artefacto contiene la identidad aprendida.

**Estado:** candidato secundario para estudio, no seleccionado.

Fuentes:
- https://github.com/manhcuong17072002/kokoro-finetune
- https://github.com/manhcuong17072002/kokoro-finetune/blob/main/docs/TRAINING_GUIDE.md
- https://huggingface.co/BSC-LT/styletts2-spanish-multispeaker

## 4. Fuera de alcance: XTTS-v2

La documentación de XTTS-v2 destaca la clonación de voz desde muestras de referencia y su licencia es Coqui Public Model License. No encaja con la definición de Lynox-spech y no se propone como base del proyecto.

Fuente: https://docs.coqui.ai/en/stable/models/xtts.html

## 5. Tamaño del dataset y riesgo de adaptación

El dataset aprobado contiene 96.765 segundos totales, pero solo 62.743 segundos TRAIN. La documentación de fine-tuning de Coqui advierte que el fine-tuning requiere dataset de calidad y menciona “un par de horas” como referencia para obtener resultados razonables con datasets pequeños. Nuestra duración de TRAIN es aproximadamente 1.05 minutos, muy por debajo de esa referencia.

Esto no demuestra que toda adaptación sea imposible, pero sí descarta prometer un fine-tuning convencional exitoso sin una prueba. La primera prueba, una vez que los datos estén auditivamente aprobados, debe ser acotada, con pocos parámetros entrenables, comparación contra el modelo base y control estricto de sobreajuste.

Fuente: https://github.com/coqui-ai/TTS/blob/dev/docs/source/finetuning.md

## 6. Decisión provisional

**No seleccionar aún un modelo.** La decisión queda bloqueada por:

- revisión auditiva pendiente de las diez grabaciones;
- necesidad de confirmar una única identidad vocal o separar identidades;
- duración de TRAIN extremadamente corta;
- falta de confirmación de checkpoint fine-tuned en español que cumpla inferencia sin referencia;
- falta de prueba de inferencia en hardware local.

## 7. Siguiente experimento documental/técnico

1. Completar validación auditiva y metadatos de los diez WAV.
2. Verificar el checkpoint y el pipeline español de StyleTTS2-LibriTTS fine-tuned.
3. Verificar Kokoro fine-tuning para español, frontend y dependencias.
4. Hacer una matriz con artefactos exactos, licencia, parámetros que se actualizan, tamaño, VRAM de entrenamiento, RAM/CPU de inferencia y ruta Android.
5. Solo entonces elegir una base para un experimento pequeño. No transferir audios ni iniciar entrenamiento antes de aprobar los datos.


## 8. Verificación adicional: coste real de adaptación y despliegue Android

### StyleTTS2: referencia cuantitativa de fine-tuning

El README oficial de StyleTTS2 describe su receta de fine-tuning con un ejemplo de LJSpeech de aproximadamente **1 hora de audio**, unas 1.000 muestras y 50 epochs; el ejemplo tardó unas 4 horas usando cuatro NVIDIA A100. Esto no es un requisito universal ni una garantía de calidad, pero sí evidencia que la receta convencional publicada está muy lejos de nuestros aproximadamente 63 segundos TRAIN (unas 57 veces menos audio).

El modelo español de BSC-LT confirma que existe una línea de fine-tuning desde yl4579/StyleTTS2-LibriTTS y que ese experimento se ejecutó durante 32 epochs. La ficha identifica la base y la configuración, pero aún hay que verificar los artefactos exactos descargables, su licencia individual y si el checkpoint final incluye un mecanismo de identidad fijo que se pueda reutilizar sin referencia externa.

**Implicación:** StyleTTS2 sigue siendo la opción mejor documentada para español, pero no queda validado como adaptación viable con nuestro dataset tan pequeño. No iniciar el fine-tuning estándar sin un experimento de viabilidad y sin aprobación de los audios.

Fuentes:
- https://github.com/yl4579/StyleTTS2#finetuning
- https://huggingface.co/BSC-LT/styletts2-spanish-multispeaker
- https://huggingface.co/yl4579/StyleTTS2-LibriTTS/blob/main/Models/LibriTTS/config.yml

### Kokoro: pipeline de adaptación y runtime móvil

La guía comunitaria de Kokoro documenta un flujo reproducible basado en StyleTTS2: conversión de pesos, adaptación single-speaker en dos etapas y extracción de un checkpoint .pth más un voicepack .pt. El ejemplo publicado es alemán y no demuestra adaptación de español latinoamericano ni éxito con un minuto de voz. Tampoco demuestra que ese voicepack personalizado se pueda cargar directamente en los runtimes Android/ONNX existentes.

Sí existe evidencia independiente de ejecución local de Kokoro en Android mediante sherpa-onnx. Una implementación documenta un paquete TTS de aproximadamente 333.7 MiB descargado y 382.6 MiB instalado. Otra medición en Galaxy S23 Ultra informa unos 604 MB de memoria pico y RTF 1.81 para el grafo completo en CPU, o 527 MB y RTF 0.75–0.88 en una variante de turnos cortos. Son referencias de implementaciones concretas, no mediciones de Lynox-spech ni del dispositivo objetivo.

**Implicación:** Kokoro demuestra una ruta razonable para estudiar inferencia local Android, pero la adaptación de identidad y la conversión del artefacto personalizado siguen sin resolverse. No confundir “Kokoro funciona en Android” con “nuestro voicepack adaptado funcionará en Android”.

Fuentes:
- https://github.com/manhcuong17072002/kokoro-finetune/blob/main/docs/TRAINING_GUIDE.md
- https://github.com/soniqo/speech-android
- https://github.com/chrissotraidis/openmobiletts/blob/main/android/README.md

## 9. Conclusión técnica actualizada

La investigación separa dos preguntas que no deben mezclarse:

1. **¿Podemos aprender una identidad vocal estable con los diez WAV?** Todavía no demostrado; 63 segundos TRAIN son un límite severo y ninguna receta revisada acredita resultados robustos con tan poco audio.
2. **¿Podemos ejecutar un TTS preentrenado localmente en Android?** Sí hay demostraciones públicas para Kokoro, pero falta probar que el modelo personalizado resultante pueda exportarse y ejecutarse con el mismo runtime.

Por tanto, no se selecciona todavía StyleTTS2 ni Kokoro como arquitectura final. La siguiente decisión debe basarse en una prueba técnica mínima que demuestre adaptación fija de identidad, síntesis sin WAV de referencia, y ruta de exportación compatible con Android.
