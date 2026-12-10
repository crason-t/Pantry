from app.schemas.recipe import ParsedRecipe
from app.services.ingestion.claude_extractor import extract_recipe_with_claude
from app.services.ingestion.jsonld_parser import parse_jsonld_recipe
from app.services.ingestion.url_fetcher import fetch_html


def _normalize_instructions(instructions: str | None) -> str | None:
    """Blank or whitespace-only instructions count as none."""
    if instructions is None:
        return None
    return instructions.strip() or None


def ingest_from_url(url: str, instructions: str | None = None) -> ParsedRecipe:
    instructions = _normalize_instructions(instructions)
    html = fetch_html(url)
    # JSON-LD can only give back the whole recipe as published, so it's
    # skipped when the user asked for something specific (e.g. "only the
    # meatballs") -- those requests always go through Claude, which sees the
    # full page, sub-headings included.
    if instructions is None:
        parsed = parse_jsonld_recipe(html)
        if parsed is not None and parsed.ingredients and parsed.steps:
            return parsed
    return extract_recipe_with_claude(html, instructions=instructions)


def ingest_from_text(text: str, instructions: str | None = None) -> ParsedRecipe:
    return extract_recipe_with_claude(text, instructions=_normalize_instructions(instructions))
