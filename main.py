# main.py
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import uvicorn
import os

# ¡CAMBIO 1: Importamos la NUEVA función!
from scraper import scrape_hostelworld_reviews

# Creamos la aplicación de FastAPI
app = FastAPI()

# ¡CAMBIO 2: Ajustamos el modelo para la nueva función!
class ScrapeRequest(BaseModel):
    url: str
    filter_option: str = "default"
    max_loads: int = 0 # 0 significa que solo cogerá la primera página

# --- Endpoint de Bienvenida ---
# (No cambia)
@app.get("/")
def read_root():
    return {"status": "OK", "message": "Scraper API de Hostelworld listo para /scrape"}

# --- Endpoint de Scraping ---
# (Este es el que llamará N8N)
@app.post("/scrape")
async def run_scraper(request: ScrapeRequest):
    print(f"🚀 Petición de scraping recibida para: {request.url}")

    try:
        # ¡CAMBIO 3: Llamamos a la NUEVA función!
        results = await scrape_hostelworld_reviews(
            url=request.url,
            filter_option=request.filter_option,
            max_loads=request.max_loads
        )

        if results["error"]:
            print(f"⚠️ Error durante el scraping: {results['error']}")
            raise HTTPException(status_code=500, detail=results["error"])

        print(f"✅ Petición completada. Devolviendo {len(results['data'])} reseñas.")
        return results['data']

    except Exception as e:
        print(f"❌ Error fatal en el endpoint: {e}")
        raise HTTPException(status_code=500, detail=f"Error interno del servidor: {str(e)}")

# (No cambia)
if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    uvicorn.run(app, host="0.0.0.0", port=port)