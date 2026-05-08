import fitz  # PyMuPDF
import os
import re
from urllib.parse import urljoin

def extract_links(pdf_path, base_url="https://servdmzw.asfi.gob.bo/circular/Textos/"):
    doc = fitz.open(pdf_path)
    links = []
    
    print(f"Analizando {pdf_path}...")
    
    for page_num in range(len(doc)):
        page = doc.load_page(page_num)
        link_list = page.get_links()
        
        for link in link_list:
            if "uri" in link:
                uri = link["uri"]
                # Normalizar la URL
                full_url = urljoin(base_url, uri)
                if full_url.endswith(".pdf"):
                    links.append(full_url)
    
    # Eliminar duplicados
    unique_links = list(set(links))
    print(f"Se encontraron {len(unique_links)} enlaces a PDFs únicos.")
    
    return unique_links

if __name__ == "__main__":
    links = extract_links("Indice.pdf")
    with open("rnsf_links.txt", "w") as f:
        for link in links:
            f.write(link + "\n")
    print("Enlaces guardados en rnsf_links.txt")
