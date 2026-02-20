"""
🧠 BMO - Orquestador Principal
"""

import threading
import queue
import time
import numpy as np
import openwakeword
from src.core.state_machine import StateMachine, BMOState
from src.core.interrupt_controller import InterruptController
from src.audio.audio_capturer import AudioCapturer 
from src.audio.vad import Vad, SpeechCollector


class BMO:    
    def __init__(self):
        # Estado y control
        self.state_machine = StateMachine()
        self.interrupt_controller = InterruptController()
        
        # Colas de comunicación
        self.input_queue = queue.Queue(maxsize=10)   # Audio capturado → Processor
        self.output_queue = queue.Queue(maxsize=10)  # Audio TTS → Player
        
        # Engines (TODO: implementar)
        self.stt_engine = None
        self.llm_engine = None
        self.tts_engine = None
        self.vad = Vad(aggressiveness=2)
        self.audio_capturer = AudioCapturer()
        self.audio_player = None
        self.speech_collector = SpeechCollector(self.vad)
  

        try:
            self.wake_model = openwakeword.Model(wakeword_model_paths=["models/bmo.onnx"])
            print("✅ Wake word model loaded successfully")
        except Exception as e:
            print(f"❌ Error loading wake word model: {e}")
            self.wake_model = None
        
        # Threads
        self._threads = []
        self._running = False
    
    
    def start(self):
        """Inicia los 3 threads principales"""
        self._running = True
        
        # Thread 1: InputMonitor (captura audio)
        self.audio_capturer.start()
        t1 = threading.Thread(target=self._input_monitor_loop, daemon=True)
        t1.start()
        self._threads.append(t1)
        """ 
        # Thread 2: Processor (STT → LLM → TTS)
        t2 = threading.Thread(target=self._processor_loop, daemon=True)
        t2.start()
        self._threads.append(t2)
        
        # Thread 3: Player (reproduce audio)
        t3 = threading.Thread(target=self._player_loop, daemon=True)
        t3.start()
        self._threads.append(t3)
        """
        self.state_machine.transition_to(BMOState.IDLE)
        print("✅ BMO iniciado")
        
    
    
    def stop(self):
        """Detiene todos los threads"""
        self._running = False
        for t in self._threads:
            t.join(timeout=2.0)
        print("🛑 BMO detenido")
    
    
    def interrupt(self):
        """Interrumpe el procesamiento actual"""
        print("🚨 INTERRUPCIÓN")
        self.interrupt_controller.set_interrupt()
        self._clear_queue(self.output_queue)
        # TODO: detener audio player inmediatamente
        self.state_machine.transition_to(BMOState.LISTENING)
    
    
    # ========================================
    # THREAD 1: INPUT MONITOR
    # ========================================
    def _input_monitor_loop(self):
        """
        Captura audio constantemente, detecta wake word y utterances
        """
        frame_count = 0
        
        while self._running:
            audio_chunk = self.audio_capturer.read_frame()  # 80ms
            frame_count += 1
            current_state = self.state_machine.current_state
            
            # Keep raw int16 frames
            audio_int16 = np.frombuffer(audio_chunk, dtype=np.int16)

            # ── 1. Wake word detection (solo en IDLE) ─────────────────────
            if current_state == BMOState.IDLE and self.wake_model:
                prediction = self.wake_model.predict(audio_int16)
                score = prediction.get('bmo', 0.0)

                # Detectar wake word
                if score > 0.5:
                    print(f"🎤 Wake word detectado! (score: {score:.3f})")
                    self.state_machine.transition_to(BMOState.LISTENING)
                    self.speech_collector.reset()
            
            # ── 2. VAD para interrupciones y speech collection ───────────
            # Split 80ms into 4 chunks of 20ms
            chunk_size_bytes = 640  # 20ms * 16000 * 2 / 1000 = 640 bytes
            chunks = [audio_chunk[i:i+chunk_size_bytes] for i in range(0, len(audio_chunk), chunk_size_bytes)]
            
            for chunk_bytes in chunks:
                has_speech = self.vad.is_speech(chunk_bytes)
                
                # Interrupción inmediata
                if has_speech and current_state in [BMOState.THINKING, BMOState.SPEAKING]:
                    self.interrupt()
                    break  # salir del loop de chunks
                
                # Speech collection en LISTENING
                if current_state == BMOState.LISTENING:
                    utterance = self.speech_collector.process_frame(chunk_bytes)
                    
                    if utterance:
                        print(f"📝 Utterance capturado: {len(utterance)} bytes")
                        try:
                            self.input_queue.put_nowait(utterance)
                            self.state_machine.transition_to(BMOState.THINKING)
                        except:
                            print("⚠ Input queue llena")
                            self.state_machine.transition_to(BMOState.IDLE)
                        break  # salir del loop de chunks

    
    # ========================================
    # THREAD 2: PROCESSOR
    # ========================================
    def _processor_loop(self):
        """
        Pipeline: STT → LLM → TTS
        
        TODO: Implementar engines en src/engines/
        """
        while self._running:
            try:
                # Esperar audio
                audio_data = self.input_queue.get(timeout=1.0)
            except queue.Empty:
                continue
            
            self.interrupt_controller.clear_interrupt()
            
            # 1. STT
            print("📝 STT...")
            # TODO: text = self.stt_engine.transcribe(audio_data)
            text = "[SIMULACIÓN] Hola BMO"
            
            if self.interrupt_controller.is_interrupted():
                continue
            
            # 2. LLM (streaming)
            self.state_machine.transition_to(BMOState.THINKING)
            print("🤔 LLM...")
            
            # TODO: for chunk in self.llm_engine.generate_stream(text):
            response_chunks = ["Hola,", "soy BMO.", "¿Cómo estás?"]
            
            for i, chunk in enumerate(response_chunks):
                if self.interrupt_controller.is_interrupted():
                    break
                
                if i == 0:
                    self.state_machine.transition_to(BMOState.SPEAKING)
                
                # 3. TTS
                print(f"🗣️  TTS: {chunk}")
                # TODO: audio_chunk = self.tts_engine.synthesize(chunk)
                time.sleep(0.3)
                audio_chunk = f"[AUDIO: {chunk}]"
                
                if self.interrupt_controller.is_interrupted():
                    break
                
                self.output_queue.put(audio_chunk)
            
            if not self.interrupt_controller.is_interrupted():
                self.state_machine.transition_to(BMOState.IDLE)
    
    
    # ========================================
    # THREAD 3: PLAYER
    # ========================================
    def _player_loop(self):
        """
        Reproduce audio de respuestas
        
        TODO: Implementar en src/audio/player.py
        """
        while self._running:
            try:
                audio_chunk = self.output_queue.get(timeout=1.0)
            except queue.Empty:
                continue
            
            if self.interrupt_controller.is_interrupted():
                continue
            
            print(f"🔊 {audio_chunk}")
            # TODO: self.audio_player.play(audio_chunk)
            time.sleep(0.5)
    
    
    # ========================================
    # UTILS
    # ========================================
    def _clear_queue(self, q):
        """Vacía una cola"""
        while not q.empty():
            try:
                q.get_nowait()
            except queue.Empty:
                break