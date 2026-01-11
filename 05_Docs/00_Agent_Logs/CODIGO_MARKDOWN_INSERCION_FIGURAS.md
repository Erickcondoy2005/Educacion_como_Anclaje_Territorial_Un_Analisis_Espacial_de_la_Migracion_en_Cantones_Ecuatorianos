# CÓDIGO MARKDOWN LISTO PARA INSERTAR EN PAPER

Copiar y pegar los bloques debajo directamente en PAPER_DRAFT_STRUCTURE.md

---

## INSERCIÓN 1: Forest Plot
**Ubicación:** Sección 3.3, después de "Interpretación de Parámetros"  
**Línea aprox:** Después de línea 220

```markdown
#### Figura 1: Forest Plot - Magnitud de Efectos del Modelo

![Forest Plot: Coeficientes con Intervalos de Confianza](../03_Output/Figures/Forest_Plot.png)

**Lectura del gráfico:** El eje X representa el valor del coeficiente β. Las barras horizontales muestran intervalos de confianza al 95% alrededor de cada coeficiente. El color indica:

- **AZUL:** Coeficientes negativos (retienen población)
- **ROJO:** Coeficientes positivos (expulsan población)  
- **GRIS:** Coeficientes no significativos (p > 0.05)

**Principales observaciones:**

1. **ESCOLARIDAD (β = -1.81***)** es el efecto más fuerte del lado de la retención
2. **TASA DEPENDENCIA (β = +5.07***)** es el efecto más fuerte del lado de la expulsión
3. **ACCESO INTERNET (β = +0.15***)** es significativo y positivo (facilitador de migración)
4. **LAG ESPACIAL (ρ = 0.30***)** refleja autocorrelación espacial moderada
5. **VIOLENCIA, DÉFICIT y DESEMPLEO** no alcanzan significancia estadística
```

---

## INSERCIÓN 2: Scatter Plot "La Paradoja Digital"
**Ubicación:** Sección 4.1 "La Paradoja Digital", después de explicaciones teóricas  
**Línea aprox:** Después de línea 280

```markdown
#### Figura 2: Scatter Plot - Internet vs. Migración

![La Paradoja Digital: Acceso a Internet y Tasa de Migración](../03_Output/Figures/Digital_Paradox.png)

**Interpretación visual:**

La línea de regresión roja con **pendiente positiva** es la evidencia gráfica de la "Paradoja Digital". Cada punto representa un cantón (N=67). El color de los puntos indica el nivel de migración (rojo=alto, azul=bajo).

**Hallazgos visuales:**

1. **Relación positiva clara:** Los puntos muestran una tendencia ascendente (más internet → más migración)
2. **Dispersión moderada:** R² = 0.1185 indica que internet solo explica ~12% de la migración univariante. El 88% viene de otras variables (especialmente educación)
3. **Algunos outliers visibles:** Cantones con acceso internet alto pero migración baja (lado inferior derecho) sugieren que educación actúa como ancla contrapuesta

**Conclusión visual:**

El gráfico ilustra por qué el efecto del internet es MODERADO (β = +0.15) comparado con el de la educación (β = -1.81). La educación es 12x más fuerte como determinante de migración que el internet.
```

---

## INSERCIÓN 3: Descomposición de Efectos Educativos
**Ubicación:** Sección 4.3 "Educación Tiene Efecto Multiplicador"  
**Línea aprox:** Después de línea 320

```markdown
#### Figura 3: Descomposición de Efectos - Educación

![Descomposición de Efectos: Directo vs. Indirecto](../03_Output/Figures/Effects_Decomposition.png)

**¿Qué muestra el gráfico?**

La barra apilada separa el efecto total de la educación en dos componentes:

1. **Azul (70%):** Efecto Directo
   - Opera localmente dentro del mismo cantón
   - Un año más de educación retiene población en ese cantón directamente

2. **Naranja (30%):** Efecto Indirecto (Spillover Espacial)
   - Opera a través del lag espacial (ρ = 0.30***)
   - La educación en cantones VECINOS también retiene población local
   - Este es el multiplicador territorial

**Fundamento teórico:**

En modelos SAR con autocorrelación espacial, el efecto total de una variable se amplifica por un multiplicador espacial. Con ρ = 0.30, el factor multiplicador es 1/(1-ρ) = 1.43. Esta proporción 70:30 refleja cómo se distribuye este efecto amplificado.

**Implicación de política:**

> "Las políticas educativas tienen un ROI (retorno de inversión) mayor de lo que sugieren modelos convencionales no-espaciales. El 30% de spillover significa que invertir en educación en un cantón beneficia también a cantones vecinos."
```

---

## NOTAS IMPORTANTES PARA INSERCIÓN

### Rutas de archivo:
- Las imágenes están en `03_Output/Figures/`
- Desde la ubicación del paper (`04_Outputs/PAPER_DRAFT_STRUCTURE.md`), la ruta relativa es: `../03_Output/Figures/`

### Nombres exactos de archivo:
```
Forest_Plot.png
Effects_Decomposition.png
Digital_Paradox.png
```

### Verificación posterior:
1. Después de insertar, verifica que las imágenes se referencia correctamente
2. Compila a PDF: `pandoc PAPER_DRAFT_STRUCTURE.md -o PAPER.pdf`
3. Abre PDF y verifica que imágenes aparecen correctamente
4. Ajusta si es necesario (tamaño, posición, leyendas)

---

## SINTAXIS ALTERNATIVA (Si prefieres más control)

```markdown
![Nombre descriptivo](../03_Output/Figures/Forest_Plot.png){width=85%}
```

O en LaTeX (si compilas con Pandoc a PDF):

```latex
\includegraphics[width=0.85\textwidth]{../03_Output/Figures/Forest_Plot.png}
```

---

## VERIFICACIÓN DE INSERCIÓN

Después de copiar/pegar, verifica que:

- ✅ Las imágenes aparecen en el documento renderizado
- ✅ Los títulos son descriptivos (Figura 1, 2, 3)
- ✅ Las rutas relativas están correctas
- ✅ Los pies de foto explican los gráficos
- ✅ Las referencias cruzadas en texto son correctas

---

## TIMELINE SUGERIDO

1. **Hoy:** Copiar/pegar código anterior
2. **Mañana:** Compilar a PDF, verificar imágenes
3. **Día 3:** Agregar referencias bibliográficas
4. **Día 4:** Enviare a revista académica

---

Listo para copiar y pegar. ¡No hay que hacer cambios adicionales!
