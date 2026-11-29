"""Tests for the JSON-LD ingredient split (#16).

JSON-LD hands each ingredient over as one unsplit string ("Ground chicken,
450 g"), so after the parser runs, the pipeline sends the lines through a
small Claude call that fills quantity/unit/colloquial_quantity/notes the same
way full extraction does. The split is best-effort: if it fails or doesn't
line up 1:1 with the source list, ingestion keeps the unsplit lines rather
than failing.

Only the Anthropic client is faked here (no network, no credentials, no DB);
the real prompt building, response validation, and pipeline wiring all run.
"""

import json
from types import SimpleNamespace

import anthropic
import httpx
import pytest

from app.schemas.recipe import IngredientSplit, IngredientSplitResult, ParsedRecipe
from app.services.ingestion import claude_extractor, pipeline
from tests.test_jsonld_parser import COMPLETE_RECIPE, html_with_jsonld

# The real-world shape that motivated #16 (app.cookwell.com): name first,
# amount after.
COOKWELL_LINES = [
    "Ground chicken, 450 g",
    "Salt, a sprinkle",
    "Thai chilies, 1–2",
]

COOKWELL_SPLIT = IngredientSplitResult(
    ingredients=[
        IngredientSplit(index=0, quantity="450", unit="g", name="Ground chicken"),
        IngredientSplit(index=1, colloquial_quantity="a sprinkle", name="Salt"),
        IngredientSplit(index=2, colloquial_quantity="1–2", name="Thai chilies"),
    ]
)


class FakeClaude:
    """Stands in for the shared Anthropic client. Each queued outcome is
    either a parsed_output value to return or an exception to raise."""

    def __init__(self, *outcomes):
        self.outcomes = list(outcomes)
        self.requests: list[dict] = []
        self.messages = self

    def parse(self, **kwargs):
        self.requests.append(kwargs)
        outcome = self.outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return SimpleNamespace(parsed_output=outcome)

    @property
    def prompt(self) -> str:
        return self.requests[-1]["messages"][0]["content"]


@pytest.fixture
def fake_claude(monkeypatch):
    def _install(*outcomes) -> FakeClaude:
        fake = FakeClaude(*outcomes)
        monkeypatch.setattr(claude_extractor, "get_claude_client", lambda: fake)
        return fake

    return _install


def bad_request(message: str) -> anthropic.BadRequestError:
    request = httpx.Request("POST", "https://api.anthropic.com/v1/messages")
    return anthropic.BadRequestError(
        message=message, response=httpx.Response(400, request=request), body=None
    )


def split_for(lines: list[str]) -> IngredientSplitResult:
    """A well-formed split that echoes each line as the name."""
    return IngredientSplitResult(
        ingredients=[IngredientSplit(index=i, name=line) for i, line in enumerate(lines)]
    )


class TestSplitIngredientsWithClaude:
    def test_populates_quantity_unit_and_colloquial_fields(self, fake_claude):
        fake_claude(COOKWELL_SPLIT)

        ingredients = claude_extractor.split_ingredients_with_claude(COOKWELL_LINES)

        assert [(i.name, i.quantity, i.unit, i.colloquial_quantity) for i in ingredients] == [
            ("Ground chicken", "450", "g", None),
            ("Salt", None, None, "a sprinkle"),
            ("Thai chilies", None, None, "1–2"),
        ]

    def test_raw_text_is_the_source_line_not_claudes(self, fake_claude):
        fake_claude(COOKWELL_SPLIT)

        ingredients = claude_extractor.split_ingredients_with_claude(COOKWELL_LINES)

        assert [i.raw_text for i in ingredients] == COOKWELL_LINES

    def test_sends_numbered_lines_with_the_shared_field_guidance(self, fake_claude):
        fake = fake_claude(COOKWELL_SPLIT)

        claude_extractor.split_ingredients_with_claude(COOKWELL_LINES)

        assert "0. Ground chicken, 450 g\n1. Salt, a sprinkle\n2. Thai chilies, 1–2" in fake.prompt
        # Same quantity/unit/colloquial_quantity conventions as full extraction.
        assert claude_extractor._INGREDIENT_FIELD_GUIDANCE in fake.prompt
        assert claude_extractor._INGREDIENT_FIELD_GUIDANCE in claude_extractor.EXTRACTION_PROMPT
        assert fake.requests[-1]["output_format"] is IngredientSplitResult
        assert fake.requests[-1]["model"] == claude_extractor.get_model()

    @pytest.mark.parametrize(
        "indexes",
        [
            [0, 1],  # dropped a line
            [0, 1, 2, 3],  # invented a line
            [0, 2, 1],  # reordered
            [1, 2, 3],  # off by one
        ],
    )
    def test_rejects_a_split_that_does_not_line_up(self, fake_claude, indexes):
        fake_claude(
            IngredientSplitResult(
                ingredients=[IngredientSplit(index=i, name=f"item {i}") for i in indexes]
            )
        )

        with pytest.raises(claude_extractor.IngredientSplitMismatch):
            claude_extractor.split_ingredients_with_claude(COOKWELL_LINES)

    def test_rejects_an_empty_parsed_output(self, fake_claude):
        fake_claude(None)

        with pytest.raises(claude_extractor.IngredientSplitMismatch):
            claude_extractor.split_ingredients_with_claude(COOKWELL_LINES)

    def test_retries_once_on_grammar_compilation_timeout(self, fake_claude):
        fake = fake_claude(bad_request("Grammar compilation timed out"), COOKWELL_SPLIT)

        ingredients = claude_extractor.split_ingredients_with_claude(COOKWELL_LINES)

        assert len(fake.requests) == 2
        assert ingredients[0].name == "Ground chicken"


