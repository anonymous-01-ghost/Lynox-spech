# Auditoría del grafo de entrenamiento MeloTTS y corrección del plan

**Estado: auditoría de código; no es un entrenador ejecutable.**  
**Fecha:** 2026-12-01

## 1. Hallazgo principal: el generador sí propaga identidad por varias rutas

En el `SynthesizerTrn.forward` oficial, el vector `emb_g(sid)` condiciona:
- el encoder de texto (`enc_p`), cuando `use_spk_conditioned_encoder` está activo;
- el encoder posterior (`enc_q`);
- el flujo (`flow`);
- el decoder/vocoder (`dec`).

Por tanto, el gradiente de una pérdida acústica puede alcanzar la fila de hablante a través de más de una ruta. No basta con probar el gradiente sobre una tabla de embeddings aislada: la prueba real debe pasar por el forward completo del checkpoint.

## 2. Corrección necesaria sobre los discriminadores

La receta oficial actualiza alternadamente:
1. el discriminador multi-periodo con audio real y audio generado separado por `detach()`;
2. el generador usando pérdida adversarial y feature matching;
3. opcionalmente, el discriminador de duración y su pérdida adversarial.

El artefacto español que se ha fijado para Lynox-spech es un checkpoint del generador MeloTTS. Hasta ahora no se ha verificado un checkpoint de discriminador compatible con esa misma revisión y configuración.

**Consecuencia:** no es correcto crear un discriminador aleatorio, congelarlo y tratar su salida como una pérdida adversarial válida. Sus puntuaciones y mapas de características no representan una frontera aprendida; optimizar contra ellos podría degradar el generador. El diseño anterior que proponía discriminadores congelados queda condicionado a localizar y verificar pesos preentrenados compatibles. No se debe asumir que existen.

## 3. Pérdidas que sí están disponibles desde el forward del generador

El forward de entrenamiento devuelve:
- `y_hat`: segmento de audio sintetizado;
- `l_length`: pérdida combinada de los predictores de duración;
- `(z, z_p, m_p, logs_p, m_q, logs_q)`: variables para KL;
- `ids_slice`: posiciones del segmento;
- máscaras de texto y audio.

Esto permite calcular, siguiendo el código oficial:
- reconstrucción mel entre el mel real del segmento y el mel calculado desde `y_hat`;
- pérdida de duración `sum(l_length)`;
- KL con `kl_loss(z_p, logs_q, m_p, logs_p, z_mask)`.

Estas pérdidas pueden servir para una **prueba técnica de gradiente** del embedding. Sin embargo, eliminar las pérdidas adversariales y de feature matching no equivale a reproducir el entrenamiento VITS2 completo. No se puede afirmar que la combinación reducida produzca naturalidad o identidad vocal suficiente.

## 4. Implicaciones para Lynox-spech

Antes de implementar un entrenador, hay que resolver una de estas rutas:

### Ruta A — comprobar si hay discriminadores compatibles
- localizar el origen exacto de los pesos del discriminador;
- verificar arquitectura, configuración, revisión y hashes;
- comprobar que el discriminador corresponde al generador español fijado;
- solo entonces evaluar una pérdida adversarial con discriminador congelado y gradiente habilitado hacia `y_hat`.

### Ruta B — experimento acústico reducido, explícitamente exploratorio
- usar solo mel, duración y KL;
- mantener congelados todos los pesos salvo la fila de embedding objetivo;
- ejecutar primero un único forward/backward, sin optimizador prolongado;
- registrar que no incluye adversarial ni feature matching;
- evaluar si el gradiente es finito, no nulo y estable;
- no presentar el resultado como fine-tuning VITS2 completo ni como voz final.

La Ruta B puede verificar si la fila de embedding recibe señal útil, pero no demuestra por sí sola que el método consiga una voz natural. Si la evaluación acústica no es satisfactoria, habrá que cambiar de estrategia/modelo en vez de aumentar epochs a ciegas.

## 5. Pruebas obligatorias antes de cualquier entrenamiento

1. Cargar el checkpoint y config locales, con SHA-256 fijados.
2. Construir `SynthesizerTrn` mediante la configuración exacta.
3. Cargar el checkpoint sin omitir ni adaptar silenciosamente claves.
4. Comprobar que `emb_g.weight` tiene la forma esperada.
5. Preparar un lote de un único WAV TRAIN remuestreado a 44.1 kHz en workspace aislado, con transcripción confirmada.
6. Ejecutar forward/backward real y verificar:
   - gradiente finito y no nulo en la fila destino;
   - gradiente cero en las demás filas;
   - ausencia de gradientes en el resto del generador;
   - pesos congelados idénticos antes/después del paso;
   - ninguna escritura junto a los WAV originales.
7. Ejecutar validación en VAL sin backward.
8. Mantener cerradas las barreras de autorización y revisión humana.

## 6. Estado y decisión

- El adaptador de embedding y su máscara de gradiente están implementados.
- El forward oficial confirma que el embedding condiciona varias partes del generador.
- No se ha verificado un discriminador preentrenado compatible.
- No existe todavía entrenador ejecutable.
- No se ha procesado el dataset ni se ha entrenado ningún peso.

**Decisión:** no implementar una pérdida adversarial ficticia. El siguiente paso de código, cuando se habiliten las revisiones y exista el entorno local, será una prueba de forward/backward con las pérdidas acústicas oficiales disponibles, etiquetada como experimento reducido; o bien verificar primero un discriminador compatible para el camino completo.
