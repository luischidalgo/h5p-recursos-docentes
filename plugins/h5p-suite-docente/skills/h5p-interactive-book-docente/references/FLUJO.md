# Flujo y límites
- Cerebro: Diseñador Pedagógico H5P de Microsoft 365 Copilot Chat. Recibe insumos, investiga, diseña y entrega ZIP principal y activos. El agente local no repite investigación.
- Ejecutor: H5P Suite original, edición portable aislada, con un adaptador Copilot. Solo Interactive Book.
- Siete archivos exactos en la raíz del ZIP principal: MANIFEST_DISENO.json, GUION_PEDAGOGICO.md, SOURCE_LEDGER.json, ACTIVIDADES.json, RECURSOS.json, QA_DISENO.json, INSTRUCCIONES_CODEX.md. ZIP de activos separado cuando corresponda, con assets/ASSET_MANIFEST.json. No cambiar el contrato 0.4.3. `HANDOFF_BINDING: EXTERNAL_MISSION_ONLY` obligatorio.
- Estados independientes: diseño, integridad, construcción, validación estática, reproductor local, revisión docente, Moodle. La entrega nunca declara compatibilidad universal ni notas LMS sin prueba.
- Respuestas abiertas: rúbrica y alternativa de entrega manual; no autocalificación semántica ficticia. Fallbacks: respetar objetivo, evidencia y feedback. No transformar todo a selección.
- H5P Suite debe ejecutar su propio QA de semántica, referencias, medios, identificación, accesibilidad y navegabilidad. No duplicar sus motores ni usar permisos privados del administrador.
- La carga en Moodle siempre es manual. El docente no debe interpretar logs ni ejecutar reparaciones. Las deficiencias sistemáticas se remiten al administrador con evidencia sanitizada.
