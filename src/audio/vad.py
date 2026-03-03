"""
 BMO - Voice Activity Detection
Two classes with a single responsibility each:

  VAD              →  is this 20ms frame speech? (yes/no)
  SpeechCollector  →  accumulate frames, return a full utterance when done

webrtcvad aggressiveness levels:
  0 = least aggressive (more false positives, catches quiet speech)
  1 = balanced  ← recommended for home environments
  2 = aggressive
  3 = most aggressive (may cut quiet voices)

"""
from collections import deque
import webrtcvad
import numpy as np

SAMPLE_RATE  = 16000
FRAME_MS     = 20  # Changed to 20ms to divide 80ms evenly

# How long silence must last after speech before we consider the utterance done.
# 700ms feels natural — not too hasty, not too slow.
SILENCE_THRESHOLD_MS = 850

# Discard utterances shorter than this (coughs, bumps, etc.)
MIN_SPEECH_MS = 300

# Discard frames with RMS energy below this (tuning parameter, may need adjustment)
ENERGY_THRESHOLD = 0.02  

class Vad:
    def __init__(self, aggressiveness: int = 1, sample_rate: int = SAMPLE_RATE):
        self._vad        = webrtcvad.Vad(aggressiveness)
        self.sample_rate = sample_rate

    def is_speech(self, frame_bytes: bytes) -> bool:
        audio_np = np.frombuffer(frame_bytes, dtype=np.int16).astype(np.float32) / 32768.0
        rms = np.sqrt(np.mean(audio_np ** 2))
        
        if rms < ENERGY_THRESHOLD:
            return False
        return self._vad.is_speech(frame_bytes, self.sample_rate)

LEAD_IN_FRAMES = 8   # ~160ms antes del speech detectado
LEAD_OUT_FRAMES = 5  # frames extra de silencio al final para no cortar palabras

class SpeechCollector:
    def __init__(self, vad: Vad, silence_threshold_ms: int = SILENCE_THRESHOLD_MS, min_speech_ms: int = MIN_SPEECH_MS):
        self.vad = vad
        self.silence_threshold_frames = int(silence_threshold_ms / FRAME_MS)
        self.min_speech_frames = int(min_speech_ms / FRAME_MS)
        self.audio_frames = []
        self.silence_frames = 0
        self.listening = False

        # Rolling buffer: siempre guarda los últimos N frames aunque no haya speech
        self._pre_buffer = deque(maxlen=LEAD_IN_FRAMES)

    def process_frame(self, frame_bytes: bytes) -> bytes | None:
        """
        Process a frame. If listening, accumulate. Return utterance if done, else None.
        """
        is_speech = self.vad.is_speech(frame_bytes)

        if not self.listening:
            self._pre_buffer.append(frame_bytes) 
            if is_speech:
                self.listening = True
                # Prepend the pre-buffer frames to the audio_frames list
                self.audio_frames = list(self._pre_buffer) + [frame_bytes]
                self.silence_frames = 0
            return None

        # Listening
        if is_speech:
            self.audio_frames.append(frame_bytes)
            self.silence_frames = 0
        else:
            self.silence_frames += 1
            if self.silence_frames <= LEAD_OUT_FRAMES:
                self.audio_frames.append(frame_bytes)  # Agrega frames de silencio al final para no cortar palabras

            # If it had enough silence 
            if self.silence_frames >= self.silence_threshold_frames:
                # Check if we had enough speech to consider it an utterance
                if len(self.audio_frames) >= self.min_speech_frames:
                    utterance = b''.join(self.audio_frames)
                    self.reset()
                    return utterance
                else:
                    # Too short, discard
                    self.reset()
        return None

    def reset(self):
        self.audio_frames = []
        self.silence_frames = 0
        self.listening = False