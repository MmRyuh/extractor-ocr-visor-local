import io
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, scrolledtext

import ocrmypdf
import ollama
from markitdown import MarkItDown
from PIL import Image
from tkinterdnd2 import DND_FILES, TkinterDnD

if getattr(sys, "frozen", False):
    BASE_DIR = Path(sys.executable).resolve().parent
    RESOURCE_DIR = Path(getattr(sys, "_MEIPASS", BASE_DIR))
else:
    BASE_DIR = Path(__file__).resolve().parent
    RESOURCE_DIR = BASE_DIR

INBOX_DIR = BASE_DIR / "inbox"
INBOX_DIR.mkdir(parents=True, exist_ok=True)

VISION_MODEL = "qwen2.5vl:7b"
MAX_WIDTH = 1600
TILE_HEIGHT = 1100
TILE_OVERLAP = 160
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}
_PROCESS_LOCK = threading.Lock()
_OLLAMA_PROC: subprocess.Popen | None = None

EXTRACT_PROMPT = (
    "Eres un extractor técnico de alta precisión. Analiza esta imagen y extrae "
    "TODO su contenido útil para un agente ejecutor en español, en formato Markdown.\n"
    "Reglas obligatorias:\n"
    "1. Transcribe TODOS los números, cifras, porcentajes, métricas (ej. Antes/Después), "
    "unidades, fechas y nombres de modelos/herramientas exactamente como aparecen.\n"
    "2. Transcribe literalmente cualquier snippet de código, JSON, comando o fórmula.\n"
    "3. Si hay diagramas o flujos con flechas, descríbelos paso a paso.\n"
    "4. Si es una fotografía de escena/objeto/espacio, describe objetos, distribución, "
    "materiales, colores y cualquier texto visible.\n"
    "5. No resumas omitiendo datos; sé directo y completo."
)


def _is_ollama_listening() -> bool:
    try:
        with socket.create_connection(("127.0.0.1", 11434), timeout=1):
            return True
    except OSError:
        return False


def _find_ollama_exe() -> str:
    found = shutil.which("ollama")
    if found:
        return found
    local_app = os.environ.get("LOCALAPPDATA", "")
    candidate = Path(local_app) / "Programs" / "Ollama" / "ollama.exe"
    if candidate.exists():
        return str(candidate)
    raise RuntimeError(
        "No se encontró Ollama. Instálalo desde https://ollama.com/ y ejecuta: ollama pull qwen2.5vl:7b"
    )


def _ensure_system_paths() -> None:
    """Agrega rutas comunes de Tesseract, Ghostscript y Ollama en Windows al PATH."""
    local_app = os.environ.get("LOCALAPPDATA", "")
    extra_dirs = [
        r"C:\Program Files\Tesseract-OCR",
        r"C:\Program Files (x86)\Tesseract-OCR",
        str(Path(local_app) / "Programs" / "Tesseract-OCR") if local_app else "",
        r"C:\Program Files\gs",
        r"C:\Program Files (x86)\gs",
    ]
    current_path = os.environ.get("PATH", "")
    additions = []
    for d in extra_dirs:
        if not d or not os.path.isdir(d):
            continue
        if d.endswith("gs"):
            for sub in Path(d).glob("gs*/bin"):
                if str(sub) not in current_path:
                    additions.append(str(sub))
        elif d not in current_path:
            additions.append(d)
    if additions:
        os.environ["PATH"] = os.pathsep.join(additions) + os.pathsep + current_path


