# Sistema de Controle de Acesso Veicular com Visão Computacional e IoT

Este projeto apresenta um sistema web integrado para gerenciamento de acesso veicular em condomínios, utilizando Inteligência Artificial para reconhecimento de placas (ALPR) e Internet das Coisas (IoT) para automação de portões.

A solução implementa um **algoritmo de consenso (votação multi-frame)** para mitigar a instabilidade do OCR, garantindo alta precisão na validação de entrada.

## Tecnologias Utilizadas

* **Backend:** Python (FastAPI), SQLAlchemy, Pydantic.
* **Banco de Dados:** PostgreSQL (via Docker).
* **Visão Computacional:** YOLOv8/v12 (Detecção), EasyOCR (Leitura), OpenCV.
* **IoT & Hardware:** ESP32 (MicroPython), Protocolo MQTT.
* **Frontend:** HTML5, CSS3, JavaScript (WebSockets para tempo real).

## Arquitetura do Projeto

O sistema é dividido em microsserviços:

1.  **Backend API (`backend/`):** Gerencia usuários, veículos, logs de acesso e autenticação JWT.
2.  **Vision Engine (`vision/`):** Processa o vídeo da câmera, detecta veículos/placas e executa o algoritmo de votação.
3.  **Firmware ESP32:** Código para o microcontrolador que aciona fisicamente o portão via MQTT.

## Pré-requisitos

* Python 3.10+
* Docker & Docker Compose
* Câmera (Webcam USB ou Câmera IP com RTSP)

## Instalação e Execução

### 1. Configuração do Ambiente
Clone o repositório e crie o arquivo de variáveis de ambiente:
```bash
git clone [https://github.com/seu-usuario/seu-repositorio.git](https://github.com/seu-usuario/seu-repositorio.git)
cd sistema_lpr_tcc
cp .env_example .env
# Edite o arquivo .env com suas configurações locais