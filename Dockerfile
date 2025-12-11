# Dockerfile

# 1. Empezamos desde la imagen oficial de Playwright con Python
FROM mcr.microsoft.com/playwright/python:v1.44.0-jammy

# 2. Establecemos dónde vivirá nuestro código dentro del contenedor
WORKDIR /app

# 3. Copiamos solo el archivo de requisitos primero
COPY requirements.txt .

# 4. Instalamos las librerías de Python
RUN pip install --no-cache-dir -r requirements.txt

# 5. ¡IMPORTANTE! Instalamos el navegador Chromium DENTRO del contenedor
# Esto es el equivalente a tu "!playwright install chromium" de Colab
RUN playwright install chromium

# 6. Copiamos el resto de nuestro código (main.py y scraper.py)
COPY . .

# 7. Exponemos el puerto que Render usará
# (Render nos da la variable $PORT, uvicorn la leerá en main.py)
EXPOSE 10000

# 8. El comando para arrancar el servidor cuando se inicie el contenedor
# Esto ejecuta: python main.py
CMD ["python", "main.py"]