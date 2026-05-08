"""
ASFI Vector Indexer
==================
Procesa los PDFs descargados y crea una base de datos vectorial usando ChromaDB y LangChain.

Mejores prácticas incluidas:
- Chunking semántico con solapamiento (overlap).
- Inyección de metadatos (Fuente, Título, Sección).
- Gestión de persistencia para evitar duplicados.
- Uso de embeddings locales (all-MiniLM-L6-v2).
"""

import os
import pandas as pd
import logging
from pathlib import Path
from tqdm import tqdm

from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import Chroma

# ── Configuración ──────────────────────────────────────────────────────────────

PDF_DIR = Path(__file__).parent.parent / "data" / "pdf"
METADATA_FILE = PDF_DIR / "metadata.csv"
CHROMA_PATH = Path(__file__).parent.parent / "data" / "chroma_db"

# Configuración de Chunking
CHUNK_SIZE = 1000
CHUNK_OVERLAP = 200

# Modelo de Embeddings (Ligero y eficiente para español/multilingüe)
EMBEDDING_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger(__name__)

# ── Proceso de Indexación ─────────────────────────────────────────────────────

class ASFIIndexer:
    def __init__(self):
        log.info("Inicializando modelos de embeddings...")
        self.embeddings = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=CHUNK_SIZE,
            chunk_overlap=CHUNK_OVERLAP,
            length_function=len,
            add_start_index=True,
        )

    def load_metadata(self):
        if not METADATA_FILE.exists():
            log.error("No se encontró metadata.csv. Ejecuta el scraper primero.")
            return None
        return pd.read_csv(METADATA_FILE)

    def process_pdfs(self):
        df_meta = self.load_metadata()
        metadata_dict = {}
        if df_meta is not None:
            # Crear un diccionario para búsqueda rápida por nombre de archivo
            for _, row in df_meta.iterrows():
                metadata_dict[row['filename']] = row

        all_splits = []
        
        # Escaneo recursivo de todos los PDFs en la carpeta pdf/
        pdf_files = list(PDF_DIR.rglob("*.pdf"))
        log.info(f"Iniciando procesamiento de {len(pdf_files)} archivos PDF encontrados...")
        
        for pdf_path in tqdm(pdf_files, desc="Procesando PDFs"):
            filename = pdf_path.name
            section = pdf_path.parent.name
            
            # Buscar metadatos en el CSV, o crear genéricos
            if filename in metadata_dict:
                row = metadata_dict[filename]
                doc_title = row['title']
                doc_url = row['url']
            else:
                # Metadatos automáticos para RNSF y otros nuevos
                doc_title = f"Reglamento {filename.replace('.pdf', '')}"
                doc_url = "https://www.asfi.gob.bo/index.php/asfi-rnsf.html"

            try:
                loader = PyPDFLoader(str(pdf_path))
                docs = loader.load()

                for doc in docs:
                    doc.metadata.update({
                        "source": filename,
                        "title": doc_title,
                        "section": section,
                        "url": doc_url
                    })

                splits = self.text_splitter.split_documents(docs)
                all_splits.extend(splits)
                
            except Exception as e:
                log.error(f"Error procesando {filename}: {e}")

        if not all_splits:
            log.warning("No se generaron fragmentos para indexar.")
            return

        log.info(f"Generados {len(all_splits)} fragmentos. Actualizando ChromaDB...")
        
        # 4. Crear/Actualizar BD Vectorial (Overwrite para asegurar frescura)
        vector_db = Chroma.from_documents(
            documents=all_splits,
            embedding=self.embeddings,
            persist_directory=str(CHROMA_PATH)
        )
        
        log.info(f"¡Éxito! Base de datos vectorial actualizada en: {CHROMA_PATH}")
        return vector_db

# ── Ejecución ──────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    # Asegurarse de que las carpetas existen
    CHROMA_PATH.mkdir(exist_ok=True)
    
    indexer = ASFIIndexer()
    indexer.process_pdfs()
