from fastapi import FastAPI, File, UploadFile
import whisper
import tempfile
import os

app = FastAPI()

# Whisperモデル読み込み
model = whisper.load_model("base")

# 不要語定義
JA_FILLERS = [
    "えー", "あのー", "えっと", "そのー",
    "まあ", "なんか", "というか",
    "ここいらない", "関係ないけど", "ようやく"
]

EN_FILLERS = [
    "uh", "um", "you know", "like", "i mean"
]

# 日本語整形
def clean_japanese(text: str) -> str:
    for w in JA_FILLERS:
        text = text.replace(w, "")
    sentences = [s.strip() for s in text.split("。") if len(s) > 6]
    return "。".join(sentences) + "。"

# 英語整形
def clean_english(text: str) -> str:
    text = text.lower()
    for w in EN_FILLERS:
        text = text.replace(w, "")
    sentences = [s.strip() for s in text.split(".") if len(s) > 20]
    return ". ".join(sentences) + "."

# 簡易要約
def simple_summary(text: str) -> str:
    sentences = text.split("。")
    return "。".join(sentences[:5]) + "。"

@app.post("/transcribe")
async def transcribe(file: UploadFile = File(...)):
    # 一時保存
    with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as tmp:
        tmp.write(await file.read())
        tmp_path = tmp.name

    # Whisper実行（自動言語判定）
    result = model.transcribe(tmp_path)
    os.remove(tmp_path)

    text = result["text"]
    lang = result.get("language", "ja")

    # 言語別処理
    if lang == "ja":
        text = clean_japanese(text)
    elif lang == "en":
        text = clean_english(text)

    summary = simple_summary(text)

    return {
        "language": lang,
        "text": text,
        "summary": summary
    }
