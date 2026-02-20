"""
 BMO - Audio Capture
Reads raw audio frames from the microphone.

Dependencies: pyaudio, numpy
Install:      pip install pyaudio numpy

Pi note: works as-is on Raspberry Pi with a USB mic or ReSpeaker HAT.
         If using ALSA directly, set device= to the correct index.
"""

import pyaudio
import numpy as np


SAMPLE_RATE   = 16000   # Hz — required by webrtcvad
CHANNELS      = 1       # mono
FRAME_MS      = 80      # OpenWakeWord expects ~80ms frames
FRAME_SAMPLES = int(SAMPLE_RATE * FRAME_MS / 1000)  # 1280 samples per frame
FORMAT        = pyaudio.paInt16  # 16-bit PCM


class AudioCapturer:
    """
    Wraps a PyAudio InputStream and exposes a single method: read_frame().
    Each call blocks until exactly one FRAME_MS chunk of audio is ready.
    """

    def __init__(self, sample_rate: int = SAMPLE_RATE, frame_ms: int = FRAME_MS, device=None):
        self.sample_rate   = sample_rate
        self.frame_ms      = frame_ms
        self.frame_samples = int(sample_rate * frame_ms / 1000)
        self.device        = device  # None = system default
        self._pyaudio      = None
        self._stream       = None

    def start(self):
        try:
            self._pyaudio = pyaudio.PyAudio()
            self._stream = self._pyaudio.open(
                format=FORMAT,
                channels=CHANNELS,
                rate=self.sample_rate,
                input=True,
                input_device_index=self.device,
                frames_per_buffer=self.frame_samples,
            )
            self._stream.start_stream()
        except Exception as e:
            self.stop()
            raise RuntimeError(f"No se pudo iniciar el micrófono: {e}") from e

    def stop(self):
        if self._stream:
            self._stream.stop_stream()
            self._stream.close()
            self._stream = None
        if self._pyaudio:
            self._pyaudio.terminate()
            self._pyaudio = None

    def read_frame(self) -> bytes:
        """
        Blocks until one audio frame is available.
        Returns raw bytes (int16 PCM) — exactly what webrtcvad expects.
        """
        if not self._stream:
            raise RuntimeError("Stream not started")
        data = self._stream.read(self.frame_samples)
        return data

    def __enter__(self):
        self.start()
        return self

    def __exit__(self, *_):
        self.stop()


def list_devices():
    """Utility — print available audio input devices."""
    p = pyaudio.PyAudio()
    try:
        info = p.get_host_api_info_by_index(0)
        num_devices = info.get('deviceCount')
        for i in range(num_devices):
            device_info = p.get_device_info_by_host_api_device_index(0, i)
            if device_info.get('maxInputChannels') > 0:
                print(f"Device {i}: {device_info.get('name')}")
    finally:
        p.terminate()