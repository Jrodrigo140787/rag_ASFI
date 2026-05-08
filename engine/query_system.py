"""
ASFI Query System
=================
Permite realizar consultas semánticas sobre la base de datos vectorial de ASFI.
Muestra los resultados más relevantes con sus metadatos (Fuente, Título, Link).
"""

import logging
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import Chroma

# ── Configuración ──────────────────────────────────────────────────────────────

CHROMA_PATH = "chroma_db"
EMBEDDING_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"

logging.basicConfig(level=logging.INFO, format="%(message)s")
log = logging.getLogger(__name__)

def query_asfi(question: str, k: int = 3):
    """
    Busca los k fragmentos más relevantes para una pregunta.
    """
    embeddings = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)
    
    # Cargar la base de datos (solo lectura)
    db = Chroma(
        persist_directory=CHROMA_PATH,
        embedding_function=embeddings
    )
    
    results = db.similarity_search_with_relevance_scores(question, k=k)
    
    print("\n" + "="*80)
    print(f"PREGUNTA: {question}")
    print("="*80 + "\n")
    
    if not results:
        print("No se encontraron resultados relevantes.")
        return

    for i, (doc, score) in enumerate(results, 1):
        print(f"RESULTADO #{i} (Similitud: {score:.4f})")
        print(f"FUENTE: {doc.metadata.get('title', 'N/A')}")
        print(f"SECCIÓN: {doc.metadata.get('section', 'N/A').upper()}")
        print(f"LINK: {doc.metadata.get('url', 'N/A')}")
        print("-" * 40)
        print(f"EXTRACTO:\n{doc.page_content}...")
        print("-" * 80 + "\n")

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        query = " ".join(sys.argv[1:])
    else:
        # Pregunta de ejemplo si no se pasa por argumento
        query = "¿Cuáles son las atribuciones de ASFI según la ley?"
    
    query_asfi(query)
