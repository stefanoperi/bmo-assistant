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

import webrtcvad

SAMPLE_RATE  = 16000
FRAME_MS     = 20  # Changed to 20ms to divide 80ms evenly

# How long silence must last after speech before we consider the utterance done.
# 700ms feels natural — not too hasty, not too slow.
SILENCE_THRESHOLD_MS = 800

# Discard utterances shorter than this (coughs, bumps, etc.)
MIN_SPEECH_MS = 200


class Vad:
    def __init__(self, aggressiveness: int = 3, sample_rate: int = SAMPLE_RATE):
        self._vad        = webrtcvad.Vad(aggressiveness)
        self.sample_rate = sample_rate

    def is_speech(self, frame_bytes: bytes) -> bool:
        return self._vad.is_speech(frame_bytes, self.sample_rate)


class SpeechCollector:
    def __init__(self, vad: Vad, silence_threshold_ms: int = SILENCE_THRESHOLD_MS, min_speech_ms: int = MIN_SPEECH_MS):
        self.vad = vad
        self.silence_threshold_frames = int(silence_threshold_ms / FRAME_MS)
        self.min_speech_frames = int(min_speech_ms / FRAME_MS)
        self.audio_frames = []
        self.silence_frames = 0
        self.listening = False

    def process_frame(self, frame_bytes: bytes) -> bytes | None:
        """
        Process a frame. If listening, accumulate. Return utterance if done, else None.
        """
        is_speech = self.vad.is_speech(frame_bytes)

        if not self.listening:
            if is_speech:
                self.listening = True
                self.audio_frames = [frame_bytes]
                self.silence_frames = 0
            return None

        # Listening
        if is_speech:
            self.audio_frames.append(frame_bytes)
            self.silence_frames = 0
        else:
            self.silence_frames += 1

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