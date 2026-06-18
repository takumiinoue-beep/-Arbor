"""
名刺OCR API - Gemini Vision APIを使って名刺画像から情報を抽出する
"""
import os
import base64
import json
from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import Optional
from google import genai
from google.genai import types
from PIL import Image
import io

app = FastAPI(title="名刺OCR API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")

app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/")
def index():
    return FileResponse("static/index.html")

OCR_PROMPT = """この名刺画像から情報を抽出し、JSON形式で返してください。

以下のフィールドを抽出してください：
- name: 氏名（フルネーム）
- name_kana: 氏名のフリガナ（記載があれば。なければ推定してカタカナで）
- company: 会社名・組織名
- department: 部署名
- title: 役職
- phones: 電話番号のリスト（複数可）
- emails: メールアドレスのリスト（複数可）
- address: 住所（郵便番号含む）
- website: WebサイトURL

注意：
- 情報がない項目はnullにしてください
- phones・emailsは配列形式で返してください
- JSON以外のテキストは含めないでください
- 日本語・英語どちらの名刺にも対応してください

出力形式：
{
  "name": "山田 太郎",
  "name_kana": "ヤマダ タロウ",
  "company": "株式会社サンプル",
  "department": "営業部",
  "title": "部長",
  "phones": ["03-1234-5678", "090-1234-5678"],
  "emails": ["yamada@example.com"],
  "address": "〒100-0001 東京都千代田区千代田1-1",
  "website": "https://www.example.com"
}"""


class OcrResult(BaseModel):
    name: Optional[str] = None
    name_kana: Optional[str] = None
    company: Optional[str] = None
    department: Optional[str] = None
    title: Optional[str] = None
    phones: list[str] = []
    emails: list[str] = []
    address: Optional[str] = None
    website: Optional[str] = None


class OcrResponse(BaseModel):
    success: bool
    data: Optional[OcrResult] = None
    raw_text: Optional[str] = None
    error: Optional[str] = None


@app.get("/health")
def health():
    api_key_set = bool(GEMINI_API_KEY)
    return {"status": "ok", "gemini_api_key_configured": api_key_set}


@app.post("/api/ocr", response_model=OcrResponse)
async def ocr_business_card(
    file: UploadFile = File(...),
    side: str = "front",  # "front" or "back"
):
    """
    名刺画像をアップロードしてOCRを実行する。
    - file: 名刺画像（JPEG/PNG/WebP）
    - side: "front"（表面）または "back"（裏面）
    """
    if not GEMINI_API_KEY:
        raise HTTPException(
            status_code=500,
            detail="GEMINI_API_KEY が設定されていません。環境変数に設定してください。",
        )

    # ファイル形式チェック
    allowed_types = {"image/jpeg", "image/png", "image/webp", "image/gif"}
    if file.content_type not in allowed_types:
        raise HTTPException(
            status_code=400,
            detail=f"対応していないファイル形式です: {file.content_type}。JPEG/PNG/WebP を使用してください。",
        )

    # ファイルサイズチェック（3MB以内）
    contents = await file.read()
    if len(contents) > 3 * 1024 * 1024:
        raise HTTPException(
            status_code=400,
            detail="ファイルサイズが3MBを超えています。",
        )

    try:
        # 画像をPillowで読み込み（前処理）
        image = Image.open(io.BytesIO(contents))

        # Gemini APIに送信
        client = genai.Client(api_key=GEMINI_API_KEY)
        prompt = OCR_PROMPT
        if side == "back":
            prompt = "これは名刺の裏面です。\n\n" + OCR_PROMPT

        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=[prompt, image],
        )
        raw_text = response.text.strip()

        # JSONを抽出（コードブロックで囲まれている場合に対応）
        json_text = raw_text
        if "```json" in raw_text:
            json_text = raw_text.split("```json")[1].split("```")[0].strip()
        elif "```" in raw_text:
            json_text = raw_text.split("```")[1].split("```")[0].strip()

        parsed = json.loads(json_text)

        result = OcrResult(
            name=parsed.get("name"),
            name_kana=parsed.get("name_kana"),
            company=parsed.get("company"),
            department=parsed.get("department"),
            title=parsed.get("title"),
            phones=parsed.get("phones") or [],
            emails=parsed.get("emails") or [],
            address=parsed.get("address"),
            website=parsed.get("website"),
        )

        return OcrResponse(success=True, data=result, raw_text=raw_text)

    except json.JSONDecodeError as e:
        return OcrResponse(
            success=False,
            raw_text=raw_text,
            error=f"JSONパースエラー: {str(e)}。生テキスト: {raw_text[:200]}",
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"OCR処理エラー: {str(e)}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("ocr:app", host="0.0.0.0", port=8000, reload=True)
