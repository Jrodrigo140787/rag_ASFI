"""
ASFI PDF Downloader Pro
=======================
Descarga y cataloga PDFs de:
  - https://www.asfi.gob.bo/pb/normativa-nacional
  - https://www.asfi.gob.bo/pb/decretos

Características:
  - Extracción de metadatos (Título, Fecha, Descripción).
  - Generación de un catálogo metadata.csv.
  - Soporte para renderizado dinámico (Playwright).
  - Reanudación de descargas (omite existentes).
"""

import os
import re
import time
import logging
import csv
import argparse
from pathlib import Path
from urllib.parse import urljoin, urlparse, unquote

import requests
from bs4 import BeautifulSoup

# ── Configuración ──────────────────────────────────────────────────────────────

BASE_URL = "https://www.asfi.gob.bo"

PAGES = {
    "normativa-nacional": f"{BASE_URL}/pb/normativa-nacional",
    "decretos":           f"{BASE_URL}/pb/decretos",
    "rnsf":               f"{BASE_URL}/node/401",
}

VALID_EXTENSIONS = {".pdf", ".zip"}
OUTPUT_DIR = Path(__file__).parent.parent / "data" / "pdf"
METADATA_FILE = OUTPUT_DIR / "metadata.csv"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "es-ES,es;q=0.9",
    "Referer": BASE_URL,
}

REQUEST_TIMEOUT   = 30
DOWNLOAD_TIMEOUT  = 120
DELAY_BETWEEN     = 1.0

# ── Logging ────────────────────────────────────────────────────────────────────

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger(__name__)

# ── Helpers ────────────────────────────────────────────────────────────────────

def sanitize_filename(name: str) -> str:
    """Limpia el nombre de archivo."""
    name = unquote(name)
    name = re.sub(r'[\\/:*?"<>|]', "_", name)
    # Limitar longitud para evitar errores en Windows
    return name.strip()[:150]

def get_filename_from_url(url: str) -> str:
    path = urlparse(url).path
    return os.path.basename(path)

# ── Scraping ──────────────────────────────────────────────────────────────────

def fetch_html(url: str) -> str | None:
    """Intenta obtener el HTML, prefiriendo Playwright si está disponible."""
    log.info("Accediendo a: %s", url)
    
    # Intento rápido con requests
    try:
        resp = requests.get(url, headers=HEADERS, timeout=REQUEST_TIMEOUT)
        if resp.status_code == 200:
            # Si el contenido parece muy corto, podría ser que falte JS
            if len(resp.text) > 5000:
                return resp.text
    except Exception as e:
        log.warning("Requests falló: %s", e)

    # Fallback a Playwright
    try:
        from playwright.sync_api import sync_playwright
        log.info("Usando Playwright para renderizado dinámico...")
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True)
            page = browser.new_page(user_agent=HEADERS["User-Agent"])
            page.goto(url, wait_until="networkidle", timeout=60000)
            # Esperar un poco más por si hay carga diferida
            time.sleep(2)
            html = page.content()
            browser.close()
            return html
    except Exception as e:
        log.error("Playwright falló o no está disponible: %s", e)
        return None

def extract_documents(html: str, page_url: str, section: str) -> list[dict]:
    """Extrae documentos y sus metadatos."""
    soup = BeautifulSoup(html, "html.parser")
    docs = []
    seen_urls = set()

    # Buscamos enlaces que terminen en .pdf o .zip
    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        
        # Especial para RNSF: a veces los links son a servdmzw.asfi.gob.bo
        if "servdmzw.asfi.gob.bo" in href:
            abs_url = href if href.startswith("http") else f"https://{href.lstrip('/')}"
        else:
            abs_url = urljoin(page_url, href)
        
        ext = Path(urlparse(abs_url).path).suffix.lower()
        if ext not in VALID_EXTENSIONS:
            continue
            
        if abs_url in seen_urls:
            continue
        seen_urls.add(abs_url)

        # Intentamos obtener contexto del documento
        # Usualmente el título está en el texto del link o en un tag superior
        title = a.get_text(strip=True)
        
        # Si el link no tiene texto útil, buscamos el contenedor
        description = ""
        parent = a.find_parent(["div", "tr", "p"])
        if parent:
            description = parent.get_text(" ", strip=True)
            if len(title) < 5: # Si el link es solo "Descargar" o un icono
                title = description.split("\n")[0][:100]

        docs.append({
            "section": section,
            "title": sanitize_filename(title) or get_filename_from_url(abs_url),
            "url": abs_url,
            "description": description.replace("\n", " ").strip(),
            "filename": get_filename_from_url(abs_url)
        })

    return docs

# ── Almacenamiento ────────────────────────────────────────────────────────────

def save_metadata(docs: list[dict]):
    """Guarda o actualiza el archivo metadata.csv."""
    file_exists = METADATA_FILE.exists()
    
    with open(METADATA_FILE, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["section", "title", "filename", "url", "description"])
        if not file_exists:
            writer.writeheader()
        writer.writerows(docs)

def download_file(doc: dict, dest_dir: Path, session: requests.Session) -> bool:
    dest_path = dest_dir / doc["filename"]
    
    if dest_path.exists():
        return True

    try:
        with session.get(doc["url"], stream=True, timeout=DOWNLOAD_TIMEOUT) as r:
            r.raise_for_status()
            with open(dest_path, "wb") as f:
                for chunk in r.iter_content(chunk_size=8192):
                    f.write(chunk)
        return True
    except Exception as e:
        log.error("Error descargando %s: %s", doc["url"], e)
        if dest_path.exists():
            dest_path.unlink()
        return False

# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", "-o", default="pdf")
    args = parser.parse_args()

    output_path = Path(args.output)
    output_path.mkdir(parents=True, exist_ok=True)
    
    session = requests.Session()
    session.headers.update(HEADERS)

    total_downloaded = 0

    for name, url in PAGES.items():
        html = fetch_html(url)
        if not html:
            log.error("No se pudo obtener contenido de %s", name)
            continue
            
        docs = extract_documents(html, url, name)
        log.info("Encontrados %d documentos en %s", len(docs), name)
        
        section_dir = output_path / name
        section_dir.mkdir(exist_ok=True)
        
        new_docs_for_metadata = []
        
        for i, doc in enumerate(docs, 1):
            log.info("[%d/%d] %s", i, len(docs), doc["title"])
            
            # Solo descargamos si no existe
            if not (section_dir / doc["filename"]).exists():
                if download_file(doc, section_dir, session):
                    total_downloaded += 1
                    new_docs_for_metadata.append(doc)
                    time.sleep(DELAY_BETWEEN)
            else:
                log.info("  ✓ Ya existe.")
        
        if new_docs_for_metadata:
            save_metadata(new_docs_for_metadata)

    log.info("Proceso terminado. Total descargados en esta sesión: %d", total_downloaded)
    log.info("Catálogo guardado en: %s", METADATA_FILE)

if __name__ == "__main__":
    main()
