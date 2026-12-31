#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
EyeRing v1.5-audio — 노트북 수신 · 링 버퍼 · 화면 캡처 · 마우스/키보드 제어 · 마이크 녹음 서버 (단일 파일, Python 3 표준 라이브러리만 사용)

  보조폰의 EyeRing 앱이 4G/Wi-Fi 로 사진(JPEG)을 POST /upload 로 보내면,
  여기서 받아 1시간(3,600칸) 링 버퍼에 차곡차곡 저장한다.
  v1.2-screen(사진 수신 · GET /screen.jpg) · v1.3-control(마우스·키보드 조종) · v1.4.1-control(drag · keyhold · space)
  기능은 그대로 두고, v1.5-audio 에서 **노트북 마이크로 방 소리를 잠깐 녹음**하는 기능을 더했다
  (POST /audio/record · POST /audio/stop · GET /audio/status · GET /audio/latest.wav → latest_audio.wav).

  ※ 마우스·키보드 제어는 기본 꺼짐!  켜는 법 (둘 중 하나)
       · 이 파일과 같은 폴더에 control_on.txt 파일이 있으면 켜짐  (control_on.bat 두 번 누르기)
       · 서버를 --allow-control 로 시작
     끄는 법: control_off.bat 두 번 누르기 · POST /control/pause (즉시 정지) · POST /control/resume (풀기)

  ※ 마이크 녹음도 기본 꺼짐!  켜는 법 (둘 중 하나)
       · 이 파일과 같은 폴더에 audio_on.txt 파일이 있으면 켜짐  (audio_on.bat 두 번 누르기)
       · 서버를 --allow-audio 로 시작
     끄는 법: audio_off.bat 두 번 누르기 (이미 녹음 중인 것은 최대 60초 안에 끝나 저장 · 바로 멈추려면 POST /audio/stop)
     녹음은 윈도우 내장 winmm.dll mciSendStringW 만 사용 — pip 설치 0개 · 16kHz 모노 16비트 WAV · 1~60초

  실행 (윈도우) : start_eyering_server.bat 을 두 번 누르기
  실행 (직접)   : python eyering_server.py

  · 기본 주소  : http://127.0.0.1:8080  (노트북의 Tailscale Funnel 이 여기로 연결해 준다)
  · 비밀 키    : 이 파일과 같은 폴더의 token.txt  (없으면 처음 실행 때 무작위로 만들어 저장)
  · 연결 코드  : 실행할 때마다 화면에 8자리로 표시 — 보조폰 앱에 한 번만 적으면 끝
  · 저장 위치  : 같은 폴더의 frames/ (frame_0000.jpg ~ frame_3599.jpg) + index.json
                 control_on.txt · control_paused.txt (제어 스위치 · 정지 표시)
                 audio_on.txt (녹음 스위치) · latest_audio.wav · latest_audio.json (마지막 녹음 · 정보)

  엔드포인트
    POST /upload                      (Bearer)  사진 받기 — image/jpeg 본문 또는 multipart/form-data
    GET  /latest.jpg                  (Bearer)  가장 최근 사진 (+ X-Frame-Slot/Ts/Age-Sec 헤더)
    GET  /frame?ago=<초> | ?ts=<ms>   (Bearer)  그 시각에 가장 가까운 사진
    GET  /status                      (Bearer)  현황 JSON  (screenCapture 포함 · v1.2 와 같은 키)
    GET  /screen.jpg?monitor=1|2|all   (Bearer)  노트북 화면 캡처 JPEG (읽기 전용 · 윈도우 전용 · 기본 1=주 모니터, 2=두 번째 모니터, all=전체)
                                            (+ X-Screen-Image-W/H · Origin-X/Y · Phys-W/H · Capture-W/H 헤더)
    GET  /screen/info                 (Bearer)  모니터별 좌표 · 캡처 크기 · 커서 위치 · 제어 상태 JSON (좌표 바꾸기용)
    GET  /control/status              (Bearer)  제어 스위치 · 한도 · 최근 1분 호출 기록 JSON
    GET  /control/log                 (Bearer)  최근 1분 제어 호출 기록만 JSON
    POST /control/move                (Bearer)  마우스 이동  {"monitor":1,"x":640,"y":360} 또는 {"dx":20,"dy":-10} · duration(ms) 선택
    POST /control/click               (Bearer)  클릭  {"button":"left|right|middle","count":1..3} + 선택 x·y·monitor·space
    POST /control/scroll              (Bearer)  스크롤  {"dy":-3, "dx":0}  (dy 양수=위, 음수=아래) + 선택 x·y
    POST /control/type                (Bearer)  글자 입력  {"text":"안녕하세요", "enter":false}  (\n=Enter, \t=Tab → 특수키)
    POST /control/key                 (Bearer)  특수키  {"key":"enter"} 또는 {"combo":"ctrl+s"} / {"combo":["ctrl","shift","tab"]}
    POST /control/drag                (Bearer)  끌기(드래그)  {"from":{"x":200,"y":400},"to":{"x":600,"y":400},"modifiers":["space"],"button":"left","duration":600}
                                                + 선택 monitor(기본 1)·space(image|screen) · duration 기본 500ms · modifiers 는 ctrl·shift·alt·win·space 목록
    POST /control/keyhold             (Bearer)  꾹 누르기/떼기  {"key":"space","state":"down"} · {"key":"space","state":"up"}  (ctrl·shift·alt·win·space · 최대 15초 뒤 자동 해제)
    POST /control/pause  (또는 /pause)  (Bearer)  즉시 정지 (control_paused.txt 로 남아 다시 켜야 풀림)
    POST /control/resume              (Bearer)  일시정지 풀기
    GET  /audio/status                (Bearer)  녹음 스위치 · 녹음 중? · 마지막 녹음(크기·길이·시각) · 백엔드 JSON
    POST /audio/record                (Bearer)  마이크 녹음 시작  {"sec": 10, "wait": false}  (기본 10초 · 1~60초 · wait:true 면 끝까지 기다려 결과를 돌려줌)
                                                → 기본은 바로 202 {"recording":true} · 상태는 GET /audio/status 로 폴링 · 끝나면 latest_audio.wav 저장
    POST /audio/stop                  (Bearer)  녹음 중인 것을 바로 멈추고 지금까지 녹음한 것을 latest_audio.wav 로 저장 (녹음 중이 아니면 409)
    GET  /audio/latest.wav            (Bearer)  마지막 녹음 WAV (audio/wav · + X-Audio-Ts/Bytes/Duration-Ms 헤더 · 없으면 404)
    POST /token                       (Bearer)  비밀 키 바꾸기 (앱의 '새로 만들기'가 부른다)
    GET  /health                      (인증 없음) {"ok":true}  — 로컬 확인용
    POST /pair                        (인증 없음, 8자리 연결 코드)  보조폰 앱에 비밀 키 전달 (1회용)

  좌표 규칙 (/control/move · click · scroll 의 x·y · drag 의 from/to)
    · 기본(space:"image") : GET /screen.jpg?monitor=N 으로 받은 그림의 픽셀 좌표 (그림 크기는 응답 머리글 X-Screen-Image-W/H)
    · space:"screen"       : GET /screen/info 의 left·top 기준 화면 물리 좌표 (가상 데스크톱)
    · dx·dy (move 만)      : 지금 커서 위치에서 상대 이동 (물리 픽셀)
    · drag 의 from·to      : 두 좌표 모두 같은 monitor · space 규칙을 쓴다 (monitor·space 는 바깥에 한 번)

  안전장치
    · 제어 스위치 기본 꺼짐 (control_on.txt 또는 --allow-control)
    · POST /control/pause 즉시 정지 — control_paused.txt 가 생겨 서버를 다시 켜도 유지 (control_on.bat · /control/resume 으로 풀기)
    · 한도: 1분에 120번 · 1분 기록 보관 · 연속 500번 하면 자동 정지 · 한 번에 글자 2000자 · 스크롤 ±30칸 · 클릭 3번 · 조합키 4개 · 이동·드래그 2000ms
    · 드래그는 try/finally 로 버튼과 modifiers(shift·space 등)를 반드시 뗀다 — 중간에 오류가 나도 눌린 키가 남지 않는다
    · keyhold 는 ctrl·shift·alt·win·space 만 · 최대 15초 뒤 자동 해제 · /control/pause · /control/resume · 서버 종료 때도 해제
    · 마이크 녹음 스위치 기본 꺼짐 (audio_on.txt 또는 --allow-audio — 없으면 POST /audio/record → 403)
    · 한 번에 1~60초 (밖이면 400) · 한 번에 하나만 (이미 녹음 중이면 409) · 녹음 파일은 latest_audio.wav 하나만 덮어씀(원자적 교체)
    · 마이크 권한이 없으면 503 과 함께 한국어 안내 (윈도우 설정 → 개인 정보 → 마이크 → 데스크톱 앱 허용)

  명령줄 옵션 (보통은 필요 없음)
    --host 127.0.0.1   --port 8080   --data-dir <폴더>
    --capacity 3600    --max-bytes 4194304   --pair-code <8자리>
    --allow-control    마우스·키보드 제어를 이번 실행에서 허용 (기본은 꺼짐)
    --allow-audio      마이크 녹음을 이번 실행에서 허용 (기본은 꺼짐)
    환경변수 EYERING_TOKEN 이 있으면 token.txt 대신 그 값을 비밀 키로 쓴다(시험용).
    환경변수 EYERING_CONTROL_BACKEND=pyautogui 이면 ctypes 대신 pyautogui(설치돼 있을 때만)를 쓴다.
    환경변수 EYERING_AUDIO_BACKEND=none 이면 마이크 녹음 백엔드를 끈다(시험용).
"""

import argparse
import hmac
import io
import json
import os
import re
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

APP_NAME = "EyeRing"
API_VERSION = 2
SERVER_VERSION = "1.5-audio"

# 연결 코드에 쓰는 글자 — 0/O, 1/I/L 처럼 헷갈리는 글자는 뺐다 (32글자 = 5비트/글자 → 8자리 = 40비트)
PAIR_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
PAIR_LENGTH = 8
MAX_PAIR_FAILS = 10          # 연결 코드를 이만큼 틀리면 서버를 다시 켤 때까지 잠근다

MAX_AGO_SEC = 86_400         # /frame?ago= 는 최대 24시간
TOKEN_MIN_LEN = 16
TOKEN_PATTERN = re.compile(r"^[A-Za-z0-9_\-]{16,256}$")
INDEX_VERSION = 2

# ──────────────────────────────────────────────────────────────
# 화면 출력 (한국어 · 윈도우 콘솔에서도 깨지지 않게)
# ──────────────────────────────────────────────────────────────


def _fix_console_encoding():
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


def _now_hms():
    return time.strftime("%H:%M:%S")


def log(msg):
    print(f"[{_now_hms()}] {msg}", flush=True)


# ──────────────────────────────────────────────────────────────
# 작은 도우미
# ──────────────────────────────────────────────────────────────


def write_atomic(path: Path, data: bytes):
    """같은 폴더의 .tmp 에 다 쓴 뒤 os.replace 로 한 번에 바꿔치기 (반쯤 쓰인 파일이 보이지 않는다)."""
    tmp = path.with_name(path.name + ".tmp")
    with open(tmp, "wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def normalize_pair_code(text: str) -> str:
    """'ABCD-EFGH', 'abcd efgh' → 'ABCDEFGH'"""
    return "".join(ch for ch in str(text).upper() if ch.isalnum())


def make_pair_code() -> str:
    raw = "".join(secrets.choice(PAIR_ALPHABET) for _ in range(PAIR_LENGTH))
    return raw[:4] + "-" + raw[4:]


def load_or_create_token(data_dir: Path):
    """(토큰, 새로 만들었나?) — EYERING_TOKEN 환경변수가 있으면 그것을 쓴다."""
    env = os.environ.get("EYERING_TOKEN", "").strip()
    if env:
        return env, False
    token_file = data_dir / "token.txt"
    if token_file.exists():
        try:
            saved = token_file.read_text(encoding="utf-8").strip()
            if len(saved) >= TOKEN_MIN_LEN:
                return saved, False
        except OSError:
            pass
    token = secrets.token_hex(32)          # 32바이트 = 256비트 → 16진수 64글자
    write_atomic(token_file, (token + "\n").encode("utf-8"))
    return token, True


def extract_multipart_file(body: bytes, boundary: str):
    """multipart/form-data 본문에서 사진(파일) 부분의 바이트만 꺼낸다. 없으면 None."""
    delim = b"--" + boundary.encode("latin-1", "replace")
    first_part = None
    for part in body.split(delim)[1:]:
        if part[:2] == b"--":            # 끝 구분선 --boundary--
            break
        if part[:2] == b"\r\n":
            part = part[2:]
        elif part[:1] == b"\n":
            part = part[1:]
        sep = part.find(b"\r\n\r\n")
        sep_len = 4
        if sep < 0:
            sep = part.find(b"\n\n")
            sep_len = 2
        if sep < 0:
            continue
        head = part[:sep].decode("latin-1", "replace").lower()
        data = part[sep + sep_len:]
        if data.endswith(b"\r\n"):
            data = data[:-2]
        elif data.endswith(b"\n"):
            data = data[:-1]
        if first_part is None:
            first_part = data
        if "filename=" in head or "content-type: image/" in head:
            return data
    return first_part


# ──────────────────────────────────────────────────────────────
# 1시간 링 버퍼 (3,600칸 원형 저장소)
# ──────────────────────────────────────────────────────────────


class RingBuffer:
    """
    frames/frame_0000.jpg ~ frame_<capacity-1>.jpg 를 돌아가며 쓴다.
    한 바퀴 돌면 가장 오래된 칸을 덮어쓴다.
    칸마다 받은 시각(epoch ms)은 메모리 list 와 index.json 에 함께 남긴다.
    """

    def __init__(self, data_dir: Path, capacity: int):
        self.dir = data_dir / "frames"
        self.dir.mkdir(parents=True, exist_ok=True)
        self.index_path = data_dir / "index.json"
        self.capacity = capacity
        self.lock = threading.RLock()
        self.ts = [0] * capacity       # ts[칸] = 받은 시각(ms), 0이면 빈 칸
        self.sizes = [0] * capacity    # sizes[칸] = 사진 크기(바이트)
        self.total_bytes = 0
        self.next_slot = 0             # 다음에 쓸 칸 번호
        self._load()

    # ---- 내부 ----
    def _slot_path(self, slot: int) -> Path:
        return self.dir / ("frame_%04d.jpg" % slot)

    def _load(self):
        if self.index_path.exists():
            try:
                obj = json.loads(self.index_path.read_text(encoding="utf-8"))
                ts = obj.get("ts")
                if isinstance(ts, list) and obj.get("capacity") == self.capacity:
                    for i in range(min(len(ts), self.capacity)):
                        v = ts[i]
                        if isinstance(v, int) and v > 0:
                            self.ts[i] = v
            except Exception:
                self.ts = [0] * self.capacity

        total = 0
        for slot in range(self.capacity):
            p = self._slot_path(slot)
            if p.is_file():
                try:
                    st = p.stat()
                    self.sizes[slot] = st.st_size
                    total += st.st_size
                    if self.ts[slot] <= 0:
                        self.ts[slot] = int(st.st_mtime * 1000)
                except OSError:
                    self.ts[slot] = 0
                    self.sizes[slot] = 0
            else:
                self.ts[slot] = 0
                self.sizes[slot] = 0
        self.total_bytes = total

        newest = self._newest_slot_locked()
        self.next_slot = 0 if newest < 0 else (newest + 1) % self.capacity

    def _newest_slot_locked(self) -> int:
        best = -1
        newest = 0
        for i, t in enumerate(self.ts):
            if t > newest:
                newest = t
                best = i
        return best

    def _save_index_locked(self):
        obj = {
            "version": INDEX_VERSION,
            "capacity": self.capacity,
            "savedAtMs": int(time.time() * 1000),
            "ts": self.ts,
        }
        write_atomic(self.index_path, json.dumps(obj, separators=(",", ":")).encode("utf-8"))

    def _read_locked(self, slot: int):
        p = self._slot_path(slot)
        try:
            data = p.read_bytes()
        except OSError:
            return None
        if not data:
            return None
        return data, self.ts[slot], slot

    # ---- 쓰기 ----
    def write(self, jpeg: bytes, ts_ms: int) -> int:
        with self.lock:
            slot = self.next_slot
            target = self._slot_path(slot)
            tmp = self.dir / ("frame_%04d.jpg.tmp" % slot)
            with open(tmp, "wb") as f:
                f.write(jpeg)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp, target)          # 원자적 교체
            old = self.sizes[slot]
            self.ts[slot] = ts_ms
            self.sizes[slot] = len(jpeg)
            self.total_bytes += len(jpeg) - old
            self.next_slot = (slot + 1) % self.capacity
            self._save_index_locked()
            return slot

    # ---- 읽기 ----
    def latest(self):
        with self.lock:
            slot = self._newest_slot_locked()
            if slot < 0:
                return None
            return self._read_locked(slot)

    def nearest(self, ts_ms: int):
        with self.lock:
            best = -1
            best_diff = None
            for i, t in enumerate(self.ts):
                if t <= 0:
                    continue
                d = abs(t - ts_ms)
                if best_diff is None or d < best_diff:
                    best_diff = d
                    best = i
            if best < 0:
                return None
            return self._read_locked(best)

    def status(self) -> dict:
        with self.lock:
            filled = [t for t in self.ts if t > 0]
            return {
                "count": len(filled),
                "capacity": self.capacity,
                "nextSlot": self.next_slot,
                "oldestTsMs": min(filled) if filled else 0,
                "newestTsMs": max(filled) if filled else 0,
                "totalBytes": self.total_bytes,
            }


# ──────────────────────────────────────────────────────────────
# 화면 캡처 (GET /screen.jpg) — pip 추가 설치 없이 노트북 화면을 JPEG 로
#   윈도우: PIL.ImageGrab 이 있으면 우선 사용 → 없거나 실패하면 기본 내장 PowerShell
#   윈도우가 아니면 501, 둘 다 실패하면 503 (서버는 절대 죽지 않는다)
# ──────────────────────────────────────────────────────────────

SCREEN_JPEG_QUALITY = 75          # 화질 75%
SCREEN_MAX_WIDTH = 1280           # 가로 최대 1280px (비율 유지)
SCREEN_TIMEOUT_SEC = 10.0         # 캡처 한 번에 최대 10초 (Lock 대기 포함)
SCREEN_MAX_MONITOR_INDEX = 32     # monitor= 숫자 상한 (오타·장난 방지)


class ScreenCaptureError(Exception):
    """화면 캡처 실패 — HTTP 상태 코드와 한국어 안내를 함께 들고 다닌다."""

    def __init__(self, status: int, message: str, detail: str = ""):
        super().__init__(message)
        self.status = status
        self.message = message
        self.detail = detail


def parse_monitor_spec(raw):
    """monitor= 값을 ''→1, 'primary'→1, '1'→1, '2'→2, 'all'→'all' 로 바꾼다. 잘못된 값이면 None."""
    text = str(raw).strip().lower()
    if text in ("", "1", "primary"):
        return 1
    if text == "all":
        return "all"
    if text.isdigit():
        n = int(text)
        if 1 <= n <= SCREEN_MAX_MONITOR_INDEX:
            return n
    return None


def _monitor_missing_message(index: int, count: int) -> str:
    return "모니터 %d번이 없어요. 지금 보이는 모니터는 %d대예요. (1 = 주 모니터, 2 = 두 번째 모니터, all = 전체)" % (index, count)


def _is_windows() -> bool:
    return os.name == "nt" or sys.platform.startswith("win")


def _load_pil_imagegrab():
    """PIL.ImageGrab 이 있으면 돌려주고 없으면 None (없어도 PowerShell 로 캡처한다)."""
    try:
        from PIL import ImageGrab  # type: ignore
    except Exception:
        return None
    if not hasattr(ImageGrab, "grab"):
        return None
    return ImageGrab


def _win_monitor_details():
    """윈도우 모니터 목록 [{'rect': (l,t,r,b), 'primary': bool, 'name': str, 'dpi': int|None}, ...]
    0번이 주 모니터, 나머지는 왼쪽 → 위 순. 좌표는 가상 데스크톱 좌표(물리 픽셀 · 음수 가능).
    ctypes(윈도우 기본 내장)만 사용한다."""
    import ctypes
    from ctypes import wintypes

    class RECT(ctypes.Structure):
        _fields_ = [
            ("left", ctypes.c_long),
            ("top", ctypes.c_long),
            ("right", ctypes.c_long),
            ("bottom", ctypes.c_long),
        ]

    class MONITORINFOEXW(ctypes.Structure):
        _fields_ = [
            ("cbSize", wintypes.DWORD),
            ("rcMonitor", RECT),
            ("rcWork", RECT),
            ("dwFlags", wintypes.DWORD),
            ("szDevice", ctypes.c_wchar * 32),
        ]

    user32 = ctypes.windll.user32
    found = []   # [{'rect', 'primary', 'name', 'dpi'}]

    MONITORENUMPROC = ctypes.WINFUNCTYPE(
        ctypes.c_int, wintypes.HANDLE, wintypes.HDC, ctypes.POINTER(RECT), wintypes.LPARAM
    )
    try:
        user32.GetMonitorInfoW.argtypes = [wintypes.HANDLE, ctypes.POINTER(MONITORINFOEXW)]
        user32.GetMonitorInfoW.restype = wintypes.BOOL
        user32.EnumDisplayMonitors.argtypes = [wintypes.HDC, ctypes.c_void_p, MONITORENUMPROC, wintypes.LPARAM]
        user32.EnumDisplayMonitors.restype = wintypes.BOOL
    except Exception:
        pass

    def _callback(hmon, hdc, lprc, lparam):
        info = MONITORINFOEXW()
        info.cbSize = ctypes.sizeof(MONITORINFOEXW)
        if user32.GetMonitorInfoW(hmon, ctypes.byref(info)):
            r = info.rcMonitor
            dpi = None
            try:
                shcore = ctypes.windll.shcore
                fn = shcore.GetDpiForMonitor
                fn.argtypes = [wintypes.HANDLE, ctypes.c_int,
                               ctypes.POINTER(wintypes.UINT), ctypes.POINTER(wintypes.UINT)]
                fn.restype = ctypes.c_long
                dx = wintypes.UINT()
                dy = wintypes.UINT()
                if fn(hmon, 0, ctypes.byref(dx), ctypes.byref(dy)) == 0 and dx.value > 0:
                    dpi = int(dx.value)
            except Exception:
                dpi = None
            found.append({
                "rect": (int(r.left), int(r.top), int(r.right), int(r.bottom)),
                "primary": bool(info.dwFlags & 1),
                "name": str(info.szDevice),
                "dpi": dpi,
            })
        return 1

    proc = MONITORENUMPROC(_callback)
    if not user32.EnumDisplayMonitors(None, None, proc, 0):
        raise OSError("EnumDisplayMonitors failed")
    if not found:
        raise OSError("no monitor found")
    # 주 모니터(1번)를 맨 앞으로, 나머지는 왼쪽 → 위 → 오른쪽 순
    found.sort(key=lambda d: (0 if d["primary"] else 1, d["rect"][0], d["rect"][1], d["rect"][2], d["rect"][3]))
    return found


def _win_list_monitors():
    """윈도우 모니터 목록 [(left, top, right, bottom), ...] — 0번이 주 모니터, 나머지는 왼쪽·위 순.
    좌표는 가상 데스크톱 좌표(주 모니터 왼쪽/위에 붙은 보조 모니터는 음수일 수 있다).
    ctypes(윈도우 기본 내장)만 사용한다."""
    return [d["rect"] for d in _win_monitor_details()]


def enable_dpi_awareness() -> bool:
    """이 서버 프로그램이 화면 좌표를 '물리 픽셀' 로 보게 맞춘다.
    (배율 125~150% 모니터에서 캡처 크기와 마우스 좌표가 어긋나지 않게 · 윈도우 전용 · 실패해도 그냥 진행)
    순서: Per-Monitor V2 → Per-Monitor → System DPI."""
    if not _is_windows():
        return False
    try:
        import ctypes
    except Exception:
        return False
    try:
        user32 = ctypes.windll.user32
    except Exception:
        return False
    try:
        fn = user32.SetProcessDpiAwarenessContext
        bits = 8 * ctypes.sizeof(ctypes.c_void_p)
        fn.argtypes = [ctypes.c_void_p]
        fn.restype = ctypes.c_int
        if fn(ctypes.c_void_p((-4) & ((1 << bits) - 1))):     # DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2
            return True
    except Exception:
        pass
    try:
        shcore = ctypes.windll.shcore
        if shcore.SetProcessDpiAwareness(2) == 0:            # PROCESS_PER_MONITOR_DPI_AWARE
            return True
    except Exception:
        pass
    try:
        return bool(user32.SetProcessDPIAware())
    except Exception:
        return False


def _shrink_image(img, Image):
    """가로가 SCREEN_MAX_WIDTH 보다 크면 비율을 지켜 줄인다."""
    w, h = img.size
    if w <= SCREEN_MAX_WIDTH:
        return img
    nh = max(1, int(round(h * SCREEN_MAX_WIDTH / float(w))))
    resample = getattr(Image, "Resampling", Image).LANCZOS
    return img.resize((SCREEN_MAX_WIDTH, nh), resample)


def _capture_with_pil(imagegrab, monitor) -> bytes:
    """PIL.ImageGrab 으로 캡처 → 가로 1280px 이하로 줄여 → JPEG(화질 75) 바이트.
    monitor: 1 = 주 모니터, 2 이상 = 그 번호 모니터(가상 데스크톱에서 잘라냄), 'all' = 전체."""
    from PIL import Image  # Pillow 가 있으면 함께 있다
    if monitor == "all":
        img = imagegrab.grab(all_screens=True)
    elif monitor == 1:
        img = imagegrab.grab()          # 주 모니터만
    else:
        monitors = _win_list_monitors()
        if monitor > len(monitors):
            raise ScreenCaptureError(404, _monitor_missing_message(monitor, len(monitors)))
        left, top, right, bottom = monitors[monitor - 1]
        # all_screens 사진은 가상 데스크톱 전체(왼쪽·위 보조 모니터가 있으면 음수 원점부터 시작)
        vx = min(r[0] for r in monitors)
        vy = min(r[1] for r in monitors)
        full = imagegrab.grab(all_screens=True)
        fw, fh = full.size
        box = (max(0, left - vx), max(0, top - vy), min(fw, right - vx), min(fh, bottom - vy))
        if box[2] - box[0] < 1 or box[3] - box[1] < 1:
            raise ScreenCaptureError(503, "모니터 %d번 위치를 화면에서 찾지 못했어요." % monitor)
        img = full.crop(box)
    img = _shrink_image(img, Image)
    if img.mode != "RGB":
        img = img.convert("RGB")
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=SCREEN_JPEG_QUALITY)
    return buf.getvalue()


# 윈도우 기본 내장 PowerShell(.NET System.Drawing) 로 캡처하는 스크립트.
# 밖의 프로그램을 부르지 않고, 파이썬에서 임시 폴더에 적어 -File 로 실행한다(따옴표 문제 없음).
# Mode: "1" = 주 모니터, "2" 이상 = Screen.AllScreens 를 주 모니터 먼저 · 왼쪽 순으로 정렬해 그 번호,
#       "all" = VirtualScreen 전체. CopyFromScreen 은 음수 좌표(왼쪽/위 보조 모니터)도 그대로 잡는다.
_POWERSHELL_SCREEN_SCRIPT = r"""
param(
  [string]$Mode = "1",
  [int]$MaxWidth = 1280,
  [int]$Quality = 75,
  [string]$OutFile = ""
)
$ErrorActionPreference = "Stop"

