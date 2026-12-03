# Metodología de lectura masiva de PDF con herramientas + revisión visual

**Flujo "por paquetes": herramientas primero, ojos después, cotejo siempre.**

Documento de referencia para retomar, con cualquier agente (Claude, Codex, Gemini u otro), tareas que
impliquen leer muchos PDF (o PDF de muchas hojas), extraer datos, cotejarlos contra otra fuente y producir
entregables con evidencia verificable.

- **Antecedente:** el flujo surgió del trabajo documental de una lotificación en una notaría de Campeche
  (2026), donde hubo que cotejar cientos de documentos escaneados contra borradores en Word para preparar una
  escritura de división. Sirve, por ejemplo, para **lotificaciones o divisiones de predios**, y en general para
  cualquier tarea con muchos PDF que deban leerse, cotejarse y convertirse en un entregable.
- **Autor:** Lic. Erik Cano.

---

## 1. Cuándo usar este flujo

Úsalo cuando se cumplan dos o más de estas condiciones:

- Hay **decenas o cientos de documentos** o páginas (expedientes, constancias, certificados, INE, recibos,
  estados de cuenta, avisos, actas).
- Los PDF son **escaneos** (imagen) y no texto seleccionable, o son mixtos.
- Hay que **cruzar** la información con otra fuente (un Word, un Excel, un sistema, otro juego de escaneos).
- El resultado tiene **efectos jurídicos o económicos**: cada dato debe poder rastrearse hasta su archivo y
  página.
- El trabajo no cabe en una sola sesión y debe poder **reanudarse** sin repetir lo hecho.

No hace falta para leer 3 o 4 documentos: ahí basta la lectura directa.

---

## 2. Idea central

| Quién | Hace | No hace |
|---|---|---|
| **Scripts (Python)** | Inventario, huellas SHA-256, separar páginas, convertir a imagen, OCR, organizar evidencia, comparar valores, generar Word/Excel/JSON, verificar totales. | Decidir qué dato es correcto cuando hay duda. |
| **Motor OCR (Tesseract `spa`)** | Proponer texto y su posición en la imagen. | Dar el dato final. El OCR es un **candidato**. |
| **Agente con visión** | Mirar cada imagen (o recorte) y transcribir lo que se lee con certeza; confirmar o corregir al OCR. | Copiar el OCR y presentarlo como lectura visual. Inventar lo que no se lee. |
| **Usuario** | Fijar qué fuente manda, resolver lo que el agente marque como REVISAR. | — |

Tres reglas que no cambian:

1. **Se conservan por separado:** la fuente, el OCR, la lectura visual y el dato que se usó en el
   entregable. Así siempre se puede explicar de dónde salió cada valor.
2. **La identidad se toma del contenido, nunca del nombre del archivo ni del orden de las páginas.** (Un desfase de
   una sola página entre dos juegos de documentos basta para cruzar datos entre expedientes.)
3. **Trabajo por paquetes** (normalmente de 100), con estado guardado, para poder pausar, reanudar y
   revisar por partes.

---

## 3. Antes de empezar: el contrato documental

Ningún script se escribe antes de llenar esta tabla con el usuario. Es lo que evita las dudas a mitad del
trabajo.

| Dato | Fuente que manda | Fuente de apoyo | Si difieren | Si falta |
|---|---|---|---|---|
| *ej. identidad del expediente* | *documento firmado escaneado* | *Word / sistema* | *se corrige conforme al firmado y se registra* | *`[FALTA: dato]`, estatus REVISAR* |
| … | … | … | … | … |

Además, definir:

- **Identificador único** de cada expediente (folio, fracción, CURP, número de escritura…) y en qué parte
  del documento aparece.
- **Validaciones obligatorias** (por ejemplo, en una división de predio: la suma de las superficies
  de lo dividido debe ser igual a la superficie del predio de origen) y **qué NO se valida** (por ejemplo, no se recalcula
  geometría: la autoridad emisora responde de ella).
