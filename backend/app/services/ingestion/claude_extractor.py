import logging
from typing import TypeVar

import anthropic
from pydantic import BaseModel

from app.schemas.recipe import IngredientSplitResult, ParsedIngredient, ParsedRecipe
from app.services.claude_client import get_claude_client, get_model

logger = logging.getLogger(__name__)

OutputT = TypeVar("OutputT", bound=BaseModel)


class RecipeExtractionUnavailable(RuntimeError):
    """Extraction couldn't complete for a transient reason. Callers should
    surface a retry-able error rather than letting it become a 500."""


class IngredientSplitMismatch(ValueError):
    """Claude's ingredient split didn't line up 1:1 with the input lines."""


# Structured outputs compile the output schema into a decoding grammar
# server-side. That compile happens once per schema and is then cached ~24h,
# so the first call after an idle day (or after any edit to the schema) pays
# it and can exceed the API's time limit -- measured at 97s cold vs 5s warm
# for ParsedRecipe. The API reports that as a 400, which the SDK does not
# retry, so we retry it once ourselves; the second attempt benefits from the
# compile work the first one already did.
_GRAMMAR_TIMEOUT_MARKER = "grammar compilation timed out"


def _is_grammar_compilation_timeout(err: anthropic.BadRequestError) -> bool:
    detail = f"{getattr(err, 'message', '') or ''} {err}".lower()
    return _GRAMMAR_TIMEOUT_MARKER in detail


# Shared by full extraction and the JSON-LD ingredient split so both paths
# fill quantity/unit/colloquial_quantity the same way.
_INGREDIENT_FIELD_GUIDANCE = (
    "For each ingredient, split out quantity/unit and also fill in "
    "colloquial_quantity: a natural, easy-to-visualize amount using "
    "everyday cooking language -- e.g. 'a spoonful', 'a handful', '1 head', "
    "'3 cherry tomatoes', 'to taste', 'for searing' -- rather than a "
    "precise weight. Use colloquial_quantity for whichever phrasing a home "
    "cook would actually picture; quantity/unit should hold the precise "
    "measurement (prefer converting solids/liquids to grams or milliliters "
    "when a reasonable conversion is derivable, otherwise keep the amount "
    "as stated). If the ingredient is only ever expressed as a plain count "
    "or descriptor with no more precise weight available (e.g. '1 tortilla', "
    "'2 eggs', 'to taste'), put that in colloquial_quantity and leave "
    "quantity/unit null rather than duplicating it."
)

EXTRACTION_PROMPT = (
    "Extract the recipe below into structured form: title, servings, "
    "prep/cook/total time (short human strings like '15m' or '1h 30m', or "
    "null if not stated), equipment mentioned, ingredients, and steps in "
    "order. If the recipe groups its ingredients under sub-headings (e.g. "
    "'For the dressing', 'Filling', 'Crust'), set each ingredient's "
    "component to that group's short label (e.g. 'Dressing'); otherwise "
    "leave component null -- don't invent a grouping that isn't in the "
    "source.\n\n"
    f"{_INGREDIENT_FIELD_GUIDANCE} Always include the "
    "original raw_text.\n\n"
    "If this text is not a recipe, do your best to extract whatever "
    "structure is present.\n\n---\n\n"
)

INGREDIENT_SPLIT_PROMPT = (
    "Each numbered line below is one entry from a recipe's ingredient list, "
    "exactly as the source wrote it. The amount may come first ('2 cups "
    "all-purpose flour') or after the name ('Ground chicken, 450 g'). Return "
    "exactly one entry per line, in the same order, with index set to that "
    "line's number -- never merge, split, drop, or add lines. name is the "
    "ingredient itself with the amount removed (e.g. 'Ground chicken'); put "
    "preparation or other detail that isn't part of the ingredient's name "
    "(e.g. 'finely chopped', 'divided', 'plus more for serving') in notes, "
    "or leave notes null.\n\n"
    f"{_INGREDIENT_FIELD_GUIDANCE}\n\n---\n\n"
)


def _parse_with_grammar_retry(
    *, content: str, output_format: type[OutputT], max_tokens: int, task: str
) -> OutputT | None:
    """`messages.parse()` with the grammar-compilation-timeout retry above.

    Raises RecipeExtractionUnavailable if a grammar-compilation timeout
    survives one retry. Every other API error propagates untouched.
    """
    client = get_claude_client()
    attempts = 2

    for attempt in range(1, attempts + 1):
        try:
            response = client.messages.parse(
                model=get_model(),
                max_tokens=max_tokens,
                messages=[{"role": "user", "content": content}],
                output_format=output_format,
            )
            return response.parsed_output
        except anthropic.BadRequestError as err:
            if not _is_grammar_compilation_timeout(err):
                raise
            if attempt == attempts:
                logger.warning(
                    "%s gave up after %s grammar-compilation timeouts (last request_id=%s)",
                    task,
                    attempts,
                    getattr(err, "request_id", None),
                )
                raise RecipeExtractionUnavailable(
                    "Recipe extraction is warming up and timed out. Try again in a moment."
                ) from err
            logger.warning(
                "%s: grammar compilation timed out on attempt %s/%s (request_id=%s); retrying",
                task,
                attempt,
                attempts,
                getattr(err, "request_id", None),
            )

    # Unreachable: the loop either returns or raises.
    raise AssertionError("_parse_with_grammar_retry exhausted its retry loop")


def extract_recipe_with_claude(text: str) -> ParsedRecipe:
    """Structured-output extraction -- used as the URL-ingestion fallback
    when JSON-LD is absent/incomplete, and unconditionally for pasted text
    (no structured markup to check there).

    Raises RecipeExtractionUnavailable if a grammar-compilation timeout
    survives one retry. Every other API error propagates untouched.
    """
    return _parse_with_grammar_retry(
        content=EXTRACTION_PROMPT + text,
        output_format=ParsedRecipe,
        max_tokens=4096,
        task="Recipe extraction",
    )


def split_ingredients_with_claude(lines: list[str]) -> list[ParsedIngredient]:
    """Split JSON-LD `recipeIngredient` strings into name/quantity/unit/
    colloquial_quantity/notes, one ParsedIngredient per input line in the
    same order. raw_text is always the input line itself, never Claude's.

    Raises IngredientSplitMismatch if the response doesn't line up 1:1 with
    `lines`, plus anything `_parse_with_grammar_retry` raises -- the caller
    decides whether to fall back.
    """
    numbered = "\n".join(f"{i}. {line}" for i, line in enumerate(lines))
    result = _parse_with_grammar_retry(
        content=INGREDIENT_SPLIT_PROMPT + numbered,
        output_format=IngredientSplitResult,
        max_tokens=4096,
        task="Ingredient split",
    )
    if result is None:
        raise IngredientSplitMismatch("Claude returned no parsed ingredient split")

    indexes = [item.index for item in result.ingredients]
    if indexes != list(range(len(lines))):
        raise IngredientSplitMismatch(
            f"Expected indexes 0..{len(lines) - 1} in order, got {indexes}"
        )

    return [
        ParsedIngredient(
            quantity=item.quantity,
            unit=item.unit,
            colloquial_quantity=item.colloquial_quantity,
            name=item.name,
            notes=item.notes,
            raw_text=line,
        )
        for item, line in zip(result.ingredients, lines)
    ]
