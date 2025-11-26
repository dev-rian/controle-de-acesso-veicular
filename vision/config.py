import os
from dotenv import load_dotenv

load_dotenv("../.env") # Carrega da pasta raiz

API_URL = f"{os.getenv('API_URL', 'http://localhost:8000')}/api/validar-placa"
VIDEO_SOURCE = int(os.getenv('CAMERA_SOURCE', 0))