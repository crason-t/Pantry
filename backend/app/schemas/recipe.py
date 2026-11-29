from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.schemas.insight import RecipeInsightRead, RecipeTipRead


class ParsedIngredient(BaseModel):
    quantity: str | None = None
    unit: str | None = None
    colloquial_quantity: str | None = None
    name: str
    notes: str | None = None
    raw_text: str
    component: str | None = None


class IngredientSplit(BaseModel):
    """One JSON-LD ingredient line split into the same fields Claude
    extraction fills. `index` is the input line's position, so the pipeline
    can check the split lines up 1:1 before trusting it."""

    index: int
    quantity: str | None = None
    unit: str | None = None
    colloquial_quantity: str | None = None
    name: str
    notes: str | None = None


class IngredientSplitResult(BaseModel):
    ingredients: list[IngredientSplit]


class ParsedStep(BaseModel):
    instruction: str


class ParsedRecipe(BaseModel):
    """The common shape both ingestion paths (JSON-LD, Claude extraction)
    converge on before persistence -- see docs/MVP.md."""

    title: str
    servings: int | None = None
    prep_time: str | None = None
    cook_time: str | None = None
    total_time: str | None = None
    equipment: list[str] = []
    ingredients: list[ParsedIngredient]
    steps: list[ParsedStep]


class IngredientRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    position: int
    quantity: str | None
    unit: str | None
    colloquial_quantity: str | None
    name: str
    notes: str | None
    raw_text: str
    component: str | None


class StepRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    position: int
    instruction: str


class RecipeRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    servings: int | None
    prep_time: str | None
    cook_time: str | None
    total_time: str | None
    equipment: list[str]
    source_url: str | None
    created_by_user_id: int
    created_at: datetime
    ingredients: list[IngredientRead]
    steps: list[StepRead]
    insights: list[RecipeInsightRead]
    tips: list[RecipeTipRead]


class RecommendationSummary(BaseModel):
    """Lightweight shape for the homepage recommendations list -- like
    RecipeSummary, but recommendations aren't cookbook-saved, so the
    timestamp is the recipe's own created_at."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    servings: int | None
    total_time: str | None
    created_at: datetime


class RecipeSummary(BaseModel):
    """Lightweight shape for cookbook list views -- no ingredients/steps."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    servings: int | None
    total_time: str | None
    saved_at: datetime
