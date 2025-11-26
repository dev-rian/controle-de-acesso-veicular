import os
from dotenv import load_dotenv
from pathlib import Path

# Pega o caminho da pasta onde este arquivo (config.py) está
BASE_DIR = Path(__file__).resolve().parent

# Aponta para o arquivo .env na pasta pai (sistema_lpr/.env)
env_path = BASE_DIR.parent / ".env"

# Carrega as variáveis
load_dotenv(dotenv_path=env_path)

# Verifica se carregou (Debug)
if not os.getenv("DB_PORT"):
    print("⚠️ ERRO CRÍTICO: Não foi possível ler o arquivo .env ou DB_PORT está vazio.")
    print(f"Tentando ler de: {env_path}")

# Monta a URL de conexão
# Usamos '5432' como padrão caso a variável falhe, para evitar o crash imediato
db_user = os.getenv("DB_USER", "admin")
db_pass = os.getenv("DB_PASSWORD", "password123")
db_host = os.getenv("DB_HOST", "localhost")
db_port = os.getenv("DB_PORT", "5432") # Valor padrão evita o erro 'None'
db_name = os.getenv("DB_NAME", "condominio_db")

DATABASE_URL = f"postgresql://{db_user}:{db_pass}@{db_host}:{db_port}/{db_name}"

SECRET_KEY = os.getenv("SECRET_KEY", "chave_padrao_insegura")
ALGORITHM = os.getenv("ALGORITHM", "HS256")