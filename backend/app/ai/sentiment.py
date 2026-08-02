from __future__ import annotations
import json
import math
from typing import TypedDict
import boto3
from botocore.exceptions import BotoCoreError, ClientError

from app.core.config import settings


class SentimentResult(TypedDict):
    sentiment_score: float
    reasoning: str


def _clamp_score(value: float) -> float:
    return max(-1.0, min(1.0, float(value)))


def _mock_sentiment(daily_return_pct: float) -> SentimentResult:
    score = _clamp_score(math.tanh(daily_return_pct / 5.0))
    direction = "bullish" if score > 0 else "bearish" if score < 0 else "neutral"
    return {
        "sentiment_score": round(score, 4),
        "reasoning": (
            f"Mock sentiment ({direction}) from daily return "
            f"{daily_return_pct:.2f}% — AWS Bedrock unavailable."
        ),
    }


def analyze_sentiment(
    ticker: str,
    headline: str | None = None,
    daily_return_pct: float = 0.0,
) -> SentimentResult:
    region = settings.aws_region.strip()
    model_id = (settings.bedrock_model_id or "amazon.nova-micro-v1:0").strip()
    access_key = settings.aws_access_key_id.strip()
    secret_key = settings.aws_secret_access_key.strip()

    if not region or not access_key or not secret_key:
        return _mock_sentiment(daily_return_pct)

    prompt_headline = headline or (
        f"Synthetic market brief for {ticker}: daily return {daily_return_pct:.2f}%."
    )
    user_prompt = (
        "You are a financial sentiment analyst. "
        "Return ONLY valid JSON with keys sentiment_score (float -1.0 to 1.0) "
        "and reasoning (string). No markdown.\n\n"
        f"Ticker: {ticker}\n"
        f"Headline/context: {prompt_headline}"
    )

    try:
        client = boto3.client(
            "bedrock-runtime",
            region_name=region,
            aws_access_key_id=access_key,
            aws_secret_access_key=secret_key,
        )
        body = {
            "messages": [{"role": "user", "content": [{"text": user_prompt}]}],
            "inferenceConfig": {"maxTokens": 256, "temperature": 0.2},
        }
        response = client.invoke_model(
            modelId=model_id,
            contentType="application/json",
            accept="application/json",
            body=json.dumps(body),
        )
        raw = json.loads(response["body"].read())

        text = ""
        if "output" in raw and "message" in raw["output"]:
            parts = raw["output"]["message"].get("content", [])
            text = "".join(p.get("text", "") for p in parts if isinstance(p, dict))
        elif "content" in raw:
            text = "".join(c.get("text", "") for c in raw["content"] if isinstance(c, dict))
        else:
            text = json.dumps(raw)

        parsed = json.loads(text)
        return {
            "sentiment_score": _clamp_score(float(parsed["sentiment_score"])),
            "reasoning": str(parsed.get("reasoning", "")),
        }
    except (BotoCoreError, ClientError, KeyError, TypeError, ValueError, json.JSONDecodeError):
        return _mock_sentiment(daily_return_pct)