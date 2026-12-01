# Diseño del entrenamiento del adaptador de identidad

**Estado: diseño técnico; no ejecutar todavía.** Este documento fija cómo debe implementarse el entrenamiento real del embedding persistente. No contiene un entrenador ejecutable ni afirma que exista un modelo Lynox entrenado.

## 1. Qué se confirmó en el código oficial

La API oficial `melo.api.TTS` acepta `language`, `device`, `use_hf`, `config_path` y `ckpt_path`. Carga el checkpoint desde `checkpoint_dict["model"]` y expone el generador como `tts.model`. La inferencia `tts_to_file(text, speaker_id, output_path, ...)` recibe el ID de hablante y no necesita un WAV de referencia.

El entrenador oficial `melo/train.py` no es directamente reutilizable para este experimento:
- configura CUDA y un proceso distribuido; mueve los lotes y modelos a CUDA;
- crea y optimiza el generador, el discriminador multi-periodo y, cuando corresponde, el discriminador de duración;
- ejecuta actualizaciones alternas del discriminador y del generador;
- usa el cargador/preprocesador oficial, cuyo split no debe sustituir nuestro split congelado 6 TRAIN / 4 VAL.

Por tanto, ejecutar el entrenamiento oficial tal cual incumpliría el alcance de «solo una fila de embedding» y la separación de datos definida para Lynox-spech.

## 2. Alcance del experimento

- Modelo base: revisión inmutable fijada en `experiments/melotts_es_speaker_embedding_poc.json`.
- Identidad española de referencia: speaker ID 0.
- Identidad experimental: speaker ID 1, inicializada copiando la fila 0.
- Único parámetro optimizable: `emb_g.weight[1]`.
- Todo el resto del generador permanece congelado.
- Discriminadores: congelados; no se guardan ni actualizan pesos de discriminador.
- TRAIN: exactamente los seis archivos declarados en el experimento.
- VAL: exactamente los cuatro archivos declarados; solo evaluación, nunca gradientes.
- Los WAV originales no se modifican. Features derivados y checkpoints van a un workspace aislado.

## 3. Pérdidas que debe reproducir el entrenador adaptado

El paso de entrenamiento debe seguir el grafo de pérdidas del generador VITS2 oficial, pero actualizar exclusivamente la fila objetivo:

1. **Reconstrucción mel**: distancia L1 entre el mel de referencia y el mel de audio generado, usando los mismos parámetros de espectrograma del checkpoint.
2. **KL**: regularización latente con la máscara de longitudes, conforme a la implementación oficial `kl_loss`.
3. **Duración**: pérdida de duración del generador (`l_length`) con el tratamiento de máscaras de la implementación oficial.
4. **Adversarial**: pérdida del generador frente al discriminador multi-periodo congelado.
5. **Feature matching**: distancia entre mapas de características reales y generadas del discriminador congelado.
6. **Duración adversarial**, solo si el checkpoint/configuración y la ruta oficial realmente la habilitan y se puede calcular sin entrenar el discriminador.

No se debe inventar una pérdida de identidad basada solo en similitud del embedding. Tampoco se debe actualizar el discriminador para «hacer que aprenda» junto con el adaptador: eso cambiaría el alcance y el artefacto final.

**Detalle de autograd:** congelar los parámetros del discriminador no significa envolver su forward en `torch.no_grad()`. El gradiente debe poder atravesar el discriminador hasta el audio generado y, desde allí, hasta la fila de embedding. Solo sus parámetros quedan con `requires_grad=False`.

La combinación exacta de pesos de pérdidas debe partir de la configuración oficial del modelo, quedar registrada en el experimento y no ajustarse mirando VAL.

## 4. Protocolo de implementación y validación

### Fase A — preparación reproducible
- Cargar el checkpoint local y comprobar hashes de checkpoint y config.
- Construir el modelo con la configuración exacta y comprobar `emb_g.weight`.
- Verificar que el optimizador contiene únicamente la matriz de embedding y que el hook deja gradiente cero en las otras 255 filas.
- Preparar el manifiesto de features desde los seis WAV TRAIN y conservar los cuatro VAL separados.
- Registrar versiones de Python, PyTorch, MeloTTS, dependencias y dispositivo.

### Fase B — prueba de gradiente sin entrenamiento prolongado
- Ejecutar un único forward/backward con un lote TRAIN.
- Confirmar gradiente finito y no nulo en la fila 1.
- Confirmar gradiente nulo o inexistente en el resto de parámetros.
- Comprobar que los pesos del generador congelado y los discriminadores no cambian.
- Si cualquiera de estas condiciones falla, abortar sin exportar adaptador.

### Fase C — entrenamiento controlado
- Usar lotes pequeños y reproducibles; no usar VAL para seleccionar gradientes ni ajustar hiperparámetros.
- Guardar checkpoints de la fila objetivo y el estado del optimizador en intervalos definidos.
- Registrar cada pérdida por separado, norma del gradiente, tasa de aprendizaje y hash del checkpoint base.
- Aplicar parada temprana basada en tendencia de TRAIN y métricas de VAL predefinidas; no seleccionar el mejor paso por escucha subjetiva aislada.
- Comparar siempre contra el modelo base con las mismas frases, parámetros de síntesis y semillas cuando sea posible.

### Fase D — evaluación
- Medir inteligibilidad/transcripción, naturalidad, estabilidad de pronunciación y consistencia de identidad en VAL y en frases inéditas.
- Hacer escucha humana ciega y pareada (base/adaptador), sin revelar cuál es cuál.
- Rechazar el adaptador si empeora inteligibilidad o naturalidad, aunque parezca acercarse al timbre objetivo.
- El resultado solo pasa a candidato si supera criterios registrados antes de escuchar los resultados.

## 5. Limitaciones que no se deben ocultar

El corpus aprobado tiene aproximadamente 62.7 segundos de TRAIN y 34.0 segundos de VAL. Es extremadamente pequeño para adaptar una identidad TTS. El embedding puede no capturar suficiente información de identidad; también puede sobreajustarse al contenido o degradar la pronunciación. El resultado no está garantizado.

La congelación del generador reduce el número de parámetros entrenables, pero **no convierte el entrenamiento en trivial ni garantiza que una sola fila pueda adaptar la voz**. La capacidad real debe demostrarse mediante la evaluación pareada.

## 6. Barreras que siguen cerradas

No iniciar entrenamiento hasta que:
- los diez audios hayan pasado revisión auditiva;
- cada WAV haya sido contrastado con su transcripción confirmada;
- exista autorización explícita de entrenamiento;
- el checkpoint y el config local hayan pasado el preflight con hashes fijados;
- se confirme un entorno de entrenamiento viable.

Hasta entonces, las herramientas de este repositorio son de auditoría, validación, aislamiento de parámetros e inferencia/evaluación. No existe todavía un checkpoint de identidad Lynox.
