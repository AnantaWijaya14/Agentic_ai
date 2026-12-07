import os
from pathlib import Path

from dotenv import load_dotenv
from google import genai

extra_dir = Path(__file__).resolve().parent
load_dotenv(extra_dir.parent / ".env")

api_key = os.getenv("GOOGLE_API_KEY", "").strip() or os.getenv("GEMINI_API_KEY", "").strip()
if not api_key:
    raise SystemExit("Isi GOOGLE_API_KEY atau GEMINI_API_KEY di file .env.")

with genai.Client(api_key=api_key, vertexai=False) as client:
    model_names = sorted(model.name for model in client.models.list() if model.name)

if not model_names:
    raise SystemExit("Gemini API tidak mengembalikan daftar model.")

output_path = extra_dir / "gemini_models_list.md"
model_lines = "\n".join(f"- {name}" for name in model_names)
output_path.write_text(f"# Daftar Model Gemini API\n\n{model_lines}\n", encoding="utf-8")

print(f"{len(model_names)} model disimpan ke {output_path}")