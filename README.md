# Metodología de lectura masiva de PDF con agentes de IA

**Herramientas primero, ojos después, cotejo siempre.**

Una forma de trabajar, probada en la práctica, para que un agente de IA (Claude, Codex, Gemini u otro) lea
cientos de documentos PDF escaneados, extraiga sus datos, los coteje contra otra fuente y produzca un
entregable con evidencia verificable: cada dato se puede rastrear hasta su archivo y su página.

Surgió del trabajo documental de una lotificación en una notaría de Campeche (2026), donde había que cotejar
cientos de certificados escaneados contra borradores en Word para preparar una escritura de división. Sirve
para lotificaciones y divisiones de predios, y para cualquier tarea con muchos PDF: expedientes,
constancias, certificados, identificaciones, estados de cuenta, etc.

## Contenido

| Carpeta | Qué hay |
|---|---|
| [`docs/METODOLOGIA.md`](docs/METODOLOGIA.md) | La metodología completa: cuándo usarla, contrato documental, flujo paso a paso, contratos de datos, lecciones aprendidas e instrucción para arrancar con un agente. **Empieza aquí.** |
| [`plantillas/`](plantillas) | `AGENTS_plantilla.md` (reglas del proyecto para cualquier agente) y `CLAUDE.md`. |
| [`herramientas/`](herramientas) | Scripts de Python reutilizables (ver abajo). |
| [`ejemplo/`](ejemplo) | PDF ficticio, configuración y datos esperados para probar todo de punta a punta. |

## Herramientas

| Script | Paso del flujo | Qué hace |
|---|---|---|
| `preparar_ocr.py` | Preparar | Renderiza cada página (pdftoppm), aplica OCR (Tesseract), clasifica la página y toma la identidad **del contenido**, no del número de página. Guarda caché y huella SHA-256. |
| `celdas.py` | Leer tablas | Detecta la rejilla de una tabla escaneada (OpenCV) y hace OCR **celda por celda**: mucho más confiable que el OCR de página completa para tablas numéricas. |
| `cotejo_tabla.py` | Cotejar | Compara cada renglón leído contra el esperado, columna por columna, y genera `cotejo.json` y `cotejo.xlsx` con las diferencias para revisión visual. |
| `recortes.py` | Revisión visual | Junta recortes de varias páginas en una imagen para que el agente o la persona revise rápido. |
| `letras.py` | Redactar | Números, rumbos, distancias e importes en letras para instrumentos notariales; arma párrafos de descripción por rumbos y distancias. |

## Requisitos

- Python 3.10 o superior: `pip install -r requirements.txt`
- [Tesseract OCR](https://github.com/tesseract-ocr/tesseract) con el idioma español (`spa`, de preferencia
  el modelo de `tessdata_best`).
- Poppler (`pdftoppm`, `pdfinfo`).

## Prueba rápida

```sh
python ejemplo/crear_pdf_ejemplo.py
python herramientas/preparar_ocr.py ejemplo/ejemplo.pdf salida --config ejemplo/config_ejemplo.json
python herramientas/cotejo_tabla.py salida --config ejemplo/config_ejemplo.json --esperado ejemplo/esperado_ejemplo.json
python -m unittest discover -s herramientas/tests -v
```

Resultado esperado: `tablas 2 · diferencias 0 · campos que coinciden 34`.

## Cómo usarlo con tu agente

1. Copia `plantillas/AGENTS_plantilla.md` a la raíz de tu proyecto como `AGENTS.md` y llena el **contrato
   documental** (qué fuente manda para cada dato, qué hacer si difieren o faltan, qué totales se validan).
2. Pon `CLAUDE.md` (una línea: `@AGENTS.md`) si usas Claude.
3. Dale al agente la instrucción de arranque de la sección 10 de `docs/METODOLOGIA.md`.
4. Ajusta `config.json` a tus documentos: palabras clave de cada tipo de página, expresión regular de la
   identidad y columnas de la tabla.

## Principios que no cambian

1. Se conservan por separado la fuente, el OCR, la lectura visual y el dato usado en el entregable.
2. La identidad se toma del contenido, nunca del nombre del archivo ni del orden de las páginas.
3. El OCR propone; la revisión visual confirma. Nunca se presenta el OCR como lectura visual.
4. Los documentos fuente nunca se modifican; lo que se corrige es el entregable, con registro del cambio.
5. Trabajo por paquetes, con estado guardado, versiones (`_v2`, `_v3`) y una validación de totales al final.

## Privacidad

Este repositorio no contiene datos reales. **No subas documentos, salidas ni datos de clientes** a un
repositorio público; el `.gitignore` incluido excluye por defecto PDF, Word, Excel y carpetas de salida.

## Licencia

[MIT](LICENSE) © 2026 Erik Cano.
