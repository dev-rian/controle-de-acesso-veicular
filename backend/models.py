from sqlalchemy import Column, Integer, String, Boolean, DateTime, Enum
from datetime import datetime
import enum
from database import Base

class CargoEnum(str, enum.Enum):
    admin = "admin"
    operador = "operador"

class Usuario(Base):
    __tablename__ = "usuarios"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True)
    hashed_password = Column(String)
    cargo = Column(String) # 'admin' ou 'operador'

class Veiculo(Base):
    __tablename__ = "veiculos"
    id = Column(Integer, primary_key=True, index=True)
    placa = Column(String, unique=True, index=True)
    proprietario = Column(String)
    modelo = Column(String)
    autorizado = Column(Boolean, default=True)

class LogAcesso(Base):
    __tablename__ = "logs_acesso"
    id = Column(Integer, primary_key=True, index=True)
    placa = Column(String)
    status = Column(String)
    data_hora = Column(DateTime, default=datetime.now)