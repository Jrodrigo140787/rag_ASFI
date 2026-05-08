from playwright.sync_api import sync_playwright
import time

def debug_page():
    with sync_playwright() as p:
        # Usamos un user agent real para evitar bloqueos
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
        )
        page = context.new_page()
        
        print("Accediendo a la página de RNSF con User-Agent...")
        page.goto('https://www.asfi.gob.bo/node/401', wait_until='networkidle', timeout=60000)
        time.sleep(10) # Espera generosa
        
        # Tomar captura para ver qué hay
        page.screenshot(path="debug_rnsf.png")
        print("Captura guardada como debug_rnsf.png")
        
        # Listar iframes
        iframes = page.frames
        print(f"Se encontraron {len(iframes)} marcos (iframes).")
        
        for i, frame in enumerate(iframes):
            links = frame.query_selector_all('a')
            print(f"Frame {i} ({frame.name}): {len(links)} enlaces.")
            for link in links[:5]: # Solo los primeros 5 por brevedad
                print(f"  - {link.inner_text()} -> {link.get_attribute('href')}")
        
        browser.close()

if __name__ == "__main__":
    debug_page()
