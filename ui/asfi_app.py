import streamlit as st
import os
import sys
import time

# Añadir el directorio raíz al path para poder importar módulos de otras carpetas
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from engine.unified_rag_asfi import ask_asfi
import engine.unified_rag_asfi as unified_rag_asfi

# Configuración de la página con estética Premium
st.set_page_config(
    page_title="ASFI AI - Asistente Normativo",
    page_icon="⚖️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Estilos CSS personalizados para mejorar la estética
st.markdown("""
    <style>
    .main {
        background-color: #0e1117;
    }
    .stChatFloatingInputContainer {
        bottom: 20px;
    }
    .source-card {
        background-color: #1e2130;
        padding: 15px;
        border-radius: 10px;
        border-left: 5px solid #00d4ff;
        margin-bottom: 10px;
    }
    </style>
    """, unsafe_allow_html=True)

# --- SIDEBAR: Configuración y Control ---
with st.sidebar:
    st.image("https://www.asfi.gob.bo/images/asfi/logo_asfi.png", width=200)
    st.title("⚙️ Configuración")
    
    st.subheader("Motor de Inteligencia")
    engine = st.radio(
        "Seleccionar IA:",
        ["☁️ Google Gemini (Nube)", "💻 Ollama (Local)"],
        index=0
    )
    
    use_local = "Local" in engine
    
    if use_local:
        model_name = st.text_input("Modelo Ollama:", value="llama3.1:8b")
        st.warning("⚠️ Asegúrate de que Ollama esté corriendo localmente.")
    else:
        model_name = "gemini-flash-latest"
        if not os.getenv("GOOGLE_API_KEY"):
            st.error("❌ No se detectó GOOGLE_API_KEY en el .env")

    st.divider()
    
    st.subheader("📊 Estado del Sistema")
    st.success("✅ Base de Datos: 7,757 fragmentos")
    st.info("📂 Fuentes: Leyes, Decretos, RNSF")
    
    if st.button("🗑️ Limpiar Conversación", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

# --- TÍTULO PRINCIPAL ---
st.title("⚖️ ASFI AI - Asistente Normativo")
st.markdown("*Consulta la Recopilación de Normas para Servicios Financieros (RNSF) y Normativa Nacional con IA.*")
st.divider()

# --- INICIALIZACIÓN DE ESTADO ---
if "messages" not in st.session_state:
    st.session_state.messages = []

# --- LAYOUT DE DOS COLUMNAS ---
col_chat, col_docs = st.columns([2, 1])

with col_chat:
    st.subheader("💬 Consulta Legal")
    # Mostrar historial de chat
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

with col_docs:
    st.subheader("📄 Fuentes y Referencias")
    if st.session_state.messages:
        last_message = st.session_state.messages[-1]
        if last_message["role"] == "assistant" and "docs" in last_message:
            for i, doc in enumerate(last_message["docs"]):
                with st.expander(f"📚 Fuente {i+1}: {os.path.basename(doc.metadata.get('source', 'Norma'))}"):
                    st.markdown(f"**Ubicación:** {doc.metadata.get('source', 'N/A')}")
                    st.markdown("**Contenido del fragmento:**")
                    st.caption(doc.page_content)

# --- ÁREA DE ENTRADA (CHAT INPUT) ---
if prompt := st.chat_input("Ej: ¿Cuáles son las condiciones para un refinanciamiento?"):
    # Guardar mensaje del usuario
    st.session_state.messages.append({"role": "user", "content": prompt})
    with col_chat:
        with st.chat_message("user"):
            st.markdown(prompt)

    # Generar respuesta
    with col_chat:
        with st.chat_message("assistant"):
            message_placeholder = st.empty()
            with st.spinner("Buscando en la normativa ASFI..."):
                try:
                    # Configurar el motor según la selección de la UI
                    unified_rag_asfi.USE_LOCAL_LLM = use_local
                    if use_local:
                        unified_rag_asfi.LOCAL_MODEL = model_name
                    
                    response, docs = ask_asfi(prompt)
                    
                    message_placeholder.markdown(response)
                    st.session_state.messages.append({
                        "role": "assistant", 
                        "content": response, 
                        "docs": docs
                    })
                    st.rerun()
                except Exception as e:
                    st.error(f"Error al procesar la consulta: {str(e)}")
                    if "memory" in str(e).lower():
                        st.warning("💡 Tip: El modelo local requiere más RAM. Intenta con un modelo más pequeño como 'gemma:2b'.")

# Footer
st.markdown("---")
st.caption("Asistente desarrollado para el análisis automatizado de normativa financiera boliviana (ASFI).")