# 화면 배율(125~150%)이 있는 노트북에서도 잘리지 않게 DPI 인식 설정 (실패해도 그냥 진행)
# 1순위: 모니터마다 다른 배율에서도 물리 픽셀 좌표를 주는 Per-Monitor V2 (윈도우 10 1703+)
try {
  Add-Type -MemberDefinition '[DllImport("user32.dll")] public static extern bool SetProcessDpiAwarenessContext(IntPtr value);' -Name EyeRingDpiV2 -Namespace EyeRing
  [EyeRing.EyeRingDpiV2]::SetProcessDpiAwarenessContext([IntPtr](-4)) | Out-Null
} catch { }
# 2순위(옛 윈도우): 시스템 전체 DPI 인식
try {
  Add-Type -MemberDefinition '[DllImport("user32.dll")] public static extern bool SetProcessDPIAware();' -Name EyeRingDpi -Namespace EyeRing
  [EyeRing.EyeRingDpi]::SetProcessDPIAware() | Out-Null
} catch { }

Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing

if ($Mode -eq "all") {
  $bounds = [System.Windows.Forms.SystemInformation]::VirtualScreen
} else {
  $screens = [System.Windows.Forms.Screen]::AllScreens
  $primary = @($screens | Where-Object { $_.Primary })
  $others = @($screens | Where-Object { -not $_.Primary } | Sort-Object @{Expression = { $_.Bounds.Left }}, @{Expression = { $_.Bounds.Top }}, @{Expression = { $_.Bounds.Width }})
  $ordered = @($primary + $others)
  $idx = 1
  try { $idx = [int]$Mode } catch { $idx = 1 }
  if ($idx -lt 1) { $idx = 1 }
  if ($idx -gt $ordered.Count) {
    [Console]::Error.WriteLine("MONITOR_NOT_FOUND:" + $idx + ":" + $ordered.Count)
    exit 3
  }
  $bounds = $ordered[$idx - 1].Bounds
}

$w = [int]$bounds.Width
$h = [int]$bounds.Height
if ($w -le 0 -or $h -le 0) { throw "screen bounds are empty" }

$bmp = New-Object System.Drawing.Bitmap($w, $h)
$g = [System.Drawing.Graphics]::FromImage($bmp)
try {
  # sourceX/sourceY 가 음수여도(왼쪽·위에 붙은 보조 모니터) 가상 데스크톱 좌표로 그대로 잡는다
  $g.CopyFromScreen([int]$bounds.Left, [int]$bounds.Top, 0, 0, (New-Object System.Drawing.Size($w, $h)))
} finally {
  $g.Dispose()
}

if ($MaxWidth -gt 0 -and $w -gt $MaxWidth) {
  $nw = $MaxWidth
  $nh = [int][Math]::Round($h * $MaxWidth / $w)
  if ($nh -lt 1) { $nh = 1 }
  $resized = New-Object System.Drawing.Bitmap($nw, $nh)
  $g2 = [System.Drawing.Graphics]::FromImage($resized)
  try {
    $g2.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
    $g2.DrawImage($bmp, 0, 0, $nw, $nh)
  } finally {
    $g2.Dispose()
  }
  $bmp.Dispose()
  $bmp = $resized
}

