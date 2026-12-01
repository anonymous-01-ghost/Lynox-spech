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


## 10. Candidato adicional: MeloTTS-Spanish (revisión del código oficial, 2026-12-01)

### Evidencia directa del repositorio y checkpoint

Se revisó el código de entrenamiento y la configuración publicada del checkpoint español, no solo una descripción general:

- Repositorio oficial: `myshell-ai/MeloTTS`, licencia de código MIT.
- El proyecto declara soporte de español y documenta inferencia local mediante `TTS(language='ES', device='cpu')`.
- El modelo publicado `myshell-ai/MeloTTS-Spanish` usa 44.1 kHz, `disable_bert=true`, encoder condicionado por hablante y `n_speakers=256`; su mapa publicado solo registra `ES: 0`.
- La arquitectura contiene un embedding de hablante de dimensión 256 (`gin_channels=256`). La fila 1 no debe tratarse como una voz aprendida: el checkpoint solo publica el identificador español `ES:0`.
- La receta oficial de entrenamiento recibe metadata con el formato `ruta.wav|speaker|language|texto`. Su preprocesador selecciona aleatoriamente hasta cuatro muestras de validación por hablante. Ese comportamiento no es compatible directamente con el split fijo TRAIN/VAL de Lynox-spech.
- El trainer oficial arranca con checkpoints genéricos `G.pth`, `D.pth` y `DUR.pth`, usa `torchrun`/CUDA y no documenta como receta lista para usar la adaptación de una nueva identidad desde el checkpoint español publicado.

### Lectura técnica

MeloTTS-Spanish es el candidato más práctico para la **primera línea base española local**. Se propone estudiar una adaptación mínima de la fila de embedding de hablante: copiar la fila conocida `ES:0` a una fila de destino, congelar todos los demás parámetros y optimizar únicamente esa fila con TRAIN. El resultado, si funciona, sería un parámetro de identidad persistente cargado junto al checkpoint; la generación no recibiría un WAV de referencia.

Esto no demuestra que una fila de embedding pueda aprender una identidad nueva desde 62.743 segundos. El checkpoint español publicado solo expone un hablante español, así que la transferencia del embedding es una hipótesis de viabilidad. Debe compararse contra la voz base y descartarse si no conserva inteligibilidad, prosodia y consistencia de identidad.

### Riesgos y adaptaciones necesarias

1. Implementar un trainer propio y pequeño que inicialice desde el checkpoint español exacto; no asumir que el trainer oficial descarga/carga ese checkpoint como punto de partida.
2. Congelar los pesos base y permitir gradiente exclusivamente para la fila de embedding de destino.
3. Mantener el split 6 TRAIN / 4 VAL de Lynox-spech; no ejecutar el split aleatorio por hablante del preprocesador oficial.
4. Remuestrear de 48 kHz a 44.1 kHz en un workspace derivado y aislado, nunca sobre los WAV originales.
5. Mantener archivos de caché `.bert.pt`, `.spec.pt` y derivados fuera de la carpeta fuente; el cargador oficial puede escribirlos junto al WAV.
6. Fijar por hash la revisión exacta del checkpoint, config y código antes de entrenar.
7. Medir la inferencia CPU y, en una fase distinta, investigar conversión/runtime Android. El soporte CPU documentado no equivale a soporte Android.

**Estado:** candidato principal para una prueba de concepto de identidad persistente; no es todavía la selección de producción y no hay entrenamiento autorizado.

Fuentes revisadas:
- https://github.com/myshell-ai/MeloTTS
- https://github.com/myshell-ai/MeloTTS/blob/main/docs/training.md
- https://github.com/myshell-ai/MeloTTS/blob/main/melo/preprocess_text.py
- https://github.com/myshell-ai/MeloTTS/blob/main/melo/train.py
- https://huggingface.co/myshell-ai/MeloTTS-Spanish
- https://huggingface.co/myshell-ai/MeloTTS-Spanish/resolve/main/config.json

## 11. Estado comparativo revisado

| Candidato | Ventaja concreta | Limitación que impide seleccionarlo ya | Próximo uso |
|---|---|---|---|
| MeloTTS-Spanish | Base española, CPU local, speaker embedding condicionado | Un hablante español publicado; adaptación de embedding aún no demostrada | Primera prueba de identidad persistente |
| StyleTTS2 | Código de fine-tuning disponible y evidencia de resultados en español | Su demo de fine-tuning usa ~15 minutos; nuestro TRAIN es ~1 minuto y requiere adaptar frontend/PL-BERT | Respaldo si el embedding de Melo no generaliza |
| Kokoro-82M | Runtime offline ligero, con demos Android | Fine-tuning comunitario localizado no demuestra español ni nuestro volumen | Investigar solo si la exportación Android se vuelve prioritaria |

No se inicia entrenamiento: faltan aprobación auditiva, revisión audio-texto, permiso explícito vigente en el manifiesto y hashes fijados del modelo base.


## 11. Auditoría del punto de adaptación y del entrenamiento MeloTTS (2026-12-01)

La inspección directa de `melo/models.py` confirma que el parámetro de identidad del generador es `SynthesizerTrn.emb_g.weight`. El generador consulta la fila del hablante y usa el vector como condición en encoder de texto, encoder posterior, flow y decoder. La configuración experimental ahora apunta a `emb_g.weight[1]`, no a un nombre genérico inventado.

El código oficial `melo/train.py` muestra que el entrenamiento VITS2 no consiste en minimizar solo una pérdida de audio: el generador se optimiza con pérdida adversarial, feature matching, mel L1, duración y KL; se entrenan además discriminadores de audio y, si está habilitado, de duración. El entrenamiento oficial depende de CUDA/DDP y de loaders/cachés propios. Por tanto, no es correcto declarar que el adaptador ya tiene un entrenador completo solo por congelar pesos y enmascarar gradientes.

El componente `tools/melotts_embedding_adapter.py` resuelve exclusivamente el aislamiento del parámetro:
- copia el embedding español base a la fila de destino;
- congela el resto del generador;
- aplica máscara de gradiente para actualizar solo la fila elegida;
- usa Adam sin weight decay para que las demás filas no se muevan por regularización;
- exporta un artefacto que contiene solo el vector y los hashes/revisión de la base.

**Pendiente de ingeniería:** implementar un bucle de entrenamiento específico que reutilice correctamente las pérdidas VITS2, determine si se necesitan discriminadores preentrenados o congelados, y mida sobreajuste con el split VAL. No se ha iniciado ni ejecutado ese bucle.
