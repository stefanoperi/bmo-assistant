import os
import pyaudio
import numpy as np
from openwakeword.model import Model

# 1. Configuración del modelo
# Ruta a tu archivo bmo.onnx
MODEL_PATH = "models/bmo.onnx" 

# Inicializamos el modelo de openWakeWord
# 'inference_framework' puede ser 'onnx' o 'tflite'
oww_model = Model(
    wakeword_model_paths=[MODEL_PATH],
)

# 2. Configuración de Audio
FORMAT = pyaudio.paInt16
CHANNELS = 1
RATE = 16000
CHUNK = 1280  # openWakeWord prefiere múltiplos de 80ms (1280 samples a 16kHz)

audio = pyaudio.PyAudio()
mic_stream = audio.open(format=FORMAT, channels=CHANNELS, rate=RATE, 
                        input=True, frames_per_buffer=CHUNK)

print(f"🤖 BMO está escuchando... (Modelo: {os.path.basename(MODEL_PATH)})")

try:
    while True:
        # Capturamos el audio del micrófono
        audio_data = mic_stream.read(CHUNK, exception_on_overflow=False)
        audio_frame = np.frombuffer(audio_data, dtype=np.int16)

        # 3. Predicción
        # El modelo devuelve un diccionario con las probabilidades de cada modelo cargado
        prediction = oww_model.predict(audio_frame)

        for model_name, score in prediction.items():
            if score > 0.5:  # Umbral de sensibilidad (ajustable)
                print(f"✨ ¡BMO detectado! (Score: {score:.2f})")
                
                # Aquí podrías disparar el evento para que BMO responda
                # Ej: bmo.trigger_response()

except KeyboardInterrupt:
    print("\n🛑 Deteniendo a BMO...")
finally:
    mic_stream.stop_stream()
    mic_stream.close()
    audio.terminate()