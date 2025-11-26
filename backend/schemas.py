from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

# --- ESQUEMAS DE SEGURANÇA (Login) ---

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    username: Optional[str] = None
    cargo: Optional[str] = None

# --- ESQUEMAS DE USUÁRIO ---

class UsuarioBase(BaseModel):
    username: str
    cargo: str # 'admin' ou 'operador'

class UsuarioCreate(UsuarioBase):
    password: str

class Usuario(UsuarioBase):
    id: int
    # Não incluímos a senha aqui para não retornar no JSON
    class Config:
        from_attributes = True # Permite converter do SQLAlchemy para JSON

# --- ESQUEMAS DE VEÍCULO ---

class VeiculoBase(BaseModel):
    placa: str
    modelo: str
    proprietario: str

class VeiculoCreate(VeiculoBase):
    # Para criar, precisamos apenas dos dados base
    pass 

class Veiculo(VeiculoBase):
    # Para leitura, retornamos também o ID e se está autorizado
    id: int
    autorizado: bool

    class Config:
        from_attributes = True

# --- ESQUEMAS DE LOGS ---

class LogAcesso(BaseModel):
    id: int
    placa: str
    status: str
    data_hora: datetime

    class Config:
        from_attributes = True

# --- ESQUEMA DE ENTRADA DA VISÃO (Motor YOLO) ---

class ValidacaoPlaca(BaseModel):
    placa: str