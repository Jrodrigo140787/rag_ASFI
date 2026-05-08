import fitz
import os
import requests
from urllib.parse import urljoin

# Base URL para los documentos de la RNSF
BASE_URL = "https://servdmzw.asfi.gob.bo/circular/Textos/"

def extract_and_download_rnsf(pdf_path, output_dir="pdf/rnsf"):
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
        
    doc = fitz.open(pdf_path)
    downloaded_count = 0
    
    print(f"Extrayendo enlaces de {pdf_path}...")
    
    seen_files = set()
    
    for page in doc:
        for link in page.get_links():
            # Los links tipo 5 (Launch) tienen la ruta del archivo en 'file'
            if link.get("kind") == 5 and "file" in link:
                filename = link["file"]
                # Solo nos interesan los PDFs de los libros (L01, L02, etc.)
                if filename.endswith(".pdf") and filename not in seen_files:
                    seen_files.add(filename)
                    
                    # Construir URL completa
                    # A veces los links tienen '../', los limpiamos
                    clean_filename = filename.replace("../Textos/", "").replace("./", "")
                    full_url = urljoin(BASE_URL, clean_filename)
                    
                    # Filtrar: Nos interesan especialmente Libro 2 y 3 para refinanciamientos
                    # Pero descargaremos todos los que sigan el patrón LxxTxx.pdf
                    if clean_filename.startswith("L"):
                        print(f"Descargando: {clean_filename}...")
                        try:
                            r = requests.get(full_url, verify=False, timeout=10)
                            if r.status_code == 200:
                                with open(os.path.join(output_dir, clean_filename), "wb") as f:
                                    f.write(r.content)
                                downloaded_count += 1
                        except Exception as e:
                            print(f"Error con {clean_filename}: {e}")

    print(f"¡Proceso completado! Se descargaron {downloaded_count} archivos de la RNSF.")

if __name__ == "__main__":
    extract_and_download_rnsf("Indice.pdf")
