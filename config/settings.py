import os
from dotenv import load_dotenv

load_dotenv()

# Modelo
MODEL_PROVIDER = os.getenv("MODEL_PROVIDER", "openai")
MODEL_NAME = os.getenv("MODEL_NAME", "gpt-4o")

# API del GDE
GDE_BASE_URL = os.getenv("GDE_BASE_URL", "https://apigde.sde.gob.ar")
GDE_EMAIL = os.getenv("GDE_EMAIL")
GDE_PASSWORD = os.getenv("GDE_PASSWORD")

# Validación
if not GDE_EMAIL or not GDE_PASSWORD:
    raise ValueError("Faltan credenciales del GDE en el .env (GDE_EMAIL y GDE_PASSWORD)")

# Mostrar modelo cargado
print(f"✅ Modelo cargado: {MODEL_PROVIDER}/{MODEL_NAME}")