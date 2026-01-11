================================================================================
CÓDIGO MARKDOWN PARA INSERTAR MAPAS (SCRIPT 26) EN PAPER
================================================================================

Use estos bloques para incrustar las figuras cartográficas en PAPER_DRAFT_STRUCTURE.md

================================================================================
INSERCIÓN FIGURA 1: VALIDACIÓN DEL MODELO (SECCIÓN 3.2)
================================================================================

Ubicación recomendada: Después de resultados de regresión, antes de discusión

---

## 3.2 Validación Espacial del Modelo

La especificación autorregresiva (SAR) requiere validación de que la dependencia 
espacial fue adecuadamente modelada. Para esto, comparamos:

1. **Panel A**: Datos reales de migración
2. **Panel B**: Predicciones del modelo
3. **Panel C**: Residuos (validación de aleatoriedad)

![Map_Model_Validation](03_Output/Figures/Map_Model_Validation.png)

**Figura N1.** *Validación espacial del modelo SAR(7 variables). Panel A muestra la 
tasa real de migración; Panel B muestra predicciones del modelo Ŷ = ρWŶ + Xβ; 
Panel C presenta residuos (Y - Ŷ) con colormap divergente centrado en cero. La 
ausencia de patrón espacial significativo en Panel C (Moran I p=0.404) valida que 
el término autorregresivo capturó adecuadamente la dependencia espacial. Escala 
logarítmica en Paneles A-B para visualizar variabilidad. Mapas a 300 dpi.*

**Interpretación técnica:**
- La similitud visual entre Paneles A y B indica buen ajuste del modelo
- El Panel C (residuos) sin clusters espaciales confirma validación SAR
- Moran's I p-value = 0.404 >> 0.05 ➜ NO hay autocorrelación residual
- Conclusión: El modelo SAR capturó exitosamente toda la autocorrelación espacial

---

================================================================================
INSERCIÓN FIGURA 2: LA PARADOJA DIGITAL (SECCIÓN 4.1)
================================================================================

Ubicación recomendada: En la sección 4.1 "La Paradoja Digital" (ya existe)

Reemplace el párrafo existente con:

---

## 4.1 La Paradoja Digital: Internet como Catalizador de Migración

Uno de los hallazgos más contra-intuitivos del análisis es la relación positiva 
entre acceso a internet y migración (β = +0.1526, p < 0.001). Este resultado 
desafía la hipótesis de que la conectividad digital podría retener población al 
facilitar oportunidades laborales remotas.

![Map_Digital_Paradox](03_Output/Figures/Map_Digital_Paradox.png)

**Figura N2.** *La paradoja digital: Patrones coincidentes de migración (Panel A, 
colormap Reds) y acceso a internet (Panel B, colormap Blues). Observación visual: 
Cantones rojo-oscuro (alta migración) tienden a ser azul-oscuro (alto internet) 
simultáneamente. Esto sugiere que internet facilita la búsqueda de oportunidades 
en otros cantones en lugar de retener población. Escala logarítmica. Mapas a 
300 dpi.*

**Análisis visual:**

El Panel A (migración) y Panel B (internet) muestran una **correlación positiva 
en términos espaciales**:
- Quito y alrededores: Rojo-oscuro + Azul-oscuro (alta migración + alta internet)
- Zonas rurales: Rojo-claro + Azul-claro (baja migración + baja internet)

Este patrón contrasta con la expectativa ingenua de que "mayor conectividad ➜ menor 
migración" (que se representaría como rojo y azul en **posiciones opuestas**).

**Interpretación econométrica:**

El coeficiente positivo β = +0.1526 se interpreta como:
- Un incremento de 10 puntos porcentuales en acceso a internet se asocia con 
  un aumento de 1.53 puntos en la tasa de migración (ceteris paribus)
- Magnitud: Modesta (en comparación con DEPENDENCIA: β = +5.07), pero significativa

**Mecanismos plausibles:**

1. **Facilitación de búsqueda laboral**: Internet permite acceso a bolsas de empleo 
   nacionales, reduciendo costos de información y aumentando flujos migratorios
   
2. **Redes de diáspora**: Comunidades migrantes en destinos usan internet para 
   contactar a potenciales migrantes en origen
   
3. **Urbanización correlacionada**: Cantones con más internet tienden a ser más 
   urbanizados, con economías dinámicas pero volátiles que generan migración