def _ensure_ollama_running() -> None:
    """Inicia 'ollama serve' en segundo plano si no está escuchando en el puerto 11434."""
    global _OLLAMA_PROC
    if _is_ollama_listening():
        return

    ollama_exe = _find_ollama_exe()
    creation_flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    _OLLAMA_PROC = subprocess.Popen(
        [ollama_exe, "serve"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=creation_flags,
    )
    for _ in range(20):
        time.sleep(0.5)
        if _is_ollama_listening():
            return
    raise RuntimeError("No se pudo iniciar Ollama en el puerto 11434.")


def _ensure_model_available() -> None:
    """Verifica que el modelo de visión esté descargado en Ollama."""
    try:
        models_resp = ollama.list()
        names = [
            getattr(m, "model", None) or m.get("model", "")
            for m in getattr(models_resp, "models", models_resp.get("models", []))
        ]
        if any(VISION_MODEL in n for n in names):
            return
    except Exception:
        return
    raise RuntimeError(
        f"Falta el modelo '{VISION_MODEL}'. Ejecuta en terminal: ollama pull {VISION_MODEL}"
    )


def unload_vram() -> None:
    """Descarga el modelo de la VRAM inmediatamente y cierra ollama serve si lo iniciamos."""
    global _OLLAMA_PROC
    if _is_ollama_listening():
        try:
            ollama.generate(model=VISION_MODEL, prompt="", keep_alive=0)
        except Exception:
            pass
    if _OLLAMA_PROC is not None and _OLLAMA_PROC.poll() is None:
        try:
            _OLLAMA_PROC.terminate()
            _OLLAMA_PROC.wait(timeout=3)
        except Exception:
            try:
                _OLLAMA_PROC.kill()
            except Exception:
                pass
        _OLLAMA_PROC = None


def process_pdf_to_md(pdf_path: Path, progress_cb=None) -> Path:
    """Aplica OCR local si hace falta y convierte el PDF a Markdown en inbox/."""
    _ensure_system_paths()
    out_md = INBOX_DIR / f"{pdf_path.stem}.md"

    with tempfile.TemporaryDirectory() as tmpdir:
        ocr_pdf = Path(tmpdir) / f"{pdf_path.stem}_ocr.pdf"
        target_pdf = pdf_path
        try:
            ocrmypdf.ocr(
                str(pdf_path),
                str(ocr_pdf),
                skip_text=True,
                language="spa+eng",
                progress_bar=False,
            )
            if ocr_pdf.exists():
                target_pdf = ocr_pdf
        except Exception as exc:
            if progress_cb:
                progress_cb(
                    f"  ⚠ OCR omitido ({exc}). Extrayendo texto directo con MarkItDown..."
                )
            target_pdf = pdf_path

        md = MarkItDown()
        converted = md.convert(str(target_pdf))
        out_md.write_text(converted.markdown, encoding="utf-8")

    return out_md


def _encode_pil_jpeg(img: Image.Image) -> bytes:
    buf = io.BytesIO()
    img.convert("RGB").save(buf, format="JPEG", quality=92)
    return buf.getvalue()


def _prepare_tiles(img_path: Path) -> list[bytes]:
    """Prepara 1 imagen completa o franjas solapadas si la imagen es alta/densa."""
    with Image.open(img_path) as img:
        img = img.convert("RGB")
        w, h = img.size
        if w > MAX_WIDTH:
            new_h = int(h * (MAX_WIDTH / w))
            img = img.resize((MAX_WIDTH, new_h), Image.Resampling.LANCZOS)
            w, h = img.size

        if h <= 1400:
            return [_encode_pil_jpeg(img)]

        tiles: list[bytes] = []
        y = 0
        while y < h:
            y_end = min(y + TILE_HEIGHT, h)
            crop = img.crop((0, y, w, y_end))
            tiles.append(_encode_pil_jpeg(crop))
            if y_end >= h:
                break
            y += TILE_HEIGHT - TILE_OVERLAP
        return tiles


def process_image_to_md(img_path: Path, progress_cb=None) -> Path:
    """Analiza la imagen en 1 o varias pasadas (loop por franjas) y guarda .md en inbox/."""
    _ensure_ollama_running()
    _ensure_model_available()
    out_md = INBOX_DIR / f"{img_path.stem}_vision.md"
    tiles = _prepare_tiles(img_path)

    if len(tiles) == 1:
        response = ollama.chat(
            model=VISION_MODEL,
            messages=[{"role": "user", "content": EXTRACT_PROMPT, "images": [tiles[0]]}],
            options={"temperature": 0.1, "num_ctx": 8192},
        )
        content = response["message"]["content"].strip()
    else:
        partials: list[str] = []
        total = len(tiles)
        for idx, tile_bytes in enumerate(tiles, start=1):
            if progress_cb:
                progress_cb(f"  ↳ Analizando bloque {idx}/{total}...")
            tile_prompt = (
                f"{EXTRACT_PROMPT}\n\n"
                f"(Este es el bloque {idx} de {total} de una imagen larga de arriba hacia abajo. "
                "Extrae todo lo visible en este bloque sin inventar lo que esté cortado.)"
            )
            res = ollama.chat(
                model=VISION_MODEL,
                messages=[{"role": "user", "content": tile_prompt, "images": [tile_bytes]}],
                options={"temperature": 0.1, "num_ctx": 8192},
            )
            partials.append(f"### Bloque {idx}/{total}\n{res['message']['content'].strip()}")

        if progress_cb:
            progress_cb("  ↳ Unificando bloques en Markdown limpio...")
        merge_prompt = (
            "Une los siguientes extractos parciales (de arriba hacia abajo con zonas solapadas) "
            "en un único documento Markdown bien estructurado en español. "
            "ELIMINA duplicados por solapamiento, pero CONSERVA absolutamente todas las cifras, "
            "porcentajes, fórmulas, snippets de código/JSON, secciones y detalles.\n\n"
            + "\n\n---\n\n".join(partials)
        )
        merged = ollama.chat(
            model=VISION_MODEL,
            messages=[{"role": "user", "content": merge_prompt}],
            options={"temperature": 0.1, "num_ctx": 12288},
        )
        content = merged["message"]["content"].strip()

    header = f"# Análisis de imagen: {img_path.name}\n\n"
    out_md.write_text(header + content + "\n", encoding="utf-8")
    return out_md


class App(TkinterDnD.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Extractor OCR & Visor Local")
        self.geometry("560x410")
        self.resizable(False, False)
        self.protocol("WM_DELETE_WINDOW", self.on_close)

        for candidate in (RESOURCE_DIR / "icon.ico", BASE_DIR / "icon.ico"):
            if candidate.exists():
                try:
                    self.iconbitmap(str(candidate))
                    break
                except Exception:
                    pass

        tk.Label(
            self,
            text="Arrastra aquí tus PDFs o Imágenes",
            font=("Segoe UI", 12, "bold"),
        ).pack(pady=(12, 2))

        tk.Label(
            self,
            text=f"Salida automática (.md) en: {INBOX_DIR}",
            font=("Segoe UI", 8),
            fg="#555555",
        ).pack(pady=(0, 10))

        self.drop_zone = tk.Label(
            self,
            text="Suelta aquí archivos PDF o Fotos\n(o haz clic para seleccionar)",
            font=("Segoe UI", 11),
            bg="#eef3f8",
            fg="#1f3a52",
            relief="ridge",
            bd=2,
            width=48,
            height=5,
            cursor="hand2",
        )
        self.drop_zone.pack(padx=16, pady=4)
        self.drop_zone.drop_target_register(DND_FILES)
        self.drop_zone.dnd_bind("<<Drop>>", self.on_drop)
        self.drop_zone.bind("<Button-1>", self.on_click_browse)

        tk.Button(
            self,
            text="Abrir carpeta inbox",
            command=lambda: os.startfile(INBOX_DIR),
        ).pack(pady=(10, 6))

        self.log = scrolledtext.ScrolledText(self, height=9, width=66, state="disabled")
        self.log.pack(padx=14, pady=(4, 12))
        self.append_log("Listo. Arrastra un PDF o una imagen a la zona superior.")

    def on_close(self) -> None:
        self.withdraw()
        threading.Thread(target=self._cleanup_and_exit, daemon=True).start()

    def _cleanup_and_exit(self) -> None:
        unload_vram()
        self.after(0, self.destroy)

    def append_log(self, msg: str) -> None:
        self.log.configure(state="normal")
        self.log.insert(tk.END, msg + "\n")
        self.log.see(tk.END)
        self.log.configure(state="disabled")

    def on_click_browse(self, _event=None) -> None:
        paths = filedialog.askopenfilenames(
            title="Selecciona PDFs o Imágenes",
            filetypes=[
                ("PDFs e Imágenes", "*.pdf *.jpg *.jpeg *.png *.webp *.bmp"),
                ("Todos los archivos", "*.*"),
            ],
        )
        if paths:
            self._process_files([Path(p) for p in paths])

    def on_drop(self, event) -> None:
        raw_paths = self.tk.splitlist(event.data)
        if raw_paths:
            self._process_files([Path(p) for p in raw_paths])

    def _process_files(self, files: list[Path]) -> None:
        def worker() -> None:
            with _PROCESS_LOCK:
                for file_path in files:
                    ext = file_path.suffix.lower()
                    if ext == ".pdf":
                        self.after(0, lambda p=file_path: self.append_log(f"[PDF] Procesando: {p.name}..."))
                        try:
                            cb = lambda m: self.after(0, lambda msg=m: self.append_log(msg))
                            out = process_pdf_to_md(file_path, progress_cb=cb)
                            self.after(0, lambda o=out: self.append_log(f"✔ Guardado en: {o.name}"))
                        except Exception as exc:
                            self.after(0, lambda e=exc: self.append_log(f"✖ Error: {e}"))
                    elif ext in IMAGE_EXTS:
                        self.after(0, lambda p=file_path: self.append_log(f"[Imagen] Analizando: {p.name}..."))
                        try:
                            cb = lambda m: self.after(0, lambda msg=m: self.append_log(msg))
                            out = process_image_to_md(file_path, progress_cb=cb)
                            self.after(0, lambda o=out: self.append_log(f"✔ Guardado en: {o.name}"))
                        except Exception as exc:
                            self.after(0, lambda e=exc: self.append_log(f"✖ Error: {e}"))
                    else:
                        self.after(0, lambda p=file_path: self.append_log(f"⚠ Formato no soportado: {p.name}"))

        threading.Thread(target=worker, daemon=True).start()


if __name__ == "__main__":
    App().mainloop()
