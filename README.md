<div align="center">

# Extractor OCR & Visor Local

**Convierte PDFs escaneados, documentos e imágenes densas en Markdown estructurado (`.md`) 100 % en local — sin APIs externas ni consumo de tokens.**

[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Ollama](https://img.shields.io/badge/Ollama-qwen2.5vl%3A7b-000000?logo=ollama&logoColor=white)](https://ollama.com/)
[![Windows Portable](https://img.shields.io/badge/Windows-Portable%20.exe-0078D6?logo=windows&logoColor=white)](../../releases)
[![License](https://img.shields.io/badge/License-Open%20Source-2EA44F)](LICENSE)

</div>

---

## ¿Por qué usar esta herramienta?

Enviar PDFs escaneados o infografías pesadas directamente a un modelo en la nube consume miles de tokens y puede exponer documentos privados. **Extractor OCR & Visor Local** procesa todo en tu propia máquina y entrega archivos `.md` listos para cualquier agente o flujo de trabajo.

| Tipo de archivo | Motor local | Qué hace |
| :--- | :--- | :--- |
| **PDFs (texto o escaneados)** | `OCRmyPDF` (`spa+eng`) + `MarkItDown` | Añade capa OCR si falta y exporta Markdown limpio. |
| **Imágenes / Infografías** | `Ollama` (`qwen2.5vl:7b`) | Analiza en bloques solapados si la imagen es alta (>1400 px) para conservar cifras, código y diagramas. |

---

## Características principales

- **Drag & Drop nativo:** arrastra uno o varios archivos a la ventana y obtén los `.md` en `inbox/`.
- **Ejecutable portable sin CMD:** `ExtractorOCRVisor.exe` funciona de forma independiente sin abrir ventanas de consola.
- **Gestión segura de VRAM:** procesa archivos de forma secuencial y descarga el modelo de la GPU (`keep_alive=0`) inmediatamente al cerrar la aplicación.
- **Privacidad total:** cero telemetría, cero claves API, procesamiento 100 % offline.

---

## Requisitos

- **Windows 10/11** (para el `.exe` portable) o **Python 3.10+**
- [Tesseract OCR](https://github.com/UB-Mannheim/tesseract/wiki) y [Ghostscript](https://www.ghostscript.com/) *(para OCR en PDFs escaneados)*
- [Ollama](https://ollama.com/) con el modelo de visión descargado:
  ```bash
  ollama pull qwen2.5vl:7b
  ```

---

## Uso rápido

### Opción A: Ejecutable portable (`.exe`)
1. Descarga `ExtractorOCRVisor.exe` desde [Releases](../../releases).
2. Haz doble clic para abrir la aplicación (creará automáticamente la carpeta `inbox/` junto al ejecutable).
3. Arrastra tus PDFs o imágenes.

### Opción B: Desde código fuente
```powershell
git clone https://github.com/MmRyuh/extractor-ocr-visor-local.git
cd extractor-ocr-visor-local
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py
```

---

## Licencia

Distribuido bajo licencia libre. Consulta [LICENSE](LICENSE) para más información.
