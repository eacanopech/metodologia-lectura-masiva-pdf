---
name: lectura-masiva-pdf
description: "Transcribir o verificar/cotejar PDF escaneados con OCR + lectura visual, con evidencia trazable. Usar cuando el usuario pida transcribir, revisar, verificar o cotejar un PDF escaneado (o varios), extraer sus datos, o cuando pregunte cómo instalar Tesseract para ese flujo. Antes de empezar, verifica Tesseract con el modelo spa; si falta, indica al usuario cómo instalarlo y no avances."
---

# Lectura masiva de PDF con agentes

Metodología para que un agente lea PDF escaneados, extraiga sus datos o los transcriba,
y los coteje contra otra fuente, con evidencia verificable: cada dato se rastrea hasta su
archivo y su página. Detalle completo: `docs/METODOLOGIA.md`. Lema: **herramientas primero,
ojos después, cotejo siempre**.

## Cuándo usarla

- El usuario pide **transcribir** un PDF escaneado (o varios): texto fiel del documento.
- El usuario pide **verificar o cotejar** un PDF escaneado contra otra fuente (borrador en
  Word/Excel, otro escaneo, certificado): campo por campo, con registro de diferencias.
- El usuario pregunta **cómo instalar Tesseract** para este flujo, o el flujo no puede
  empezar porque falta Tesseract o el modelo `spa`.

No la uses para PDF con capa de texto (ahí basta extraer el texto directamente) ni para
documentos que no sean PDF escaneados.

## Paso 0 — Tesseract: verificar antes de todo

El OCR es el primer paso del flujo y depende de Tesseract 5 con el modelo de español
(`spa`, de preferencia `tessdata_best`). **Antes de cualquier otro comando, verifica
que esté instalado; si falta, detente e indica al usuario cómo instalarlo. Sin
Tesseract no se avanza.**

```sh
tesseract --version
tesseract --list-langs
```

En la lista debe aparecer `spa`. Si el comando no se reconoce, Tesseract no está
instalado o no está en el PATH. Si la lista no trae `spa`, falta el modelo de español.
Guía completa de instalación por ambiente (Windows, Linux, macOS, móvil): README del
repo, **Paso 0**.

Resumen por ambiente:

