import logging

from app.schemas.recipe import ParsedRecipe
from app.services.ingestion.claude_extractor import (
    extract_recipe_with_claude,
    split_ingredients_with_claude,
)
from app.services.ingestion.jsonld_parser import parse_jsonld_recipe
from app.services.ingestion.url_fetcher import fetch_html

logger = logging.getLogger(__name__)


def _split_jsonld_ingredients(parsed: ParsedRecipe) -> ParsedRecipe:
    """JSON-LD gives each ingredient as one unsplit string, so run the lines
    through a small Claude call to fill quantity/unit/colloquial_quantity the
    way full extraction does. Best-effort: on any failure keep the unsplit
    lines (name = raw string) rather than failing the ingestion."""
    try:
        ingredients = split_ingredients_with_claude([i.raw_text for i in parsed.ingredients])
    except Exception:
        logger.exception(
            "Ingredient split failed for JSON-LD recipe %r; keeping unsplit lines", parsed.title
        )
        return parsed
    return parsed.model_copy(update={"ingredients": ingredients})


def ingest_from_url(url: str) -> ParsedRecipe:
    html = fetch_html(url)
    parsed = parse_jsonld_recipe(html)
    if parsed is not None and parsed.ingredients and parsed.steps:
        return _split_jsonld_ingredients(parsed)
    return extract_recipe_with_claude(html)


def ingest_from_text(text: str) -> ParsedRecipe:
    return extract_recipe_with_claude(text)
