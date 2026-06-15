#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
pc_qr_http_server.py

电脑上位机二维码解码服务：
- 电脑运行这个 Python；
- 小车到 QR_POINT 后原地转 20 秒，并把摄像头 JPEG 照片 POST 到 http://电脑IP:8899/qr；
- 电脑使用 ZBar/pyzbar 优先解码，失败再用 OpenCV QRCodeDetector；
- 解码结果通过 HTTP JSON 返回给小车；
- 小车转满 20 秒后采用电脑识别结果；没有结果则默认方向。

电脑依赖：
    pip install opencv-python pyzbar numpy

Windows 如果 pyzbar 报 zbar DLL 问题：
    方案1：pip install pyzbar 后按报错安装 zbar DLL；
    方案2：先用 OpenCV fallback，也能跑，但 ZBar 效果更好。
"""

from __future__ import annotations

import json
import os
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Tuple

import cv2
import numpy as np

try:
    from pyzbar.pyzbar import decode as zbar_decode
    from pyzbar.pyzbar import ZBarSymbol
    PYZBAR_OK = True
    PYZBAR_ERR = ""
except Exception as e:
    zbar_decode = None
    ZBarSymbol = None
    PYZBAR_OK = False
    PYZBAR_ERR = str(e)


HOST = "0.0.0.0"
PORT = 8899
DEBUG_DIR = "pc_qr_debug"
SAVE_LAST_FRAME = True

os.makedirs(DEBUG_DIR, exist_ok=True)

cv_detector = cv2.QRCodeDetector()
last_text = ""
last_method = ""
last_decode_time = 0.0
frame_count = 0


def decode_zbar(img: np.ndarray) -> Tuple[str, str]:
    if not PYZBAR_OK:
        return "", ""
    try:
        results = zbar_decode(img, symbols=[ZBarSymbol.QRCODE])
        if results:
            data = results[0].data
            if isinstance(data, bytes):
                text = data.decode("utf-8", errors="ignore").strip()
            else:
                text = str(data).strip()
            if text:
                return text, "zbar"
    except Exception:
        pass
    return "", ""


def decode_opencv(img: np.ndarray) -> Tuple[str, str]:
    try:
        data, _, _ = cv_detector.detectAndDecode(img)
        if data:
            return str(data).strip(), "opencv"
    except Exception:
        pass

    try:
        if hasattr(cv_detector, "detectAndDecodeMulti"):
            ok, decoded_info, _, _ = cv_detector.detectAndDecodeMulti(img)
            if ok and decoded_info:
                for data in decoded_info:
                    if data:
                        return str(data).strip(), "opencv_multi"
    except Exception:
        pass

    return "", ""


def decode_candidates(frame: np.ndarray) -> Tuple[str, str]:
    h, w = frame.shape[:2]
    candidates = [("full", frame)]

    # 中心裁剪，减少背景干扰。二维码一般在中间。
    for ratio in [0.95, 0.85, 0.70, 0.55]:
        x1 = int(w * (1.0 - ratio) / 2.0)
        x2 = int(w * (1.0 + ratio) / 2.0)
        y1 = int(h * (1.0 - ratio) / 2.0)
        y2 = int(h * (1.0 + ratio) / 2.0)
        crop = frame[y1:y2, x1:x2]
        if crop.size > 0:
            candidates.append((f"center_{int(ratio * 100)}", crop))

    expanded = []
    for name, img in candidates:
        expanded.append((name, img))
        for scale in [1.5, 2.0, 2.8]:
            try:
                big = cv2.resize(img, None, fx=scale, fy=scale, interpolation=cv2.INTER_LINEAR)
                expanded.append((f"{name}_x{scale}", big))
            except Exception:
                pass

        try:
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            expanded.append((f"{name}_gray", gray))

            clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(gray)
            expanded.append((f"{name}_clahe", clahe))

            _, otsu = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            expanded.append((f"{name}_otsu", otsu))
            expanded.append((f"{name}_otsu_inv", cv2.bitwise_not(otsu)))
        except Exception:
            pass

    for name, img in expanded:
        text, method = decode_zbar(img)
        if text:
            return text, f"{method}:{name}"

        text, method = decode_opencv(img)
        if text:
            return text, f"{method}:{name}"

    return "", ""


class QRHandler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        return

    def do_GET(self):
        if self.path.startswith("/status"):
            payload = {
                "ok": True,
                "pyzbar": PYZBAR_OK,
                "pyzbar_error": PYZBAR_ERR,
                "last_text": last_text,
                "last_method": last_method,
                "last_decode_time": last_decode_time,
                "frame_count": frame_count,
            }
            self.send_json(payload)
            return
        self.send_json({"ok": True, "usage": "POST JPEG bytes to /qr"})

    def do_POST(self):
        global last_text, last_method, last_decode_time, frame_count

        if not self.path.startswith("/qr"):
            self.send_json({"decoded": False, "text": "", "method": "bad_path"}, status=404)
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))
            data = self.rfile.read(length)
            if not data:
                self.send_json({"decoded": False, "text": "", "method": "empty_body"})
                return

            arr = np.frombuffer(data, dtype=np.uint8)
            frame = cv2.imdecode(arr, cv2.IMREAD_COLOR)
            if frame is None:
                self.send_json({"decoded": False, "text": "", "method": "jpeg_decode_failed"})
                return

            frame_count += 1

            if SAVE_LAST_FRAME:
                cv2.imwrite(os.path.join(DEBUG_DIR, "last_frame.jpg"), frame)

            started = time.time()
            text, method = decode_candidates(frame)
            cost_ms = round((time.time() - started) * 1000.0, 1)

            if text:
                last_text = text
                last_method = method
                last_decode_time = time.time()
                print(f"[PC_QR] DECODED text=[{text}] method={method} cost={cost_ms}ms shape={frame.shape}", flush=True)
                self.send_json({
                    "decoded": True,
                    "text": text,
                    "method": method,
                    "cost_ms": cost_ms,
                    "frame_count": frame_count,
                })
                return

            if frame_count % 10 == 0:
                print(f"[PC_QR] no decode, frame_count={frame_count}, shape={frame.shape}", flush=True)

            self.send_json({
                "decoded": False,
                "text": "",
                "method": "none",
                "cost_ms": cost_ms,
                "frame_count": frame_count,
            })
        except Exception as e:
            self.send_json({"decoded": False, "text": "", "method": "exception", "error": str(e)}, status=500)

    def send_json(self, payload, status=200):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def main():
    print("=" * 70)
    print(f"PC QR HTTP server listening: http://{HOST}:{PORT}/qr")
    print(f"pyzbar={PYZBAR_OK}, err={PYZBAR_ERR}")
    print("Robot should POST JPEG frames to: http://<THIS_PC_IP>:8899/qr")
    print("Debug last frame:", os.path.abspath(os.path.join(DEBUG_DIR, "last_frame.jpg")))
    print("=" * 70, flush=True)

    server = ThreadingHTTPServer((HOST, PORT), QRHandler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n[PC_QR] stopped.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
