#!/usr/bin/env python3
"""Downloads the lab's test models from Hugging Face into ./models (skips files already present)."""
import sys, urllib.request
from pathlib import Path
BASE = 'https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/main/'
FILES = ['qwen2.5-0.5b-instruct-q2_k.gguf', 'qwen2.5-0.5b-instruct-q4_k_m.gguf', 'qwen2.5-0.5b-instruct-q8_0.gguf',
         'qwen2.5-0.5b-instruct-fp16.gguf']
out = Path(sys.argv[1] if len(sys.argv) > 1 else 'models'); out.mkdir(exist_ok=True)
EXTRA = {
    'SmolVLM-256M-Instruct-Q8_0.gguf': 'https://huggingface.co/ggml-org/SmolVLM-256M-Instruct-GGUF/resolve/main/SmolVLM-256M-Instruct-Q8_0.gguf',
    'mmproj-SmolVLM-256M-Instruct-Q8_0.gguf': 'https://huggingface.co/ggml-org/SmolVLM-256M-Instruct-GGUF/resolve/main/mmproj-SmolVLM-256M-Instruct-Q8_0.gguf',
    'ggml-tiny.en.bin': 'https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-tiny.en.bin',
    'all-MiniLM-L6-v2-Q8_0.gguf': 'https://huggingface.co/second-state/All-MiniLM-L6-v2-Embedding-GGUF/resolve/main/all-MiniLM-L6-v2-Q8_0.gguf',
    'Kokoro_no_espeak_Q4.gguf': 'https://huggingface.co/koboldcpp/tts/resolve/main/Kokoro_no_espeak_Q4.gguf',
    'tiny-voca-f32.gguf': 'https://huggingface.co/koboldcpp/tts/resolve/main/audiocpp/tiny-voca-f32.gguf',
    'Qwen3-0.6B-Q4_K_M.gguf': 'https://huggingface.co/unsloth/Qwen3-0.6B-GGUF/resolve/main/Qwen3-0.6B-Q4_K_M.gguf',
    **{f'stories15M-q8_0-0000{i}-of-00003.gguf': f'https://huggingface.co/ggml-org/models/resolve/main/tinyllamas/split/stories15M-q8_0-0000{i}-of-00003.gguf' for i in (1, 2, 3)},
    'jfk.wav': 'https://raw.githubusercontent.com/ggerganov/whisper.cpp/master/samples/jfk.wav',
    'test-image.png': 'https://raw.githubusercontent.com/dencyclopedia/test-KoboldCpp/ccr-53650854-paobqt/samples/test-image.png',
}
for f, u in EXTRA.items():
    if not (out / f).exists():
        try:
            urllib.request.urlretrieve(u, out / f); print('got', f)
        except Exception as e:
            print('skip', f, e)
for f in FILES:
    if not (out / f).exists():
        urllib.request.urlretrieve(BASE + f, out / f); print('got', f, (out / f).stat().st_size)
