"""Tests for how the extraction prompt is assembled (no Claude call made)."""

from app.services.ingestion.claude_extractor import (
    EXTRACTION_PROMPT,
    SOURCE_SEPARATOR,
    build_extraction_prompt,
)


def test_without_instructions_is_base_prompt_then_source():
    assert build_extraction_prompt("SOURCE") == EXTRACTION_PROMPT + SOURCE_SEPARATOR + "SOURCE"


def test_without_instructions_has_no_instructions_block():
    assert "<user_instructions>" not in build_extraction_prompt("SOURCE")


def test_instructions_sit_between_base_prompt_and_source():
    prompt = build_extraction_prompt("SOURCE", "Only the lamb meatballs")

    assert prompt.startswith(EXTRACTION_PROMPT)
    assert prompt.endswith(SOURCE_SEPARATOR + "SOURCE")
    block = "<user_instructions>\nOnly the lamb meatballs\n</user_instructions>"
    assert block in prompt
    assert prompt.index(block) < prompt.index(SOURCE_SEPARATOR + "SOURCE")
