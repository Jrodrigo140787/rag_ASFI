# ⚖️ Manual de Desarrollo: Asistente Legal RAG - ASFI

Este documento proporciona una guía técnica completa sobre la arquitectura, funcionamiento y mantenimiento del sistema de Recuperación de Información Generativa (RAG) diseñado para la normativa de la ASFI (Bolivia).

---

## 1. Arquitectura del Sistema
El proyecto sigue una **Arquitectura de Capas Modular**, separando la obtención de datos, el procesamiento, el motor de inteligencia y la interfaz de usuario.

```mermaid
graph TD
    A[Scraping] -->|PDFs| B[Data Storage]
    B -->|Ingestión| C[Indexing]
    C -->|Vectores| D[ChromaDB]
    E[User Query] -->|Streamlit| F[Engine RAG]
    D <-->|Búsqueda Semántica| F
    F -->|LLM Cloud/Local| G[Respuesta Experta]
```

---

## 2. Estructura del Proyecto

### 📂 `scraping/` (Captura de Datos)
*   **`downloader.py`**: El motor de captura. Utiliza `Playwright` para navegar el sitio de la ASFI y `BeautifulSoup` para extraer enlaces de PDFs de la RNSF y Decretos. 
    *   *Mantenimiento*: Si la web de ASFI cambia su estructura, se debe ajustar la lógica de selectores aquí.

### 📂 `indexing/` (Cerebro Vectorial)
*   **`indexer.py`**: Convierte PDFs en "conocimiento". 
    1. Fragmenta los textos (Chunking de 1000 caracteres con solapamiento).
    2. Genera Embeddings multilingües (`paraphrase-multilingual-MiniLM-L12-v2`).
    3. Almacena todo en **ChromaDB**.

### 📂 `engine/` (Motor de Inteligencia)
*   **`unified_rag_asfi.py`**: El núcleo lógico. Implementa:
    *   **MultiQueryRetriever**: Genera 3 versiones de la pregunta del usuario para no perder contexto.
    *   **MMR (Maximal Marginal Relevance)**: Selecciona fragmentos relevantes pero diversos para evitar repeticiones.
*   **`asfi_prompts.py`**: Contiene las "instrucciones maestras" de la IA para asegurar que responda como un experto legal boliviano y no alucine.

### 📂 `ui/` (Interfaz Visual)
*   **`asfi_app.py`**: Interfaz profesional en Streamlit. Permite al usuario elegir entre el motor **Google Gemini** (Nube) u **Ollama** (Local).

### 📂 `data/`
*   **`pdf/`**: Repositorio de documentos fuente.
*   **`chroma_db/`**: La base de datos vectorial persistente.

---

## 3. Configuración y Ejecución

### Requisitos Previos
*   Python 3.10+
*   Clave de API de Google (en `.env`)
*   Ollama (opcional, para ejecución local con Llama 3.1)

### Instalación
```bash
pip install -r requirements.txt
```

### Flujo de Trabajo
1.  **Actualizar Normas**: Ejecutar `python scraping/downloader.py`.
2.  **Re-indexar**: Si hay nuevos PDFs, ejecutar `python indexing/indexer.py`.
3.  **Lanzar Aplicación**: 
    ```bash
    python -m streamlit run ui/asfi_app.py
    ```

---

## 4. Estrategia Anti-Alucinación
Para garantizar respuestas veraces, el sistema utiliza:
1.  **Contexto Estricto**: Se instruye a la IA a decir "No sé" si la respuesta no está en los documentos proporcionados.
2.  **Citas Directas**: El sistema siempre devuelve el nombre del PDF y la fuente original de donde extrajo la información.
3.  **Hibridación**: Uso de Gemini para razonamiento complejo y Llama 3.1 para privacidad local.

---

## 5. Recomendaciones para el Futuro
*   **Base de Datos en la Nube**: Para producción masiva, migrar de ChromaDB local a Pinecone o MongoDB Atlas Vector Search.
*   **Evaluación RAGAS**: Implementar métricas de evaluación automática para medir la precisión de las respuestas.
*   **OCR Avanzado**: Si la ASFI publica PDFs escaneados (imágenes), integrar `Tesseract` o `Azure Document Intelligence`.

---
*Este sistema fue desarrollado para automatizar la consulta normativa financiera con precisión legal.*
