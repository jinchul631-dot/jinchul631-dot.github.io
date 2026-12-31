# -*- coding: utf-8 -*-
"""
EyeRing 오프라인 음성인식 도우미 (faster-whisper)
사용법:
  python eyering_stt.py [입력_wav_경로] [모델크기: tiny|base|small] [언어: ko]

기본값:
  입력: C:\\EYERING\\latest_audio.wav
  모델: base (약 150MB, CPU int8)
  언어: ko
결과:
  표준 출력 + C:\\EYERING\\latest_transcript.json / latest_transcript.txt 저장
"""
import json
import os
import sys
import time
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


def _load_wav_float32(wav_path: str):
    """PyAV(av) 버전 충돌을 피하기 위해 표준 wave + numpy 로 float32 모노 16kHz 배열을 만든다."""
    import wave
    import numpy as np

    with wave.open(wav_path, "rb") as w:
        ch = w.getnchannels()
        sw = w.getsampwidth()
        fr = w.getframerate()
        raw = w.readframes(w.getnframes())
    if sw == 2:
        arr = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    elif sw == 1:
        arr = (np.frombuffer(raw, dtype=np.uint8).astype(np.float32) - 128.0) / 128.0
    elif sw == 4:
        arr = np.frombuffer(raw, dtype=np.int32).astype(np.float32) / 2147483648.0
    else:
        raise ValueError(f"지원하지 않는 샘플 너비: {sw}")
    if ch > 1:
        arr = arr.reshape(-1, ch).mean(axis=1)
    if fr != 16000 and len(arr) > 0:
        target_len = int(round(len(arr) * 16000.0 / fr))
        x_old = np.linspace(0.0, 1.0, num=len(arr), endpoint=False)
        x_new = np.linspace(0.0, 1.0, num=target_len, endpoint=False)
        arr = np.interp(x_new, x_old, arr).astype(np.float32)
    return arr


def transcribe(wav_path: str, model_size: str = "base", language: str = "ko"):
    from faster_whisper import WhisperModel

    t0 = time.time()
    model = WhisperModel(model_size, device="cpu", compute_type="int8")
    load_sec = time.time() - t0

    audio_arr = _load_wav_float32(wav_path)
    t1 = time.time()
    segments, info = model.transcribe(
        audio_arr,
        language=language or None,
        vad_filter=True,
        beam_size=5,
    )
    items = []
    texts = []
    for seg in segments:
        txt = (seg.text or "").strip()
        if txt:
            items.append({
                "start": round(float(seg.start), 2),
                "end": round(float(seg.end), 2),
                "text": txt,
            })
            texts.append(txt)
    full_text = " ".join(texts).strip()
    trans_sec = time.time() - t1

    result = {
        "ok": True,
        "wav": str(wav_path),
        "model": model_size,
        "language": getattr(info, "language", language),
        "language_probability": round(float(getattr(info, "language_probability", 0.0) or 0.0), 3),
        "duration_sec": round(float(getattr(info, "duration", 0.0) or 0.0), 2),
        "load_sec": round(load_sec, 2),
        "transcribe_sec": round(trans_sec, 2),
        "text": full_text,
        "segments": items,
    }
    return result


def main():
    wav = sys.argv[1] if len(sys.argv) >= 2 else str(BASE_DIR / "latest_audio.wav")
    model_size = sys.argv[2] if len(sys.argv) >= 3 else "base"
    language = sys.argv[3] if len(sys.argv) >= 4 else "ko"

    if not os.path.exists(wav):
        out = {"ok": False, "error": f"파일 없음: {wav}"}
        print(json.dumps(out, ensure_ascii=False, indent=2))
        sys.exit(1)

    res = transcribe(wav, model_size=model_size, language=language)
    out_json = BASE_DIR / "latest_transcript.json"
    out_txt = BASE_DIR / "latest_transcript.txt"
    out_json.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    out_txt.write_text(res["text"] or "(인식된 말소리 없음)", encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
