# Plan de desarrollo — Lynox-spech

**Estado:** planificación técnica inicial  
**Fecha:** 2026-12-01  
**Rama objetivo:** `main`

## 1. Objetivo

Desarrollar Lynox-spech como un sistema de síntesis de voz (TTS) basado en un **modelo preentrenado de terceros que se adapte mediante entrenamiento adicional a las características de la voz contenida en grabaciones propias**.

El resultado esperado es un modelo de voz adaptado, con parámetros propios derivados del proceso de adaptación, capaz de sintetizar texto nuevo manteniendo una identidad vocal consistente.

## 2. Alcance y terminología

Este proyecto no busca entrenar un TTS completo desde cero. Se parte de una arquitectura y unos pesos preentrenados, se evalúa si admiten adaptación con pocos datos y se realiza el ajuste correspondiente.

Tampoco se plantea como un flujo de clonación de voz bajo demanda ni como un sistema que necesite recibir una muestra de referencia en cada generación. El objetivo es obtener un modelo adaptado que pueda cargarse para sintetizar texto.

Conceptos:

- **Modelo TTS base:** modelo preentrenado que convierte texto en voz.
- **Adaptación del modelo:** entrenamiento adicional controlado con las grabaciones y transcripciones aprobadas.
- **Modelo de voz Lynox:** artefacto resultante de la adaptación, si las pruebas demuestran que los datos son suficientes y el resultado es estable.
- **Runtime o motor de inferencia:** software que carga el modelo adaptado y genera audio. Es una pieza distinta de los pesos del modelo.

No se debe llamar “modelo entrenado” a un perfil de referencia, embedding o configuración que no contenga los parámetros adaptados que se hayan definido como objetivo.

## 3. Datos de partida

La carpeta de referencia identificada en el proyecto original es:

`datasets/lykenox/identity_voice/recording_v2/nuevos_audios/`

Contiene las diez grabaciones originales seleccionadas. La distribución documentada en el proyecto original es:

| Grupo | Archivos |
|---|---|
| TRAIN (6) | `rec_02.wav`, `rec_04.wav`, `rec_05.wav`, `rec_06.wav`, `rec_07.wav`, `rec_08.wav` |
| VAL (4) | `rec_01.wav`, `rec_03.wav`, `rec_09.wav`, `rec_10.wav` |

### Reglas para los datos

1. Tratar esos diez WAV como el conjunto de referencia aprobado; no agregar audios históricos, descartados o generados.
2. No modificar los originales.
3. Verificar nombres, duración, frecuencia de muestreo, canales, integridad y hashes antes de cualquier experimento.
4. Confirmar que las transcripciones correspondan exactamente a cada grabación.
5. No asumir que los diez archivos representan dos voces. Identificar cuántas identidades vocales hay y qué grabaciones pertenecen a cada una.
6. Confirmar autorización para utilizar las grabaciones en entrenamiento y para los usos previstos del modelo resultante.
7. Mantener el conjunto VAL separado de cualquier actualización de pesos.

Los archivos no se copian automáticamente desde el repositorio original. La transferencia al nuevo proyecto requiere una decisión explícita y una verificación de integridad/licencias.

## 4. Estrategia técnica

### Fase A — Auditoría de datos

- Inventariar los diez WAV y sus transcripciones.
- Validar hashes SHA-256 contra los valores de referencia disponibles.
- Medir duración, sample rate, canales, clipping, silencios y calidad acústica.
- Evaluar cobertura fonética del español y diversidad prosódica.
- Determinar si el volumen de datos permite adaptar el modelo candidato.
- Documentar las limitaciones de un conjunto de solo diez grabaciones.

**Salida:** informe de dataset reproducible, sin modificar audios originales.

### Fase B — Selección del modelo base

Investigar modelos TTS abiertos que permitan adaptación real del modelo o fine-tuning de hablante. Comparar:

- Calidad y naturalidad en español.
- Soporte para adaptación con pocos minutos de audio.
- Compatibilidad entre el formato de audio del dataset y el requerido por el modelo.
- Requisitos de GPU/RAM para entrenamiento.
- Requisitos de CPU/RAM para inferencia.
- Posibilidad real de ejecutar el runtime localmente en Android.
- Licencia del código, pesos preentrenados, datos y artefactos derivados.
- Restricciones de uso, redistribución y monetización.

No seleccionar un modelo solo por una demostración de clonación instantánea. Debe permitir el tipo de adaptación de parámetros que exige este proyecto.

**Salida:** matriz comparativa, decisión justificada y ficha de licencia.

### Fase C — Preparación del pipeline

- Preparar un entorno reproducible y aislado.
- Crear manifiestos de dataset con ruta, transcripción, split, duración y hash.
- Implementar preprocesamiento no destructivo.
- Mantener separación estricta entre TRAIN y VAL.
- Registrar configuración, versiones, semillas, métricas y resultados de cada experimento.

