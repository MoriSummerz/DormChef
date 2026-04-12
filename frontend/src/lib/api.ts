import { apiConfig } from './config'
import type {
  Ingredient,
  IngredientCategory,
  IngredientState,
  LeverageBuy,
  MatchResult,
  Recipe,
} from '../types'

type ApiIngredient = {
  id: string
  name: string
  state: IngredientState
  category: IngredientCategory
  amount: string | null
  use_by_days: number | null
  updated_at: string
}

type ApiKitchenList = {
  items: ApiIngredient[]
}

type ApiRecipeIngredient = {
  name: string
  amount: string | null
  optional: boolean
}

type ApiRecipe = {
  id: string
  title: string
  description: string
  time_minutes: number
  effort: 'easy' | 'medium' | 'involved'
  author: string | null
  tags: string[]
  ingredients: ApiRecipeIngredient[]
  steps: string[]
  created_at: string
}

type ApiRecipePage = {
  items: ApiRecipe[]
  next_cursor: string | null
}

type ApiSearchResult = {
  recipe: ApiRecipe
  matched: string[]
  missing: string[]
  match_pct: number
  uses_soon_items: string[]
}

type ApiSearchResponse = {
  results: ApiSearchResult[]
}

type ApiFromKitchenResponse = ApiSearchResponse & {
  leverage_buys: LeverageBuy[]
}

type ApiError = {
  detail?: string
}

type CreateRecipeInput = Omit<Recipe, 'id' | 'createdAt'>

type ListRecipesParams = {
  q?: string
  tag?: string
}

function mapIngredient(payload: ApiIngredient): Ingredient {
  return {
    id: payload.id,
    name: payload.name,
    state: payload.state,
    category: payload.category,
    amount: payload.amount ?? undefined,
    useByDays: payload.use_by_days ?? undefined,
    updatedAt: payload.updated_at,
  }
}

function mapRecipe(payload: ApiRecipe): Recipe {
  return {
    id: payload.id,
    title: payload.title,
    description: payload.description,
    timeMinutes: payload.time_minutes,
    effort: payload.effort,
    author: payload.author ?? undefined,
    tags: payload.tags,
    ingredients: payload.ingredients.map((ingredient) => ({
      name: ingredient.name,
      amount: ingredient.amount ?? undefined,
      optional: ingredient.optional,
    })),
    steps: payload.steps,
    createdAt: payload.created_at,
  }
}

function mapMatchResult(payload: ApiSearchResult): MatchResult {
  return {
    recipe: mapRecipe(payload.recipe),
    matched: payload.matched,
    missing: payload.missing,
    matchPct: payload.match_pct,
    usesSoonItems: payload.uses_soon_items,
  }
}

async function request<TResponse>(path: string, init?: RequestInit): Promise<TResponse> {
  const response = await fetch(`${apiConfig.baseUrl}${path}`, {
    headers: {
      'Content-Type': 'application/json',
      ...(init?.headers ?? {}),
    },
    ...init,
  })

  if (!response.ok) {
    const errorBody = (await response.json().catch(() => null)) as ApiError | null
    throw new Error(errorBody?.detail ?? `Request failed with ${response.status}`)
  }

  if (response.status === 204) {
    return undefined as TResponse
  }

  return (await response.json()) as TResponse
}

export async function listKitchenIngredients(): Promise<Ingredient[]> {
  const response = await request<ApiKitchenList>('/kitchen/ingredients')
  return response.items.map(mapIngredient)
}

export async function upsertKitchenIngredient(input: {
  name: string
  state: IngredientState
  category?: IngredientCategory
  amount?: string
  useByDays?: number
}): Promise<Ingredient> {
  const response = await request<ApiIngredient>('/kitchen/ingredients', {
    method: 'POST',
    body: JSON.stringify({
      name: input.name,
      state: input.state,
      category: input.category ?? 'other',
      amount: input.amount ?? null,
      use_by_days: input.useByDays ?? null,
    }),
  })
  return mapIngredient(response)
}

export async function patchKitchenIngredient(
  ingredientId: string,
  input: {
    name?: string
    state?: IngredientState
    category?: IngredientCategory
    amount?: string
    useByDays?: number
  },
): Promise<Ingredient> {
  const response = await request<ApiIngredient>(`/kitchen/ingredients/${ingredientId}`, {
    method: 'PATCH',
    body: JSON.stringify({
      ...(input.name !== undefined ? { name: input.name } : {}),
      ...(input.state !== undefined ? { state: input.state } : {}),
      ...(input.category !== undefined ? { category: input.category } : {}),
      ...(input.amount !== undefined ? { amount: input.amount } : {}),
      ...(input.useByDays !== undefined ? { use_by_days: input.useByDays } : {}),
    }),
  })
  return mapIngredient(response)
}

export async function deleteKitchenIngredient(ingredientId: string): Promise<void> {
  await request<void>(`/kitchen/ingredients/${ingredientId}`, {
    method: 'DELETE',
  })
}

export async function createRecipe(input: CreateRecipeInput): Promise<Recipe> {
  const response = await request<ApiRecipe>('/recipes', {
    method: 'POST',
    body: JSON.stringify({
      title: input.title,
      description: input.description,
      time_minutes: input.timeMinutes,
      effort: input.effort,
      author: input.author ?? null,
      tags: input.tags,
      ingredients: input.ingredients.map((ingredient) => ({
        name: ingredient.name,
        amount: ingredient.amount ?? null,
        optional: ingredient.optional ?? false,
      })),
      steps: input.steps,
    }),
  })
  return mapRecipe(response)
}

export async function listRecipes(params: ListRecipesParams = {}): Promise<Recipe[]> {
  const allRecipes: Recipe[] = []
  let cursor: string | null = null

  do {
    const searchParams = new URLSearchParams()
    searchParams.set('limit', '100')
    if (params.q) {
      searchParams.set('q', params.q)
    }
    if (params.tag) {
      searchParams.set('tag', params.tag)
    }
    if (cursor) {
      searchParams.set('cursor', cursor)
    }

    const response = await request<ApiRecipePage>(`/recipes?${searchParams.toString()}`)
    allRecipes.push(...response.items.map(mapRecipe))
    cursor = response.next_cursor
  } while (cursor)

  return allRecipes
}

export async function getRecipe(recipeId: string): Promise<Recipe> {
  const response = await request<ApiRecipe>(`/recipes/${recipeId}`)
  return mapRecipe(response)
}

export async function searchFromKitchen(input: {
  maxMissing: number
  limit: number
}): Promise<{ results: MatchResult[]; leverageBuys: LeverageBuy[] }> {
  const response = await request<ApiFromKitchenResponse>('/search/from-kitchen', {
    method: 'POST',
    body: JSON.stringify({
      max_missing: input.maxMissing,
      limit: input.limit,
    }),
  })

  return {
    results: response.results.map(mapMatchResult),
    leverageBuys: response.leverage_buys,
  }
}

export async function searchByIngredients(input: {
  have: string[]
  exclude?: string[]
  maxMissing: number
  limit: number
}): Promise<MatchResult[]> {
  const response = await request<ApiSearchResponse>('/search/by-ingredients', {
    method: 'POST',
    body: JSON.stringify({
      have: input.have,
      exclude: input.exclude ?? [],
      max_missing: input.maxMissing,
      limit: input.limit,
    }),
  })

  return response.results.map(mapMatchResult)
}
