import os
from langchain_community.vectorstores import Chroma
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_ollama import ChatOllama
from langchain_core.prompts import PromptTemplate
from langchain_core.runnables import RunnablePassthrough
from langchain_core.output_parsers import StrOutputParser
try:
    from langchain_classic.retrievers.multi_query import MultiQueryRetriever
except ImportError:
    try:
        from langchain.retrievers.multi_query import MultiQueryRetriever
    except ImportError:
        from langchain_community.retrievers.multi_query import MultiQueryRetriever

from langchain_huggingface import HuggingFaceEmbeddings
from dotenv import load_dotenv

# Cargar variables de entorno desde .env si existe
load_dotenv()

# Importar nuestros nuevos prompts y configuración
try:
    from .asfi_prompts import RAG_TEMPLATE, MULTI_QUERY_PROMPT
except ImportError:
    from asfi_prompts import RAG_TEMPLATE, MULTI_QUERY_PROMPT

# --- CONFIGURACIÓN DE MOTOR ---
USE_LOCAL_LLM = True # Cambiar a False para usar Google Gemini
LOCAL_MODEL = "llama3.1:8b" 
# ------------------------------

# Configuración (Arquitectura Híbrida de Élite)
CHROMA_DB_PATH = os.path.join(os.path.dirname(__file__), "..", "chroma_db")
EMBEDDING_MODEL_NAME = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
GENERATION_MODEL = "gemini-flash-latest" 
SEARCH_K = 5

def initialize_asfi_system():
    # 1. Configurar Embeddings locales (Compatibles con nuestra BD de 7k+ fragmentos)
    embeddings = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL_NAME)
    
    vectorstore = Chroma(
        persist_directory=CHROMA_DB_PATH,
        embedding_function=embeddings
    )

    # 2. Configurar el "Cerebro" (Local o Nube)
    if USE_LOCAL_LLM:
        print(f"Usando modelo LOCAL vía Ollama: {LOCAL_MODEL}")
        llm_queries = ChatOllama(model=LOCAL_MODEL, temperature=0)
        llm_gen = ChatOllama(model=LOCAL_MODEL, temperature=0)
    else:
        print(f"Usando modelo NUBE vía Google Gemini: {GENERATION_MODEL}")
        if not os.getenv("GOOGLE_API_KEY"):
            raise ValueError("ERROR: No se encontró la variable de entorno 'GOOGLE_API_KEY'. Por favor, configúrala para usar Gemini.")
        llm_queries = ChatGoogleGenerativeAI(model="gemini-flash-latest", temperature=0)
        llm_gen = ChatGoogleGenerativeAI(model=GENERATION_MODEL, temperature=0)

    # 3. Configurar el Retriever Avanzado (MMR + MultiQuery)
    base_retriever = vectorstore.as_retriever(
        search_type="mmr",
        search_kwargs={"k": SEARCH_K, "fetch_k": 20, "lambda_mult": 0.5}
    )

    multi_query_prompt = PromptTemplate.from_template(MULTI_QUERY_PROMPT)
    
    advanced_retriever = MultiQueryRetriever.from_llm(
        retriever=base_retriever,
        llm=llm_queries,
        prompt=multi_query_prompt
    )

    # 4. Construir la cadena RAG
    prompt = PromptTemplate.from_template(RAG_TEMPLATE)

    def format_docs(docs):
        formatted = []
        for i, doc in enumerate(docs, 1):
            source = doc.metadata.get('title', doc.metadata.get('source', 'Desconocido'))
            section = doc.metadata.get('section', 'Normativa')
            url = doc.metadata.get('url', '#')
            
            content = f"--- [DOCUMENTO {i}: {source} ({section})] ---\n"
            content += f"{doc.page_content}\n"
            content += f"Link: {url}\n"
            formatted.append(content)
        return "\n\n".join(formatted)

    rag_chain = (
        {
            "context": advanced_retriever | format_docs,
            "question": RunnablePassthrough()
        }
        | prompt
        | llm_gen
        | StrOutputParser()
    )

    return {"rag_chain": rag_chain, "ensemble_retriever": advanced_retriever}

def ask_asfi(query):
    system = initialize_asfi_system()
    
    # Obtener respuesta con fuentes
    result = system["rag_chain"].invoke(query)
    
    # Obtener los documentos fuente para la UI
    source_docs = system["ensemble_retriever"].invoke(query)
    
    return result, source_docs

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        user_query = sys.argv[1]
        print(f"\nConsultando al Asistente Legal ASFI sobre: '{user_query}'...")
        response, docs = ask_asfi(user_query)
        print("\n" + "="*50)
        print("RESPUESTA:")
        print(response)
        print("\nFUENTES UTILIZADAS:")
        for i, doc in enumerate(docs, 1):
            print(f"{i}. {doc.metadata.get('source', 'Desconocida')}")
        print("="*50)
    else:
        query = "Que dice la norma sobre refinanciamientos?"
        ask_asfi(query)