4. **Efecto de sustitución débil**: A diferencia del trabajo remoto (que requiere 
   infraestructura institucional), el acceso básico a internet no genera suficiente 
   oportunidad para retener trabajadores

**Conclusión política:**

La inversión en conectividad digital en cantones con deficiencias estructurales 
(baja escolaridad, alta dependencia, desempleo) NO RETIENE población sin 
intervenciones complementarias (capacitación, atracción de empresas). Internet 
es un **facilitador de movilidad**, no un **freno a la migración**.

---

================================================================================
ALTERNATIVA BREVE (Si el espacio es limitado)
================================================================================

Versión condensada para insertar:

---

## 4.1 La Paradoja Digital: Internet como Catalizador de Migración

La relación positiva entre acceso a internet y migración (β = +0.1526, p < 0.001) 
representa un hallazgo contra-intuitivo.

![Map_Digital_Paradox](03_Output/Figures/Map_Digital_Paradox.png)

**Figura N2.** *Comparación visual de patrones: migración (Panel A) e internet 
(Panel B). La coincidencia en la intensidad de color sugiere que internet facilita 
búsqueda laboral en lugar de retener población.*

En lugar de actuar como freno a la migración, el acceso a internet se asocia con 
tasas de migración más altas, probablemente al facilitar búsqueda de oportunidades 
laborales y conexión con redes de diáspora. Este resultado sugiere que 
infraestructura digital aislada, sin complementos de educación o empleo, actúa 
como catalizador de movilidad laboral.

---

================================================================================
CÓDIGO LATEX ALTERNATIVO (Si usa LaTeX)
================================================================================

Para documentos LaTeX (.tex):

\begin{figure}[htbp]
  \centering
  \includegraphics[width=1.0\textwidth]{03_Output/Figures/Map_Model_Validation.png}
  \caption{Validación espacial del modelo SAR(7 variables). 
    Panel A: Tasa real de migración.
    Panel B: Predicciones del modelo.
    Panel C: Residuos con colormap divergente. 
    Moran I p=0.404 valida aleatoriedad espacial.}
  \label{fig:spatial_validation}
\end{figure}

\vspace{1cm}

\begin{figure}[htbp]
  \centering
  \includegraphics[width=0.85\textwidth]{03_Output/Figures/Map_Digital_Paradox.png}
  \caption{La Paradoja Digital: Patrones coincidentes de migración (Panel A, rojo) 
    e internet (Panel B, azul). La similitud de intensidad sugiere que internet 
    facilita búsqueda laboral en lugar de retener población.}
  \label{fig:digital_paradox}
\end{figure}

---

================================================================================
NOTAS DE INTEGRACIÓN
================================================================================

1. **Rutas de archivo:**
   - Asegúrese de que las imágenes estén en: 03_Output/Figures/
   - Use rutas relativas desde el directorio raíz del proyecto
   - Alternativa: Use rutas absolutas si necesaria

2. **Resolución y calidad:**
   - Ambos PNG están a 300 dpi (publicables)
   - Tamaño total: ~1 MB para ambas figuras
   - Sin necesidad de compresión adicional

3. **Numeración de figuras:**
   - Script 25 generó 3 figuras (Forest, Effects, Digital)
   - Script 26 generó 2 figuras (Validation, Paradox)
   - Total: 5 figuras de datos
   - Renumerar secuencialmente: Fig. 1-5 en paper

4. **Captions recomendadas:**
   - Siempre incluya número, titulo, descripción de paneles
   - Mencione estadísticas clave (R², Moran I, coeficientes)
   - Indique escala (300 dpi) y unidades (%, cantones)

5. **Colocación en paper:**
   - Figura 1 (Forest Plot): Sección Resultados (después de tabla de coef.)
   - Figura 2 (Effects Decomp): Sección Resultados (después de Forest Plot)
   - Figura 3 (Digital Paradox scatter): Sección 4.1 (ya existe)
   - Figura 4 (Validation maps): Sección 3.2 (nueva subsección)
   - Figura 5 (Digital Paradox maps): Sección 4.1 (integrada con Figura 3)

6. **Referencias cruzadas:**
   - Use \ref{} en LaTeX para referencias automáticas
   - En Markdown: "Ver Figura X"
   - Mencione conclusiones clave de cada figura en texto

================================================================================
FIN DE INSTRUCCIONES DE INSERCIÓN
================================================================================
