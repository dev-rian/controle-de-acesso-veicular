import cv2
import easyocr
from ultralytics import YOLO
import requests
import re
import os
import time
from flask import Flask, Response
from threading import Thread
from dotenv import load_dotenv
from consensus import SistemaVotacao

# Carrega variáveis de ambiente
load_dotenv("../.env")

# --- CONFIGURAÇÕES ---
API_URL = f"{os.getenv('BACKEND_URL')}/api/validar-placa"
src = os.getenv('CAMERA_SOURCE', '0')
VIDEO_SOURCE = int(src) if src.isdigit() else src

# --- PARÂMETROS ---
SKIP_FRAMES = 2 
COOLDOWN_SEGUNDOS = 3

# --- INICIALIZAÇÃO ---
print("🔄 Carregando modelos...")
model = YOLO("models/best.pt")
reader = easyocr.Reader(['pt'], gpu=False) # GPU False conforme seu ultimo codigo
votacao = SistemaVotacao(buffer_size=3, quorum=2)

padrao_placa = re.compile(r'[A-Z]{3}[0-9][A-Z0-9][0-9]{2}')

output_frame = None
app = Flask(__name__)

# --- FUNÇÃO DE ENVIO ---
def enviar_para_api(placa):
    try:
        print(f"📡 Enviando placa: {placa}")
        requests.post(API_URL, json={"placa": placa}, timeout=2)
    except Exception as e:
        print(f"❌ Erro API: {e}")

# --- LOOP DE VISÃO ---
def processar_video():
    global output_frame
    
    print(f"📷 Iniciando câmera: {VIDEO_SOURCE}")
    cap = cv2.VideoCapture(VIDEO_SOURCE)
    
    frame_count = 0
    placa_cache = "" 
    ultimo_sucesso = 0 # <--- NOVO: Marca o tempo do último envio

    while True:
        ret, frame = cap.read()
        if not ret:
            print("⚠️ Reconectando câmera...")
            time.sleep(2)
            cap = cv2.VideoCapture(VIDEO_SOURCE)
            continue

        frame_count += 1
        agora = time.time()

        # Verifica se está em Cooldown (Pausa)
        em_cooldown = (agora - ultimo_sucesso) < COOLDOWN_SEGUNDOS

        # 1. DETECÇÃO YOLO (Roda sempre para manter o visual fluido)
        results = model.predict(frame, conf=0.5, verbose=False)
        
        placa_lida_ciclo = None

        for box in results[0].boxes:
            x1, y1, x2, y2 = map(int, box.xyxy[0])
            
            # Desenha quadrado (Muda de cor se estiver em espera)
            cor_box = (0, 255, 255) if em_cooldown else (0, 255, 0) # Amarelo = Espera, Verde = Lendo
            cv2.rectangle(frame, (x1, y1), (x2, y2), cor_box, 2)

            # SÓ RODA OCR SE NÃO ESTIVER EM COOLDOWN
            if not em_cooldown:
                # 2. OCR
                if frame_count % SKIP_FRAMES == 0:
                    try:
                        crop = frame[y1:y2, x1:x2]
                        txt_list = reader.readtext(crop, detail=0)
                        texto_sujo = "".join(txt_list).upper().replace("-", "").replace(" ", "")
                        
                        match = padrao_placa.search(texto_sujo)
                        if match:
                            placa_limpa = match.group()
                            placa_lida_ciclo = placa_limpa
                            placa_cache = placa_limpa 
                    except: pass
            
            # Desenha texto
            msg_display = placa_cache
            if em_cooldown:
                tempo_restante = int(COOLDOWN_SEGUNDOS - (agora - ultimo_sucesso))
                msg_display = f"Aguarde {tempo_restante}s..."
            
            if msg_display:
                cv2.putText(frame, msg_display, (x1, y1 - 10), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.8, cor_box, 2)

        # 3. VOTAÇÃO E ENVIO (Só se não estiver em cooldown)
        if not em_cooldown and placa_lida_ciclo:
            placa_final = votacao.processar(placa_lida_ciclo)
            
            if placa_final:
                print(f"🚀 CONFIRMADO: {placa_final}")
                
                Thread(target=enviar_para_api, args=(placa_final,)).start()
                
                # APLICA A LÓGICA DE RESET E COOLDOWN
                votacao.reset()
                placa_cache = f"ENVIADO: {placa_final}"
                ultimo_sucesso = time.time() # <--- Inicia a contagem dos 5 segundos

        # 4. STREAMING
        try:
            encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), 70]
            (flag, encodedImage) = cv2.imencode(".jpg", frame, encode_param)
            if flag:
                output_frame = bytearray(encodedImage)
        except: pass

# --- SERVIDOR WEB ---
def generate():
    while True:
        if output_frame:
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + output_frame + b'\r\n')
        else:
            time.sleep(0.05)

@app.route("/video_feed")
def video_feed():
    return Response(generate(), mimetype="multipart/x-mixed-replace; boundary=frame")

if __name__ == "__main__":
    t = Thread(target=processar_video)
    t.daemon = True
    t.start()
    
    app.run(host="0.0.0.0", port=5000, debug=False, use_reloader=False)