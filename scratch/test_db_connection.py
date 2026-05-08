import os
import sys
from langchain_community.vectorstores import Chroma
from langchain_huggingface import HuggingFaceEmbeddings

# Configurar rutas
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
CHROMA_PATH = os.path.join(BASE_DIR, "data", "chroma_db")
MODEL_NAME = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"

print(f"Probando conexión a: {CHROMA_PATH}")

try:
    embeddings = HuggingFaceEmbeddings(model_name=MODEL_NAME)
    vectorstore = Chroma(persist_directory=CHROMA_PATH, embedding_function=embeddings)
    
    count = vectorstore._collection.count()
    print(f"ÉXITO: Se encontraron {count} fragmentos en la base de datos.")
    
    # Probar una búsqueda simple
    docs = vectorstore.similarity_search("crédito de vivienda", k=1)
    if docs:
        print(f"Búsqueda de prueba: Encontrado fragmento de '{docs[0].metadata.get('source')}'")
    else:
        print("ADVERTENCIA: La búsqueda no devolvió resultados.")

except Exception as e:
    print(f"ERROR: {str(e)}")
