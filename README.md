# Extractor OCR & Visor Local

> Convierte PDFs escaneados e imágenes en **Markdown estructurado (`.md`)** 100 % en local, sin gastar tokens de API.

[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![Ollama](https://img.shields.io/badge/Ollama-qwen2.5vl%3A7b-black.svg)](https://ollama.com/)
[![License](https://img.shields.io/badge/License-Open%20Source-green.svg)](LICENSE)

---

## Qué hace
- **PDFs (incluidos escaneados):** aplica OCR local con `OCRmyPDF` (`spa+eng`) y convierte a Markdown limpio con `MarkItDown`.
- **Imágenes / Infografías:** analiza en local con `Ollama` (`qwen2.5vl:7b`). Si la imagen supera `1400 px` de alto, la divide automáticamente en franjas horizontales solapadas y unifica la extracción para conservar cifras, código y diagramas.
- **Drag & Drop nativo:** arrastra uno o varios archivos a la ventana (o usa `ExtractorOCRVisor.exe` sin consola CMD) y recibe los `.md` en `inbox/`.

---

## Requisitos
- **Windows** (para el `.exe`) o **Python 3.10+**
- [Tesseract OCR](https://github.com/UB-Mannheim/tesseract/wiki) y [Ghostscript](https://www.ghostscript.com/)
- [Ollama](https://ollama.com/) con el modelo descargado:
  ```bash
  ollama pull qwen2.5vl:7b
  ```

---

## Uso rápido

### Opción A: Ejecutable (`.exe`)
Descarga `ExtractorOCRVisor.exe` desde [Releases](../../releases) y ejecútalo con doble clic (no abre ventana CMD).

### Opción B: Desde código fuente
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py
```
