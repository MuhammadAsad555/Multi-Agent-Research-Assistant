import os
from groq import Groq
from dotenv import load_dotenv

from pathlib import Path

# Load .env from current directory or parent directories
env_path = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(dotenv_path=env_path)
load_dotenv()

_client = None

def get_client():
    global _client
    if _client is None:
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            raise ValueError(
                "GROQ_API_KEY is not set. Please set it in your .env file or environment variables."
            )
        _client = Groq(api_key=api_key)
    return _client

# Expose client for backwards compatibility
client = None
try:
    if os.getenv("GROQ_API_KEY"):
        client = get_client()
except Exception:
    pass

def llm(prompt):
    active_client = get_client()
    preferred_model = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
    candidate_models = [preferred_model, "openai/gpt-oss-120b", "qwen/qwen3.8-27b", "openai/gpt-oss-20b"]
    
    # Remove duplicates preserving order
    seen = set()
    models = []
    for m in candidate_models:
        if m and m not in seen:
            seen.add(m)
            models.append(m)

    last_error = None
    for model_name in models:
        try:
            chat = active_client.chat.completions.create(
                model=model_name,
                messages=[
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1,
                max_tokens=1500
            )
            content = chat.choices[0].message.content
            if content and content.strip():
                return content
        except Exception as e:
            last_error = e
            continue

    if last_error:
        print(f"LLM Error across all candidate models: {last_error}")
        return f"Unable to generate response due to API error: {last_error}"

    return "No response generated."

