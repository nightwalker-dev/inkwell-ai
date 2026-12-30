# Plan de implementación

## Fase 1 — API mock y preservación
- Archivos previstos: `backend/app/main.py`, `backend/tests/test_api.py`.
- Alcance: Endpoints del PRD, trabajos en memoria, notas de contexto sin modificaciones y pass-through del documento hasta conectar un modelo.
- Comprobación: Pruebas HTTP verifican igualdad exacta del texto/contexto y errores explícitos.
- Supuesto pendiente: Sin persistencia ni cola distribuida en la versión de demostración.

## Fase 2 — PDF
- Archivos previstos: `backend/app/pdf_pipeline.py`.
- Alcance: Validación de 10 MB/30 páginas, extracción con PyPDF, exportación A4 con ReportLab.
- Comprobación: PDFs sintéticos, rechazo de archivos inválidos y descarga válida.

## Fase 3 — Interfaz
- Archivos previstos: `frontend/src/App.jsx`, `frontend/src/styles.css`, `frontend/src/api.js`.
- Alcance: Archivos, pegado, vista comparativa, coach, tabs móviles e historial local.
- Comprobación: Build Vite y recorrido manual en navegador.

## Fase 4 — Integración ML
- Archivos previstos: `inkwell.py`, `scratch.py`, `backend/app/model.py`.
- Alcance: Adaptador QLoRA, `Qwen3-1.7B-Base`, entrenamiento solo tras acción explícita y fallback seguro.
- Comprobación: Muestreo humano, preservación revisada, métricas de números/longitud y benchmark en GPU.
- Supuesto pendiente: El proyecto aún no contiene modelo ni GPU configurados.

## Fase 5 — Research con fuentes
- Archivos previstos: `backend/app/main.py`, `frontend/src/App.jsx`, `frontend/src/App.css`.
- Alcance: Búsqueda arXiv y scaffold de planificación enlazado a fuentes; corpus Common Pile mostrado solo como candidato de estilo.
- Comprobación: Pruebas con resultados simulados y revisión de comportamiento sin coincidencias; no afirmar resultados experimentales.
- Supuesto pendiente: Sin síntesis por modelo ni comprobación de licencias automatizada.