$encoders = [System.Drawing.Imaging.ImageCodecInfo]::GetImageEncoders()
$enc = $encoders | Where-Object { $_.MimeType -eq "image/jpeg" } | Select-Object -First 1
if ($null -eq $enc) { throw "jpeg encoder not found" }
$params = New-Object System.Drawing.Imaging.EncoderParameters(1)
$params.Param[0] = New-Object System.Drawing.Imaging.EncoderParameter([System.Drawing.Imaging.Encoder]::Quality, [long]$Quality)
try {
  $bmp.Save($OutFile, $enc, $params)
} finally {
  $bmp.Dispose()
}
"""


def _find_powershell():
    for name in ("powershell.exe", "powershell"):
        p = shutil.which(name)
        if p:
            return p
    system_root = os.environ.get("SystemRoot") or r"C:\Windows"
    cand = Path(system_root) / "System32" / "WindowsPowerShell" / "v1.0" / "powershell.exe"
    if cand.is_file():
        return str(cand)
    return None


def _capture_with_powershell(monitor, timeout: float) -> bytes:
    """powershell.exe -NoProfile -File ... 로 캡처. 성공하면 JPEG 바이트, 아니면 ScreenCaptureError."""
    exe = _find_powershell()
    if not exe:
        raise ScreenCaptureError(503, "윈도우 PowerShell 을 찾지 못해 화면을 캡처할 수 없어요.")

    tmp_dir = Path(tempfile.mkdtemp(prefix="eyering_screen_"))
    try:
        ps1 = tmp_dir / "capture.ps1"
        out = tmp_dir / "screen.jpg"
        ps1.write_text(_POWERSHELL_SCREEN_SCRIPT, encoding="utf-8")
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)   # 검은 창이 깜박이지 않게
        try:
            proc = subprocess.run(
                [
                    exe, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
                    "-File", str(ps1),
                    "-Mode", str(monitor),
                    "-MaxWidth", str(SCREEN_MAX_WIDTH),
                    "-Quality", str(SCREEN_JPEG_QUALITY),
                    "-OutFile", str(out),
                ],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                timeout=max(1.0, float(timeout)),
                creationflags=creationflags,
            )
        except subprocess.TimeoutExpired:
            raise ScreenCaptureError(
                504,
                "화면 캡처가 %.0f초 안에 끝나지 않았어요. 잠시 뒤에 다시 해 주세요." % SCREEN_TIMEOUT_SEC,
            )

        err = (proc.stderr or b"").decode("utf-8", "replace").strip()
        m = re.search(r"MONITOR_NOT_FOUND:(\d+):(\d+)", err)
        if m:
            raise ScreenCaptureError(404, _monitor_missing_message(int(m.group(1)), int(m.group(2))))

        if out.is_file():
            data = out.read_bytes()
            if data[:2] == b"\xff\xd8" and len(data) > 4:
                return data

        if len(err) > 300:
            err = err[-300:]
        raise ScreenCaptureError(
            503,
            "노트북 화면을 캡처하지 못했어요. (PowerShell 종료 코드 %s)" % proc.returncode,
            detail=err,
        )
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def capture_screen_jpeg(monitor=1, timeout: float = SCREEN_TIMEOUT_SEC) -> bytes:
    """노트북 화면을 JPEG 바이트로 잡는다. 실패하면 ScreenCaptureError(한국어 안내).
    monitor: 1(주 모니터 · 기본) · 2 이상(그 번호 모니터) · 'all'(전체 가상 데스크톱)."""
    if not _is_windows():
        raise ScreenCaptureError(
            501,
            "이 서버는 윈도우가 아니라서 노트북 화면을 캡처할 수 없어요. 노트북(윈도우)에서 켜 주세요.",
        )

    problems = []

    # 1순위: PIL.ImageGrab (설치돼 있으면 가장 빠름)
    imagegrab = _load_pil_imagegrab()
    if imagegrab is not None:
        try:
            data = _capture_with_pil(imagegrab, monitor)
            if data[:2] == b"\xff\xd8" and len(data) > 4:
                return data
            problems.append("PIL.ImageGrab: JPEG 결과가 비어 있음")
        except ScreenCaptureError as e:
            if e.status == 404:            # 모니터 번호가 없다 — 이건 PowerShell 로 가도 마찬가지다
                raise
            problems.append("PIL.ImageGrab: %s" % e.message)
        except Exception as e:
            problems.append("PIL.ImageGrab: %s" % (e,))

    # 2순위: 윈도우 기본 내장 PowerShell
    try:
        return _capture_with_powershell(monitor, timeout)
    except ScreenCaptureError as e:
        problems.append("PowerShell: %s%s" % (e.message, (" — " + e.detail) if e.detail else ""))
        raise ScreenCaptureError(e.status, e.message, detail=" / ".join(problems))
    except Exception as e:
        problems.append("PowerShell: %s" % (e,))

    raise ScreenCaptureError(
        503,
        "노트북 화면을 캡처하지 못했어요. 잠금 화면이거나 검은 화면이면 안 될 수 있어요. 잠시 뒤에 다시 해 보세요.",
        detail=" / ".join(problems),
    )


class ScreenCapturer:
    """화면 캡처가 겹치지 않게 한 번에 하나만 — threading.Lock + 10초 타임아웃."""

    def __init__(self, timeout: float = SCREEN_TIMEOUT_SEC, capture_fn=None):
        self.lock = threading.Lock()
        self.timeout = float(timeout)
        self.capture_fn = capture_fn or capture_screen_jpeg

    def capture(self, monitor):
        started = time.monotonic()
        if not self.lock.acquire(timeout=self.timeout):
            raise ScreenCaptureError(
                503,
                "다른 화면 캡처가 아직 끝나지 않아서 기다리다 시간이 초과됐어요. 잠시 뒤에 다시 해 주세요.",
            )
        try:
            remaining = self.timeout - (time.monotonic() - started)
            if remaining < 0.5:
                remaining = 0.5
            return self.capture_fn(monitor, remaining)
        finally:
            self.lock.release()


# ──────────────────────────────────────────────────────────────
# 마우스·키보드 제어 (v1.4.1-control · drag/keyhold · space 꾹 누르기 포함) — POST /control/...
#   · 기본 꺼짐. control_on.txt 파일이 있거나 --allow-control 로 시작해야 켜짐
#   · POST /control/pause (또는 /pause) → 즉시 정지 (control_paused.txt 로 남아 다시 켜야 풀림)
#   · 윈도우 ctypes user32 (SendInput · SetCursorPos) 만 사용 — 추가 설치 없음
#     (ctypes 가 안 되는 환경에서만 pyautogui 가 설치돼 있으면 그것을 쓴다)
# ──────────────────────────────────────────────────────────────

CONTROL_BODY_LIMIT = 64 * 1024
CONTROL_MAX_CALLS_PER_MINUTE = 120
CONTROL_MAX_CALLS_BEFORE_AUTOPAUSE = 500
CONTROL_LOG_WINDOW_SEC = 60.0
CONTROL_LOG_MAX = 400
CONTROL_MAX_TEXT_LEN = 2000
CONTROL_MAX_SCROLL = 30
CONTROL_MAX_CLICKS = 3
CONTROL_MAX_DURATION_MS = 2000
CONTROL_MAX_COMBO_KEYS = 4
CONTROL_MAX_REL_STEP = 5000
CONTROL_MOVE_STEP_SEC = 0.015
CONTROL_DRAG_DEFAULT_MS = 500          # drag 에서 duration 을 안 보내면 이만큼(ms) 끈다
CONTROL_DRAG_MAX_STEPS = 60            # 드래그 중간 보간 이동 최대 칸 수 (이동과 같은 규칙)
CONTROL_DRAG_PRESS_DELAY_SEC = 0.05    # 커서를 시작점으로 옮긴 뒤 버튼을 누르기까지 (앱이 먼저 커서를 알아채게)
CONTROL_DRAG_SETTLE_SEC = 0.03         # 보조키·버튼을 누른 뒤 첫 이동까지 잠깐 쉼
CONTROL_KEYHOLD_MAX_SEC = 15.0         # keyhold 로 꾹 누른 보조키를 자동으로 떼는 시간(초)
CONTROL_FLAG_FILE = "control_on.txt"
CONTROL_PAUSED_FILE = "control_paused.txt"

CONTROL_ACTION_NAMES = ("move", "click", "scroll", "type", "key", "drag", "keyhold")
CONTROL_POST_PATHS = set("/control/" + a for a in CONTROL_ACTION_NAMES) | {"/control/pause", "/control/resume", "/pause"}

CONTROL_OFF_MSG = (
    "마우스·키보드 제어가 꺼져 있어요. 노트북 EyeRing 폴더에서 control_on.bat 을 두 번 누르거나 "
    "(control_on.txt 파일 만들기), 서버를 --allow-control 로 켜면 돼요."
)
CONTROL_PAUSED_MSG = (
    "마우스·키보드 제어가 일시정지됐어요. 다시 켜려면 POST /control/resume 하거나 control_on.bat 을 두 번 누르세요."
)
CONTROL_WIN_ONLY_MSG = "마우스·키보드 제어는 윈도우에서만 돼요. 노트북(윈도우)에서 켜 주세요."


class ControlError(Exception):
    """제어 실패 — HTTP 상태 코드와 한국어 안내를 함께 들고 다닌다."""

    def __init__(self, status: int, message: str, detail: str = ""):
        super().__init__(message)
        self.status = int(status)
        self.message = message
        self.detail = detail


def _is_int(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


# ── 키 이름표 ──────────────────────────────────────────────────

KEY_MODIFIERS = ("ctrl", "shift", "alt", "win")
# v1.4.1: drag 의 modifiers 와 keyhold 로 '꾹 누를 수 있는 키' — 보조키 + space
#   (DroPai 어노테이션은 스페이스바를 누른 채 왼쪽 버튼으로 끌어 화면을 옮긴다 · 시프트+드래그는 예전 그대로)
KEY_HOLD_KEYS = KEY_MODIFIERS + ("space",)

KEY_ALIASES = {
    "return": "enter", "escape": "esc", "del": "delete", "ins": "insert",
    "control": "ctrl", "ctl": "ctrl", "windows": "win", "super": "win",
    "meta": "win", "cmd": "win", "spacebar": "space", "pgup": "pageup",
    "pgdn": "pagedown", "break": "pause", "print": "printscreen", "prtsc": "printscreen",
}

KEY_VK = {
    "ctrl": 0x11, "shift": 0x10, "alt": 0x12, "win": 0x5B,
    "enter": 0x0D, "tab": 0x09, "esc": 0x1B, "backspace": 0x08, "delete": 0x2E,
    "insert": 0x2D, "space": 0x20, "up": 0x26, "down": 0x28, "left": 0x25,
    "right": 0x27, "home": 0x24, "end": 0x23, "pageup": 0x21, "pagedown": 0x22,
    "capslock": 0x14, "printscreen": 0x2C, "pause": 0x13, "apps": 0x5D,
    "f1": 0x70, "f2": 0x71, "f3": 0x72, "f4": 0x73, "f5": 0x74, "f6": 0x75,
    "f7": 0x76, "f8": 0x77, "f9": 0x78, "f10": 0x79, "f11": 0x7A, "f12": 0x7B,
}

# SendInput 에서 KEYEVENTF_EXTENDEDKEY 를 같이 줘야 하는 가상 키 (화살표·편집키·윈도우 키 등)
KEY_EXTENDED = {0x26, 0x28, 0x25, 0x27, 0x24, 0x23, 0x21, 0x22, 0x2D, 0x2E, 0x2C, 0x5D, 0x5B, 0x5C}


def normalize_key_name(raw):
    """'Enter' · 'return' · 's' → 소문자 표준 이름 ('enter' · 's'). 모르는 이름이면 None."""
    name = str(raw).strip().lower()
    name = KEY_ALIASES.get(name, name)
    if name in KEY_VK:
        return name
    if len(name) == 1:
        o = ord(name)
        if (0x61 <= o <= 0x7A) or (0x30 <= o <= 0x39):    # a-z · 0-9
            return name
    return None


def key_vk(name: str):
    """표준 키 이름 → 윈도우 가상 키 코드 (VK). 모르면 None."""
    if name in KEY_VK:
        return KEY_VK[name]
    if len(name) == 1:
        o = ord(name)
        if 0x61 <= o <= 0x7A:
            return o - 0x20
        if 0x30 <= o <= 0x39:
            return o
    return None


def parse_key_combo(raw):
    """'ctrl+s' · ['ctrl', 's'] → ['ctrl', 's'] (보조키 먼저 · 검증 실패면 ValueError(한국어))."""
    if isinstance(raw, str):
        parts = [p.strip() for p in raw.split("+")]
    elif isinstance(raw, (list, tuple)):
        parts = [str(p).strip() for p in raw]
    else:
        raise ValueError("combo 는 'ctrl+s' 같은 글자 또는 ['ctrl','s'] 목록이어야 해요")
    if not parts or any(p == "" for p in parts):
        raise ValueError("키 이름이 비어 있어요. 예: 'ctrl+s' 또는 ['ctrl','s']")
    if len(parts) > CONTROL_MAX_COMBO_KEYS:
        raise ValueError("한 번에 누르는 키는 최대 %d개까지예요" % CONTROL_MAX_COMBO_KEYS)
    names = []
    for p in parts:
        n = normalize_key_name(p)
        if n is None:
            raise ValueError("모르는 키 이름이에요: %r (쓸 수 있는 키: %s, 한 글자 a-z 0-9)" % (p, ", ".join(sorted(KEY_VK))))
        names.append(n)
    mods = [n for n in names if n in KEY_MODIFIERS]
    rest = [n for n in names if n not in KEY_MODIFIERS]
    if len(set(mods)) != len(mods) or len(set(rest)) != len(rest):
        raise ValueError("같은 키가 두 번 들어 있어요: %s" % "+".join(names))
    if not rest:
        raise ValueError("보조키(ctrl·shift·alt·win)만으로는 누를 수 없어요. 예: {'combo': 'ctrl+s'}")
    return mods + rest


def parse_modifiers(raw):
    """drag 의 modifiers 값 → ['shift'] · ['space'] 같은 '꾹 누를 키' 이름 목록 (ctrl·shift·alt·win·space 만).
    None·빈 값 → [] · 목록 ["shift", "space"] 또는 글자 "shift" · "ctrl+space" 를 받는다. 잘못이면 ValueError(한국어)."""
    if raw is None:
        return []
    if isinstance(raw, str):
        text = raw.strip()
        if not text:
            return []
        parts = [p for p in re.split(r"[+\s,]+", text) if p]
    elif isinstance(raw, (list, tuple)):
        parts = []
        for item in raw:
            if not isinstance(item, str):
                raise ValueError("modifiers 목록에는 키 이름 글자만 넣을 수 있어요. 예: [\"shift\"]")
            parts.append(item.strip())
    else:
        raise ValueError("modifiers 는 [\"shift\"] 같은 목록 또는 \"shift\" 글자여야 해요")
    names = []
    for p in parts:
        n = normalize_key_name(p)
        if n is None or n not in KEY_HOLD_KEYS:
            raise ValueError("modifiers 에는 보조키 ctrl·shift·alt·win 과 space 만 넣을 수 있어요 (받은 값: %r)" % (p,))
        if n in names:
            raise ValueError("modifiers 에 같은 키가 두 번 들어 있어요: %s" % n)
        names.append(n)
    return names


# ── 좌표 정보 (모니터 · 캡처 크기) ──────────────────────────────


def jpeg_dimensions(data: bytes):
    """JPEG 바이트에서 (가로, 세로) 를 꺼낸다 (Pillow 없이 SOF 머리글만 읽음). 실패하면 (0, 0)."""
    if not data or len(data) < 4 or data[:2] != b"\xff\xd8":
        return (0, 0)
    i = 2
    n = len(data)
    sof = (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF)
    while i + 3 < n:
        if data[i] != 0xFF:
            i += 1
            continue
        marker = data[i + 1]
        if marker == 0xFF:
            i += 1
            continue
        if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7:
            i += 2
            continue
        if marker == 0xD9 or marker == 0xDA:      # 끝 · 이미지 데이터 시작
            break
        seg_len = (data[i + 2] << 8) | data[i + 3]
        if marker in sof:
            if i + 9 <= n:
                h = (data[i + 5] << 8) | data[i + 6]
                w = (data[i + 7] << 8) | data[i + 8]
                return (int(w), int(h))
            break
        if seg_len < 2:
            break
        i += 2 + seg_len
    return (0, 0)


def _capture_size_for(width, height, max_width=SCREEN_MAX_WIDTH):
    """화면 캡처가 실제로 몇 픽셀로 줄어 나오는지 — _shrink_image/_POWERSHELL_SCREEN_SCRIPT 와 같은 규칙."""
    w = int(width)
    h = int(height)
    if w <= 0 or h <= 0:
        return (0, 0)
    if w <= max_width:
        return (w, h)
    nh = max(1, int(round(h * max_width / float(w))))
    return (int(max_width), nh)


def build_screen_geometry(details, max_width=SCREEN_MAX_WIDTH):
    """모니터 상세 목록 [{'rect':(l,t,r,b), 'primary':bool, 'name':str, 'dpi':int|None}, ...]
    → /screen/info 에서 보여 줄 좌표 정보 (index 1 = 주 모니터). details 순서를 그대로 믿는다."""
    monitors = []
    for i, d in enumerate(details, 1):
        left, top, right, bottom = [int(v) for v in d["rect"]]
        w = right - left
        h = bottom - top
        if w <= 0 or h <= 0:
            continue
        cw, ch = _capture_size_for(w, h, max_width)
        e = {
            "index": len(monitors) + 1,
            "name": str(d.get("name") or ""),
            "primary": bool(d.get("primary")),
            "left": left, "top": top, "right": right, "bottom": bottom,
            "width": w, "height": h,
            "capture": {"width": cw, "height": ch},
            "scale": round(w / float(cw), 4) if cw else 0,
        }
        dpi = d.get("dpi")
        if dpi:
            e["dpi"] = int(dpi)
            e["dpiScale"] = round(int(dpi) / 96.0, 3)
        monitors.append(e)
    if not monitors:
        raise ControlError(503, "모니터 정보를 읽지 못했어요.")
    vx = min(e["left"] for e in monitors)
    vy = min(e["top"] for e in monitors)
    vw = max(e["right"] for e in monitors) - vx
    vh = max(e["bottom"] for e in monitors) - vy
    cw, ch = _capture_size_for(vw, vh, max_width)
    return {
        "maxWidth": int(max_width),
        "monitors": monitors,
        "virtual": {
            "left": vx, "top": vy, "width": vw, "height": vh,
            "capture": {"width": cw, "height": ch},
            "scale": round(vw / float(cw), 4) if cw else 0,
        },
    }


def screen_geometry():
    """윈도우 모니터 좌표 정보 (물리 픽셀 기준). 윈도우가 아니면 ControlError 501."""
    if not _is_windows():
        raise ControlError(501, CONTROL_WIN_ONLY_MSG)
    try:
        details = _win_monitor_details()
    except Exception as e:
        raise ControlError(503, "모니터 정보를 읽지 못했어요 (%s)" % e)
    return build_screen_geometry(details)


def resolve_control_point(spec, geometry):
    """요청 본문의 x·y → 가상 데스크톱 물리 좌표 (px, py) 와 설명 dict.
    기본(space:'image')은 /screen.jpg?monitor=N 그림의 픽셀 좌표, space:'screen' 은 물리 좌표."""
    x = spec.get("x")
    y = spec.get("y")
    if x is None or y is None:
        raise ControlError(400, "x, y 가 필요해요 (그림 속 픽셀 좌표 · 또는 dx, dy 로 상대 이동)")
    if not _is_int(x) or not _is_int(y):
        raise ControlError(400, "x, y 는 정수여야 해요")
    space = str(spec.get("space") or "image").strip().lower()
    if space not in ("image", "screen"):
        raise ControlError(400, "space 는 image(그림 속 좌표 · 기본) 또는 screen(화면 물리 좌표) 중 하나예요")
    if space == "screen":
        v = geometry["virtual"]
        if not (v["left"] <= x < v["left"] + v["width"] and v["top"] <= y < v["top"] + v["height"]):
            raise ControlError(400, "화면 좌표가 범위를 벗어났어요: x %d..%d, y %d..%d (가상 화면 전체)" % (
                v["left"], v["left"] + v["width"] - 1, v["top"], v["top"] + v["height"] - 1))
        return int(x), int(y), {"space": "screen"}

    mon_raw = spec.get("monitor")
    if mon_raw is None:
        mon_raw = 1
    mon = parse_monitor_spec(mon_raw)
    if mon is None:
        raise ControlError(400, "monitor 는 1(주 모니터 · 기본), 2(두 번째 모니터), all(전체 화면) 중 하나예요")
    if mon == "all":
        area = geometry["virtual"]
        label = "all"
    else:
        monitors = geometry["monitors"]
        if mon > len(monitors):
            raise ControlError(404, _monitor_missing_message(mon, len(monitors)))
        area = monitors[mon - 1]
        label = mon
    cap = area["capture"]
    cw = int(cap["width"])
    ch = int(cap["height"])
    if cw <= 0 or ch <= 0:
        raise ControlError(503, "모니터 %s번 캡처 크기를 알 수 없어요" % label)
    if not (0 <= x < cw and 0 <= y < ch):
        raise ControlError(400, "그림 속 좌표가 범위를 벗어났어요: x 0..%d, y 0..%d (%s 모니터 그림 %dx%d)" % (
            cw - 1, ch - 1, label, cw, ch))
    px = area["left"] + int(round(x * area["width"] / float(cw)))
    py = area["top"] + int(round(y * area["height"] / float(ch)))
    px = max(area["left"], min(area["left"] + area["width"] - 1, px))
    py = max(area["top"], min(area["top"] + area["height"] - 1, py))
    info = {
        "space": "image",
        "monitor": label,
        "image": {"x": int(x), "y": int(y), "width": cw, "height": ch},
    }
    return px, py, info


# ── 제어 백엔드 (실제 입력을 보내는 쪽) ──────────────────────────


class ControlBackend:
    """제어 백엔드가 갖춰야 할 것 (시험에서는 가짜 백엔드를 끼운다)."""

    def screen_geometry(self):
        raise NotImplementedError

    def cursor(self):
        raise NotImplementedError

    def move(self, x, y):
        raise NotImplementedError

    def click(self, button, count):
        raise NotImplementedError

    def scroll(self, dy, dx):
        raise NotImplementedError

    def type_text(self, text):
        raise NotImplementedError

    def press_combo(self, keys):
        raise NotImplementedError

    def button_down(self, button):
        raise NotImplementedError

    def button_up(self, button):
        raise NotImplementedError

    def key_down(self, key):
        raise NotImplementedError

    def key_up(self, key):
        raise NotImplementedError


class _FailingBackend(ControlBackend):
    """쓸 수 없을 때 — 부를 때마다 정해 둔 한국어 안내를 낸다."""

    def __init__(self, status, message):
        self._status = int(status)
        self._message = message

    def _fail(self, *args, **kwargs):
        raise ControlError(self._status, self._message)

    screen_geometry = cursor = move = click = scroll = type_text = press_combo = _fail
    button_down = button_up = key_down = key_up = _fail


def UnsupportedControlBackend():
    """윈도우가 아닌 컴퓨터용 백엔드."""
    return _FailingBackend(501, CONTROL_WIN_ONLY_MSG)


def BrokenControlBackend(message):
    return _FailingBackend(503, message)


INPUT_MOUSE = 0
INPUT_KEYBOARD = 1
KEYEVENTF_EXTENDEDKEY = 0x0001
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_UNICODE = 0x0004
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004
MOUSEEVENTF_RIGHTDOWN = 0x0008
MOUSEEVENTF_RIGHTUP = 0x0010
MOUSEEVENTF_MIDDLEDOWN = 0x0020
MOUSEEVENTF_MIDDLEUP = 0x0040
MOUSEEVENTF_WHEEL = 0x0800
MOUSEEVENTF_HWHEEL = 0x1000
WHEEL_DELTA = 120

# 버튼 이름 → (누름 플래그, 뗌 플래그) — click · drag · button_down/up 이 같이 쓴다
MOUSE_BUTTON_FLAGS = {
    "left": (MOUSEEVENTF_LEFTDOWN, MOUSEEVENTF_LEFTUP),
    "right": (MOUSEEVENTF_RIGHTDOWN, MOUSEEVENTF_RIGHTUP),
    "middle": (MOUSEEVENTF_MIDDLEDOWN, MOUSEEVENTF_MIDDLEUP),
}

_WIN32 = None


def _win32():
    """윈도우 user32 구조체·함수를 한 번만 준비해 돌려준다. (윈도우 전용)"""
    global _WIN32
    if _WIN32 is not None:
        return _WIN32
    if not _is_windows():
        raise ControlError(501, CONTROL_WIN_ONLY_MSG)
    import ctypes
    from ctypes import wintypes

    ULONG_PTR = ctypes.c_size_t

    class MOUSEINPUT(ctypes.Structure):
        _fields_ = [
            ("dx", wintypes.LONG), ("dy", wintypes.LONG),
            ("mouseData", wintypes.DWORD), ("dwFlags", wintypes.DWORD),
            ("time", wintypes.DWORD), ("dwExtraInfo", ULONG_PTR),
        ]

    class KEYBDINPUT(ctypes.Structure):
        _fields_ = [
            ("wVk", wintypes.WORD), ("wScan", wintypes.WORD),
            ("dwFlags", wintypes.DWORD), ("time", wintypes.DWORD),
            ("dwExtraInfo", ULONG_PTR),
        ]

    class HARDWAREINPUT(ctypes.Structure):
        _fields_ = [("uMsg", wintypes.DWORD), ("wParamL", wintypes.WORD), ("wParamH", wintypes.WORD)]

    class _INPUTUNION(ctypes.Union):
        _fields_ = [("mi", MOUSEINPUT), ("ki", KEYBDINPUT), ("hi", HARDWAREINPUT)]

    class INPUT(ctypes.Structure):
        _fields_ = [("type", wintypes.DWORD), ("u", _INPUTUNION)]

    class POINT(ctypes.Structure):
        _fields_ = [("x", wintypes.LONG), ("y", wintypes.LONG)]

    user32 = ctypes.WinDLL("user32", use_last_error=True)
    user32.SendInput.argtypes = (wintypes.UINT, ctypes.POINTER(INPUT), ctypes.c_int)
    user32.SendInput.restype = wintypes.UINT
    user32.SetCursorPos.argtypes = (ctypes.c_int, ctypes.c_int)
    user32.SetCursorPos.restype = wintypes.BOOL
    user32.GetCursorPos.argtypes = (ctypes.POINTER(POINT),)
    user32.GetCursorPos.restype = wintypes.BOOL
    user32.MapVirtualKeyW.argtypes = (wintypes.UINT, wintypes.UINT)
    user32.MapVirtualKeyW.restype = wintypes.UINT

    _WIN32 = {
        "ctypes": ctypes, "wintypes": wintypes,
        "INPUT": INPUT, "POINT": POINT, "user32": user32,
    }
    return _WIN32


class WindowsCtypesBackend(ControlBackend):
    """윈도우 user32 ctypes 만으로 마우스·키보드 조종 (추가 설치 없음 · 윈도우 전용)."""

    def __init__(self):
        self.w = _win32()

    # ---- INPUT 구조체 만들기 ----
    def _mouse_input(self, flags, dx=0, dy=0, data=0):
        inp = self.w["INPUT"]()
        inp.type = INPUT_MOUSE
        mi = inp.u.mi
        mi.dx = int(dx)
        mi.dy = int(dy)
        mi.mouseData = int(data) & 0xFFFFFFFF
        mi.dwFlags = int(flags)
        mi.time = 0
        mi.dwExtraInfo = 0
        return inp

    def _key_input(self, vk=0, scan=0, flags=0):
        inp = self.w["INPUT"]()
        inp.type = INPUT_KEYBOARD
        ki = inp.u.ki
        ki.wVk = int(vk)
        ki.wScan = int(scan)
        ki.dwFlags = int(flags)
        ki.time = 0
        ki.dwExtraInfo = 0
        return inp

    def _send(self, inputs):
        ctypes = self.w["ctypes"]
        n = len(inputs)
        arr = (self.w["INPUT"] * n)(*inputs)
        sent = self.w["user32"].SendInput(n, arr, ctypes.sizeof(self.w["INPUT"]))
        if sent != n:
            err = ctypes.get_last_error()
            raise ControlError(
                503,
                "윈도우에 마우스·키보드 입력을 보내지 못했어요. (SendInput %d/%d, 오류 %d — 잠금 화면이거나 관리자 권한 창일 수 있어요)" % (sent, n, err),
            )

    def _scan(self, vk):
        return int(self.w["user32"].MapVirtualKeyW(int(vk), 0))

    # ---- ControlBackend ----
    def screen_geometry(self):
        return screen_geometry()

    def cursor(self):
        ctypes = self.w["ctypes"]
        pt = self.w["POINT"]()
        if not self.w["user32"].GetCursorPos(ctypes.byref(pt)):
            raise ControlError(503, "마우스 위치를 읽지 못했어요. (잠금 화면일 수 있어요)")
        return int(pt.x), int(pt.y)

    def move(self, x, y):
        if not self.w["user32"].SetCursorPos(int(x), int(y)):
            raise ControlError(503, "마우스 위치를 (%d, %d) 로 옮기지 못했어요. 잠금 화면이면 안 돼요." % (x, y))

    def click(self, button, count):
        pair = MOUSE_BUTTON_FLAGS[button]
        n = max(1, int(count))
        for i in range(n):
            self._send([self._mouse_input(pair[0]), self._mouse_input(pair[1])])
            if i + 1 < n:
                time.sleep(0.08)     # 두 번 누르기 간격 (윈도우 기본 두 번 누르기 시간 0.5초 안)

    # ---- 버튼·키를 따로 누르고 떼기 (drag · keyhold 가 쓴다) ----
    def button_down(self, button):
        if button not in MOUSE_BUTTON_FLAGS:
            raise ControlError(400, "button 은 left·right·middle 중 하나예요")
        self._send([self._mouse_input(MOUSE_BUTTON_FLAGS[button][0])])

    def button_up(self, button):
        if button not in MOUSE_BUTTON_FLAGS:
            raise ControlError(400, "button 은 left·right·middle 중 하나예요")
        self._send([self._mouse_input(MOUSE_BUTTON_FLAGS[button][1])])

    def _key_event_input(self, name, up):
        vk = key_vk(name)
        if vk is None:
            raise ControlError(400, "모르는 키 이름이에요: %r" % (name,))
        flags = KEYEVENTF_EXTENDEDKEY if vk in KEY_EXTENDED else 0
        if up:
            flags |= KEYEVENTF_KEYUP
        return self._key_input(vk, self._scan(vk), flags)

    def key_down(self, name):
        self._send([self._key_event_input(name, False)])

    def key_up(self, name):
        self._send([self._key_event_input(name, True)])

    def scroll(self, dy, dx):
        inputs = []
        if dy:
            inputs.append(self._mouse_input(MOUSEEVENTF_WHEEL, data=int(dy) * WHEEL_DELTA))
        if dx:
            inputs.append(self._mouse_input(MOUSEEVENTF_HWHEEL, data=int(dx) * WHEEL_DELTA))
        if inputs:
            self._send(inputs)

    def type_text(self, text):
        units = []
        raw = str(text).encode("utf-16-le")
        for i in range(0, len(raw) - 1, 2):
            u = raw[i] | (raw[i + 1] << 8)
            if u:
                units.append(u)
        for start in range(0, len(units), 32):        # 32글자씩 나눠 보낸다
            chunk = units[start:start + 32]
            inputs = []
            for u in chunk:
                inputs.append(self._key_input(0, u, KEYEVENTF_UNICODE))
                inputs.append(self._key_input(0, u, KEYEVENTF_UNICODE | KEYEVENTF_KEYUP))
            if inputs:
                self._send(inputs)

    def press_combo(self, keys):
        vks = []
        for name in keys:
            vk = key_vk(name)
            if vk is None:
                raise ControlError(400, "모르는 키 이름이에요: %r" % (name,))
            vks.append(vk)
        down = [self._key_event_input(name, False) for name in keys]
        up = [self._key_event_input(name, True) for name in reversed(keys)]
        self._send(down + up)


class PyAutoGuiBackend(ControlBackend):
    """ctypes 경로가 안 될 때만 쓰는 선택 폴백 (pyautogui 가 설치돼 있을 때만).
    한글 타이핑과 일부 특수키 이름은 ctypes 쪽이 아니면 안 될 수 있다."""

    def __init__(self, pg=None):
        if pg is None:
            import pyautogui as pg      # type: ignore
        self.pg = pg

    def screen_geometry(self):
        return screen_geometry()

    def cursor(self):
        x, y = self.pg.position()
        return int(x), int(y)

    def move(self, x, y):
        self.pg.moveTo(int(x), int(y), _pause=False)

    def click(self, button, count):
        self.pg.click(button=button, clicks=int(count), interval=0.08, _pause=False)

    def scroll(self, dy, dx):
        if dy:
            self.pg.scroll(int(dy), _pause=False)
        if dx:
            self.pg.hscroll(int(dx), _pause=False)

    def type_text(self, text):
        self.pg.write(str(text), _pause=False)

    def press_combo(self, keys):
        self.pg.hotkey(*keys, _pause=False)

    def button_down(self, button):
        self.pg.mouseDown(button=button, _pause=False)

    def button_up(self, button):
        self.pg.mouseUp(button=button, _pause=False)

    def key_down(self, key):
        self.pg.keyDown(str(key), _pause=False)

    def key_up(self, key):
        self.pg.keyUp(str(key), _pause=False)


def make_default_backend():
    """이 컴퓨터에서 쓸 제어 백엔드를 고른다 (윈도우: ctypes 우선 → pyautogui 폴백)."""
    if not _is_windows():
        return UnsupportedControlBackend()
    forced = (os.environ.get("EYERING_CONTROL_BACKEND") or "").strip().lower()
    if forced == "pyautogui":
        try:
            return PyAutoGuiBackend()
        except Exception as e:
            return BrokenControlBackend("pyautogui 를 불러오지 못했어요 (%s)" % e)
    try:
        return WindowsCtypesBackend()
    except Exception as first:
        try:
            return PyAutoGuiBackend()          # 선택 폴백 (설치돼 있을 때만)
        except Exception:
            return BrokenControlBackend("윈도우 제어 기능을 준비하지 못했어요 (%s)" % first)


# ── 제어 관리자: 스위치 · 안전장치 · 호출 기록 ────────────────────


class ControlManager:
    """제어 스위치 · 안전장치 · 좌표 계산 · 호출 기록을 맡는다. 실제 입력은 backend 가 보낸다."""

    def __init__(self, data_dir, backend=None, allow_control=False,
                 max_calls_per_minute=CONTROL_MAX_CALLS_PER_MINUTE,
                 max_steps=CONTROL_MAX_CALLS_BEFORE_AUTOPAUSE,
                 log_window_sec=CONTROL_LOG_WINDOW_SEC,
                 clock=time.time, sleeper=time.sleep,
                 keyhold_max_sec=CONTROL_KEYHOLD_MAX_SEC):
        self.data_dir = Path(data_dir)
        self.backend = backend if backend is not None else make_default_backend()
        self.allow_control = bool(allow_control)
        self.max_calls_per_minute = int(max_calls_per_minute)
        self.max_steps = int(max_steps)
        self.log_window_sec = float(log_window_sec)
        self.clock = clock
        self.sleeper = sleeper
        self.keyhold_max_sec = float(keyhold_max_sec)
        self.lock = threading.RLock()
        self._paused_memory = False     # 정지 파일을 못 써도 이번 실행 동안은 멈춘다
        self.call_times = deque()       # 최근 1분 호출 시각 (횟수 제한용)
        self.steps_since_resume = 0     # resume 뒤 몇 번 했나 (단계 수 제한용)
        self._held_keys = []            # keyhold 로 꾹 누르고 있는 키 (누른 순서 · ctrl·shift·alt·win·space)
        self._keyhold_timer = None      # 자동 해제 타이머
        self._keyhold_gen = 0           # 타이머 세대 번호 (옛 타이머는 무효)
        self.log = deque(maxlen=CONTROL_LOG_MAX)
        self.flag_path = self.data_dir / CONTROL_FLAG_FILE
        self.paused_path = self.data_dir / CONTROL_PAUSED_FILE

    # ---- 스위치 · 일시정지 ----
    def switch_on(self):
        """제어 스위치: control_on.txt 파일이 있거나 --allow-control 로 시작했나."""
        return self.allow_control or self.flag_path.is_file()

    def is_paused(self):
        return self._paused_memory or self.paused_path.is_file()

    def is_enabled(self):
        return self.switch_on() and not self.is_paused()

    def state_reason(self):
        if self.is_paused():
            return "paused"
        if not self.switch_on():
            return "switch_off"
        return None

    def pause(self):
        """즉시 정지 — control_paused.txt 를 만들어 서버를 다시 켜도 풀리지 않게 한다."""
        with self.lock:
            self._release_held_locked()
            try:
                write_atomic(self.paused_path, (time.strftime("%Y-%m-%d %H:%M:%S") + " 일시정지\n").encode("utf-8"))
                self._paused_memory = False
            except OSError:
                self._paused_memory = True

    def resume(self):
        """일시정지 풀기 (제어 스위치 자체가 꺼져 있으면 여전히 꺼진 상태)."""
        with self.lock:
            self._release_held_locked()
            self._paused_memory = False
            try:
                self.paused_path.unlink()
            except OSError:
                pass
            self.steps_since_resume = 0
            self.call_times.clear()

    # ---- keyhold (키 꾹 누르기 · 자동 해제 — ctrl·shift·alt·win·space) ----
    def held_keys(self):
        with self.lock:
            return list(self._held_keys)

    def _cancel_keyhold_timer_locked(self):
        self._keyhold_gen += 1          # 지금까지 타이머는 모두 무효
        timer = self._keyhold_timer
        self._keyhold_timer = None
        if timer is not None:
            try:
                timer.cancel()
            except Exception:
                pass

    def _schedule_keyhold_release_locked(self):
        self._cancel_keyhold_timer_locked()
        if not self._held_keys or self.keyhold_max_sec <= 0:
            return
        gen = self._keyhold_gen
        timer = threading.Timer(self.keyhold_max_sec, self._keyhold_timer_fired, args=(gen,))
        timer.daemon = True
        self._keyhold_timer = timer
        timer.start()

    def _keyhold_timer_fired(self, gen=None):
        """keyhold 로 누른 보조키가 너무 오래 남지 않게 자동으로 뗀다."""
        with self.lock:
            if gen is not None and gen != self._keyhold_gen:
                return                  # 그 사이 keyhold 를 다시 했거나 타이머가 바뀜
            self._keyhold_timer = None
            if not self._held_keys:
                return
            keys = list(self._held_keys)
            self._release_held_locked()
            log("제어: keyhold 자동 해제 — %s (%.0f초 지남)" % ("+".join(keys), self.keyhold_max_sec))

    def _release_held_locked(self):
        """keyhold 로 꾹 누른 보조키를 모두 뗸다 (실패해도 다음 키를 계속 뗀다)."""
        keys = list(self._held_keys)
        self._held_keys = []
        self._cancel_keyhold_timer_locked()
        for key in reversed(keys):
            try:
                self.backend.key_up(key)
            except Exception as e:
                log("제어: keyhold 해제 실패 %s — %s" % (key, e))
        return keys

    def release_all_held(self):
        """서버를 끌 때처럼 밖에서 불러 꾹 누른 보조키를 모두 뗀다."""
        with self.lock:
            return self._release_held_locked()

    # ---- 기록 ----
    def _prune_locked(self, now):
        cutoff = now - self.log_window_sec
        while self.call_times and self.call_times[0] < cutoff:
            self.call_times.popleft()
        while self.log and self.log[0]["t"] < cutoff:
            self.log.popleft()

    def _log_locked(self, now, action, detail, ok, status, error=""):
        self.log.append({
            "t": now,
            "tsMs": int(now * 1000),
            "time": time.strftime("%H:%M:%S", time.localtime(now)),
            "action": action,
            "detail": detail,
            "ok": bool(ok),
            "status": int(status),
            "error": error or "",
        })

    def _reject(self, now, action, body, status, message):
        try:
            detail = json.dumps(body, ensure_ascii=False)[:120]
        except Exception:
            detail = ""
        self._log_locked(now, action, detail, False, status, message)
        return ControlError(status, message)

    def recent_log(self):
        with self.lock:
            now = self.clock()
            self._prune_locked(now)
            return list(self.log)

    def brief_state(self):
        return {"enabled": self.is_enabled(), "paused": self.is_paused(), "reason": self.state_reason()}

    def status(self):
        with self.lock:
            now = self.clock()
            self._prune_locked(now)
            try:
                cx, cy = self.backend.cursor()
                cursor = {"x": int(cx), "y": int(cy)}
            except Exception:
                cursor = None
            return {
                "ok": True,
                "serverVersion": SERVER_VERSION,
                "enabled": self.is_enabled(),
                "switchOn": self.switch_on(),
                "paused": self.is_paused(),
                "reason": self.state_reason(),
                "allowControlArg": self.allow_control,
                "flagFile": CONTROL_FLAG_FILE,
                "flagFileExists": self.flag_path.is_file(),
                "pausedFileExists": self.paused_path.is_file(),
                "stepsSinceResume": self.steps_since_resume,
                "maxStepsBeforeAutopause": self.max_steps,
                "callsLastMinute": len(self.call_times),
                "heldKeys": list(self._held_keys),
                "limits": {
                    "callsPerMinute": self.max_calls_per_minute,
                    "maxStepsBeforeAutopause": self.max_steps,
                    "logWindowSec": self.log_window_sec,
                    "maxTextLen": CONTROL_MAX_TEXT_LEN,
                    "maxScroll": CONTROL_MAX_SCROLL,
                    "maxClicks": CONTROL_MAX_CLICKS,
                    "maxDurationMs": CONTROL_MAX_DURATION_MS,
                    "maxComboKeys": CONTROL_MAX_COMBO_KEYS,
                    "maxRelStep": CONTROL_MAX_REL_STEP,
                    "dragDefaultMs": CONTROL_DRAG_DEFAULT_MS,
                    "maxDragSteps": CONTROL_DRAG_MAX_STEPS,
                    "keyHoldMaxSec": self.keyhold_max_sec,
                    "holdKeys": list(KEY_HOLD_KEYS),
                },
                "cursor": cursor,
                "recentCalls": list(self.log),
            }

    # ---- 실행 ----
    def perform(self, action, body):
        if action not in CONTROL_ACTION_NAMES:
            raise ControlError(404, "그런 제어 동작은 없어요: %r" % (action,))
        with self.lock:
            now = self.clock()
            self._prune_locked(now)
            if self.is_paused():
                self._release_held_locked()
                raise self._reject(now, action, body, 423, CONTROL_PAUSED_MSG)
            if not self.switch_on():
                self._release_held_locked()
                raise self._reject(now, action, body, 403, CONTROL_OFF_MSG)
            if len(self.call_times) >= self.max_calls_per_minute:
                msg = "제어 요청이 너무 잦아요. 1분에 %d번까지만 할 수 있어요. 잠시 뒤에 다시 해 주세요." % self.max_calls_per_minute
                raise self._reject(now, action, body, 429, msg)
            if self.steps_since_resume >= self.max_steps:
                self.pause()
                msg = ("연속 제어 %d번을 채워서 안전장치가 자동으로 멈췄어요. 계속하려면 POST /control/resume 해 주세요."
                       % self.max_steps)
                raise self._reject(now, action, body, 423, msg)
            try:
                result, detail = getattr(self, "_do_" + action)(body)
            except ControlError as e:
                self._log_locked(now, action, "요청 거부", False, e.status, e.message)
                raise
            except Exception as e:        # 백엔드가 예상 못 한 오류 → 서버는 살아 있다
                self._log_locked(now, action, "실행 오류", False, 503, repr(e))
                raise ControlError(503, "제어를 실행하지 못했어요 (%s)" % (e,))
            self.call_times.append(now)
            self.steps_since_resume += 1
            self._log_locked(now, action, detail, True, 200)
            log("제어: %s — %s" % (action, detail))
            out = {"ok": True, "action": action}
            out.update(result)
            return out

    # ---- 동작 도우미 ----
    def _geometry(self):
        try:
            return self.backend.screen_geometry()
        except ControlError:
            raise
        except Exception as e:
            raise ControlError(503, "모니터 좌표 정보를 읽지 못했어요 (%s)" % (e,))

    def _cursor(self):
        try:
            x, y = self.backend.cursor()
            return int(x), int(y)
        except ControlError:
            raise
        except Exception as e:
            raise ControlError(503, "마우스 위치를 읽지 못했어요 (%s)" % (e,))

    def _parse_duration(self, body, default=0):
        d = body.get("duration")
        if d is None:
            return int(default)
        if not _is_int(d) or d < 0 or d > CONTROL_MAX_DURATION_MS:
            raise ControlError(400, "duration(부드럽게 움직이는 시간 ms) 은 0..%d 정수여야 해요" % CONTROL_MAX_DURATION_MS)
        return int(d)

    def _move_to(self, px, py, duration_ms=0):
        if duration_ms and duration_ms > 0:
            try:
                cx, cy = self._cursor()
            except ControlError:
                cx, cy = px, py
            step_ms = max(1, int(CONTROL_MOVE_STEP_SEC * 1000))
            steps = max(2, min(60, int(duration_ms // step_ms)))
            step_sleep = (duration_ms / 1000.0) / steps
            for i in range(1, steps + 1):
                nx = int(round(cx + (px - cx) * i / float(steps)))
                ny = int(round(cy + (py - cy) * i / float(steps)))
                self.backend.move(nx, ny)
                if i < steps:
                    self.sleeper(step_sleep)
        else:
            self.backend.move(px, py)

    # ---- 동작들 ----
    def _do_move(self, body):
        geometry = self._geometry()
        duration = self._parse_duration(body)
        has_rel = ("dx" in body) or ("dy" in body)
        has_abs = ("x" in body) or ("y" in body)
        if has_rel and has_abs:
            raise ControlError(400, "x·y(절대) 와 dx·dy(상대) 를 한 번에 보낼 수 없어요")
        if has_rel:
            dx = body.get("dx", 0)
            dy = body.get("dy", 0)
            if not _is_int(dx) or not _is_int(dy):
                raise ControlError(400, "dx, dy 는 정수여야 해요")
            if abs(dx) > CONTROL_MAX_REL_STEP or abs(dy) > CONTROL_MAX_REL_STEP:
                raise ControlError(400, "dx, dy 는 한 번에 ±%d 픽셀까지예요" % CONTROL_MAX_REL_STEP)
            cx, cy = self._cursor()
            v = geometry["virtual"]
            px = max(v["left"], min(v["left"] + v["width"] - 1, cx + dx))
            py = max(v["top"], min(v["top"] + v["height"] - 1, cy + dy))
            info = {"space": "relative", "from": {"x": cx, "y": cy}, "dx": dx, "dy": dy}
            detail = "→ (%d, %d) [상대 %+d, %+d]" % (px, py, dx, dy)
        elif has_abs:
            px, py, info = resolve_control_point(body, geometry)
            if info.get("space") == "image":
                detail = "→ (%d, %d) [monitor %s 그림 (%d, %d)]" % (
                    px, py, info["monitor"], info["image"]["x"], info["image"]["y"])
            else:
                detail = "→ (%d, %d) [화면 좌표]" % (px, py)
        else:
            raise ControlError(400, "x·y (또는 dx·dy) 가 필요해요")
        self._move_to(px, py, duration)
        out = {"x": px, "y": py, "durationMs": duration}
        out.update(info)
        return out, detail

    def _do_click(self, body):
        button = str(body.get("button") or "left").strip().lower()
        if button not in ("left", "right", "middle"):
            raise ControlError(400, "button 은 left(왼쪽 · 기본), right(오른쪽), middle(가운데) 중 하나예요")
        count = body.get("count", 1)
        if not _is_int(count) or count < 1 or count > CONTROL_MAX_CLICKS:
            raise ControlError(400, "count(누르는 횟수) 는 1..%d 정수여야 해요" % CONTROL_MAX_CLICKS)
        moved = False
        info = {}
        px = py = None
        if ("x" in body) or ("y" in body):
            geometry = self._geometry()
            px, py, info = resolve_control_point(body, geometry)
            self.backend.move(px, py)
            self.sleeper(0.03)            # 커서가 옮겨진 뒤 누르기
            moved = True
        if px is None:
            px, py = self._cursor()
        self.backend.click(button, int(count))
        name = {"left": "왼쪽", "right": "오른쪽", "middle": "가운데"}[button]
        out = {"button": button, "count": int(count), "x": px, "y": py, "moved": moved}
        out.update(info)
        detail = "%s 버튼 %d번 @ (%d, %d)%s" % (name, int(count), px, py, "" if moved else " (지금 커서)")
        return out, detail

    def _do_scroll(self, body):
        dy = body.get("dy", 0)
        dx = body.get("dx", 0)
        if not _is_int(dy) or not _is_int(dx):
            raise ControlError(400, "dy, dx 는 정수여야 해요")
        if dy == 0 and dx == 0:
            raise ControlError(400, "dy(위·아래) 또는 dx(좌우) 를 하나는 보내야 해요. 예: {\"dy\": -3} (아래로 3칸)")
        if abs(dy) > CONTROL_MAX_SCROLL or abs(dx) > CONTROL_MAX_SCROLL:
            raise ControlError(400, "스크롤은 한 번에 dy·dx 각각 ±%d 칸까지예요" % CONTROL_MAX_SCROLL)
        moved = False
        info = {}
        mx = my = None
        if ("x" in body) or ("y" in body):
            geometry = self._geometry()
            mx, my, info = resolve_control_point(body, geometry)
            self.backend.move(mx, my)
            self.sleeper(0.03)
            moved = True
        self.backend.scroll(int(dy), int(dx))
        out = {"dy": int(dy), "dx": int(dx), "moved": moved}
        if moved:
            out["x"] = mx
            out["y"] = my
            out.update(info)
        detail = "dy %+d, dx %+d%s" % (int(dy), int(dx), (" @ (%d, %d)" % (mx, my)) if moved else "")
        return out, detail

    def _do_type(self, body):
        text = body.get("text")
        if not isinstance(text, str):
            raise ControlError(400, "text 는 글자(문자열)여야 해요. 예: {\"text\": \"안녕하세요\"}")
        enter = body.get("enter", False)
        if not isinstance(enter, bool):
            raise ControlError(400, "enter 는 true/false 여야 해요")
        if len(text) > CONTROL_MAX_TEXT_LEN:
            raise ControlError(400, "한 번에 치는 글자는 %d자까지예요 (지금 %d자)" % (CONTROL_MAX_TEXT_LEN, len(text)))
        for ch in text:
            o = ord(ch)
            if (o < 0x20 and ch not in "\n\t") or o == 0x7F:
                raise ControlError(400, "글자에 쓸 수 없는 제어 문자가 있어요 (U+%04X). 줄바꿈 \\n 과 탭 \\t 만 돼요." % o)
        if text == "" and not enter:
            raise ControlError(400, "text 가 비어 있어요. 뭘 칠지 보내 주세요 (또는 enter:true)")
        # \n · \t 는 특수키로 보낸다
        buf = []
        for ch in text:
            if ch == "\n":
                if buf:
                    self.backend.type_text("".join(buf))
                    buf = []
                self.backend.press_combo(["enter"])
            elif ch == "\t":
                if buf:
                    self.backend.type_text("".join(buf))
                    buf = []
                self.backend.press_combo(["tab"])
            else:
                buf.append(ch)
        if buf:
            self.backend.type_text("".join(buf))
        if enter:
            self.backend.press_combo(["enter"])
        preview = text.replace("\n", "\\n").replace("\t", "\\t")
        if len(preview) > 30:
            preview = preview[:30] + "…"
        out = {"chars": len(text), "enter": enter}
        detail = "\"%s\" %d자%s" % (preview, len(text), " + Enter" if enter else "")
        return out, detail

    def _do_key(self, body):
        has_combo = body.get("combo") is not None
        has_key = body.get("key") is not None
        if has_combo and has_key:
            raise ControlError(400, "key(한 키) 와 combo(조합) 를 한 번에 보낼 수 없어요")
        if not has_combo and not has_key:
            raise ControlError(400, "key 또는 combo 가 필요해요. 예: {\"key\": \"enter\"} · {\"combo\": \"ctrl+s\"}")
        if has_key:
            raw = body.get("key")
            if not isinstance(raw, str):
                raise ControlError(400, "key 는 글자여야 해요. 예: \"enter\"")
            name = normalize_key_name(raw)
            if name is None:
                raise ControlError(400, "모르는 키 이름이에요: %r (쓸 수 있는 키: %s, 한 글자 a-z 0-9)" % (raw, ", ".join(sorted(KEY_VK))))
            if name in KEY_MODIFIERS:
                raise ControlError(400, "보조키(ctrl·shift·alt·win) 하나만은 누를 수 없어요. combo 로 보내 주세요. 예: {\"combo\": \"ctrl+s\"} (꾹 누르고 싶으면 /control/keyhold)")
            keys = [name]
        else:
            try:
                keys = parse_key_combo(body.get("combo"))
            except ValueError as e:
                raise ControlError(400, str(e))
        self.backend.press_combo(keys)
        out = {"keys": keys}
        if len(keys) == 1:
            out["key"] = keys[0]
        detail = "+".join(keys)
        return out, detail

    # ---- v1.4: 끌기(드래그) — 꾹 누를 키(ctrl·shift·alt·win·space) 다운 → 시작점 → 버튼 다운 → 보간 이동 → 버튼 업 → 키 업 ----
    def _drag_point_spec(self, body, point, label, common):
        if point is None:
            raise ControlError(
                400,
                "from(시작 좌표) 과 to(끝 좌표) 가 필요해요. 예: {\"from\":{\"x\":200,\"y\":400},\"to\":{\"x\":600,\"y\":400},\"modifiers\":[\"shift\"]}",
            )
        if not isinstance(point, dict):
            raise ControlError(400, "%s 은 {\"x\":숫자, \"y\":숫자} 개체여야 해요" % label)
        if "monitor" in point or "space" in point:
            raise ControlError(400, "monitor·space 는 from·to 안이 아니라 바깥에 한 번만 적어 주세요. 예: {\"monitor\":2,\"from\":{...},\"to\":{...}}")
        if "x" not in point or "y" not in point:
            raise ControlError(400, "%s 에 x, y(정수) 가 필요해요. 예: {\"%s\":{\"x\":200,\"y\":400}}" % (label, label))
        spec = dict(common)
        spec["x"] = point.get("x")
        spec["y"] = point.get("y")
        return spec

    def _do_drag(self, body):
        if "x" in body or "y" in body or "dx" in body or "dy" in body:
            raise ControlError(
                400,
                "드래그는 from(시작) 과 to(끝) 좌표로 보내 주세요. 예: {\"from\":{\"x\":200,\"y\":400},\"to\":{\"x\":600,\"y\":400},\"modifiers\":[\"shift\"]}. (x·y 는 /control/move 에서)",
            )
        button = str(body.get("button") or "left").strip().lower()
        if button not in ("left", "right", "middle"):
            raise ControlError(400, "button 은 left(왼쪽 · 기본), right(오른쪽), middle(가운데) 중 하나예요")
        try:
            modifiers = parse_modifiers(body.get("modifiers"))
        except ValueError as e:
            raise ControlError(400, str(e))
        duration = self._parse_duration(body, default=CONTROL_DRAG_DEFAULT_MS)

        geometry = self._geometry()
        common = {}
        if "monitor" in body:
            common["monitor"] = body.get("monitor")
        if "space" in body:
            common["space"] = body.get("space")
        start_spec = self._drag_point_spec(body, body.get("from"), "from", common)
        end_spec = self._drag_point_spec(body, body.get("to"), "to", common)
        sx, sy, info1 = resolve_control_point(start_spec, geometry)
        ex, ey, info2 = resolve_control_point(end_spec, geometry)

        step_ms = max(1, int(CONTROL_MOVE_STEP_SEC * 1000))
        if duration > 0:
            steps = max(2, min(CONTROL_DRAG_MAX_STEPS, int(duration // step_ms)))
            step_sleep = (duration / 1000.0) / steps
        else:
            steps = 1
            step_sleep = 0.0

        pressed_mods = []
        pressed_button = False
        try:
            # 1) modifier 키 다운 (이미 keyhold 로 눌려 있는 키는 건드리지 않는다)
            for name in modifiers:
                if name in self._held_keys:
                    continue
                pressed_mods.append(name)
                self.backend.key_down(name)
            if pressed_mods:
                self.sleeper(CONTROL_DRAG_SETTLE_SEC)
            # 2) 시작 좌표로 커서 이동 → 버튼 다운
            self.backend.move(sx, sy)
            self.sleeper(CONTROL_DRAG_PRESS_DELAY_SEC)
            pressed_button = True
            self.backend.button_down(button)
            self.sleeper(CONTROL_DRAG_SETTLE_SEC)
            # 3) 끝 좌표까지 보간 이동 여러 단계
            for i in range(1, steps + 1):
                nx = int(round(sx + (ex - sx) * i / float(steps)))
                ny = int(round(sy + (ey - sy) * i / float(steps)))
                self.backend.move(nx, ny)
                if i < steps and step_sleep > 0:
                    self.sleeper(step_sleep)
            # 4) 버튼 업
            self.backend.button_up(button)
            pressed_button = False
        finally:
            # 오류가 나도 버튼과 modifier 키는 반드시 뗀다
            if pressed_button:
                try:
                    self.backend.button_up(button)
                except Exception as e:
                    log("제어: drag 버튼 풀기 실패 (%s) — %s" % (button, e))
            for name in reversed(pressed_mods):
                try:
                    self.backend.key_up(name)
                except Exception as e:
                    log("제어: drag 보조키 풀기 실패 (%s) — %s" % (name, e))

        name_ko = {"left": "왼쪽", "right": "오른쪽", "middle": "가운데"}[button]
        mods_text = ("+".join(modifiers) + " + ") if modifiers else ""
        if info1.get("space") == "image":
            where = " [monitor %s 그림 (%d, %d)→(%d, %d)]" % (
                info1["monitor"], info1["image"]["x"], info1["image"]["y"], info2["image"]["x"], info2["image"]["y"])
        else:
            where = " [화면 좌표]"
        out = {
            "button": button,
            "modifiers": list(modifiers),
            "durationMs": duration,
            "steps": steps,
            "space": info1.get("space"),
            "from": {"x": sx, "y": sy},
            "to": {"x": ex, "y": ey},
        }
        if info1.get("space") == "image":
            out["monitor"] = info1.get("monitor")
            out["image"] = {
                "from": {"x": info1["image"]["x"], "y": info1["image"]["y"]},
                "to": {"x": info2["image"]["x"], "y": info2["image"]["y"]},
                "width": info1["image"]["width"],
                "height": info1["image"]["height"],
            }
        detail = "%s%s 버튼 드래그 (%d, %d) → (%d, %d)%s · %dms · %d단계" % (
            mods_text, name_ko, sx, sy, ex, ey, where, duration, steps)
        return out, detail

    # ---- v1.4: 키 꾹 누르기/떼기 (keyhold · ctrl·shift·alt·win·space) ----
    def _do_keyhold(self, body):
        raw = body.get("key")
        if raw is None:
            raise ControlError(400, "key 가 필요해요. 예: {\"key\":\"shift\",\"state\":\"down\"} · {\"key\":\"shift\",\"state\":\"up\"}")
        if not isinstance(raw, str):
            raise ControlError(400, "key 는 글자여야 해요. 예: \"shift\"")
        name = normalize_key_name(raw)
        if name is None or name not in KEY_HOLD_KEYS:
            raise ControlError(400, "keyhold 는 보조키(ctrl·shift·alt·win)와 space 만 할 수 있어요. 보통은 /control/drag 의 modifiers 로 함께 보내면 돼요.")
        state = body.get("state")
        state = str(state).strip().lower() if state is not None else ""
        if state not in ("down", "up"):
            raise ControlError(400, "state 는 \"down\"(꾹 누르기) 또는 \"up\"(떼기) 이어야 해요. 예: {\"key\":\"shift\",\"state\":\"down\"}")
        if state == "down":
            already = name in self._held_keys
            if not already:
                self._held_keys.append(name)
                try:
                    self.backend.key_down(name)
                except Exception:
                    self._held_keys.remove(name)
                    raise
            self._schedule_keyhold_release_locked()
            out = {
                "key": name,
                "state": "down",
                "alreadyHeld": already,
                "heldKeys": list(self._held_keys),
                "autoReleaseSec": self.keyhold_max_sec,
            }
            detail = "%s 꾹 누르기%s (자동 해제 %.0f초)" % (name, " (이미 눌려 있음)" if already else "", self.keyhold_max_sec)
            return out, detail
        was_held = name in self._held_keys
        if was_held:
            self.backend.key_up(name)
            self._held_keys.remove(name)
        if self._held_keys:
            self._schedule_keyhold_release_locked()
        else:
            self._cancel_keyhold_timer_locked()
        out = {"key": name, "state": "up", "wasHeld": was_held, "heldKeys": list(self._held_keys)}
        detail = "%s 떼기%s" % (name, "" if was_held else " (눌려 있지 않았음)")
        return out, detail


# ──────────────────────────────────────────────────────────────
# 노트북 마이크 녹음 (v1.5-audio) — POST /audio/record · POST /audio/stop · GET /audio/status · GET /audio/latest.wav
#   · 기본 꺼짐. audio_on.txt 파일이 있거나 --allow-audio 로 시작해야 녹음된다
#   · 외부 패키지 없이 윈도우 내장 winmm.dll mciSendStringW 로 녹음 (16kHz · 모노 · 16비트 WAV)
#   · 한 번에 1~60초 · 녹음은 백그라운드 스레드 · 마지막 파일은 latest_audio.wav 하나만 (원자적 교체)
# ──────────────────────────────────────────────────────────────

AUDIO_FLAG_FILE = "audio_on.txt"
AUDIO_LATEST_FILE = "latest_audio.wav"
AUDIO_LATEST_META_FILE = "latest_audio.json"
AUDIO_TMP_FILE = "audio_tmp.wav"
AUDIO_DEFAULT_SEC = 10.0
AUDIO_MIN_SEC = 1.0
AUDIO_MAX_SEC = 60.0
AUDIO_WAIT_GRACE_SEC = 10.0
AUDIO_BODY_LIMIT = 4096
AUDIO_SAMPLE_RATE = 16000
AUDIO_CHANNELS = 1
AUDIO_BITS = 16
AUDIO_POST_PATHS = {"/audio/record", "/audio/stop"}

AUDIO_OFF_MSG = (
    "마이크 녹음이 꺼져 있어요. 노트북 EyeRing 폴더에서 audio_on.bat 을 두 번 누르거나 "
    "(audio_on.txt 파일 만들기), 서버를 --allow-audio 로 켜면 돼요."
)
AUDIO_BUSY_MSG = "이미 녹음 중이에요. 끝나기를 기다리거나 POST /audio/stop 으로 먼저 멈춰 주세요."
AUDIO_NOT_RECORDING_MSG = "지금 녹음 중이 아니에요."
AUDIO_MIC_HINT = (
    "마이크를 열지 못했어요. 윈도우 설정 → 개인 정보 및 보안 → 마이크 에서 "
    "'마이크 액세스' 와 '데스크톱 앱이 마이크에 액세스하도록 허용' 이 켜져 있는지, "
    "노트북에 마이크(입력 장치)가 잡혀 있는지 확인해 주세요."
)


class AudioError(Exception):
    def __init__(self, status: int, message: str, detail: str = ""):
        super().__init__(message)
        self.status = int(status)
        self.message = str(message)
        self.detail = str(detail or "")


def parse_wav_info(data: bytes):
    """RIFF/WAVE 바이트에서 WAV 형식·길이를 읽는다. WAV 가 아니면 ValueError.
    돌려주는 값: {"sampleRate", "channels", "bitsPerSample", "dataBytes", "durationSec", "format"}"""
    if not isinstance(data, (bytes, bytearray)) or len(data) < 44:
        raise ValueError("WAV 파일이 너무 짧아요")
    if data[:4] != b"RIFF" or data[8:12] != b"WAVE":
        raise ValueError("RIFF/WAVE 헤더가 없어요")
    pos = 12
    fmt = None
    data_bytes = None
    while pos + 8 <= len(data):
        cid = bytes(data[pos:pos + 4])
        size = int.from_bytes(data[pos + 4:pos + 8], "little")
        body_start = pos + 8
        if cid == b"fmt ":
            if body_start + 16 > len(data):
                raise ValueError("fmt 청크가 짧아요")
            audio_format = int.from_bytes(data[body_start:body_start + 2], "little")
            channels = int.from_bytes(data[body_start + 2:body_start + 4], "little")
            rate = int.from_bytes(data[body_start + 4:body_start + 8], "little")
            bits = int.from_bytes(data[body_start + 14:body_start + 16], "little")
            if audio_format != 1:
                raise ValueError("PCM WAV 가 아니에요 (format=%d)" % audio_format)
            fmt = (rate, channels, bits)
        elif cid == b"data":
            data_bytes = max(0, min(size, len(data) - body_start))
            break
        pos = body_start + size + (size & 1)
    if fmt is None:
        raise ValueError("fmt 청크가 없어요")
    if data_bytes is None:
        raise ValueError("data 청크가 없어요")
    rate, channels, bits = fmt
    if rate <= 0 or channels <= 0 or bits <= 0 or bits % 8 != 0:
        raise ValueError("WAV 형식 값이 이상해요 (rate=%s channels=%s bits=%s)" % (rate, channels, bits))
    byte_rate = rate * channels * (bits // 8)
    duration = data_bytes / float(byte_rate) if byte_rate > 0 else 0.0
    return {
        "format": "PCM",
        "sampleRate": int(rate),
        "channels": int(channels),
        "bitsPerSample": int(bits),
        "dataBytes": int(data_bytes),
        "durationSec": round(duration, 3),
    }


def make_wav_bytes(samples, sample_rate=AUDIO_SAMPLE_RATE, channels=AUDIO_CHANNELS, bits=AUDIO_BITS) -> bytes:
    """정수 PCM 샘플 목록(모노)을 RIFF/WAVE 바이트로 만든다 (시험 · 가짜 백엔드용)."""
    import struct
    width = bits // 8
    if width == 2:
        raw = struct.pack("<%dh" % len(samples), *[int(s) for s in samples])
    elif width == 1:
        raw = bytes((int(s) + 128) & 0xFF for s in samples)
    else:
        raise ValueError("지원하지 않는 비트 수: %r" % (bits,))
    byte_rate = sample_rate * channels * width
    header = b"RIFF" + (36 + len(raw)).to_bytes(4, "little") + b"WAVE"
    header += b"fmt " + (16).to_bytes(4, "little")
    header += (1).to_bytes(2, "little") + channels.to_bytes(2, "little")
    header += sample_rate.to_bytes(4, "little") + byte_rate.to_bytes(4, "little")
    header += (channels * width).to_bytes(2, "little") + bits.to_bytes(2, "little")
    header += b"data" + len(raw).to_bytes(4, "little")
    return header + raw


class AudioBackend:
    """녹음 백엔드 공통 약속 — start(초) 로 녹음을 시작하고 stop() 이 WAV 바이트를 돌려준다."""
    name = "none"

    def available(self):
        return False, "마이크 녹음 백엔드가 없어요"

    def start(self, sample_sec):
        raise AudioError(501, "이 컴퓨터에서는 마이크 녹음을 할 수 없어요.")

    def stop(self) -> bytes:
        raise AudioError(501, "이 컴퓨터에서는 마이크 녹음을 할 수 없어요.")

    def cancel(self):
        pass


class UnsupportedAudioBackend(AudioBackend):
    name = "unsupported"

    def __init__(self, reason=None):
        self.reason = reason or (
            "마이크 녹음은 윈도우 노트북에서만 돼요 (지금 실행 환경: %s). "
            "노트북 EyeRing 서버(윈도우)에서 부르면 윈도우 내장 기능(mciSendStringW)으로 녹음해요." % sys.platform
        )

    def available(self):
        return False, self.reason

    def start(self, sample_sec):
        raise AudioError(501, self.reason)

    def stop(self) -> bytes:
        raise AudioError(501, self.reason)

    def cancel(self):
        pass


def _winmm_mci_send(cmd: str):
    """윈도우 winmm.dll mciSendStringW 한 번 호출 → (err, 출력문자열, 오류문자열). 윈도우가 아니면 501."""
    if os.name != "nt":
        raise AudioError(501, "마이크 녹음은 윈도우에서만 돼요 (지금 실행 환경: %s)." % sys.platform)
    import ctypes
    buf = ctypes.create_unicode_buffer(512)
    err = ctypes.windll.winmm.mciSendStringW(cmd, buf, 511, None)
    text = ""
    if err != 0:
        try:
            ebuf = ctypes.create_unicode_buffer(512)
            ctypes.windll.winmm.mciGetErrorStringW(err, ebuf, 511)
            text = ebuf.value
        except Exception:
            text = ""
    return int(err), buf.value, text


class MciWaveAudioBackend(AudioBackend):
    """윈도우 내장 winmm.dll mciSendStringW 로 마이크 녹음 (pip 설치 0개).
    open new Type waveaudio Alias eyering_rec → set (16kHz·모노·16비트) → record
    → (끝나면) stop → save 임시파일 → close → 임시파일 바이트를 읽어 latest_audio.wav 로 원자적 교체.
    · MCI 는 한글 경로에서 save 가 실패할 때가 있어 ASCII 경로의 임시 WAV 에 저장한다.
    · send_fn 을 넣으면(시험용) 진짜 윈도우 없이도 명령 순서를 확인할 수 있다."""
    name = "winmm-mci"
    ALIAS = "eyering_rec"

    def __init__(self, data_dir=None, send_fn=None, sample_rate=AUDIO_SAMPLE_RATE,
                 channels=AUDIO_CHANNELS, bits=AUDIO_BITS):
        self.data_dir = Path(data_dir) if data_dir is not None else None
        self._send_fn = send_fn
        self.sample_rate = int(sample_rate)
        self.channels = int(channels)
        self.bits = int(bits)
        self._opened = False
        self._tmp_path = None
        self._recording = False
        self._mci_q = None
        self._mci_thread = None

    def _run_on_mci_thread(self, fn):
        import queue
        if self._mci_q is None:
            q = queue.Queue()
            def _worker():
                while True:
                    item = q.get()
                    if item is None:
                        break
                    work_fn, res_q = item
                    try:
                        res_q.put((True, work_fn()))
                    except Exception as exc:
                        res_q.put((False, exc))
            t = threading.Thread(target=_worker, name="EyeRingMci", daemon=True)
            t.start()
            self._mci_q = q
            self._mci_thread = t
        rq = queue.Queue(maxsize=1)
        self._mci_q.put((fn, rq))
        ok, val = rq.get()
        if ok:
            return val
        raise val

    def available(self):
        if os.name != "nt" and self._send_fn is None:
            return False, "윈도우에서만 써요"
        return True, ""

    def _raw_send(self, cmd):
        if self._send_fn is not None:
            return self._send_fn(cmd)
        # Windows MCI alias 는 open 을 호출한 스레드에 묶이므로
        # 모든 mciSendStringW 호출을 전용 단일 스레드에서 실행한다.
        return self._run_on_mci_thread(lambda: _winmm_mci_send(cmd))

    def _cmd(self, cmd, what=""):
        res = self._raw_send(cmd)
        try:
            err, out, errtext = res
        except Exception:
            raise AudioError(503, "마이크 녹음 명령 결과를 읽지 못했어요 (%r)" % (res,), detail=cmd)
        if int(err) != 0:
            what = what or cmd.split()[0]
            tail = "MCI 오류 %d%s" % (int(err), (": " + errtext) if errtext else "")
            if what in ("open", "record", "set"):
                msg = "%s (%s · %s)" % (AUDIO_MIC_HINT, what, tail)
            else:
                msg = "마이크 녹음 명령(%s)이 실패했어요 (%s)" % (what, tail)
            raise AudioError(503, msg, detail=cmd)
        return out or ""

    def _pick_tmp_path(self) -> Path:
        """ASCII 글자만 있는 임시 WAV 경로 (한글 경로에서 MCI save 가 깨지는 것을 피한다)."""
        candidates = []
        if self.data_dir is not None:
            candidates.append(self.data_dir / AUDIO_TMP_FILE)
        try:
            candidates.append(Path(tempfile.gettempdir()) / ("eyering_audio_tmp_%d.wav" % os.getpid()))
        except Exception:
            pass
        candidates.append(Path("C:/eyering_audio_tmp.wav"))
        for c in candidates:
            try:
                str(c).encode("ascii")
                return c
            except (UnicodeEncodeError, OSError):
                continue
        return candidates[-1]

    def start(self, sample_sec):
        self._safe_close()
        tmp = self._pick_tmp_path()
        try:
            tmp.parent.mkdir(parents=True, exist_ok=True)
        except OSError:
            pass
        try:
            if tmp.exists():
                tmp.unlink()
        except OSError:
            pass
        self._tmp_path = tmp
        try:
            self._cmd("open new Type waveaudio Alias %s" % self.ALIAS, "open")
            self._opened = True
            self._cmd("set %s time format ms" % self.ALIAS, "set")
            # 일부 윈도우 드라이버는 16kHz/단일 set 명령을 거부(MCI 282)하므로
            # 16kHz → 44.1kHz → 기본 포맷 순으로 시도한다.
            fmt_ok = False
            for sr in (self.sample_rate, 44100):
                align = max(1, (self.channels * self.bits) // 8)
                bps = sr * align
                try:
                    self._cmd(
                        "set %s bitspersample %d channels %d samplespersec %d bytespersec %d alignment %d"
                        % (self.ALIAS, self.bits, self.channels, sr, bps, align),
                        "set",
                    )
                    fmt_ok = True
                    break
                except AudioError:
                    continue
            if not fmt_ok:
                # 개별 설정도 실패하면 드라이버 기본 포맷으로 녹음한다.
                try:
                    self._cmd("set %s bitspersample %d" % (self.ALIAS, self.bits), "set")
                except AudioError:
                    pass
                try:
                    self._cmd("set %s channels %d" % (self.ALIAS, self.channels), "set")
                except AudioError:
                    pass
            self._cmd("record %s" % self.ALIAS, "record")
            self._recording = True
        except Exception:
            self._safe_close()
            raise

    def stop(self) -> bytes:
        if not self._opened or self._tmp_path is None:
            raise AudioError(503, "녹음이 시작되지 않았어요")
        tmp = self._tmp_path
        try:
            if self._recording:
                try:
                    self._raw_send("stop %s" % self.ALIAS)
                except Exception:
                    pass
                self._recording = False
            self._cmd('save %s "%s"' % (self.ALIAS, str(tmp)), "save")
            try:
                data = tmp.read_bytes()
            except OSError as e:
                raise AudioError(503, "녹음한 임시 파일을 읽지 못했어요 (%s)" % e, detail=str(tmp))
            return data
        finally:
            self._safe_close()

    def _safe_close(self):
        if self._opened:
            try:
                self._raw_send("close %s" % self.ALIAS)
            except Exception:
                pass
            self._opened = False
        self._recording = False
        if self._tmp_path is not None:
            try:
                self._tmp_path.unlink()
            except Exception:
                pass
            self._tmp_path = None

    def cancel(self):
        self._safe_close()


def make_default_audio_backend(data_dir=None):
    """윈도우 → winmm mciSendStringW, 그 밖(리눅스 등) → Unsupported(501 안내)."""
    env = (os.environ.get("EYERING_AUDIO_BACKEND") or "").strip().lower()
    if env == "none":
        return UnsupportedAudioBackend()
    if os.name == "nt":
        return MciWaveAudioBackend(data_dir=data_dir)
    return UnsupportedAudioBackend()


class AudioManager:
    """녹음 스위치 · 녹음 시작/중지 · 마지막 녹음 상태를 맡는다. 실제 녹음은 backend 가 한다."""

    def __init__(self, data_dir, backend=None, allow_audio=False, clock=time.time):
        self.data_dir = Path(data_dir)
        self.backend = backend if backend is not None else make_default_audio_backend(self.data_dir)
        self.allow_audio = bool(allow_audio)
        self.clock = clock
        self.lock = threading.RLock()
        self.flag_path = self.data_dir / AUDIO_FLAG_FILE
        self.latest_path = self.data_dir / AUDIO_LATEST_FILE
        self.meta_path = self.data_dir / AUDIO_LATEST_META_FILE
        self._recording = False
        self._rec_started = 0.0
        self._rec_sec = 0.0
        self._rec_deadline = 0.0
        self._stop_event = None
        self._stop_requested = False
        self._job = None
        self._last_error = ""
        self._last_result = None
        self._meta = self._load_meta()

    def _load_meta(self):
        try:
            if self.meta_path.is_file() and self.latest_path.is_file():
                obj = json.loads(self.meta_path.read_text(encoding="utf-8"))
                if isinstance(obj, dict):
                    return obj
        except Exception:
            pass
        return {}

    def latest_meta(self):
        with self.lock:
            return dict(self._meta or {})

    def _write_latest(self, data: bytes):
        """latest_audio.wav 를 원자적으로 바꿔치기. 윈도우에서 누가 그 파일을 읽는 중이면(os.replace PermissionError)
        잠깐 기다렸다 몇 번 다시 해 본다."""
        last = None
        for i in range(4):
            try:
                write_atomic(self.latest_path, data)
                return
            except PermissionError as e:
                last = e
                time.sleep(0.05 * (i + 1))
        raise last

    # ---- 스위치 ----
    def switch_on(self):
        """녹음 스위치: audio_on.txt 파일이 있거나 --allow-audio 로 시작했나."""
        return self.allow_audio or self.flag_path.is_file()

    def is_recording(self):
        with self.lock:
            return self._recording

    # ---- 상태 ----
    def status(self):
        with self.lock:
            now = self.clock()
            try:
                avail, note = self.backend.available()
            except Exception as e:
                avail, note = False, repr(e)
            has_file = False
            size = 0
            try:
                if self.latest_path.is_file():
                    size = self.latest_path.stat().st_size
                    has_file = size > 0
            except OSError:
                has_file = False
                size = 0
            meta = self._meta or {}
            ts_ms = int(meta.get("tsMs", 0) or 0)
            dur = float(meta.get("durationSec", 0.0) or 0.0)
            if has_file and ts_ms <= 0:
                try:
                    ts_ms = int(self.latest_path.stat().st_mtime * 1000)
                except OSError:
                    ts_ms = 0
            if has_file and dur <= 0:
                try:
                    dur = float(parse_wav_info(self.latest_path.read_bytes())["durationSec"])
                except Exception:
                    dur = 0.0
            rec_elapsed = round(max(0.0, now - self._rec_started), 1) if self._recording else 0.0
            rec_remain = round(max(0.0, self._rec_deadline - now), 1) if self._recording else 0.0
            sw = self.switch_on()
            return {
                "ok": True,
                "serverVersion": SERVER_VERSION,
                "enabled": sw,
                "switchOn": sw,
                "allowAudioArg": self.allow_audio,
                "flagFile": AUDIO_FLAG_FILE,
                "flagFileExists": self.flag_path.is_file(),
                "recording": self._recording,
                "recordingSec": self._rec_sec if self._recording else 0.0,
                "recordingElapsedSec": rec_elapsed,
                "recordingRemainingSec": rec_remain,
                "stopRequested": bool(self._stop_requested) if self._recording else False,
                "hasLatest": bool(has_file),
                "latestBytes": int(size),
                "latestDurationSec": round(dur, 2),
                "latestTsMs": int(ts_ms),
                "latestAgoSec": (((int(now * 1000) - ts_ms) // 1000) if (has_file and ts_ms > 0) else -1),
                "latestFile": AUDIO_LATEST_FILE,
                "backend": getattr(self.backend, "name", "unknown"),
                "backendAvailable": bool(avail),
                "backendNote": note or "",
                "lastError": self._last_error,
                "lastResult": self._last_result,
                "limits": {
                    "defaultSec": AUDIO_DEFAULT_SEC,
                    "minSec": AUDIO_MIN_SEC,
                    "maxSec": AUDIO_MAX_SEC,
                    "sampleRate": AUDIO_SAMPLE_RATE,
                    "channels": AUDIO_CHANNELS,
                    "bitsPerSample": AUDIO_BITS,
                    "waitGraceSec": AUDIO_WAIT_GRACE_SEC,
                },
            }

    # ---- 녹음 시작 · 중지 ----
    def parse_sec(self, body):
        if not isinstance(body, dict):
            raise AudioError(400, "본문은 JSON 개체({...})여야 해요")
        if "sec" not in body or body.get("sec") is None:
            return AUDIO_DEFAULT_SEC
        raw = body.get("sec")
        if isinstance(raw, bool):
            raise AudioError(400, "sec 는 숫자(초)여야 해요. 예: {\"sec\": 10} (1~60초)")
        if isinstance(raw, str):
            try:
                raw = float(raw.strip())
            except Exception:
                raise AudioError(400, "sec 는 숫자(초)여야 해요. 예: {\"sec\": 10} (1~60초)")
        if not isinstance(raw, (int, float)):
            raise AudioError(400, "sec 는 숫자(초)여야 해요. 예: {\"sec\": 10} (1~60초)")
        sec = float(raw)
        if sec != sec or sec in (float("inf"), float("-inf")):
            raise AudioError(400, "sec 는 숫자(초)여야 해요. 예: {\"sec\": 10} (1~60초)")
        if sec < AUDIO_MIN_SEC or sec > AUDIO_MAX_SEC:
            raise AudioError(400, "sec 는 %.0f초부터 %.0f초 사이여야 해요 (받은 값: %s)" % (
                AUDIO_MIN_SEC, AUDIO_MAX_SEC, ("%g" % sec)))
        return sec

    def start(self, body, wait=False):
        """녹음 시작. wait=False 면 바로 돌아오고(accepted True → 202), wait=True 면 끝날 때까지 기다려 결과를 돌려준다."""
        with self.lock:
            if not self.switch_on():
                raise AudioError(403, AUDIO_OFF_MSG)
            sec = self.parse_sec(body)
            if self._recording:
                raise AudioError(409, AUDIO_BUSY_MSG)
            try:
                self.backend.start(sec)
            except AudioError as e:
                self._last_error = e.message
                raise
            except Exception as e:
                self._last_error = "녹음을 시작하지 못했어요 (%s)" % (e,)
                raise AudioError(503, "녹음을 시작하지 못했어요 (%s)" % (e,))
            now = self.clock()
            self._recording = True
            self._stop_requested = False
            self._rec_started = now
            self._rec_sec = sec
            self._rec_deadline = now + sec
            ev = threading.Event()
            self._stop_event = ev
            job = {"thread": None, "result": None, "sec": sec, "startedTsMs": int(now * 1000)}
            self._job = job
            t = threading.Thread(target=self._worker, args=(job, ev, sec), name="eyering-audio", daemon=True)
            job["thread"] = t
            t.start()
        log("오디오: 녹음 시작 — %.1f초 (backend %s)" % (sec, getattr(self.backend, "name", "?")))
        if wait:
            return self.wait_result(job, sec + AUDIO_WAIT_GRACE_SEC)
        return {
            "ok": True,
            "accepted": True,
            "recording": True,
            "sec": sec,
            "startedTsMs": int(now * 1000),
            "backend": getattr(self.backend, "name", "?"),
            "serverVersion": SERVER_VERSION,
            "note": "녹음 중이에요. GET /audio/status 로 확인하고, 끝나면 GET /audio/latest.wav 로 받으세요.",
        }

    def _worker(self, job, ev, sec):
        stopped_early = ev.wait(sec)
        data = None
        err = None
        try:
            data = self.backend.stop()
        except AudioError as e:
            err = e
        except Exception as e:
            err = AudioError(503, "녹음을 마무리하지 못했어요 (%s)" % (e,))
        finally:
            with self.lock:
                self._recording = False
                self._stop_event = None
        if err is not None:
            try:
                self.backend.cancel()
            except Exception:
                pass
            res = {"ok": False, "status": err.status, "error": err.message,
                   "tsMs": int(self.clock() * 1000), "stoppedEarly": bool(stopped_early), "requestedSec": sec}
            with self.lock:
                self._last_error = err.message
                self._last_result = res
                job["result"] = res
            log("오디오: 녹음 실패 — %s" % err.message)
            return
        ts_ms = int(self.clock() * 1000)
        try:
            info = parse_wav_info(data)
            if not data or info["dataBytes"] <= 0:
                raise ValueError("녹음된 소리가 비어 있어요")
            self._write_latest(data)
        except Exception as e:
            msg = "녹음 파일을 저장하지 못했어요 (%s)" % (e,)
            res = {"ok": False, "status": 503, "error": msg,
                   "tsMs": ts_ms, "stoppedEarly": bool(stopped_early), "requestedSec": sec}
            with self.lock:
                self._last_error = msg
                self._last_result = res
                job["result"] = res
            log("오디오: " + msg)
            return
        meta = {
            "tsMs": ts_ms,
            "bytes": len(data),
            "durationSec": info["durationSec"],
            "requestedSec": sec,
            "stoppedEarly": bool(stopped_early),
            "sampleRate": info["sampleRate"],
            "channels": info["channels"],
            "bitsPerSample": info["bitsPerSample"],
            "file": AUDIO_LATEST_FILE,
        }
        try:
            write_atomic(self.meta_path, json.dumps(meta, ensure_ascii=False).encode("utf-8"))
        except OSError:
            pass
        res = {"ok": True, "saved": True, "tsMs": ts_ms, "bytes": len(data),
               "durationSec": info["durationSec"], "requestedSec": sec,
               "stoppedEarly": bool(stopped_early), "file": AUDIO_LATEST_FILE,
               "sampleRate": info["sampleRate"], "channels": info["channels"],
               "bitsPerSample": info["bitsPerSample"]}
        with self.lock:
            self._meta = meta
            self._last_error = ""
            self._last_result = res
            job["result"] = res
        log("오디오: 녹음 저장 — %.1f초 · %d바이트 → %s%s" % (
            info["durationSec"], len(data), AUDIO_LATEST_FILE, " (중간 중지)" if stopped_early else ""))

    def wait_result(self, job, timeout):
        t = job.get("thread")
        if t is not None:
            t.join(timeout)
        res = job.get("result")
        if res is None:
            return {"ok": False, "status": 504, "error": "녹음이 아직 끝나지 않았어요. GET /audio/status 로 확인해 주세요."}
        if not res.get("ok"):
            return {"ok": False, "status": int(res.get("status", 503)), "error": res.get("error", "녹음을 마무리하지 못했어요")}
        out = {"ok": True, "saved": True, "recording": False, "hasLatest": True, "serverVersion": SERVER_VERSION}
        for k in ("tsMs", "bytes", "durationSec", "requestedSec", "stoppedEarly", "file", "sampleRate", "channels", "bitsPerSample"):
            if k in res:
                out[k] = res[k]
        return out

    def stop(self):
        """녹음 중인 것을 바로 멈추고 지금까지 녹음한 것을 저장한다."""
        with self.lock:
            if not self._recording or self._stop_event is None or self._job is None:
                raise AudioError(409, AUDIO_NOT_RECORDING_MSG)
            self._stop_requested = True
            ev = self._stop_event
            job = self._job
            ev.set()
        t = job.get("thread")
        if t is not None:
            t.join(5.0)
        res = job.get("result")
        if res is None:
            return {"ok": True, "stopped": False, "stopping": True, "recording": self.is_recording(),
                    "message": "멈추는 중이에요. 잠시 뒤 GET /audio/status 로 확인해 주세요.", "serverVersion": SERVER_VERSION}
        if not res.get("ok"):
            raise AudioError(int(res.get("status", 503)), res.get("error", "녹음을 멈추지 못했어요"))
        out = {"ok": True, "stopped": True, "stopping": False, "recording": False, "hasLatest": True,
               "serverVersion": SERVER_VERSION}
        for k in ("tsMs", "bytes", "durationSec", "requestedSec", "stoppedEarly", "file"):
            if k in res:
                out[k] = res[k]
        return out

    def shutdown(self):
        """서버를 끌 때 녹음 중이면 멈춰서 지금까지 녹음한 것을 저장한다."""
        with self.lock:
            job = self._job if self._recording else None
            ev = self._stop_event
            if ev is not None:
                ev.set()
        if job is not None and job.get("thread") is not None:
            try:
                job["thread"].join(5.0)
            except Exception:
                pass
        try:
            self.backend.cancel()
        except Exception:
            pass


# ──────────────────────────────────────────────────────────────
# 서버 상태 (토큰 · 연결 코드 · 카운터)
# ──────────────────────────────────────────────────────────────


class ServerState:
    def __init__(self, data_dir: Path, capacity: int, max_bytes: int, token: str, token_created: bool, pair_code: str,
                 screen_capturer=None, control=None, allow_control=False, audio=None, allow_audio=False):
        self.data_dir = data_dir
        self.ring = RingBuffer(data_dir, capacity)
        self.max_bytes = max_bytes
        self.lock = threading.RLock()
        self.token = token
        self.token_created = token_created
        self.pair_code = normalize_pair_code(pair_code)
        self.pair_display = pair_code
        self.pair_used = False
        self.pair_fail_count = 0
        self.uploads = 0
        self.started_at = time.time()
        self.screen = screen_capturer if screen_capturer is not None else ScreenCapturer()
        self.allow_control = bool(allow_control)
        if control is not None:
            self.control = control
        else:
            self.control = ControlManager(data_dir, allow_control=allow_control)
        self.allow_audio = bool(allow_audio)
        if audio is not None:
            self.audio = audio
        else:
            self.audio = AudioManager(data_dir, allow_audio=allow_audio)

    def rotate_token(self, new_token: str) -> bool:
        with self.lock:
            self.token = new_token
            try:
                write_atomic(self.data_dir / "token.txt", (new_token + "\n").encode("utf-8"))
                return True
            except OSError:
                return False

    def write_pair_file(self, text: str):
        """지금 연결 코드 상태를 pair_code.txt 에도 적어 둔다.
        (검은 창을 못 보는 혜정이가 파일을 읽어 사용자에게 코드를 말해 줄 수 있게)"""
        try:
            write_atomic(self.data_dir / "pair_code.txt", (text + "\n").encode("utf-8"))
        except OSError:
            pass


# ──────────────────────────────────────────────────────────────
# HTTP 요청 처리
# ──────────────────────────────────────────────────────────────


class EyeRingHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"      # 한 연결로 여러 요청을 처리(빠름). 모든 응답에 Content-Length 를 꼭 넣는다
    server_version = "EyeRingServer/" + SERVER_VERSION
    sys_version = ""

    # ── 기본 도우미 ──────────────────────────────────────────────

    def log_message(self, fmt, *args):      # 기본 접속 로그는 끈다(우리 문구만 보이게)
        pass

    def _send(self, code: int, body: bytes, content_type="text/plain; charset=utf-8", extra=None):
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        if extra:
            for k, v in extra.items():
                self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            try:
                self.wfile.write(body)
            except (BrokenPipeError, ConnectionResetError):
                pass

    def _json(self, code: int, obj: dict, extra=None):
        body = json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        self._send(code, body, "application/json; charset=utf-8", extra)

    def _text(self, code: int, text: str, extra=None):
        self._send(code, text.encode("utf-8"), "text/plain; charset=utf-8", extra)

    def _unauthorized(self):
        self._send(
            401,
            b"unauthorized\n",
            extra={"WWW-Authenticate": 'Bearer realm="EyeRing"'},
        )

    def _method_not_allowed(self, allow: str):
        self._text(405, "method not allowed\n", extra={"Allow": allow})

    # ── 본문 읽기 ────────────────────────────────────────────────

    def _read_body(self, limit: int):
        """요청 본문을 읽는다. limit 보다 크면 None(=413)."""
        te = (self.headers.get("Transfer-Encoding") or "").lower()
        if "chunked" in te:
            return self._read_chunked(limit)

        cl = self.headers.get("Content-Length")
        if cl is None:
            return b""
        try:
            n = int(cl)
        except ValueError:
            return b""
        if n < 0:
            return b""
        if n > limit:
            self.close_connection = True
            return None
        if n == 0:
            return b""
        data = self.rfile.read(n)
        return data if data is not None else b""

    def _read_chunked(self, limit: int):
        out = bytearray()
        while True:
            line = self.rfile.readline(1024)
            if not line:
                break
            try:
                size = int(line.split(b";", 1)[0].strip(), 16)
            except ValueError:
                self.close_connection = True
                return None
            if size == 0:
                # 끝: 마지막 빈 줄(이어지는 헤더는 없음)을 읽어 둔다
                while True:
                    trailer = self.rfile.readline(1024)
                    if trailer in (b"\r\n", b"\n", b""):
                        break
                break
            if len(out) + size > limit:
                self.close_connection = True
                return None
            chunk = self.rfile.read(size)
            out.extend(chunk)
            self.rfile.read(2)      # \r\n
        return bytes(out)

    # ── 인증 ─────────────────────────────────────────────────────

    def _authorized(self) -> bool:
        header = self.headers.get("Authorization")
        if not header:
            return False
        parts = header.strip().split(None, 1)
        if len(parts) != 2 or parts[0].lower() != "bearer":
            return False
        given = parts[1].strip().encode("utf-8")
        expected = self.server.state.token.encode("utf-8")
        return hmac.compare_digest(given, expected)

    # ── HTTP 메서드들 ────────────────────────────────────────────

    def do_GET(self):
        self._handle("GET")

    def do_HEAD(self):
        self._handle("HEAD")

    def do_POST(self):
        self._handle("POST")

    def do_PUT(self):
        self._handle("PUT")

    def do_DELETE(self):
        self._handle("DELETE")

    def _handle(self, method: str):
        try:
            self._dispatch(method)
        except Exception as e:                    # 어떤 예외도 서버를 죽이지 않는다
            log(f"요청 처리 오류: {e!r}")
            try:
                self._text(500, "internal error\n")
            except Exception:
                pass

    def _dispatch(self, method: str):
        u = urlsplit(self.path)
        path = u.path
        if len(path) > 1 and path.endswith("/"):
            path = path.rstrip("/")

        # 1) 인증 없이 여는 문 두 개: /health (확인용) · /pair (연결 코드)
        if path == "/health":
            if method not in ("GET", "HEAD"):
                return self._method_not_allowed("GET")
            return self._json(200, {"ok": True})

        if path == "/pair":
            if method != "POST":
                return self._method_not_allowed("POST")
            return self._handle_pair()

        # 2) POST 는 본문을 먼저 읽어 둔 뒤 인증을 본다(연결 상태가 깨끗하게 유지됨)
        if path == "/upload":
            if method != "POST":
                return self._method_not_allowed("POST")
            body = self._read_body(self.server.state.max_bytes)
            if body is None:
                return self._text(413, "too large\n", extra={"Connection": "close"})
            if not self._authorized():
                return self._unauthorized()
            return self._handle_upload(body)

        if path == "/token":
            if method != "POST":
                return self._method_not_allowed("POST")
            body = self._read_body(64 * 1024)
            if body is None:
                return self._text(413, "too large\n", extra={"Connection": "close"})
            if not self._authorized():
                return self._unauthorized()
            return self._handle_rotate_token(body)

        # 2-b) 제어 POST (/control/...) 도 본문을 먼저 읽고 인증을 본다 (연결 상태가 깨끗하게)
        if path in CONTROL_POST_PATHS:
            if method != "POST":
                return self._method_not_allowed("POST")
            body = self._read_body(CONTROL_BODY_LIMIT)
            if body is None:
                return self._text(413, "too large\n", extra={"Connection": "close"})
            if not self._authorized():
                return self._unauthorized()
            return self._handle_control_post(path, body)

        # 2-c) 마이크 녹음 POST (/audio/record · /audio/stop) 도 본문을 먼저 읽고 인증을 본다
        if path in AUDIO_POST_PATHS:
            if method != "POST":
                return self._method_not_allowed("POST")
            body = self._read_body(AUDIO_BODY_LIMIT)
            if body is None:
                return self._text(413, "too large\n", extra={"Connection": "close"})
            if not self._authorized():
                return self._unauthorized()
            return self._handle_audio_post(path, body)

        # 3) 나머지는 모두 Bearer 인증이 필요하다
        if not self._authorized():
            return self._unauthorized()

        if path == "/latest.jpg":
            if method not in ("GET", "HEAD"):
                return self._method_not_allowed("GET")
            return self._handle_latest()

        if path == "/frame":
            if method not in ("GET", "HEAD"):
                return self._method_not_allowed("GET")
            return self._handle_frame(parse_qs(u.query))

        if path == "/status":
            if method not in ("GET", "HEAD"):
                return self._method_not_allowed("GET")
            return self._handle_status()

        if path == "/screen.jpg":
            if method not in ("GET", "HEAD"):
                return self._method_not_allowed("GET")
            return self._handle_screen(parse_qs(u.query))

        if path == "/screen/info":
            if method not in ("GET", "HEAD"):
                return self._method_not_allowed("GET")
            return self._handle_screen_info()

        if path == "/control/status":
            if method not in ("GET", "HEAD"):
                return self._method_not_allowed("GET")
            return self._handle_control_status()

        if path == "/control/log":
            if method not in ("GET", "HEAD"):
                return self._method_not_allowed("GET")
            return self._handle_control_log()

        if path == "/audio/status":
            if method not in ("GET", "HEAD"):
                return self._method_not_allowed("GET")
            return self._handle_audio_status()

        if path == "/audio/latest.wav":
            if method not in ("GET", "HEAD"):
                return self._method_not_allowed("GET")
            return self._handle_audio_latest()

        return self._text(404, "not found\n")

    # ── POST /pair ───────────────────────────────────────────────

    def _handle_pair(self):
        st = self.server.state
        body = self._read_body(4096)
        if body is None:
            return self._text(413, "too large\n", extra={"Connection": "close"})

        with st.lock:
            if st.pair_used:
                return self._json(410, {"ok": False, "error": "pair code already used"})
            if st.pair_fail_count >= MAX_PAIR_FAILS:
                return self._json(429, {"ok": False, "error": "too many wrong codes — restart the server"})

            code = ""
            try:
                code = str(json.loads(body.decode("utf-8")).get("code", ""))
            except Exception:
                code = ""

            given = normalize_pair_code(code)
            if given and hmac.compare_digest(given, st.pair_code):
                st.pair_used = True
                st.write_pair_file("사용 완료 (다시 연결하려면 서버를 껐다 켜세요)")
                log("보조폰과 연결됐어요! (연결 코드는 이제 쓸 수 없어요)")
                return self._json(200, {"ok": True, "token": st.token})

            st.pair_fail_count += 1
            if st.pair_fail_count >= MAX_PAIR_FAILS:
                st.write_pair_file("잠김 — 코드를 %d번 틀렸어요. 서버를 껐다 켜세요" % MAX_PAIR_FAILS)
            log(f"연결 코드가 달라요 ({st.pair_fail_count}/{MAX_PAIR_FAILS})")
            return self._json(403, {"ok": False, "error": "bad code"})

    # ── POST /token (비밀 키 교체) ───────────────────────────────

    def _handle_rotate_token(self, body: bytes):
        st = self.server.state
        try:
            new_token = str(json.loads(body.decode("utf-8")).get("token", "")).strip()
        except Exception:
            new_token = ""
        if not TOKEN_PATTERN.match(new_token):
            return self._json(400, {"ok": False, "error": "token must be 16~256 chars of A-Z a-z 0-9 - _"})
        ok = st.rotate_token(new_token)
        if not ok:
            return self._json(500, {"ok": False, "error": "could not write token.txt"})
        log("비밀 키를 새것으로 바꿨어요 (token.txt 저장)")
        return self._json(200, {"ok": True})

    # ── POST /upload ─────────────────────────────────────────────

    def _handle_upload(self, body: bytes):
        st = self.server.state
        ctype_raw = self.headers.get("Content-Type") or ""
        ctype = ctype_raw.lower()

        jpeg = None
        if "multipart/form-data" in ctype:
            m = re.search(r'boundary\s*=\s*(?:"([^"]+)"|([^;\s]+))', ctype_raw)
            boundary = (m.group(1) or m.group(2)) if m else None
            if boundary:
                jpeg = extract_multipart_file(body, boundary)
        else:
            jpeg = body

        if not jpeg or len(jpeg) < 4:
            return self._text(400, "empty image\n")
        if not jpeg.startswith(b"\xff\xd8"):
            return self._text(400, "not a jpeg (body must start with FFD8)\n")

        ts_ms = int(time.time() * 1000)
        slot = st.ring.write(jpeg, ts_ms)

        with st.lock:
            st.uploads += 1

        status = st.ring.status()
        total_mb = round(status["totalBytes"] / (1024.0 * 1024.0), 1)

        log("받음 #%d  %d칸  %.1fKB  (보관 %d/%d장 · %.1fMB)" % (
            st.uploads, slot, len(jpeg) / 1024.0, status["count"], status["capacity"], total_mb))

        return self._json(200, {
            "ok": True,
            "slot": slot,
            "tsMs": ts_ms,
            "bytes": len(jpeg),
            "count": status["count"],
            "capacity": status["capacity"],
            "totalBytes": status["totalBytes"],
            "totalMB": total_mb,
        })

    # ── GET /latest.jpg ──────────────────────────────────────────

    def _handle_latest(self):
        frame = self.server.state.ring.latest()
        if frame is None:
            return self._text(404, "buffer is empty\n")
        return self._jpeg_response(frame)

    # ── GET /frame?ago=<초> | ?ts=<ms> ───────────────────────────

    def _handle_frame(self, query: dict):
        ts_text = (query.get("ts") or [None])[0]
        ago_text = (query.get("ago") or [None])[0]
        if ts_text is not None and ago_text is not None:
            return self._text(400, "use only one of: ago, ts\n")

        ring = self.server.state.ring
        if ts_text is not None:
            try:
                ts = int(str(ts_text).strip())
            except ValueError:
                ts = -1
            if ts <= 0:
                return self._text(400, "ts must be epoch milliseconds (positive integer)\n")
            frame = ring.nearest(ts)
        elif ago_text is not None:
            try:
                ago = int(str(ago_text).strip())
            except ValueError:
                ago = -1
            if ago < 0 or ago > MAX_AGO_SEC:
                return self._text(400, "ago must be 0..%d seconds\n" % MAX_AGO_SEC)
            target = int(time.time() * 1000) - ago * 1000
            frame = ring.nearest(target)
        else:
            return self._text(400, "query needed: ?ago=600 or ?ts=1798440000000\n")

        if frame is None:
            return self._text(404, "buffer is empty\n")
        return self._jpeg_response(frame)

    def _jpeg_response(self, frame):
        data, ts_ms, slot = frame
        age_sec = max(0, (int(time.time() * 1000) - ts_ms) // 1000)
        self._send(
            200,
            data,
            "image/jpeg",
            extra={
                "X-Frame-Slot": str(slot),
                "X-Frame-Ts": str(ts_ms),
                "X-Frame-Age-Sec": str(age_sec),
            },
        )

    # ── GET /screen.jpg?monitor=1|2|all ──────────────────────────

    def _handle_screen(self, query: dict):
        monitor_raw = (query.get("monitor") or ["1"])[0]
        monitor = parse_monitor_spec(monitor_raw)
        if monitor is None:
            return self._json(400, {"ok": False, "error": "monitor 는 1(주 모니터 · 기본), 2(두 번째 모니터), all(전체 화면) 중 하나예요"})
        try:
            jpeg = self.server.state.screen.capture(monitor)
        except ScreenCaptureError as e:
            log("화면 캡처 실패(%d): %s%s" % (e.status, e.message, (" — " + e.detail) if e.detail else ""))
            obj = {"ok": False, "error": e.message}
            if e.detail:
                obj["detail"] = e.detail
            return self._json(e.status, obj)
        except Exception as e:                     # 어떤 오류도 서버를 죽이지 않는다
            log("화면 캡처 오류: %r" % (e,))
            return self._json(503, {"ok": False, "error": "화면을 캡처하지 못했어요 (%s)" % e})
        if not jpeg:
            return self._json(503, {"ok": False, "error": "화면 캡처 결과가 비어 있어요"})
        ts_ms = int(time.time() * 1000)
        extra = {
            "X-Screen-Monitor": str(monitor),
            "X-Screen-Ts": str(ts_ms),
            "X-Screen-Bytes": str(len(jpeg)),
        }
        extra.update(self._screen_geometry_headers(monitor, jpeg))
        self._send(200, jpeg, "image/jpeg", extra=extra)

    def _screen_geometry_headers(self, monitor, jpeg: bytes):
        """그림 크기와 그 그림이 화면의 어디인지 알려 주는 머리글 (제어 좌표 바꾸기용).
        윈도우가 아니거나 정보를 못 읽으면 조용히 빠진다."""
        try:
            iw, ih = jpeg_dimensions(jpeg)
            if iw <= 0 or ih <= 0:
                return {}
            geo = self.server.state.control.backend.screen_geometry()
            if monitor == "all":
                area = geo["virtual"]
            else:
                area = geo["monitors"][int(monitor) - 1]
            return {
                "X-Screen-Image-W": str(iw),
                "X-Screen-Image-H": str(ih),
                "X-Screen-Origin-X": str(area["left"]),
                "X-Screen-Origin-Y": str(area["top"]),
                "X-Screen-Phys-W": str(area["width"]),
                "X-Screen-Phys-H": str(area["height"]),
                "X-Screen-Capture-W": str(area["capture"]["width"]),
                "X-Screen-Capture-H": str(area["capture"]["height"]),
            }
        except Exception:
            return {}

    # ── GET /screen/info ────────

    def _handle_screen_info(self):
        st = self.server.state
        ctl = st.control
        try:
            geo = ctl.backend.screen_geometry()
        except ControlError as e:
            log("화면 정보 실패(%d): %s" % (e.status, e.message))
            obj = {"ok": False, "error": e.message}
            if e.detail:
                obj["detail"] = e.detail
            return self._json(e.status, obj)
        except Exception as e:
            log("화면 정보 오류: %r" % (e,))
            return self._json(503, {"ok": False, "error": "화면 좌표 정보를 읽지 못했어요 (%s)" % e})
        cursor = None
        try:
            cx, cy = ctl.backend.cursor()
            cursor = {"x": int(cx), "y": int(cy)}
        except Exception:
            cursor = None
        self._json(200, {
            "ok": True,
            "serverVersion": SERVER_VERSION,
            "captureMaxWidth": geo.get("maxWidth", SCREEN_MAX_WIDTH),
            "virtual": geo["virtual"],
            "monitors": geo["monitors"],
            "cursor": cursor,
            "control": ctl.brief_state(),
            "note": "x·y 는 /screen.jpg?monitor=N 그림의 픽셀 좌표(기본) · space:'screen' 이면 여기 left·top 기준 물리 좌표 · dx·dy 는 상대 이동",
        })

    # ── GET /control/status · /control/log ─────────────────────────

    def _handle_control_status(self):
        try:
            obj = self.server.state.control.status()
        except Exception as e:
            return self._json(503, {"ok": False, "error": "제어 상태를 읽지 못했어요 (%s)" % e})
        return self._json(200, obj)

    def _handle_control_log(self):
        ctl = self.server.state.control
        try:
            entries = ctl.recent_log()
        except Exception as e:
            return self._json(503, {"ok": False, "error": "제어 기록을 읽지 못했어요 (%s)" % e})
        return self._json(200, {
            "ok": True,
            "serverVersion": SERVER_VERSION,
            "windowSec": ctl.log_window_sec,
            "entries": entries,
        })

    # ── POST /control/move · click · scroll · type · key · drag · keyhold · pause · resume ──

    def _handle_control_post(self, path: str, body: bytes):
        st = self.server.state
        ctl = st.control
        if path in ("/control/pause", "/pause"):
            ctl.pause()
            log("제어 일시정지 (POST %s) — 다시 켜려면 /control/resume 또는 control_on.bat" % path)
            return self._json(200, {"ok": True, "paused": True, "enabled": ctl.is_enabled()})
        if path == "/control/resume":
            ctl.resume()
            log("제어 일시정지 풀기 (POST /control/resume)")
            return self._json(200, {"ok": True, "paused": False, "enabled": ctl.is_enabled()})
        action = path.rsplit("/", 1)[-1]
        if action not in CONTROL_ACTION_NAMES:
            return self._text(404, "not found\n")
        try:
            obj = json.loads(body.decode("utf-8")) if body.strip() else {}
        except Exception:
            return self._json(400, {"ok": False, "error": "본문이 JSON 이 아니에요. 예: {\"x\": 640, \"y\": 360}"})
        if not isinstance(obj, dict):
            return self._json(400, {"ok": False, "error": "본문은 JSON 개체({...})여야 해요"})
        try:
            result = ctl.perform(action, obj)
        except ControlError as e:
            log("제어 거부(%d · %s): %s" % (e.status, action, e.message))
            out = {"ok": False, "error": e.message}
            if e.detail:
                out["detail"] = e.detail
            return self._json(e.status, out)
        return self._json(200, result)

    # ── GET /audio/status · GET /audio/latest.wav · POST /audio/record · /audio/stop ──

    def _audio_error(self, e: AudioError):
        obj = {"ok": False, "error": e.message}
        if e.detail:
            obj["detail"] = e.detail
        return self._json(e.status, obj)

    def _handle_audio_status(self):
        try:
            obj = self.server.state.audio.status()
        except Exception as e:
            return self._json(503, {"ok": False, "error": "녹음 상태를 읽지 못했어요 (%s)" % (e,)})
        return self._json(200, obj)

    def _handle_audio_latest(self):
        aud = self.server.state.audio
        path = aud.latest_path
        try:
            data = path.read_bytes() if path.is_file() else b""
        except OSError:
            data = b""
        if not data:
            return self._json(404, {"ok": False, "error": "아직 저장된 녹음이 없어요. 먼저 POST /audio/record 로 녹음해 주세요."})
        if len(data) < 44 or data[:4] != b"RIFF" or data[8:12] != b"WAVE":
            return self._json(503, {"ok": False, "error": "저장된 녹음 파일이 올바른 WAV 가 아니에요"})
        meta = aud.latest_meta()
        ts_ms = int(meta.get("tsMs", 0) or 0)
        dur = float(meta.get("durationSec", 0.0) or 0.0)
        if dur <= 0:
            try:
                dur = float(parse_wav_info(data)["durationSec"])
            except Exception:
                dur = 0.0
        extra = {
            "X-Audio-Ts": str(ts_ms),
            "X-Audio-Bytes": str(len(data)),
            "X-Audio-Duration-Ms": str(int(round(dur * 1000))),
            "Content-Disposition": 'inline; filename="%s"' % AUDIO_LATEST_FILE,
        }
        self._send(200, data, "audio/wav", extra=extra)

    def _handle_audio_post(self, path: str, body: bytes):
        aud = self.server.state.audio
        if path == "/audio/stop":
            try:
                out = aud.stop()
            except AudioError as e:
                log("오디오 거부(%d · stop): %s" % (e.status, e.message))
                return self._audio_error(e)
            return self._json(200, out)

        # POST /audio/record
        obj = {}
        if body.strip():
            try:
                obj = json.loads(body.decode("utf-8"))
            except Exception:
                return self._json(400, {"ok": False, "error": "본문이 JSON 이 아니에요. 예: {\"sec\": 10}"})
            if not isinstance(obj, dict):
                return self._json(400, {"ok": False, "error": "본문은 JSON 개체({...})여야 해요"})
        wait_raw = obj.get("wait", False)
        wait = (wait_raw is True or wait_raw == 1
                or (isinstance(wait_raw, str) and wait_raw.strip().lower() in ("1", "true", "yes", "on")))
        try:
            out = aud.start(obj, wait=wait)
        except AudioError as e:
            log("오디오 거부(%d · record): %s" % (e.status, e.message))
            return self._audio_error(e)
        if not out.get("ok"):
            return self._json(int(out.get("status", 503)), out)
        return self._json(202 if out.get("accepted") else 200, out)

    # ── GET /status ──────────────────────────────────────────────

    def _handle_status(self):
        st = self.server.state
        ring_status = st.ring.status()
        now_ms = int(time.time() * 1000)
        newest = ring_status["newestTsMs"]
        total_mb = round(ring_status["totalBytes"] / (1024.0 * 1024.0), 1)
        self._json(200, {
            "app": APP_NAME,
            "apiVersion": API_VERSION,
            "serverVersion": SERVER_VERSION,
            "mode": "push",
            "screenCapture": True,
            "audioCapture": True,
            "nowMs": now_ms,
            "capacity": ring_status["capacity"],
            "count": ring_status["count"],
            "nextSlot": ring_status["nextSlot"],
            "oldestTsMs": ring_status["oldestTsMs"],
            "newestTsMs": newest,
            "totalBytes": ring_status["totalBytes"],
            "totalMB": total_mb,
            "lastUploadAgeSec": ((now_ms - newest) // 1000) if newest > 0 else -1,
            "uploads": st.uploads,
            "uptimeSec": int(time.time() - st.started_at),
        })


class EyeRingServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


# ──────────────────────────────────────────────────────────────
# 시작
# ──────────────────────────────────────────────────────────────


def check_something_listening(host: str, port: int):
    """아무도 안 듣고 있으면 None. EyeRing 서버가 이미 있으면 'eyering', 다른 게 있으면 'other'."""
    try:
        with socket.create_connection((host, port), timeout=1.0):
            pass
    except OSError:
        return None
    # /health 에 물어보자
    try:
        url = "http://%s:%d/health" % (host, port)
        with urllib.request.urlopen(url, timeout=2) as resp:
            if resp.status == 200 and b'"ok"' in resp.read(200):
                return "eyering"
    except Exception:
        pass
    return "other"


def print_banner(host: str, port: int, state: ServerState):
    line = "=" * 62
    print("", flush=True)
    print(line, flush=True)
    print("   EyeRing 노트북 서버가 켜졌어요!", flush=True)
    print(line, flush=True)
    print("  주소      : http://%s:%d   (Tailscale Funnel 이 여기로 연결)" % (host, port), flush=True)
    print("  저장 위치 : %s   (1시간 = %d칸)" % (state.ring.dir, state.ring.capacity), flush=True)
    print("  화면 캡처 : GET /screen.jpg?monitor=1|2|all (비밀 키 필요 · 윈도우 전용)", flush=True)
    ctl = state.control
    if ctl.is_enabled():
        how = "--allow-control" if ctl.allow_control else CONTROL_FLAG_FILE
        ctrl_text = "켜짐 (%s)" % how
    elif ctl.is_paused():
        ctrl_text = "일시정지 — control_on.bat 두 번 누르기 또는 POST /control/resume"
    else:
        ctrl_text = "꺼짐 (기본) — 켜려면 control_on.bat 두 번 누르기 또는 --allow-control"
    print("  마우스·키보드 제어 : %s" % ctrl_text, flush=True)
    print("  제어 주소 : GET /screen/info · GET /control/status · POST /control/move|click|scroll|type|key|drag|keyhold", flush=True)
    print("  드래그    : POST /control/drag {\"from\":{\"x\":200,\"y\":400},\"to\":{\"x\":600,\"y\":400},\"monitor\":2,\"modifiers\":[\"shift\"]}", flush=True)
    print("  화면 이동 : POST /control/drag ... \"modifiers\":[\"space\"]  (스페이스바 꾹 누른 채 끌기 — DroPai 어노테이션 화면 이동 · v1.4.1)", flush=True)
    print("  안전장치  : POST /control/pause (즉시 정지) · 1분에 %d번 · 연속 %d번 하면 자동 정지 · 1분 기록만 보관" % (
        ctl.max_calls_per_minute, ctl.max_steps), flush=True)
    aud = state.audio
    if aud.switch_on():
        ahow = "--allow-audio" if aud.allow_audio else AUDIO_FLAG_FILE
        audio_text = "켜짐 (%s)" % ahow
    else:
        audio_text = "꺼짐 (기본) — 켜려면 audio_on.bat 두 번 누르기 또는 --allow-audio"
    print("  마이크 녹음 : %s" % audio_text, flush=True)
    print("  녹음 주소 : GET /audio/status · POST /audio/record {\"sec\":10} · POST /audio/stop · GET /audio/latest.wav (1~60초 · 마지막 녹음 %s)" % AUDIO_LATEST_FILE, flush=True)
    print("  비밀 키   : 이 폴더의 token.txt 에 있어요", flush=True)
    if state.token_created:
        print("              (처음 시작이라 새 비밀 키를 무작위로 만들어 저장했어요)", flush=True)
    print("", flush=True)
    print("  ★ 연결 코드 : %s" % state.pair_display, flush=True)
    print("     → 보조폰 EyeRing 앱의 '연결 코드' 칸에 딱 한 번만 적으세요.", flush=True)
    print("     → 한 번 쓰면 없어지고, 서버를 새로 켤 때마다 새 코드가 나와요.", flush=True)
    print("-" * 62, flush=True)
    print("  * 이 검은 창을 닫으면 서버가 꺼져요. 작게 내려 두고 쓰세요.", flush=True)
    print("  * 보조폰에서 사진이 올 때마다 아래에 '받음' 줄이 올라와요.", flush=True)
    print("  * 끄려면 이 창에서 Ctrl+C 를 누르거나 창을 닫으면 돼요.", flush=True)
    print(line, flush=True)
    print("", flush=True)


def main(argv=None) -> int:
    _fix_console_encoding()
    enable_dpi_awareness()      # 배율 다른 모니터에서도 캡처·클릭 좌표가 물리 픽셀로 맞게 (윈도우만)
    here = Path(__file__).resolve().parent

    parser = argparse.ArgumentParser(description="EyeRing v1.5-audio 노트북 수신 · 화면 캡처 · 마우스/키보드 제어 · 마이크 녹음 서버")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--data-dir", default=str(here), help="frames/, index.json, token.txt, control_on.txt, audio_on.txt, latest_audio.wav 를 둘 폴더")
    parser.add_argument("--capacity", type=int, default=3600, help="링 버퍼 칸 수 (1초 간격이면 3600 = 1시간)")
    parser.add_argument("--max-bytes", type=int, default=4 * 1024 * 1024, help="사진 한 장 최대 크기(바이트)")
    parser.add_argument("--pair-code", default=None, help="연결 코드 직접 지정(시험용). 없으면 무작위 8자리")
    parser.add_argument("--allow-control", action="store_true", help="마우스·키보드 제어를 이번 실행에서 허용 (기본은 꺼짐 · control_on.txt 로도 켜짐)")
    parser.add_argument("--allow-audio", action="store_true", help="마이크 녹음을 이번 실행에서 허용 (기본은 꺼짐 · audio_on.txt 로도 켜짐)")
    args = parser.parse_args(argv)

    data_dir = Path(args.data_dir).resolve()
    data_dir.mkdir(parents=True, exist_ok=True)

    if args.capacity < 1:
        print("capacity 는 1 이상이어야 해요", file=sys.stderr)
        return 2

    # 같은 포트에 이미 뭐가 떠 있나?
    existing = check_something_listening(args.host, args.port)
    if existing == "eyering":
        print("", flush=True)
        print("  EyeRing 서버가 이미 켜져 있어요! (검은 창이 두 개면 하나만 남기세요)", flush=True)
        print("  새로 켜려면 먼저 켜져 있는 EyeRing 창을 닫아 주세요.", flush=True)
        return 1
    if existing == "other":
        print("", flush=True)
        print("  포트 %d 를 다른 프로그램이 쓰고 있어요." % args.port, flush=True)
        print("  (지난 밤 USB 로 연결할 때 쓴 adb 가 남아 있거나, 다른 서버일 수 있어요)", flush=True)
        print("  노트북을 한 번 껐다 켜고 다시 눌러 보세요. 그래도 안 되면 알려 주세요.", flush=True)
        return 1

    token, token_created = load_or_create_token(data_dir)
    pair_code = args.pair_code if args.pair_code else make_pair_code()
    state = ServerState(data_dir, args.capacity, args.max_bytes, token, token_created, pair_code,
                        allow_control=args.allow_control, allow_audio=args.allow_audio)

    try:
        server = EyeRingServer((args.host, args.port), EyeRingHandler)
    except OSError as e:
        print("", flush=True)
        print("  서버를 열지 못했어요: %s" % e, flush=True)
        print("  포트 %d 를 다른 프로그램이 쓰고 있을 수 있어요. 노트북을 껐다 켜 보세요." % args.port, flush=True)
        return 1
    server.state = state
    state.write_pair_file(state.pair_display)

    print_banner(args.host, args.port, state)

    try:
        server.serve_forever(poll_interval=0.5)
    except KeyboardInterrupt:
        print("", flush=True)
        print("  서버를 끕니다. 안녕히!", flush=True)
    finally:
        try:
            state.control.release_all_held()      # keyhold 로 꾹 누른 보조키가 남지 않게
        except Exception:
            pass
        try:
            state.audio.shutdown()                # 녹음 중이면 멈춰서 저장하고 마이크를 닫는다
        except Exception:
            pass
        try:
            server.server_close()
        except Exception:
            pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
