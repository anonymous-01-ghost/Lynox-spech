# Reconciliación de transcripciones — diez grabaciones

**Fecha:** 2026-12-01  
**Estado:** fuente de texto fijada para investigación; revisión auditiva pendiente.

## Fuente que debe usar Lynox-spech

La referencia vigente indicada expresamente en el repositorio original es:

`datasets/lykenox/identity_voice/recording_v2/nuevos_audios/transcripciones_confirmadas.json`

El archivo `revision_frases_y_orden.md` declara que el propietario proporcionó y confirmó los diez textos y que esa referencia es la vigente. Por ello, el manifiesto de Lynox-spech conserva literalmente esos diez textos, sin correcciones automáticas.

## Conflicto detectado

Existe otra fuente en el lote de recaptura:

`datasets/lykenox/identity_voice/recording_v2/batches/recapture_20261015_text_v2_20261017/manifest.csv`

Esta contiene variantes en algunas transcripciones. El propio proyecto original marca la revisión auditiva de las diez tomas como `PENDING_REVIEW`. No se deben mezclar silenciosamente ambas fuentes ni reemplazar el texto confirmado por la salida automática.

| Archivo | Diferencia observada | Tratamiento actual |
|---|---|---|
| rec_01 | “ama a la sabiduría” frente a “ama la sabiduría” | Conservar JSON confirmado |
| rec_05 | Variación de mayúsculas en “Señor/Él” | Conservar JSON confirmado |
| rec_06 | “antes sus propios ojos” frente a “ante sus propios ojos” | Conservar JSON confirmado |
| rec_07 | Variantes de tiempo verbal y puntuación (“cambie/habló/marco” frente a “cambié/hablo/marco”) | Conservar JSON confirmado |
| rec_08 | “a los lejos” frente a “a lo lejos” y puntuación de la última parte | Conservar JSON confirmado |
| rec_10 | Diferencias de puntuación final | Conservar JSON confirmado |
| rec_02, rec_03, rec_04, rec_09 | Sin diferencia sustantiva identificada en el cotejo | Conservar JSON confirmado |

La tabla identifica diferencias entre fuentes, no decide cuál frase se oye en el WAV. No se debe “corregir” una transcripción basándose solo en gramática, similitud automática o intuición.

## Bloqueo previo a entrenamiento

Antes de entrenar, una persona debe escuchar cada uno de los diez WAV y confirmar que el texto vigente corresponde exactamente a lo pronunciado. Si se solicita cambiar una palabra, registrar el cambio con autorización del propietario, fecha y motivo; mantener la versión anterior en el historial. No cambiar el split por resolver una transcripción.

La auditoría de integridad SHA-256 y formato es independiente de la revisión de texto y de la aprobación auditiva.

**Estado:** 10/10 textos confirmados por el propietario en la fuente vigente; 10/10 revisiones auditivas pendientes; entrenamiento no autorizado.
