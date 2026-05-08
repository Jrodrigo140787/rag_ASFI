import fitz

def debug_pdf_links(pdf_path):
    doc = fitz.open(pdf_path)
    print(f"Páginas: {len(doc)}")
    
    for i in range(min(5, len(doc))): # Revisar las primeras 5 páginas
        page = doc.load_page(i)
        links = page.get_links()
        print(f"\n--- Página {i+1} ---")
        print(f"Enlaces encontrados: {len(links)}")
        for link in links:
            print(f"Link: {link}")
            
debug_pdf_links("Indice.pdf")
