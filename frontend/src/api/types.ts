export interface User {
  id: number;
  email: string;
  username: string;
  created_at: string;
}

export interface Token {
  access_token: string;
  token_type: string;
}

export interface Ingredient {
  id: number;
  position: number;
  quantity: string | null;
  unit: string | null;
  colloquial_quantity: string | null;
  name: string;
  notes: string | null;
  raw_text: string;
  component: string | null;
}

export interface RecipeStep {
  id: number;
  position: number;
  title: string | null;
  instruction: string;
}

export type GlossaryCategory = "flavor" | "technique" | "reaction";

export interface GlossaryTerm {
  slug: string;
  category: GlossaryCategory;
  name: string;
  definition: string;
}

export interface RecipeInsight {
  id: number;
  glossary_term: GlossaryTerm;
  note: string | null;
  step_id: number | null;
  ingredient_id: number | null;
  position: number;
}

export interface RecipeTip {
  id: number;
  position: number;
  tip_text: string;
}

export interface Recipe {
  id: number;
  title: string;
  servings: number | null;
  prep_time: string | null;
  cook_time: string | null;
  total_time: string | null;
  equipment: string[];
  source_url: string | null;
  created_by_user_id: number;
  created_at: string;
  ingredients: Ingredient[];
  steps: RecipeStep[];
  insights: RecipeInsight[];
  tips: RecipeTip[];
}

export interface SubstitutionSuggestion {
  substitute: string;
  reason: string;
}

export interface SubstitutionSuggestions {
  suggestions: SubstitutionSuggestion[];
}

// The fields RecipeCard actually renders — shared by the cookbook and
// recommendation list shapes, which differ only in their timestamp field.
export interface RecipeCardSummary {
  id: number;
  title: string;
  servings: number | null;
  total_time: string | null;
}

export interface RecipeSummary extends RecipeCardSummary {
  saved_at: string;
}

// One entry in the user's latest recommendation batch
// (GET/POST /recipes/recommendations).
export interface RecommendedRecipe extends RecipeCardSummary {
  created_at: string;
}

// One ingredient row after this user's ingredient customizations (see
// api/ingredientCustomizations.ts) are merged with the recipe's canonical
// ingredients. `ingredient_id` is the canonical Ingredient this row is
// backed by (null for a line the user added themselves); `customization_id`
// is set whenever this row has been edited or added by the user.
export interface MergedIngredient {
  ingredient_id: number | null;
  customization_id: number | null;
  position: number;
  quantity: string | null;
  unit: string | null;
  colloquial_quantity: string | null;
  name: string;
  component: string | null;
  notes: string | null;
  raw_text: string;
  is_custom: boolean;
}

export interface CustomizedIngredients {
  is_saved: boolean;
  ingredients: MergedIngredient[];
}

export interface IngredientEdit {
  ingredient_id: number | null;
  quantity: string | null;
  unit: string | null;
  name: string;
}

export interface IngredientListEdit {
  items: IngredientEdit[];
  removed_ingredient_ids: number[];
}
