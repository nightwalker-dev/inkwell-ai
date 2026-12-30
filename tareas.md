# Tareas de Inkwell

1. **API y salvaguardas de contenido**
   - Objetivo: Exponer `/rewrite`, `/research`, `/pdf`, `/jobs/{id}` y exportación, conservando el texto original y el contexto mientras no exista modelo conectado.
   - Dependencias: Entorno Python y FastAPI.
   - Criterio: Pruebas HTTP verifican texto/contexto exactos y los trabajos reportan errores de fuente explícitamente.

2. **Pipelines de PDF y texto**
   - Objetivo: Validar archivos, extraer texto seleccionable y producir PDF limpio.
   - Dependencias: Tarea 1.
   - Criterio: Rechazo por tipo/tamaño/páginas y exportación A4 verificable.

3. **Interfaz React**
   - Objetivo: Construir Home, Workspace, Compare y Coach con los tokens del PRD.
   - Dependencias: API mock.
   - Criterio: Flujo completo navegable en escritorio y móvil sin pérdida de teclado.

4. **Historial local**
   - Objetivo: Guardar resultados en el navegador y permitir borrado.
   - Dependencias: Tarea 3.
   - Criterio: Persistencia tras recarga y borrado inmediato.

5. **Adaptador y validación real**
   - Objetivo: Conectar Qwen/QLoRA y ejecutar datos, pares y métricas; solo con inicio explícito del usuario.
   - Dependencias: GPU y contenido licenciable.
   - Criterio: Las métricas objetivo se verifican con datos documentados.
