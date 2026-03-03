# 🤖 BMO Assistant

BMO is a conversational AI assistant with speech recognition, text-to-speech synthesis, and intelligent response generation. Designed to be lightweight and portable for deployment on edge devices like Raspberry Pi.

## Features

- 🎤 **Speech Recognition**: Powered by Faster Whisper (local, offline-capable)
- 🔊 **Text-to-Speech**: Multi-language support via Piper TTS (English, Spanish, German)
- 🧠 **Wake Word Detection**: Local OpenWakeWord model for always-on listening
- 🤝 **LLM Integration**: Support for local and remote language models
- 🛑 **Interrupt Handling**: Smart interruption detection while speaking
- 🔇 **Noise Reduction**: Real-time audio preprocessing and VAD

## Quick Start

### Prerequisites

- Python 3.8+
- `pip` and `venv`
- ~2-3 GB disk space for models
- Audio hardware (microphone + speakers)

### Installation (2 steps)

```bash
# 1. Run setup script (handles venv, dependencies, and model downloads)
bash setup.sh

# 2. Activate and run
source .venv/bin/activate
python -m src.main
```

That's it! The project is **plug&play** — no manual configuration needed.

## Project Structure

```
.
├── src/                           # Main source code
│   ├── main.py                   # Entry point
│   ├── core/                     # Core components
│   │   ├── bmo.py               # Main BMO orchestrator
│   │   ├── state_machine.py     # State management
│   │   └── interrupt_controller.py
│   ├── engines/                 # ML engines
│   │   ├── whisper.py           # STT (Speech-to-Text)
│   │   ├── tts.py               # Text-to-Speech
│   │   └── llm.py               # Language model interface
│   ├── audio/                   # Audio processing
│   │   ├── audio_capturer.py    # Mic input capture
│   │   ├── AudioPreprocessor.py # Noise reduction, VAD
│   │   └── vad.py               # Voice activity detection
│   └── utils/
├── models/                       # ML models (git-ignored, auto-downloaded)
│   ├── bmo.onnx                 # Wake word model
│   ├── tts/                     # Piper TTS models (multi-language)
│   └── whisper/                 # Faster Whisper models
├── requirements.txt             # Python dependencies
├── setup.sh                     # Automated setup script
├── download_models.sh           # Model download script
└── README.md                    # This file
```

## Model Management

### Automatic Model Download

Models are **not** included in the repository (too large). The `setup.sh` script handles downloads automatically:

- **TTS Models** (Piper): Auto-downloaded on first run (~200 MB)
- **Whisper Models**: Auto-downloaded on first run (~1.5 GB for "small")
- **Wake Word Model** (OpenWakeWord): Manual setup required

### Manual Model Setup

If automated download fails, you can manually place models:

1. **Wake Word Model** (OpenWakeWord):
   ```bash
   # Download from: https://huggingface.co/openwakeword/models
   mkdir -p models
   # Place bmo.onnx in models/
   ```

2. **TTS Models** (Piper):
   ```bash
   # Models auto-download from Hugging Face on first run to models/tts/
   # Or manually download from: https://huggingface.co/rhasspy/piper-voices
   ```

3. **Whisper Models** (Faster Whisper):
   ```bash
   # Auto-downloaded on first run to models/whisper/
   # Download from: https://huggingface.co/Systran
   ```

## Configuration

### Language Selection

Edit `src/core/bmo.py` to change TTS language:

```python
self.tts = PiperTTSEngine(
    model_path="models/tts/es/es_ES-mls_10246-low.onnx",  # Spanish
    config_path="models/tts/es/es_ES-mls_10246-low.onnx.json"
)
```

Available languages:
- `en` → English (en_GB-semaine-medium)
- `es` → Spanish (es_ES-mls_10246)
- `de` → German (de_DE-eva_k-x_low)

### Whisper Model Size

In `src/engines/whisper.py`, change the model:

```python
self.model = WhisperModel(
    "tiny",    # Options: tiny, base, small, medium, large
    device="cpu",
    compute_type="int8"  # int8 optimal for RPi
)
```

Model sizes:
- `tiny`: ~39 MB ⭐ (fastest, RPi-friendly)
- `base`: ~140 MB (good balance)
- `small`: ~466 MB (better accuracy)
- `medium`: ~1.5 GB
- `large`: ~3 GB (most accurate)

## Usage

### Start the Assistant

```bash
# With environment activated
python -m src.main
```

Output:
```
🤖 BMO ASSISTANT
========================================
✅ Whisper model loaded successfully
🔊 Piper sample_rate real: 22050
✅ OpenWakeWord model loaded
💡 Presiona Ctrl+C para salir
========================================
```

### Interaction Flow

1. **Listening**: Waits for wake word ("BMO")
2. **Recognition**: Records audio after wake word
3. **Transcription**: Converts speech to text (Whisper)
4. **Processing**: Sends to LLM for response
5. **Synthesis**: Generates audio response (Piper TTS)
6. **Playback**: Plays response audio

Press `Ctrl+C` to exit gracefully.

## Development

### Adding a New Language

1. Download Piper model from [Hugging Face](https://huggingface.co/rhasspy/piper-voices)
2. Place in `models/tts/{lang_code}/`
3. Update `src/core/bmo.py` to use it

### Extending the LLM

Modify `src/engines/llm.py` to integrate:
- Local LLMs (Ollama, llama.cpp)
- Cloud APIs (OpenAI, Anthropic)
- Custom models

### Audio Configuration

Edit `src/audio/audio_capturer.py`:
- Adjust microphone input device
- Change sample rate or chunk size
- Add custom audio preprocessing

## Troubleshooting

### Models not downloading

```bash
# Manual download
bash download_models.sh

# Or download directly from Hugging Face and place in models/
```

### Audio issues (no mic detected)

```bash
# List available audio devices
python -c "import pyaudio; p = pyaudio.PyAudio(); print([p.get_device_info_by_index(i) for i in range(p.get_device_count())])"

# Edit src/audio/audio_capturer.py to specify device:0 index
```

### Memory issues on RPi

- Use `model_type="tiny"` for Whisper
- Use `compute_type="int8"` for lower precision
- Reduce `audio_chunk_size` in `AudioPreprocessor`

### Performance optimization

For Raspberry Pi:
```bash
# Use lightweight models in src/core/bmo.py
whisper_model = "tiny"
tts_model = "en_GB-semaine-medium"  # small model
```

## Dependencies

Core libraries:
- `faster-whisper`: Speech recognition
- `piper-tts`: Text-to-speech  
- `openwakeword`: Wake word detection
- `onnxruntime`: Neural network inference
- `PyAudio`: Audio I/O
- `webrtcvad`: Voice activity detection
- `noisereduce`: Audio noise suppression

See `src/requirements.txt` for full list with versions.

## Performance Notes

| Task | Time | Device |
|------|------|--------|
| Whisper transcription | 2-5s | CPU (small model) |
| Piper TTS synthesis | 0.5-2s | CPU |
| Wake word detection | <50ms | CPU |
| E2E latency | ~3-7s | RPi 4 |

Performance scales with:
- Model size (larger = slower but more accurate)
- CPU cores and frequency
- RAM available

## License

[Specify your license here]

## Contributing

Contributions welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Submit a pull request

## Support

For issues, questions, or feature requests: [your contact info]

---

**Happy BOMing! 🤖**
