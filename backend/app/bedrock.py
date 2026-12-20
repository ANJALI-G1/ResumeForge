import json
import re
from .config import settings


def _extract_json(text: str) -> dict:
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text)
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1:
        raise ValueError("Model did not return JSON")
    return json.loads(text[start : end + 1])


def _ask_bedrock(system: str, user: str, max_tokens: int) -> str:
    import boto3
    from botocore.config import Config
    client = boto3.client(
        "bedrock-runtime",
        region_name=settings.aws_region,
        config=Config(read_timeout=120, retries={"max_attempts": 2}),
    )
    resp = client.converse(
        modelId=settings.bedrock_model_id,
        system=[{"text": system}],
        messages=[{"role": "user", "content": [{"text": user}]}],
        inferenceConfig={"maxTokens": max_tokens, "temperature": 0.1},
    )
    return resp["output"]["message"]["content"][0]["text"]


def _ask_gemini(system: str, user: str, max_tokens: int) -> str:
    from google import genai
    from google.genai import types
    client = genai.Client(api_key=settings.gemini_api_key)
    resp = client.models.generate_content(
        model=settings.gemini_model,
        contents=user,
        config=types.GenerateContentConfig(
            system_instruction=system,
            response_mime_type="application/json",
            temperature=0.1,
            max_output_tokens=max_tokens,
        ),
    )
    return resp.text


def ask_json(system: str, user: str, max_tokens: int = 3000) -> dict:
    if settings.ai_provider == "gemini":
        text = _ask_gemini(system, user, max_tokens)
    else:
        text = _ask_bedrock(system, user, max_tokens)
    return _extract_json(text)