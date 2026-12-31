# Tippin TTS

English text to speech. Tippin TTS is the desk. The voice is [Kokoro-82M v1.0](https://huggingface.co/hexgrad/Kokoro-82M) by hexgrad.

Read [NOTICE](NOTICE) before you redistribute the program or the AppImage. The `licenses/` directory has the Apache-2.0, MIT, and GPL-3 texts those components require.

## Desktop

```bash
pip install -r desktop/requirements.txt
python3 desktop/tippin_tts.py
```

The first Run downloads `kokoro-v1.0.onnx` and `voices-v1.0.bin` into `~/.local/share/tippin-tts`. Phonemes come from espeak-ng through the `espeakng-loader` package, so a system espeak install is not required.

`TippinTTS-x86_64.AppImage` on the GitHub release is that same program, packed with its Python runtime and the license notices.

## Notices, short form

- Kokoro-82M v1.0, hexgrad. Apache-2.0. Trained by @rzvzn. https://github.com/hexgrad/kokoro
- StyleTTS 2, Aaron (Yinghao) Li. MIT, Copyright (c) 2023 Aaron (Yinghao) Li. https://github.com/yl4579/StyleTTS2
- kokoro-onnx, MIT, Copyright (c) 2025 github.com/thewh1teagle
- kokoro-js and misaki, hexgrad, Apache-2.0
- phonemizer and espeak-ng, GPL-3. The desktop build loads both.
- PySide6 and Qt, LGPL-3
- ONNX Runtime, MIT
- Training audio named on the Kokoro model card: Koniwa `tnc` (CC BY 3.0) and SIWIS (CC BY 4.0)

The Tippin TTS source in this repository is MIT. See [LICENSE](LICENSE). A build that includes phonemizer and espeak-ng is also covered by GPL-3 for those parts. The Kokoro weights stay Apache-2.0.
