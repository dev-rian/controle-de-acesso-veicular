from fastapi import FastAPI, Depends, HTTPException, status, Request, WebSocket, WebSocketDisconnect
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session
from typing import List

# Importações dos seus módulos locais
import models
import database
import auth
import schemas
import config
from manager import manager  # <--- IMPORTANTE: Importa o gerenciador que criamos acima

# Cria as tabelas no Banco de Dados (se não existirem)
models.Base.metadata.create_all(bind=database.engine)

app = FastAPI(title="Sistema de Controle de Acesso LPR")

# Configuração dos Templates (Frontend)
templates = Jinja2Templates(directory="templates")

# Configuração de Segurança (OAuth2)
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

# --- DEPENDÊNCIAS (Funções auxiliares) ---

def get_db():
    """Cria uma sessão do banco de dados para cada requisição e fecha depois."""
    db = database.SessionLocal()
    try:
        yield db
    finally:
        db.close()

def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    """Verifica se o token JWT é válido e retorna o usuário logado."""
    try:
        payload = auth.jwt.decode(token, config.SECRET_KEY, algorithms=[config.ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise HTTPException(status_code=401, detail="Token inválido")
    except auth.JWTError:
        raise HTTPException(status_code=401, detail="Token inválido")
    
    user = db.query(models.Usuario).filter(models.Usuario.username == username).first()
    if user is None:
        raise HTTPException(status_code=401, detail="Usuário não encontrado")
    return user

def require_admin(user: models.Usuario = Depends(get_current_user)):
    """Bloqueia acesso se o usuário não for admin."""
    if user.cargo != "admin":
        raise HTTPException(status_code=403, detail="Acesso restrito a administradores")
    return user

# --- EVENTO DE INICIALIZAÇÃO ---

@app.on_event("startup")
def startup_db():
    """Ao iniciar, cria o usuário 'admin' se ele não existir."""
    db = database.SessionLocal()
    if not db.query(models.Usuario).first():
        print("⚠️ Criando usuário padrão 'admin'...")
        admin = models.Usuario(
            username="admin",
            hashed_password=auth.get_password_hash("admin123"), # Senha padrão
            cargo="admin"
        )
        db.add(admin)
        db.commit()
        print("✅ Usuário 'admin' criado! Senha: 'admin123'")
    db.close()

# --- ROTAS DE AUTENTICAÇÃO ---

@app.post("/token", response_model=schemas.Token)
def login_para_token(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    """Rota que recebe usuário/senha e retorna o Token JWT."""
    user = db.query(models.Usuario).filter(models.Usuario.username == form_data.username).first()
    
    if not user or not auth.verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuário ou senha incorretos",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Cria o token
    access_token = auth.create_access_token(data={"sub": user.username, "cargo": user.cargo})
    return {"access_token": access_token, "token_type": "bearer"}

# --- WEBSOCKET (O Canal de Tempo Real) ---

@app.websocket("/ws/logs")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            # Mantém a conexão viva esperando mensagens (ping/pong)
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)

# --- ROTAS PRINCIPAIS (CORE DO TCC) ---

@app.post("/api/validar-placa", response_model=schemas.LogAcesso)
async def validar_placa(dados: schemas.ValidacaoPlaca, db: Session = Depends(get_db)):
    """
    Recebe a placa do Sistema de Visão (Python/YOLO), verifica no banco,
    registra o log e AVISA O FRONTEND via WebSocket.
    """
    print(f"🔎 Processando placa: {dados.placa}")
    
    # 1. Busca veículo
    veiculo = db.query(models.Veiculo).filter(models.Veiculo.placa == dados.placa).first()
    
    status_acesso = "NEGADO"
    
    # 2. Lógica de Validação
    if veiculo and veiculo.autorizado:
        status_acesso = "LIBERADO"
        # AQUI ENTRARÁ O CÓDIGO DO ESP32 (MQTT) FUTURAMENTE
        print(f"🔓 PORTÃO ABERTO PARA: {veiculo.proprietario}")
    else:
        print(f"🔒 ACESSO NEGADO PARA: {dados.placa}")

    # 3. Registra no Histórico (Log)
    novo_log = models.LogAcesso(placa=dados.placa, status=status_acesso)
    db.add(novo_log)
    db.commit()
    db.refresh(novo_log) # Atualiza o objeto com o ID e Data gerados

    # 4. [IMPORTANTE] Avisa o Frontend em Tempo Real!
    log_json = {
        "id": novo_log.id,
        "placa": novo_log.placa,
        "status": novo_log.status,
        "data_hora": novo_log.data_hora.strftime("%d/%m/%Y %H:%M:%S")
    }
    await manager.broadcast_log(log_json)
    
    return novo_log

# --- ROTAS DE GERENCIAMENTO (CRUD) ---

@app.post("/api/usuarios", response_model=schemas.TokenData) # Retorna dados básicos
def cadastrar_usuario(
    novo_usuario: schemas.UsuarioCreate, 
    db: Session = Depends(get_db), 
    user_logado: models.Usuario = Depends(require_admin) # <--- SEGURANÇA: Só admin acessa
):
    # 1. Verifica se já existe
    usuario_existente = db.query(models.Usuario).filter(models.Usuario.username == novo_usuario.username).first()
    if usuario_existente:
        raise HTTPException(status_code=400, detail="Nome de usuário já existe")
    
    # 2. Criptografa a senha (HASH)
    senha_hash = auth.get_password_hash(novo_usuario.password)
    
    # 3. Salva no Banco
    db_usuario = models.Usuario(
        username=novo_usuario.username,
        hashed_password=senha_hash,
        cargo=novo_usuario.cargo
    )
    
    try:
        db.add(db_usuario)
        db.commit()
        db.refresh(db_usuario)
        return {"username": db_usuario.username, "cargo": db_usuario.cargo}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail="Erro ao salvar usuário")
    
@app.post("/api/veiculos", response_model=schemas.Veiculo)
def cadastrar_veiculo(
    veiculo: schemas.VeiculoCreate, 
    db: Session = Depends(get_db), 
    user: models.Usuario = Depends(require_admin)
):
    """Cadastra um novo veículo (Somente Admin)."""
    db_veiculo = models.Veiculo(
        placa=veiculo.placa,
        modelo=veiculo.modelo,
        proprietario=veiculo.proprietario
    )
    try:
        db.add(db_veiculo)
        db.commit()
        db.refresh(db_veiculo)
        return db_veiculo
    except Exception:
        db.rollback()
        raise HTTPException(status_code=400, detail="Placa já cadastrada")

@app.get("/api/logs", response_model=List[schemas.LogAcesso])
def listar_logs(db: Session = Depends(get_db), user: models.Usuario = Depends(get_current_user)):
    """Retorna os últimos 20 acessos para carregar a lista ao abrir a página."""
    logs = db.query(models.LogAcesso).order_by(models.LogAcesso.data_hora.desc()).limit(20).all()
    return logs

# --- ROTAS DE FRONTEND (Telas HTML) ---

@app.get("/", response_class=HTMLResponse)
def pagina_login(request: Request):
    """Renderiza a tela de login."""
    return templates.TemplateResponse("login.html", {"request": request})

@app.get("/dashboard", response_class=HTMLResponse)
def pagina_dashboard(request: Request):
    """Renderiza o painel principal."""
    return templates.TemplateResponse("dashboard.html", {"request": request})