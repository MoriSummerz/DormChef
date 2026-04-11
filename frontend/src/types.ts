export type IngredientState =
  | 'in_stock'
  | 'low'
  | 'use_soon'
  | 'out'
  | 'excluded';

export type Ingredient = {
  id: string;
  name: string;
  state: IngredientState;
  category?: string;
  /** Approx days until it should be used (if in fridge). Lower = more urgent. */
  useByDays?: number;
  /** Free-text amount, e.g. "half a block", "2 left" */
  amount?: string;
};

export type RecipeIngredient = {
  name: string;
  amount?: string;
  optional?: boolean;
};

export type Recipe = {
  id: string;
  title: string;
  description: string;
  ingredients: RecipeIngredient[];
  steps: string[];
  timeMinutes: number;
  effort: 'easy' | 'medium' | 'involved';
  author?: string;
  tags?: string[];
};

export type MatchResult = {
  recipe: Recipe;
  matched: string[];
  missing: string[];
  matchPct: number; // 0..1
  usesSoonItems: string[]; // names of "use soon" ingredients this recipe would consume
};

export type View =
  | { name: 'home' }
  | { name: 'recipe'; id: string }
  | { name: 'add-recipe' }
  | { name: 'fridge-search' }
  | { name: 'browse' };
