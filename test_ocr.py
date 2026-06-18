"""
OCR APIの動作確認テストスクリプト
使い方: python3 test_ocr.py <名刺画像ファイルパス>
"""
import sys
import json
import requests

API_URL = "http://localhost:8000"


def test_health():
    resp = requests.get(f"{API_URL}/health")
    print("=== Health Check ===")
    print(json.dumps(resp.json(), ensure_ascii=False, indent=2))
    print()


def test_ocr(image_path: str, side: str = "front"):
    print(f"=== OCR Test: {image_path} (side={side}) ===")
    with open(image_path, "rb") as f:
        files = {"file": (image_path, f, "image/jpeg")}
        params = {"side": side}
        resp = requests.post(f"{API_URL}/api/ocr", files=files, params=params)

    if resp.status_code == 200:
        result = resp.json()
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"Error {resp.status_code}: {resp.text}")


if __name__ == "__main__":
    test_health()
    if len(sys.argv) > 1:
        image_path = sys.argv[1]
        side = sys.argv[2] if len(sys.argv) > 2 else "front"
        test_ocr(image_path, side)
    else:
        print("使い方: python3 test_ocr.py <名刺画像パス> [front|back]")