class TestPipelineSplitsJsonldIngredients:
    @pytest.fixture
    def serve_recipe(self, monkeypatch):
        def _serve(lines: list[str]):
            html = html_with_jsonld(dict(COMPLETE_RECIPE, recipeIngredient=lines))
            monkeypatch.setattr(pipeline, "fetch_html", lambda url: html)

        return _serve

    @pytest.fixture(autouse=True)
    def no_full_extraction(self, monkeypatch):
        def explode(text: str) -> ParsedRecipe:
            raise AssertionError("complete JSON-LD must not fall back to full extraction")

        monkeypatch.setattr(pipeline, "extract_recipe_with_claude", explode)

    def test_split_fields_reach_the_parsed_recipe(self, fake_claude, serve_recipe):
        fake_claude(COOKWELL_SPLIT)
        serve_recipe(COOKWELL_LINES)

        recipe = pipeline.ingest_from_url("https://app.cookwell.com/recipe/x")

        assert [(i.name, i.quantity, i.unit) for i in recipe.ingredients] == [
            ("Ground chicken", "450", "g"),
            ("Salt", None, None),
            ("Thai chilies", None, None),
        ]
        assert [i.raw_text for i in recipe.ingredients] == COOKWELL_LINES

    def test_everything_else_still_comes_from_jsonld(self, fake_claude, serve_recipe):
        fake = fake_claude(COOKWELL_SPLIT)
        serve_recipe(COOKWELL_LINES)

        recipe = pipeline.ingest_from_url("https://app.cookwell.com/recipe/x")

        assert recipe.title == "Sheet-Pan Chicken Thighs"
        assert recipe.servings == 4
        assert recipe.total_time == "1h"
        assert [s.instruction for s in recipe.steps][0] == "Heat the oven to 425F."
        # Only the ingredient lines go to Claude -- not the page or the steps.
        assert len(fake.requests) == 1
        assert "Heat the oven" not in fake.prompt

    def test_mismatched_split_falls_back_to_unsplit_lines(self, fake_claude, serve_recipe, caplog):
        fake_claude(split_for(COOKWELL_LINES[:2]))
        serve_recipe(COOKWELL_LINES)

        recipe = pipeline.ingest_from_url("https://app.cookwell.com/recipe/x")

        assert [i.name for i in recipe.ingredients] == COOKWELL_LINES
        assert [i.raw_text for i in recipe.ingredients] == COOKWELL_LINES
        assert all(i.quantity is None and i.unit is None for i in recipe.ingredients)
        assert "Ingredient split failed" in caplog.text

    @pytest.mark.parametrize(
        "error",
        [
            bad_request("messages: something else entirely"),
            anthropic.APIConnectionError(
                request=httpx.Request("POST", "https://api.anthropic.com/v1/messages")
            ),
        ],
    )
    def test_api_failure_falls_back_to_unsplit_lines(self, fake_claude, serve_recipe, caplog, error):
        fake_claude(error)
        serve_recipe(COOKWELL_LINES)

        recipe = pipeline.ingest_from_url("https://app.cookwell.com/recipe/x")

        assert [i.name for i in recipe.ingredients] == COOKWELL_LINES
        assert "Ingredient split failed" in caplog.text

    def test_persistent_grammar_timeout_falls_back_instead_of_503(self, fake_claude, serve_recipe):
        """Full extraction turns a stuck grammar compile into a 503, but the
        JSON-LD recipe is already usable, so the split just gives up."""
        timeout = bad_request("Grammar compilation timed out")
        fake = fake_claude(timeout, timeout)
        serve_recipe(COOKWELL_LINES)

        recipe = pipeline.ingest_from_url("https://app.cookwell.com/recipe/x")

        assert len(fake.requests) == 2
        assert [i.name for i in recipe.ingredients] == COOKWELL_LINES


class TestTextIngestionIsUnchanged:
    def test_pasted_text_goes_only_to_full_extraction(self, fake_claude, monkeypatch):
        extracted = ParsedRecipe(title="From Text", ingredients=[], steps=[])
        fake = fake_claude(extracted)

        def no_split(lines):
            raise AssertionError("pasted text must not go through the JSON-LD split")

        monkeypatch.setattr(pipeline, "split_ingredients_with_claude", no_split)
        pasted = json.dumps(dict(COMPLETE_RECIPE, recipeIngredient=COOKWELL_LINES))

        recipe = pipeline.ingest_from_text(pasted)

        assert recipe is extracted
        assert len(fake.requests) == 1
        assert fake.requests[0]["output_format"] is ParsedRecipe
        assert fake.prompt == claude_extractor.EXTRACTION_PROMPT + pasted
