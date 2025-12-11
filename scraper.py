# scraper.py
import asyncio
from playwright.async_api import async_playwright
from datetime import datetime

async def safe_get_text(card, selector, default=""):
    """Función helper para extraer texto de forma segura."""
    try:
        locator = card.locator(selector).first
        if await locator.count() > 0:
            return (await locator.inner_text()).strip()
    except:
        pass
    return default

async def _extract_reviews_from_page(page, reviews_data, scraped_review_texts):
    """Extrae todas las reseñas del modal actualmente visible."""

    print("   🔍 Buscando tarjetas de reseñas en el modal...")
    try:
        await page.wait_for_selector('div.review-card-container.comment', timeout=10000)
    except Exception as e:
        print(f"   ⚠️ No se encontraron tarjetas de reseña en esta vista: {e}")
        return 0 # No hay reseñas

    review_cards = await page.locator('div.review-card-container.comment').all()

    new_reviews_added = 0
    for card in review_cards:
        try:
            rating = await safe_get_text(card, 'span.score')
            user_name = await safe_get_text(card, 'div.avatar-title')
            review_date = await safe_get_text(card, 'span.review-card-date')
            user_info = await safe_get_text(card, 'div.avatar-description')
            review_text = await safe_get_text(card, 'div.review-card-text > div')

            if not review_text or review_text in scraped_review_texts:
                continue
            scraped_review_texts.add(review_text)

            reviews_data.append({
                "Rating": rating,
                "User Name": user_name.replace("\n", "").replace("\t", ""),
                "Review Text": review_text.replace("\n", " "),
                "Review Date": review_date,
                "User Info": user_info.replace("\n", "").replace("\t", ""),
                "Scraped Timestamp": datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            })
            new_reviews_added += 1

        except Exception as e:
            print(f"   ❌ Error en una reseña: {str(e)[:100]}...")

    print(f"   ✨ {new_reviews_added} reseñas nuevas añadidas. Total: {len(reviews_data)}")
    return new_reviews_added


async def scrape_hostelworld_reviews(url, filter_option, max_loads):
    """
    Función principal de scraping que será llamada por la API.
    """
    # IMPORTANTE: Las listas se inicializan AQUÍ, no globalmente.
    reviews_data = []
    scraped_review_texts = set()

    async with async_playwright() as p:
        print("🌐 Iniciando navegador...")
        browser = await p.chromium.launch(
            headless=True,
            args=['--disable-gpu', '--disable-dev-shm-usage', '--no-sandbox']
        )
        context = await browser.new_context(
            viewport={'width': 1920, 'height': 1080},
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36',
            locale='es-ES'
        )
        page = await context.new_page()

        try:
            print(f"➡️ Navegando a: {url}")
            # ¡EL ARREGLO CLAVE! Usamos 'load' en lugar de 'networkidle'
            await page.goto(url, timeout=90000, wait_until='load')
            print("... Página cargada. Esperando 3 seg a que el JavaScript se 'asiente'...")
            await page.wait_for_timeout(3000)

            # --- 1. Clic en "comentarios" ---
            print("🔍 Buscando el botón 'comentarios'...")
            reviews_btn = page.locator('button.nav-link:has-text("comentarios")')
            if await reviews_btn.count() > 0:
                await reviews_btn.click()
                print("✅ Clic en 'comentarios'. Abriendo modal...")
                await page.wait_for_selector('div.review-details-body', timeout=15000)
                print("... Modal de reseñas cargado.")
            else:
                print("⚠️ No se encontró el botón 'comentarios'.")
                await page.screenshot(path='debug_hostelworld_nobutton.jpg', full_page=True)
                raise Exception("No se encontró el botón 'comentarios'. Ver screenshot.")

            # --- 2. Aplicar Filtro de Ordenamiento ---
            if filter_option != "default":
                try:
                    print(f"🔧 Aplicando filtro (valor: {filter_option})...")
                    await page.locator('button[aria-label="Ordenar por"]').click()
                    await page.wait_for_timeout(1000)
                    await page.locator(f'li[value="{filter_option}"]').click()
                    print("⏳ Esperando que el filtro se aplique...")
                    await page.wait_for_timeout(3000)
                    print("✅ Filtro aplicado.")
                except Exception as e:
                    print(f"⚠️ No se pudo aplicar el filtro: {e}")

            # --- 3. Loop de Paginación (Clic en "Cargar Más") ---
            print("\n" + "="*30)
            print("📄 Extrayendo página inicial...")
            await _extract_reviews_from_page(page, reviews_data, scraped_review_texts)

            for load_num in range(1, max_loads + 1):
                print("\n" + "="*30)
                print(f"🔄 Buscando botón 'Cargar más...' (Intento {load_num} de {max_loads})")
                try:
                    load_more_btn = page.locator('button[data-test-id="load-more-reviews"]')
                    if await load_more_btn.count() == 0 or not await load_more_btn.is_visible():
                        print("🏁 No se encontró el botón 'Cargar más'. Terminando.")
                        break

                    print("... ⏬ Clic en 'Cargar más comentarios'...")
                    await load_more_btn.click()
                    await page.wait_for_timeout(3000)

                    print("... 📄 Extrayendo nuevas reseñas cargadas...")
                    await _extract_reviews_from_page(page, reviews_data, scraped_review_texts)

                except Exception as e:
                    print(f"❌ Error al cargar más reseñas: {e}")
                    break

            print("\n🏁 Se alcanzó el límite de cargas.")

        except Exception as e:
            print(f"❌ Error fatal durante el scraping: {e}")
            await browser.close()
            # Devolvemos un error
            return {"error": str(e), "data": []}

        await browser.close()
        print(f"\n✅ Scraping completado. Total de reseñas únicas: {len(reviews_data)}")

        # Devolvemos los datos
        return {"error": None, "data": reviews_data}