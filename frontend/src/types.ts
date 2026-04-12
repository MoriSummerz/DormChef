export type IngredientState = 'in_stock' | 'low' | 'use_soon' | 'out' | 'excluded'
export type IngredientCategory = 'produce' | 'dairy' | 'pantry' | 'protein' | 'frozen' | 'other'

export type Ingredient = {
  id: string
  name: string
  state: IngredientState
  category: IngredientCategory
  useByDays?: number
  amount?: string
  updatedAt: string
}

export type RecipeIngredient = {
  name: string
  amount?: string
  optional?: boolean
}

export type Recipe = {
  id: string
  title: string
  description: string
  ingredients: RecipeIngredient[]
  steps: string[]
  timeMinutes: number
  effort: 'easy' | 'medium' | 'involved'
  author?: string
  tags: string[]
  createdAt: string
}

export type MatchResult = {
  recipe: Recipe
  matched: string[]
  missing: string[]
  matchPct: number
  usesSoonItems: string[]
}

export type LeverageBuy = {
  name: string
  unlocks: number
}

export type View =
  | { name: 'home' }
  | { name: 'recipe'; id: string }
  | { name: 'add-recipe' }
  | { name: 'fridge-search' }
  | { name: 'browse' }