- **Valor de relleno** para datos que no puedan determinarse (por ejemplo, en una lotificación: "colindando con
  ÁREA PRIVATIVA", después de agotar documento firmado → croquis → planos).
- **Qué se puede corregir y qué no:** los documentos fuente **nunca** se modifican; lo que se corrige es el
  entregable.

Todo esto se escribe en el `AGENTS.md` del proyecto (§9) antes de la primera corrida.

### Criterio de prevalencia (ámbito notarial)

Para una escritura **valen los anexos firmados**. Si un borrador (Word, Excel, captura) difiere del
documento firmado y escaneado, **se corrige conforme al escaneo** y se deja constancia. Los cuadros,
superficies e importes se reproducen **tal cual** vienen en el firmado, sin medir ni recalcular.

---

## 4. Estructura de carpetas

```text
PROYECTO\
├── AGENTS.md            ← reglas del proyecto (contrato documental + criterios vigentes §0)
├── README.md            ← guía corta para el usuario
├── CLAUDE.md            ← una línea: @AGENTS.md
├── FUENTE_1\            ← solo lectura (p. ej. PDF escaneados)
├── FUENTE_2\            ← solo lectura (p. ej. Word / Excel de captura)
└── SALIDAS\             ← ÚNICO lugar donde escriben los agentes
    ├── _script\         ← herramientas y pruebas (test_*.py)
    ├── _herramientas\   ← Tesseract portátil, modelos (no reinstalar)
    ├── Paquete_001_0001-0100\
    │   ├── _evidencia\  ← imágenes, OCR por página, lecturas visuales (JSON)
    │   ├── CONTROL_Paquete_001.xlsx
    │   ├── RESULTADO_Paquete_001.docx
    │   ├── datos_Paquete_001.json
    │   └── bitacora_Paquete_001.txt
    ├── Paquete_002_0101-0200\ …
    ├── REGISTRO_DISCREPANCIAS.xlsx   ← acumulado de todos los paquetes
    └── RESUMEN_FINAL.txt
```

Reglas de carpetas:

- Las fuentes son **solo lectura**; se toma su SHA-256 al inicio y al final de cada paquete. Si una
  cambia durante el trabajo, se detiene y se avisa.
- **Nunca se sobrescribe** un paquete: si existe, se crea `_v2`, `_v3`…
- Los entregables finales (escritura, informe) van en una subcarpeta con fecha dentro de `SALIDAS`, también
  versionados (`_v2`, `_v3`).

---

## 5. Herramientas

Este repositorio trae implementados los pasos centrales en [`herramientas/`](../herramientas): `preparar_ocr.py`
(render + OCR + clasificación + identidad por contenido), `celdas.py` (OCR de tablas celda por celda),
`cotejo_tabla.py` (cotejo campo por campo con Excel de diferencias), `recortes.py` (imágenes para revisión
visual) y `letras.py` (números, rumbos e importes en letras). Ver el [README](../README.md).

| Necesidad | Herramienta | Nota |
|---|---|---|
| Lenguaje | Python 3 | Usar el que ya exista en la máquina; no crear entornos dentro del proyecto. |
| PDF → imagen | `pdftoppm` (Poppler) o `pypdf` | `pdftoppm -r 200` **renderiza la página completa**. `pypdf` extrae la imagen incrustada: rápido, pero solo sirve si cada página es **una** imagen completa; verificarlo. |
| OCR | Tesseract 5 + modelo `spa` (tessdata_best), vía `pytesseract` | Ruta explícita al ejecutable; `image_to_data` para obtener palabras **con posición**; `--psm 3` por defecto, `--psm 6` para tablas. **Verificar antes de empezar (Paso 0 del README): sin Tesseract + `spa` no se avanza.** |
| Imágenes | Pillow | Recortes de campos, JPEG calidad 85, lado mayor ≤ 2200 px para la evidencia. |
| Word | `python-docx`, `lxml` | Un `.docx` es un ZIP: los datos están en `word/document.xml`, las imágenes en `word/media/`. |
| Excel | `openpyxl` | Totales con fórmula **y** valor calculado. |
| Comparación numérica | `decimal.Decimal` | Sin tolerancias ni redondeos; los literales originales se conservan como texto (`25.00` ≠ `25.0` como texto). |
| Visión | La propia del agente | Sobre imágenes de `_evidencia` o recortes generados por las cajas del OCR. |

Configuración mínima del OCR (Windows, portátil):

```python
import os, sys
from pathlib import Path
BASE = Path(r"D:\PROYECTO")
sys.path.insert(0, str(BASE / "SALIDAS" / "_herramientas" / "python"))
os.environ["OMP_THREAD_LIMIT"] = "1"          # 1 hilo por proceso; paralelizar por páginas (máx. 4)
import pytesseract
pytesseract.pytesseract.tesseract_cmd = str(BASE / "SALIDAS" / "_herramientas" / "tesseract" / "tesseract.exe")
datos = pytesseract.image_to_data(imagen, lang="spa", config="--psm 3",
                                  output_type=pytesseract.Output.DICT)
```

Registrar desde el principio: versión del motor y del modelo, origen (URL) y SHA-256. Instalar solo
`pytesseract` **no** instala el motor.

---

## 6. El flujo, paso a paso

```mermaid
flowchart TD
    A[0. Contrato documental y AGENTS.md] --> B[1. Inventario, pruebas y SHA-256]
    B --> C[2. Preparar paquete: páginas → imágenes → OCR]
    C --> D[3. Lectura visual del agente]
    D --> E[4. Cotejo automático contra la otra fuente]
    E --> F[5. Generar entregables del paquete]
    F --> G[6. Registrar discrepancias y estado]
    G -->|siguiente paquete| C
    G --> H[7. Cierre: cobertura, totales, huellas, resumen]
    H --> I[8. Entregable final versionado]
```

### Paso 0. Contrato documental

Llenar §3 con el usuario y escribirlo en `AGENTS.md`. Revisar a mano **una muestra** de 5–10 documentos
para conocer el formato real (¿texto o escaneo?, ¿una o dos hojas por expediente?, ¿rotadas?, ¿tablas?).

### Paso 1. Inventario y protección

- Listar todos los archivos fuente, contar páginas, calcular SHA-256.
- Identificar expedientes **por su contenido** (OCR de la zona del identificador) y detectar duplicados,
  faltantes y páginas sin identidad.
- Verificar Tesseract: `tesseract --version` y `tesseract --list-langs` (debe aparecer `spa`). Si falta
  el motor o el modelo, **no se avanza**: el agente le indica al usuario cómo instalarlo (README, Paso 0)
  y se detiene hasta que esté instalado.
- Correr las pruebas unitarias (`python -m unittest discover -v`). Si fallan, no se avanza.
- Guardar el estado de la corrida en `SALIDAS\_corrida_actual.json`.

### Paso 2. Preparar el paquete (100 expedientes)

- Separar las páginas del rango, convertirlas a imagen y guardar el JPEG de evidencia.
- OCR por página → JSON con texto, líneas, cajas `[izq, arriba, der, abajo]` y **campos candidatos**
  extraídos con expresiones regulares adaptadas al formato (p. ej. `FOLIO\s+(\d+)`,
  `\$\s*[\d,]+\.\d{2}`, `SUPERFICIE\s*=\s*([\d,\.]+)`).
- Clave única de cada página: `tipo|archivo.pdf|página` (página base 1).
- Los rangos se seleccionan por la identidad que proponga el OCR, **y** se revisa la cobertura: una
  identidad mal leída puede dejar una página fuera.

### Paso 3. Lectura visual

El agente abre **cada** imagen (o los recortes de los campos) y transcribe solo lo que lee con certeza en
los JSON de captura (§7). Reglas:

- El OCR orienta; la lectura visual es **independiente**. Nunca se copia el OCR al archivo visual.
- En tablas (cuadros de construcción, estados de cuenta) se captura **renglón por renglón con clave
  explícita** (p. ej. `"1→2"`), nunca listas por posición: el número de renglones puede no coincidir.
- Si algo no se lee, se deja vacío; el cotejo lo marca. No se completa "por lógica".
- Donde OCR y visual difieran, quedan las dos lecturas; manda la visual y el expediente queda REVISAR
  (categoría LECTURA).

### Paso 4. Cotejo automático

El script compara, campo por campo y con `Decimal`:

- OCR vs lectura visual del mismo documento (categoría **LECTURA**).
- Documento A vs documento B (p. ej. Word vs escaneo firmado) (categoría **DOCUMENTO_VS_DOCUMENTO**).
- Consistencia interna (secuencia de renglones, cierre, duplicados, identidad del título vs del cuerpo).
- Faltantes y duplicados de páginas (categoría **FALTANTE**).

Cada diferencia se aplica según el contrato (§3): si manda el firmado, el entregable usa el firmado y la
diferencia se registra como **CORREGIDO CONFORME A ESCANEO**; si no hay criterio, se registra como
**PENDIENTE** con el documento probable a revisar.

### Paso 5. Generar entregables del paquete

Todo se genera desde **un mismo conjunto de datos** (el JSON del paquete), para que Word, Excel, JSON y
bitácora digan lo mismo.

- **Excel de control:** hoja de expedientes (OK / REVISAR en amarillo), hoja de detalle (renglones), hoja de
  discrepancias, hoja de cotejo OCR/visual.
- **Word / texto final** con el formato exigido.
- **JSON** con todo lo extraído, leído y decidido (útil para SGNOT u otros sistemas).
- **Bitácora** generada por el script (no a mano): fuentes, huellas, conteos, motivos de REVISAR.

Estatus: **OK** solo si no hay ninguna discrepancia ni faltante; todo lo demás es **REVISAR**.

### Paso 6. Registrar y continuar

- Agregar las discrepancias al `REGISTRO_DISCREPANCIAS.xlsx` acumulado (conservando lo que el usuario ya
  marcó CORREGIDO / ACEPTADO).
- Guardar estado y pasar al siguiente paquete **sin pedir autorización** para lo que ya está autorizado
  por las reglas. Solo se detiene si cambia una fuente, fallan las pruebas o no se puede escribir.

### Paso 7. Cierre de la corrida

- Cobertura: cada expediente esperado aparece una sola vez; no sobran ni faltan páginas.
- **Validación de totales** que fije el contrato (sumas de superficies, importes, conteos). Si no cuadra,
  se reporta la diferencia y **qué expedientes la causan**.
- SHA-256 de las fuentes sin cambios.
- `RESUMEN_FINAL.txt`: paquetes y rutas, OK/REVISAR por paquete, discrepancias agrupadas por documento
  probable a revisar, faltantes, estado de huellas.

### Paso 8. Entregable final

Se arma desde los datos del cierre (no desde copias sueltas), en una versión nueva (`_v2`, `_v3`) con un
**control de cambios** en Excel: expediente, campo, antes, ahora y fundamento (archivo y página).

---

## 7. Contratos de datos (JSON)

**Documento escaneado — clave completa por página:**

```json
{
  "certificado|CERTIFICADOS 101 A 200.pdf|7": {
    "identidad": "107",
    "numero_oficial": "552",
    "superficie": "412.098",
    "importe": "54.85",
    "metodo": "lectura visual",
    "imagen": "_evidencia/pdf/CERT_101_200_p007.jpg"
  }
}
```

**Tabla dentro de un documento — renglones con clave explícita:**

```json
{
  "107": {
    "renglones": {
      "1→2": {"rumbo": "S 86°19'00.25\" E", "distancia": "25.02", "colindancia": "LOTE 551"},
      "2→3": {"rumbo": "S 05°54'01.24\" W", "distancia": "16.97", "colindancia": ""}
    },
    "lectura_parcial": false
  }
}
```

- Todos los valores como **cadena** (se conservan ceros, letras y decimales).
- Vacío = no identificado (el cotejo lo marca).
- La asociación con el expediente se hace por la identidad leída, no por el número de página.

**Registro de discrepancias — columnas:**
ID · Paquete · Expediente · Categoría · Código · Campo · Valor fuente A · Valor fuente B · Archivo y página ·
Documento probable a revisar · Criterio aplicado · Impacto en el entregable (SÍ/NO) · Estatus
(PENDIENTE / CORREGIDO CONFORME A ESCANEO / ACEPTADO) · Resolución y fecha.

---

## 8. Lecciones aprendidas

1. **No asignar por número de página.** Un desfase de una página entre dos juegos de escaneos basta para
   que el importe de un expediente se pegue a otro. Siempre unir por identidad leída y, en el cotejo, verificar que
   número, superficie e importe sean del **mismo** documento.
2. **Validar el generador contra la salida anterior.** Antes de regenerar textos, el nuevo generador debe
   reproducir **letra por letra** los entregables ya aprobados (todos, sin excepción). Solo entonces se
   usa para lo nuevo.
3. **La suma de control descubre errores de documentos.** Cuando el total no cuadra, la
   diferencia suele explicarse exacta con unos pocos expedientes cuyo borrador no coincide con el documento
   firmado.
4. **Los rótulos pueden omitir sufijos** (por ejemplo "397" por "397A") y referirse a otro expediente
   existente. Cotejar contra la lista de identidades válidas.
5. **Los criterios del usuario se escriben en `AGENTS.md §0` en cuanto se dan**, con fecha y "prevalece
   sobre lo demás", y se marcan como sustituidas las reglas anteriores. Así la siguiente sesión no
   pregunta lo mismo ni revierte una decisión. Respaldar el `AGENTS.md` antes de editarlo.
6. **Lo provisional se marca como provisional.** Si un dato se llenó por un método que el usuario después
   no acepta (por ejemplo, datos deducidos por un método
   auxiliar), se anota en §0 para sustituirlo en el
   siguiente cotejo.
7. **Extraer la imagen incrustada (`page.images[0]`) no es renderizar la página.** Funciona solo si cada
   página es una sola imagen completa; si no, usar `pdftoppm`.
8. **Escaneo de calidad:** 300 dpi, escala de grises, hojas derechas y completas. El blanco y negro puro
   borra decimales y segundos.
9. **Primero lo más delicado.** Si el tiempo aprieta (firma próxima), cotejar primero los expedientes que
   ya tuvieron diferencias y luego el resto.

---

## 9. Plantilla de `AGENTS.md` para un proyecto nuevo

```markdown
# AGENTS.md — <Nombre del proyecto>

## 0. CRITERIOS VIGENTES DEL USUARIO — PREVALECEN SOBRE TODO LO DEMÁS
(fecha) 1. Fuente que manda: … 2. Si difieren: … 3. Qué no se valida/calcula: …
4. Validación de totales obligatoria: … 5. Relleno para datos no determinables: …
### Estado al (fecha)
- Último entregable vigente: …  - Provisional / pendiente: …

## 1. Objetivo y entregables
## 2. Mapa de carpetas (fuentes solo lectura, SALIDAS)
## 3. Reglas absolutas (no modificar fuentes, no sobrescribir paquetes, no inventar, SHA-256, paquetes de 100,
##    trabajo continuo, causas únicas para detenerse)
## 4. Herramientas autorizadas (Python, Tesseract y rutas; no instalar sin autorización)
## 5. Contrato documental (tabla §3 de la metodología)
## 6. Flujo por paquete y comandos
## 7. Formato de capturas (JSON) y de discrepancias
## 8. Redacción / formato del entregable
## 9. Entregables por paquete y resumen final
```

Y un `CLAUDE.md` con una sola línea: `@AGENTS.md`.

---

## 10. Instrucción para arrancar con otro agente

> Lee `METODOLOGIA_LECTURA_MASIVA_PDF.md` y el `AGENTS.md` del proyecto. Antes de escribir código,
> confirma el contrato documental (qué fuente manda para cada dato, qué hacer si difieren y si faltan, qué
> validación de totales es obligatoria). Inventaría las fuentes por contenido y con SHA-256, revisa una
> muestra, reutiliza las herramientas ya instaladas (Python, Tesseract `spa`) y trabaja en paquetes de 100:
> preparar (imágenes + OCR con posiciones) → lectura visual independiente → cotejo automático →
> entregables desde un solo JSON → registro de discrepancias. No modifiques fuentes, no sobrescribas
> paquetes, no presentes el OCR como lectura visual ni asignes datos por número de página. Al terminar,
> verifica cobertura, totales y huellas, entrega el resumen final y anota en `AGENTS.md §0` cualquier
> criterio nuevo que yo te dé.

---