**Salida:** pipeline verificable de preparación y carga de datos.

### Fase D — Adaptación del modelo

- Ejecutar primero una línea base con el modelo preentrenado sin adaptar.
- Aplicar el método de adaptación recomendado por la arquitectura seleccionada.
- Entrenar únicamente con el split TRAIN.
- Usar VAL para evaluar y detectar sobreajuste, nunca para actualizar pesos.
- Guardar checkpoints experimentales y metadatos fuera de los datos originales.
- Comparar el resultado con la línea base usando las mismas frases de prueba.

No se presupone que diez grabaciones basten. Si los resultados son inestables, detener la adaptación y documentar qué datos adicionales autorizados harían falta, sin incorporar grabaciones descartadas.

**Salida:** checkpoint candidato o informe de que el dataset/modelo no permite alcanzar el umbral requerido.

### Fase E — Evaluación de calidad

Evaluar al menos:

- Inteligibilidad y pronunciación del español.
- Naturalidad, ritmo, pausas y entonación.
- Consistencia de identidad entre frases.
- Artefactos, ruido y estabilidad de la generación.
- Generalización a textos que no aparezcan en las transcripciones de entrenamiento.
- Comparación ciega entre modelo base y modelo adaptado, cuando sea posible.

Definir umbrales de aceptación antes de declarar un modelo apto.

**Salida:** informe de evaluación y decisión de aceptar, repetir o descartar el checkpoint.

### Fase F — Runtime e integración

Una vez aprobado el modelo:

- Separar claramente pesos, tokenizer/frontend, configuración y runtime.
- Medir tamaño del modelo, memoria, latencia y consumo.
- Investigar conversión/optimización compatible con el runtime seleccionado.
- Probar primero inferencia local en un entorno controlado.
- Evaluar Android en dispositivo real; no asumir que un modelo entrenable en PC será viable en móvil.
- Mantener la app consumidora desacoplada del proceso de entrenamiento.

No se requiere servidor de síntesis permanente. El entrenamiento puede realizarse fuera del dispositivo; la meta de despliegue local debe validarse con mediciones reales.

**Salida:** prototipo de inferencia local y reporte de compatibilidad.

## 5. Organización propuesta del repositorio

La estructura se concretará después de inspeccionar el repositorio y elegir el modelo base. Como orientación:

```
docs/
  PLAN.md
  AVANCES.md
  decisions/
  evaluations/
data/
  manifests/
configs/
experiments/
src/
  data/
  adaptation/
  evaluation/
  inference/
models/
  README.md
tests/
```

Los WAV originales y los checkpoints pesados no deben añadirse al repositorio Git sin revisar privacidad, autorización, tamaño y política de almacenamiento. Se pueden mantener fuera de Git y referenciarlos mediante manifiestos locales.

## 6. Hitos y criterios de salida

| Hito | Resultado requerido |
|---|---|
| H1. Auditoría | Diez audios y transcripciones verificados; identidades vocales identificadas |
| H2. Modelo base | Modelo seleccionado con licencia y adaptación compatibles |
| H3. Pipeline | Manifiestos y preparación reproducibles |
| H4. Adaptación | Experimento controlado y checkpoint candidato, si es viable |
| H5. Evaluación | Comparación objetiva y auditiva contra la línea base |
| H6. Runtime | Generación repetible con el modelo adaptado |
| H7. Android | Viabilidad local medida en un dispositivo objetivo |

Un hito no se considera completado por crear carpetas o scripts vacíos: debe existir evidencia verificable.

## 7. Riesgos y decisiones pendientes

- **Pocos datos:** diez grabaciones pueden ser insuficientes para una adaptación robusta. La viabilidad depende del modelo, duración, calidad y diversidad del material.
- **Identidades vocales:** aún se debe confirmar si el conjunto contiene una sola voz o más de una.
- **Licencias:** código, pesos y artefactos derivados pueden tener condiciones diferentes.
- **Sobreajuste:** un conjunto pequeño puede memorizar frases y degradar la generalización.
- **Despliegue móvil:** la calidad de síntesis no garantiza que el modelo quepa o funcione con fluidez en Android.
- **Atribución de resultados:** todo experimento debe identificar dataset, hashes, configuración, checkpoint y métricas.

## 8. Límites del proyecto

- No entrenar una arquitectura TTS completa desde cero.
- No convertir el proyecto en un clonador de voz bajo demanda.
- No depender de un servicio de síntesis de pago ni de un servidor permanente como requisito de funcionamiento.
- No alterar el repositorio original ni sus diez audios.
- No incorporar grabaciones descartadas o no autorizadas.
- No declarar calidad equivalente a un servicio comercial sin pruebas comparativas.

## 9. Próxima acción

Completar la auditoría del conjunto de diez WAV y construir una matriz de modelos TTS preentrenados que admitan adaptación real de parámetros, priorizando español, pocos datos, licencias compatibles y posibilidad de inferencia local.
