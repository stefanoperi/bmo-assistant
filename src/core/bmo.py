"""
🧠 BMO - Orquestador Principal
"""

import threading
import queue
import time
import numpy as np
import openwakeword
import pyaudio
from src.core.state_machine import StateMachine, BMOState
from src.core.interrupt_controller import InterruptController
from src.audio.audio_capturer import AudioCapturer 
from src.audio.vad import Vad, SpeechCollector
from src.engines.whisper import WhisperSTTEngine
from src.engines.llm import QwenEngine
from src.engines.tts import PiperTTSEngine
from src.utils.silence_alsa import ignore_stderr

class BMO:    
    def __init__(self):
        # Estado y control
        self.state_machine = StateMachine()
        self.interrupt_controller = InterruptController()
        
        # Parámetros de robustez
        self.INTERRUPT_CONFIRMATION_FRAMES = 15 
        self.consecutive_speech_frames = 0
        self.LISTENING_TIMEOUT = 30  # segundos sin utterance para ir a IDLE
        
        # Idioma
        self.language = "en"
        
        # Colas
        self.input_queue = queue.Queue(maxsize=1)
        self.output_queue = queue.Queue(maxsize=10)
        
        # Engines
        try:
            self.vad = Vad(aggressiveness=3)
            self.audio_capturer = AudioCapturer()
            self.speech_collector = SpeechCollector(self.vad)

            with ignore_stderr():
                self.stt_engine = WhisperSTTEngine(model_path="small", language=self.language)

            self.llm_engine = QwenEngine(model_name="qwen2.5:3b", language=self.language) 
            self.tts_engine = PiperTTSEngine()
            self.wake_model = openwakeword.Model(wakeword_model_paths=["models/bmo.onnx"])
        except Exception as e:
            print(f"❌ Error al inicializar BMO: {e}")
            raise e    
        
        
        self._pyaudio_out = pyaudio.PyAudio()
        self.output_stream = self._pyaudio_out.open(
            format=pyaudio.paInt16,
            channels=1,
            rate=self.tts_engine.sample_rate, # Piper suele usar 22050Hz
            output=True
        )
        self._threads = []
        self._running = False
        self.listening_start_time = None
    
    def start(self):
        self._running = True
        with ignore_stderr():
            self.audio_capturer.start()
        
        t1 = threading.Thread(target=self._input_monitor_loop, daemon=True)
        t2 = threading.Thread(target=self._processor_loop, daemon=True)
        t3 = threading.Thread(target=self._player_loop, daemon=True) 
        
        for t in [t1, t2, t3]:
            t.start()
            self._threads.append(t)
            
        self.state_machine.transition_to(BMOState.IDLE)
        print("✅ BMO iniciado")
        
    def stop(self):
        self._running = False
        for t in self._threads:
            t.join(timeout=2.0)
        print("🛑 BMO detenido")
    
    def interrupt(self):
        print("⚡ ¡Interrupción detectada!")
        self.interrupt_controller.set_interrupt()
        self._clear_queue(self.input_queue)
        self._clear_queue(self.output_queue)
        self.state_machine.transition_to(BMOState.LISTENING)
        self.listening_start_time = time.time()

    def set_language(self, lang):
        if lang in ["en", "es", "de"]:
            self.language = lang
            self.stt_engine.language = lang
            self.llm_engine.language = lang
            print(f"🌍 Idioma cambiado a: {lang}")
        else:
            print(f"❌ Idioma no soportado: {lang}")

    # --- THREAD 1: INPUT MONITOR ---
    def _input_monitor_loop(self):
        while self._running:
            audio_chunk = self.audio_capturer.read_frame()
            current_state = self.state_machine.current_state
            audio_int16 = np.frombuffer(audio_chunk, dtype=np.int16)
    
            # Timeout en LISTENING
            if current_state == BMOState.LISTENING and self.listening_start_time and time.time() - self.listening_start_time > self.LISTENING_TIMEOUT:
                self.state_machine.transition_to(BMOState.IDLE)
                self.listening_start_time = None
                continue
    
            if current_state == BMOState.IDLE and self.wake_model:
                prediction = self.wake_model.predict(audio_int16)
                if prediction.get('bmo', 0.0) > 0.5:
                    print("Hola, ese soy yo! Score:", prediction['bmo'])
                    self.state_machine.transition_to(BMOState.LISTENING)
                    self.speech_collector.reset()
                    self.listening_start_time = time.time()

            chunk_size = 640
            chunks = [audio_chunk[i:i+chunk_size] for i in range(0, len(audio_chunk), chunk_size)]
            
            for chunk_bytes in chunks:
                has_speech = self.vad.is_speech(chunk_bytes)
                
                if current_state in [BMOState.THINKING, BMOState.SPEAKING]:
                    if has_speech:
                        self.listening_start_time = time.time()  
                        self.consecutive_speech_frames += 1
                        if self.consecutive_speech_frames >= self.INTERRUPT_CONFIRMATION_FRAMES:
                            self.interrupt()
                            self.consecutive_speech_frames = 0
                            break
                    else:
                        self.consecutive_speech_frames = max(0, self.consecutive_speech_frames - 1)

                if self.state_machine.current_state == BMOState.LISTENING:
                    utterance = self.speech_collector.process_frame(chunk_bytes)
                    if utterance:
                        self._clear_queue(self.input_queue)
                        self.input_queue.put_nowait(utterance)
                        self.state_machine.transition_to(BMOState.THINKING)
                        self.listening_start_time = None

    # --- THREAD 2: PROCESSOR ---
    def _processor_loop(self):
        while self._running:
            try:
                audio_data = self.input_queue.get(timeout=1.0)
            except queue.Empty:
                continue
            
            self.interrupt_controller.clear_interrupt()
            self.state_machine.transition_to(BMOState.THINKING)
            text = self.stt_engine.transcribe(audio_data, self.interrupt_controller)
            
            if self.interrupt_controller.is_interrupted() or not text:
                continue
                
            print(f"📝 Tú: {text}")
           
            
            sentence_buffer = ""
            for chunk in self.llm_engine.generate_stream(text, self.interrupt_controller):
                if self.interrupt_controller.is_interrupted():
                    listening_start_time = time.time()  # Reiniciar timeout si fue interrumpido durante la generación
                    break
                print(f"{chunk}", end="", flush=True)
                sentence_buffer += chunk
                if chunk in [".", "!", "?", "\n"]:
                    audio = self.tts_engine.synthesize(sentence_buffer)
                    self.output_queue.put(audio)
                    sentence_buffer = "" # Limpiamos para la siguiente frase
            print()
            if not self.interrupt_controller.is_interrupted():
                if sentence_buffer.strip():
                    audio = self.tts_engine.synthesize(sentence_buffer)
                    self.output_queue.put(audio)
                self.output_queue.put(None) # Fin de la respuesta
 
    def _player_loop(self):
        while self._running:
                try:    
                    audio = self.output_queue.get(timeout=0.1)
                    if audio is None:
                        print("BMO ha terminado de hablar.")  
                        if not self.interrupt_controller.is_interrupted():
                            self.state_machine.transition_to(BMOState.LISTENING)
                            self.listening_start_time = time.time()
                            continue

                    if self.state_machine.current_state != BMOState.SPEAKING:
                        self.state_machine.transition_to(BMOState.SPEAKING)

                    self.output_stream.write(audio)
                except queue.Empty:
                    continue
    
    # --- UTILS ---
    def _clear_queue(self, q):
        """Elimina el contenido de una cola de forma segura"""
        while not q.empty():
            try:
                q.get_nowait()
            except queue.Empty:
                break