# 名刺OCR API

## セットアップ

### 1. Gemini APIキーを取得
[Google AI Studio](https://aistudio.google.com/apikey) でAPIキーを発行する。

### 2. 環境変数を設定
```bash
export GEMINI_API_KEY="your_api_key_here"
```

### 3. 起動
```bash
cd backend
python3 ocr.py
```

サーバーが `http://localhost:8000` で起動する。

## API一覧

### GET /health
APIの稼働状況とGemini APIキーの設定確認。

### POST /api/ocr
名刺画像をOCRして情報を抽出する。

**リクエスト:**
- `file`: 名刺画像（JPEG/PNG/WebP、3MB以内）
- `side`: `front`（表面・デフォルト）または `back`（裏面）

**レスポンス:**
```json
{
  "success": true,
  "data": {
    "name": "山田 太郎",
    "name_kana": "ヤマダ タロウ",
    "company": "株式会社サンプル",
    "department": "営業部",
    "title": "部長",
    "phones": ["03-1234-5678"],
    "emails": ["yamada@example.com"],
    "address": "〒100-0001 東京都千代田区千代田1-1",
    "website": "https://www.example.com"
  },
  "raw_text": "...",
  "error": null
}
```

## テスト
```bash
# 動作確認
python3 test_ocr.py

# 名刺画像でテスト
python3 test_ocr.py /path/to/meishi.jpg
python3 test_ocr.py /path/to/meishi.jpg back  # 裏面
```

## Swagger UI
起動後に http://localhost:8000/docs でインタラクティブにAPIを試せる。