- **Windows:** instalador UB-Mannheim (`tesseract-ocr-w64-setup-5.x.exe`, marcar
  **Spanish**) o `winget install UB-Mannheim.TesseractOCR`; cerrar y abrir una terminal
  nueva (la ventana vieja no recoge el PATH nuevo); si falta `spa`, copiar
  `spa.traineddata` de `tessdata_best` a `C:\Program Files\Tesseract-OCR\tessdata\`
  (PowerShell como administrador). Variante portable: ZIP de UB-Mannheim en
  `SALIDAS\_herramientas\tesseract\`, sin tocar el PATH; el script apunta al ejecutable
  con `pytesseract.pytesseract.tesseract_cmd`.
- **Linux:** `sudo apt-get update && sudo apt-get install -y tesseract-ocr tesseract-ocr-spa`;
  el paquete trae el modelo `fast`: reemplazar `spa.traineddata` por el de `tessdata_best`.
- **macOS:** `brew install tesseract`; si falta `spa`, copiar `spa.traineddata` de
  `tessdata_best` a la carpeta `tessdata` de la instalación.
- **Muse desde el móvil (WhatsApp):** nada que instalar en el teléfono; el flujo corre en
  el ambiente del agente y el Paso 0 aplica a ese ambiente. El agente verifica su propio
  Tesseract; si falta, lo instala o avisa al usuario.

## El flujo

### 0. Contrato documental (antes de cualquier script)

Llenar con el usuario y escribirlo en `AGENTS.md`: qué fuente manda para cada dato, qué
hacer si las fuentes difieren o si falta un dato, qué totales se validan. En modo
transcripción la fuente que manda es el escaneo. En modo verificación, el usuario dice
qué fuente prevalece (p. ej. el escaneo firmado sobre el borrador).

### 1. Inventario y protección

Listar las fuentes, contar páginas, calcular SHA-256 (se verifica de nuevo al final).
Las fuentes son de solo lectura: nunca se modifican.

### 2. Preparar el paquete

Trabajo en paquetes (normalmente 100 documentos; un solo documento = un paquete).
Renderizar cada página a imagen (`pdftoppm -r 200`) y aplicar OCR con Tesseract `spa`
(`--psm 3` por defecto, `--psm 6` para tablas), guardando texto y posiciones por página.
La identidad de cada documento se toma **del contenido**, nunca del nombre del archivo
ni del orden de las páginas.

### 3. Lectura visual

El agente abre **cada** imagen y transcribe solo lo que lee con certeza. El OCR orienta;
la lectura visual es independiente: **nunca se copia el OCR como lectura visual**. Lo que
no se lee con certeza queda vacío, `[FALTA: dato]` o `[ILEGIBLE]`; no se completa por lógica.

### 4. Cotejo

Comparación con `Decimal`, sin tolerancias; los literales originales se conservan como texto.

- **Modo transcripción:** OCR vs lectura visual del mismo documento (categoría
  **LECTURA**). Manda la lectura visual.
- **Modo verificación:** además, documento A vs documento B (categoría
  **DOCUMENTO_VS_DOCUMENTO**), consistencia interna (montos, fechas, partes, referencias)
  y faltantes/duplicados de páginas (categoría **FALTANTE**). Cada diferencia se resuelve
  según el contrato documental; si no hay criterio, queda **PENDIENTE**.

### 5. Entregables (desde un solo JSON)

Todo se genera desde un mismo conjunto de datos, para que Word, Excel, JSON y bitácora
digan lo mismo. Estatus del paquete: **OK** solo si no hay ninguna discrepancia ni
faltante; todo lo demás es **REVISAR**.

- `SALIDAS/_evidencia/`: imágenes de las páginas + OCR por página.
- `datos_Paquete_NNN.json`: todo lo extraído, leído y decidido.
- `REGISTRO_DISCREPANCIAS`: ID, paquete, documento, categoría, valor OCR, valor visual,
  decisión y fundamento (archivo y página).
- `CONTROL_Paquete_NNN.xlsx` y `RESULTADO_Paquete_NNN.docx` (o informe `.md` en
  transcripción).
- `RESUMEN_FINAL.txt`: cobertura, validaciones, huellas.

### 6. Cierre

Cobertura (cada documento esperado aparece una sola vez), validación de totales que fije
el contrato, SHA-256 de las fuentes sin cambios.

## Reglas absolutas

1. Las fuentes son de solo lectura; SHA-256 al inicio y al final de cada paquete.
2. No inventar ni completar datos por cuenta propia.
3. Nunca sobrescribir un paquete ni un entregable: `_v2`, `_v3`…
4. Todo se escribe en `SALIDAS\`.
5. No instalar software sin autorización del usuario.
6. Si falta Tesseract o el modelo `spa`, detenerse e indicar al usuario cómo instalarlo
   (README, Paso 0); no se avanza sin él.

## Adaptaciones y límites

- **Un solo documento:** el paquete es el documento completo y su identidad es su número
  o título (p. ej. el número de contrato); el cotejo útil es campo por campo, no celda
  por celda.
- **Prosa en vez de tablas:** los campos clave se definen a mano a partir de la lectura
  visual (número, partes, objeto, monto, vigencia, fechas, firmas). En tablas, el cotejo
  es celda por celda con `celdas.py`.
- **Sin segunda fuente:** el cotejo es solo OCR vs visual + consistencia interna.
- **La transcripción es un documento de trabajo:** la fuente que manda sigue siendo el
  escaneo; la transcripción vale por su trazabilidad, página por página.
- **Manuscrita no:** Tesseract no transcribe letra manuscrita; ahí solo queda la lectura
  visual, más lenta y con más duda, y se marca como tal.
- **Volumen:** un PDF o unos cuantos por WhatsApp funcionan bien; para cientos de
  documentos el flujo está pensado para carpetas en PC; un archivo muy pesado puede topar
  con los límites de subida del canal.
