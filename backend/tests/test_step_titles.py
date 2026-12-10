"""Tests for step titles ("Brown the meatballs").

`fill_missing_step_titles` labels the untitled steps JSON-LD ingestion
produces. The Claude call is stubbed; these pin down when it's made and how
its answer is applied.
"""

from types import SimpleNamespace

import pytest

from app.schemas.recipe import ParsedIngredient, ParsedRecipe, ParsedStep
from app.services import step_titles
from app.services.ingestion.claude_extractor import build_extraction_prompt
from app.services.recipes import _clean_step_title
from app.services.step_titles import STEP_TITLE_GUIDANCE, StepTitles, fill_missing_step_titles


def recipe(*steps: ParsedStep) -> ParsedRecipe:
    return ParsedRecipe(
        title="Lamb Meatballs",
        ingredients=[ParsedIngredient(name="lamb", raw_text="450 g ground lamb")],
        steps=list(steps),
    )


class FakeClaude:
    """Stands in for the Anthropic client, returning fixed titles."""

    def __init__(self, titles: list[str]):
        self.titles = titles
        self.prompts: list[str] = []
        self.messages = SimpleNamespace(parse=self._parse)

    def _parse(self, *, messages, output_format, **_):
        assert output_format is StepTitles
        self.prompts.append(messages[0]["content"])
        return SimpleNamespace(parsed_output=StepTitles(titles=self.titles))


@pytest.fixture
def claude(monkeypatch):
    def _install(titles: list[str]) -> FakeClaude:
        fake = FakeClaude(titles)
        monkeypatch.setattr(step_titles, "get_claude_client", lambda: fake)
        return fake

    return _install


def test_untitled_steps_get_labeled_in_order(claude):
    fake = claude(["Mix the meat", "Brown the meatballs"])
    parsed = recipe(ParsedStep(instruction="Mix lamb and spices."), ParsedStep(instruction="Sear in a hot pan."))

    result = fill_missing_step_titles(parsed)

    assert [s.title for s in result.steps] == ["Mix the meat", "Brown the meatballs"]
    assert "1. Mix lamb and spices." in fake.prompts[0]
    assert "2. Sear in a hot pan." in fake.prompts[0]


def test_existing_titles_are_kept(claude):
    claude(["Ignored", "Brown the meatballs"])
    parsed = recipe(
        ParsedStep(title="Make the mixture", instruction="Mix lamb and spices."),
        ParsedStep(instruction="Sear in a hot pan."),
    )

    result = fill_missing_step_titles(parsed)

    assert [s.title for s in result.steps] == ["Make the mixture", "Brown the meatballs"]


def test_no_call_when_every_step_is_titled(claude):
    fake = claude(["Should not be used"])
    parsed = recipe(ParsedStep(title="Brown the meatballs", instruction="Sear in a hot pan."))

    assert fill_missing_step_titles(parsed) is parsed
    assert fake.prompts == []


def test_no_call_when_there_are_no_steps(claude):
    fake = claude([])
    parsed = recipe()

    assert fill_missing_step_titles(parsed) is parsed
    assert fake.prompts == []


def test_wrong_title_count_leaves_steps_untitled(claude):
    claude(["Only one title"])
    parsed = recipe(ParsedStep(instruction="Mix."), ParsedStep(instruction="Sear."))

    result = fill_missing_step_titles(parsed)

    assert [s.title for s in result.steps] == [None, None]


def test_extraction_prompt_asks_for_step_titles():
    assert STEP_TITLE_GUIDANCE in build_extraction_prompt("SOURCE")


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("Brown the meatballs", "Brown the meatballs"),
        ("  Brown the meatballs.  ", "Brown the meatballs"),
        ("", None),
        ("   ", None),
        (None, None),
        ("x" * 200, "x" * 120),
    ],
)
def test_clean_step_title(raw, expected):
    assert _clean_step_title(raw) == expected
