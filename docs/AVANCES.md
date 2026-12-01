# Avances del proyecto — Lynox-spech

**Última actualización:** 2026-12-01  
**Rama:** `main`  
**Estado general:** documentación inicial creada; investigación técnica y desarrollo de modelo pendientes.

## 1. Objetivo confirmado

Lynox-spech partirá de un modelo TTS preentrenado de terceros y lo adaptará a las características de la voz presente en las grabaciones propias.

El objetivo es obtener un **modelo de voz adaptado**, con parámetros resultantes del entrenamiento adicional, que genere frases nuevas sin necesitar una muestra de referencia en cada solicitud.

No se desarrollará un TTS desde cero y el enfoque del proyecto no será clonación de voz bajo demanda.

## 2. Repositorios y separación

- **Repositorio de trabajo:** `anonymous-01-ghost/Lynox-spech`, rama `main`.
- **Repositorio original:** `anonymous-01-ghost/LYKENOX-Voice-Engine`, rama `master`.

El repositorio original se conserva intacto. No se deben modificar sus archivos, ramas, commits, políticas, grabaciones ni workflows como parte del desarrollo de Lynox-spech.

El nuevo repositorio puede utilizar herramientas y modelos abiertos de terceros, después de revisar sus licencias y compatibilidad.

## 3. Datos identificados

Carpeta original identificada:

`datasets/lykenox/identity_voice/recording_v2/nuevos_audios/`

Se ha identificado que contiene las diez grabaciones originales seleccionadas.

Distribución de referencia documentada:

- **TRAIN:** `rec_02.wav`, `rec_04.wav`, `rec_05.wav`, `rec_06.wav`, `rec_07.wav`, `rec_08.wav`.
- **VAL:** `rec_01.wav`, `rec_03.wav`, `rec_09.wav`, `rec_10.wav`.

No se han copiado los audios al nuevo repositorio. La transferencia y la verificación de hashes quedan pendientes.

## 4. Antecedente técnico del proyecto original

En la revisión de los informes del 22 de octubre de 2026 se observó que un diagnóstico trabajó con seis grabaciones TRAIN y cuatro VAL, usando intervalos vocálicos reales revisados: 23 intervalos TRAIN y 17 VAL.

Ese diagnóstico evaluó una hipótesis de corrección acústica, la rechazó por regresiones en algunas vocales y no exportó un checkpoint. No debe presentarse como un modelo TTS entrenado ni como una adaptación terminada.

Este antecedente sirve para evitar confundir el análisis acústico previo con el entrenamiento que se realizará en Lynox-spech.

## 5. Decisiones confirmadas

- [x] Utilizar un modelo TTS preentrenado de terceros como punto de partida.
- [x] Adaptar el modelo con las grabaciones propias.
- [x] Orientar el resultado a un modelo de voz con parámetros adaptados.
- [x] No entrenar un TTS completo desde cero.
- [x] No diseñar el producto como clonación de voz bajo demanda.
- [x] Mantener separado el repositorio original.
- [x] Considerar los diez WAV identificados como el conjunto de referencia; no sumar audios históricos descartados.

## 6. Trabajo todavía no realizado

- [ ] Inspeccionar y verificar los diez archivos WAV y sus hashes.
- [ ] Confirmar transcripciones y metadatos.
- [ ] Identificar cuántas identidades vocales contiene el conjunto.
- [ ] Comparar modelos TTS abiertos que permitan fine-tuning/adaptación real con pocos datos.
- [ ] Revisar licencias de código, pesos y modelos derivados.
- [ ] Seleccionar modelo base y método de adaptación.
- [ ] Preparar manifiestos y pipeline reproducible.
- [ ] Ejecutar una línea base sin adaptar.
- [ ] Entrenar y evaluar un checkpoint adaptado.
- [ ] Medir viabilidad del runtime local y de Android.

## 7. Modelos y tecnología

Todavía no se ha seleccionado un modelo base. Cualquier candidato mencionado durante la exploración debe tratarse como opción de investigación, no como decisión ni dependencia del proyecto.

La selección debe basarse en adaptación de parámetros, calidad en español, viabilidad con diez grabaciones, licencia y recursos de inferencia.

## 8. Estado de implementación

A la fecha de esta actualización:

- Repositorio Lynox-spech confirmado en GitHub y con rama predeterminada `main`.
- El repositorio estaba vacío antes de añadir esta documentación.
- No hay código de entrenamiento ni runtime implementado.
- No hay modelo base seleccionado.
- No hay checkpoint Lynox-spech.
- No se han transferido grabaciones.
- No se ha ejecutado entrenamiento en este repositorio.

## 9. Próximo paso

Realizar una auditoría de los diez WAV sin modificar el repositorio original. Después, elaborar una comparación técnica de modelos TTS preentrenados con adaptación real de parámetros y seleccionar el candidato antes de implementar el pipeline.
