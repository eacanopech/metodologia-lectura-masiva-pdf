# Metodología de lectura masiva de PDF con agentes de IA

**Herramientas primero, ojos después, cotejo siempre.**

Una forma de trabajar, probada en la práctica, para que un agente de IA (Claude, Codex, Gemini u otro) lea
cientos de documentos PDF escaneados, extraiga sus datos, los coteje contra otra fuente y produzca un
entregable con evidencia verificable: cada dato se puede rastrear hasta su archivo y su página.

Surgió del trabajo documental de una lotificación en una notaría de Campeche (2026), donde había que cotejar
cientos de certificados escaneados contra borradores en Word para preparar una escritura de división. Sirve
para lotificaciones y divisiones de predios, y para cualquier tarea con muchos PDF: expedientes,
constancias, certificados, identificaciones, estados de cuenta, etc.

## Paso 0 — Tesseract: verificar antes de todo

El OCR es el primer paso del flujo y depende de Tesseract con el modelo de español.
**Antes de cualquier otro comando, el agente verifica que esté instalado; si falta,
se detiene y le indica al usuario cómo instalarlo. Sin Tesseract no se avanza.**

En cualquier terminal:

```sh
tesseract --version
tesseract --list-langs
```

En la lista de idiomas debe aparecer `spa`. Si el comando no se reconoce, Tesseract no está
instalado o no está en el PATH. Si la lista no trae `spa`, falta el modelo de español.

### Windows

Instalador oficial (UB-Mannheim, los builds estándar de Tesseract 5 para Windows):

1. Descargar el instalador de 64 bits (`tesseract-ocr-w64-setup-5.x.exe`) desde
   https://github.com/UB-Mannheim/tesseract/wiki y ejecutarlo, marcando **Spanish**
   entre los idiomas adicionales.
2. O en PowerShell: `winget install UB-Mannheim.TesseractOCR`
3. Cerrar y abrir una terminal nueva (la ventana vieja no recoge el PATH nuevo) y
   verificar con los comandos de arriba.

Si `tesseract --list-langs` no muestra `spa`, copiar el archivo `spa.traineddata` del
modelo `tessdata_best` a `C:\Program Files\Tesseract-OCR\tessdata\`. En PowerShell
como administrador:

```powershell
Invoke-WebRequest -Uri "https://github.com/tesseract-ocr/tessdata_best/raw/main/spa.traineddata" -OutFile "C:\Program Files\Tesseract-OCR\tessdata\spa.traineddata"
```

Variante portable (la que prescribe la metodología): descargar el ZIP de UB-Mannheim y
descomprimirlo en `SALIDAS\_herramientas\tesseract\`, sin tocar el PATH; en ese caso el
script apunta al ejecutable con `pytesseract.pytesseract.tesseract_cmd`.

### Linux

```sh
sudo apt-get update
sudo apt-get install -y tesseract-ocr tesseract-ocr-spa
```

El paquete `tesseract-ocr-spa` de la distribución trae el modelo `fast`; la metodología
prescribe el modelo `best` (más preciso). Para usarlo, reemplazar el archivo
`spa.traineddata` por el de `tessdata_best`:

```sh
sudo curl -sL -o /usr/share/tesseract-ocr/5/tessdata/spa.traineddata https://github.com/tesseract-ocr/tessdata_best/raw/main/spa.traineddata
```

(Ruta de ejemplo en Ubuntu/Debian; la carpeta `tessdata` depende de la instalación:
verificarla con `tesseract --list-langs`.)

### Si usas Muse desde el móvil (WhatsApp)

No necesitas instalar nada en el teléfono. El flujo corre en el ambiente del agente
(Muse): tú envías el PDF por WhatsApp pidiendo la revisión y el agente hace el
inventario, el OCR, la lectura visual, el cotejo y los entregables, y te los devuelve
por el mismo canal. El Paso 0 aplica al ambiente del agente, no a tu teléfono: el
agente verifica su propio Tesseract antes de empezar y, si falta, lo instala o te
avisa. Nota: el ambiente del agente se puede reemplazar y lo instalado fuera de su
carpeta personal no persiste, por eso el Paso 0 se verifica en cada sesión. Límites:
un PDF o unos cuantos por WhatsApp funcionan bien; para cientos de documentos, el
flujo está pensado para carpetas en PC; y un archivo muy pesado puede topar con los
límites de subida del canal.

### macOS

```sh
brew install tesseract
```

Si `spa` no aparece en la lista, copiar `spa.traineddata` de `tessdata_best` a la
carpeta `tessdata` de la instalación (`$(brew --prefix)/share/tessdata/`).

## Contenido

| Carpeta | Qué hay |
|---|---|
| [`docs/METODOLOGIA.md`](docs/METODOLOGIA.md) | La metodología completa: cuándo usarla, contrato documental, flujo paso a paso, contratos de datos, lecciones aprendidas e instrucción para arrancar con un agente. **Empieza aquí.** |
| [`plantillas/`](plantillas) | `AGENTS_plantilla.md` (reglas del proyecto para cualquier agente) y `CLAUDE.md`. |
| [`skills/`](skills) | `lectura-masiva-pdf/SKILL.md`: skill para cualquier agente (Muse, Claude, Codex) — verifica Tesseract primero e inicia el flujo de transcripción o verificación de PDF escaneados. |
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
  el modelo de `tessdata_best`). Instalación y verificación: ver **Paso 0** arriba.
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

Antes de todo, el agente verifica Tesseract según el **Paso 0**: si falta, se detiene y le indica
al usuario cómo instalarlo.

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
