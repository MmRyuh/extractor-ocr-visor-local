# Extractor OCR & Visor Local

Aplicación de escritorio ligera con **Drag & Drop** para procesar PDFs e imágenes 100 % en local (0 tokens de API) y guardar los resultados en formato `.md` dentro de `inbox/`.

## Qué hace
- **PDFs (incluidos escaneados):** aplica OCR local con `OCRmyPDF` (`spa+eng`) y convierte a Markdown con `MarkItDown`.
- **Imágenes / Infografías:** analiza con `Ollama` (`qwen2.5vl:7b`). Si la imagen supera `1400 px` de alto, la divide automáticamente en franjas horizontales solapadas y unifica la extracción para conservar cifras, código y diagramas.

## Requisitos
- Python 3.10+
- [Tesseract OCR](https://github.com/UB-Mannheim/tesseract/wiki) y [Ghostscript](https://www.ghostscript.com/) instalados en Windows.
- [Ollama](https://ollama.com/) con el modelo descargado:
  ```bash
  ollama pull qwen2.5vl:7b
  ```

## Instalación y uso
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py
```

### Compilar `.exe` sin consola CMD
```powershell
pyinstaller --noconfirm --noconsole --onefile --name ExtractorOCRVisor --icon=icon.ico --collect-all tkinterdnd2 --collect-all magika --distpath . app.py
```
