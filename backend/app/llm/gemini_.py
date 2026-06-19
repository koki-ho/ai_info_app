"""Gemini + Google Search グラウンディングによる収集実装(docs/DESIGN.md §4.2)。

- Google Search grounding を types.Tool(google_search=...) で有効化
- 構造化出力はグラウンディングと非互換のため、テキストJSONパース方式(llm/parse.py)
- 429/5xx は google-genai SDK が自動リトライ
"""

from google import genai
from google.genai import types

from app.llm.base import ArticleCollector, CollectedArticle, CollectionRequest
from app.llm.parse import extract_articles_json
from app.llm.prompts import build_system_prompt, build_user_prompt

_DEFAULT_MODEL = "gemini-2.0-flash"


class GeminiCollector(ArticleCollector):
    def __init__(self, model: str = _DEFAULT_MODEL):
        if model.startswith("claude-"):
            model = _DEFAULT_MODEL
        from app.config import settings
        self.client = genai.Client(api_key=settings.gemini_api_key or None)
        self.model = model

    async def collect(self, req: CollectionRequest) -> list[CollectedArticle]:
        config = types.GenerateContentConfig(
            system_instruction=build_system_prompt(req.kind),
            tools=[types.Tool(google_search=types.GoogleSearch())],
        )
        response = await self.client.aio.models.generate_content(
            model=self.model,
            contents=build_user_prompt(req),
            config=config,
        )
        text = response.text or ""
        return extract_articles_json(text)


def _cli() -> None:
    """1トピックでの動作確認用CLI: uv run python -m app.llm.gemini_ --topic "...\""""
    import argparse
    import asyncio

    parser = argparse.ArgumentParser(description="GeminiCollector 動作確認")
    parser.add_argument("--topic", required=True, help="収集するトピック名")
    parser.add_argument("--max-articles", type=int, default=5)
    parser.add_argument("--model", default=_DEFAULT_MODEL)
    args = parser.parse_args()

    req = CollectionRequest(
        kind="topic",
        query_text=args.topic,
        known_urls=[],
        max_articles=args.max_articles,
    )
    articles = asyncio.run(GeminiCollector(model=args.model).collect(req))
    for a in articles:
        print(a.model_dump_json(indent=2))
    print(f"--- {len(articles)} 件")


if __name__ == "__main__":
    _cli()
