"""Short imperative titles for recipe steps ("Brown the meatballs").

Claude extraction and recommendations write titles as part of the recipe.
JSON-LD ingestion makes no LLM call, so its steps arrive untitled;
`fill_missing_step_titles` labels those with one small Claude call.
"""

import logging

from pydantic import BaseModel

from app.schemas.recipe import ParsedRecipe
from app.services.claude_client import get_claude_client, get_model

logger = logging.getLogger(__name__)

STEP_TITLE_GUIDANCE = (
    "Give each step a short title: a 2-5 word imperative label in sentence "
    "case, with no trailing period, naming the step's main action and what "
    "it's done to -- e.g. 'Brown the meatballs', 'Make the dill sauce', "
    "'Cook the lentils'. Don't restate the whole step."
)

_LABEL_PROMPT = (
    "Below are the numbered steps of the recipe \"{title}\". " + STEP_TITLE_GUIDANCE +
    " Return exactly one title per step, in the same order.\n\n{steps}"
)


class StepTitles(BaseModel):
    titles: list[str]


def fill_missing_step_titles(parsed: ParsedRecipe) -> ParsedRecipe:
    """Return `parsed` with any untitled steps labeled. Makes no Claude call
    when every step already has a title. If Claude returns the wrong number
    of titles, the recipe is returned unchanged rather than mislabeled."""
    if not parsed.steps or all(step.title for step in parsed.steps):
        return parsed

    numbered = "\n".join(f"{i}. {step.instruction}" for i, step in enumerate(parsed.steps, start=1))
    client = get_claude_client()
    response = client.messages.parse(
        model=get_model(),
        max_tokens=1024,
        messages=[{"role": "user", "content": _LABEL_PROMPT.format(title=parsed.title, steps=numbered)}],
        output_format=StepTitles,
    )
    titles = response.parsed_output.titles
    if len(titles) != len(parsed.steps):
        logger.warning(
            "Step labeling returned %s titles for %s steps; leaving steps untitled",
            len(titles),
            len(parsed.steps),
        )
        return parsed

    steps = [
        step if step.title else step.model_copy(update={"title": title.strip() or None})
        for step, title in zip(parsed.steps, titles)
    ]
    return parsed.model_copy(update={"steps": steps})
