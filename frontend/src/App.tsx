import { useCallback, useEffect, useMemo, useState } from 'react'
import type { Ingredient, IngredientState, LeverageBuy, MatchResult, Recipe, View } from './types'
import {
  createRecipe,
  deleteKitchenIngredient,
  listKitchenIngredients,
  listRecipes,
  patchKitchenIngredient,
  searchByIngredients,
  searchFromKitchen,
  upsertKitchenIngredient,
} from './lib/api'
import { KitchenHome } from './components/KitchenHome'
import { RecipeDetail } from './components/RecipeDetail'
import { AddRecipe } from './components/AddRecipe'
import { FridgeSearch } from './components/FridgeSearch'
import { BrowseRecipes } from './components/BrowseRecipes'
import { BottomSheet } from './components/BottomSheet'

const norm = (value: string) => value.trim().toLowerCase()

function nextState(state: IngredientState): IngredientState {
  const order: IngredientState[] = ['in_stock', 'low', 'use_soon', 'out']
  const index = order.indexOf(state)
  if (index === -1) {
    return 'in_stock'
  }
  return order[(index + 1) % order.length]
}

function getErrorMessage(error: unknown): string {
  return error instanceof Error ? error.message : 'Something went wrong'
}

function App() {
  const [view, setView] = useState<View>({ name: 'home' })
  const [ingredients, setIngredients] = useState<Ingredient[]>([])
  const [recipes, setRecipes] = useState<Recipe[]>([])
  const [kitchenResults, setKitchenResults] = useState<MatchResult[]>([])
  const [leverageBuys, setLeverageBuys] = useState<LeverageBuy[]>([])
  const [openIngId, setOpenIngId] = useState<string | null>(null)
  const [isLoading, setIsLoading] = useState(true)
  const [isRefreshing, setIsRefreshing] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const refreshKitchenData = useCallback(async () => {
    const [nextIngredients, searchResponse] = await Promise.all([
      listKitchenIngredients(),
      searchFromKitchen({ maxMissing: 99, limit: 100 }),
    ])

    setIngredients(nextIngredients)
    setKitchenResults(searchResponse.results)
    setLeverageBuys(searchResponse.leverageBuys)
  }, [])

  const refreshRecipes = useCallback(async () => {
    const nextRecipes = await listRecipes()
    setRecipes(nextRecipes)
  }, [])

  const loadAppData = useCallback(async () => {
    setError(null)
    setIsLoading(true)

    try {
      await Promise.all([refreshRecipes(), refreshKitchenData()])
    } catch (taskError) {
      setError(getErrorMessage(taskError))
    } finally {
      setIsLoading(false)
    }
  }, [refreshKitchenData, refreshRecipes])

  useEffect(() => {
    void loadAppData()
  }, [loadAppData])

  const runMutation = useCallback(async (task: () => Promise<void>) => {
    setError(null)
    setIsRefreshing(true)

    try {
      await task()
      return true
    } catch (taskError) {
      setError(getErrorMessage(taskError))
      return false
    } finally {
      setIsRefreshing(false)
    }
  }, [])

  const addIngredient = useCallback(
    async (name: string): Promise<'added' | 'restocked' | 'exists' | null> => {
      const normalized = norm(name)
      if (!normalized) {
        return null
      }

      const existing = ingredients.find((ingredient) => norm(ingredient.name) === normalized)
      if (existing) {
        if (existing.state === 'out' || existing.state === 'excluded') {
          const didUpdate = await runMutation(async () => {
            await patchKitchenIngredient(existing.id, { state: 'in_stock' })
            await refreshKitchenData()
          })
          return didUpdate ? 'restocked' : null
        }

        return 'exists'
      }

      const didCreate = await runMutation(async () => {
        await upsertKitchenIngredient({
          name: name.trim(),
          state: 'in_stock',
          category: 'other',
        })
        await refreshKitchenData()
      })

      return didCreate ? 'added' : null
    },
    [ingredients, refreshKitchenData, runMutation],
  )

  const cycleState = useCallback(
    async (ingredientId: string) => {
      const ingredient = ingredients.find((item) => item.id === ingredientId)
      if (!ingredient) {
        return
      }

      await runMutation(async () => {
        await patchKitchenIngredient(ingredientId, { state: nextState(ingredient.state) })
        await refreshKitchenData()
      })
    },
    [ingredients, refreshKitchenData, runMutation],
  )

  const setState = useCallback(
    async (ingredientId: string, state: IngredientState) => {
      await runMutation(async () => {
        await patchKitchenIngredient(ingredientId, { state })
        await refreshKitchenData()
      })
    },
    [refreshKitchenData, runMutation],
  )

  const removeIngredient = useCallback(
    async (ingredientId: string) => {
      const didDelete = await runMutation(async () => {
        await deleteKitchenIngredient(ingredientId)
        await refreshKitchenData()
      })

      if (didDelete) {
        setOpenIngId(null)
      }
    },
    [refreshKitchenData, runMutation],
  )

  const addMissingToBuy = useCallback(
    async (name: string) => {
      const normalized = norm(name)
      const existing = ingredients.find((ingredient) => norm(ingredient.name) === normalized)

      if (existing) {
        await runMutation(async () => {
          await patchKitchenIngredient(existing.id, { state: 'out' })
          await refreshKitchenData()
        })
        return
      }

      await runMutation(async () => {
        await upsertKitchenIngredient({
          name,
          state: 'out',
          category: 'other',
        })
        await refreshKitchenData()
      })
    },
    [ingredients, refreshKitchenData, runMutation],
  )

  const saveRecipe = useCallback(
    async (recipeInput: Omit<Recipe, 'id' | 'createdAt' | 'tags'>) => {
      const didSave = await runMutation(async () => {
        await createRecipe({
          ...recipeInput,
          tags: [],
        })
        await Promise.all([refreshRecipes(), refreshKitchenData()])
      })

      if (didSave) {
        setView({ name: 'home' })
      }
    },
    [refreshKitchenData, refreshRecipes, runMutation],
  )

  const searchRecipesByIngredients = useCallback(async (items: string[]) => {
    try {
      setError(null)
      return await searchByIngredients({
        have: items,
        maxMissing: 2,
        limit: 12,
      })
    } catch (taskError) {
      setError(getErrorMessage(taskError))
      return []
    }
  }, [])

  const recipeMatchesById = useMemo(
    () =>
      kitchenResults.reduce<Record<string, MatchResult>>((accumulator, result) => {
        accumulator[result.recipe.id] = result
        return accumulator
      }, {}),
    [kitchenResults],
  )

  const activeRecipe =
    view.name === 'recipe' ? recipes.find((recipe) => recipe.id === view.id) : null
  const openIngredient = openIngId
    ? (ingredients.find((ingredient) => ingredient.id === openIngId) ?? null)
    : null

  if (isLoading) {
    return (
      <div className="app-status">
        <p>Loading the kitchen…</p>
      </div>
    )
  }

  return (
    <>
      {error && (
        <div className="app-status app-status--error">
          <p>{error}</p>
          <button className="app-status__action" onClick={() => void loadAppData()}>
            Try again
          </button>
        </div>
      )}

      {isRefreshing && !error && (
        <div className="app-status app-status--inline">
          <p>Updating…</p>
        </div>
      )}

      {view.name === 'home' && (
        <KitchenHome
          ingredients={ingredients}
          searchResults={kitchenResults}
          leverageBuys={leverageBuys}
          onOpenRecipe={(id) => setView({ name: 'recipe', id })}
          onAddIngredient={addIngredient}
          onCycleState={cycleState}
          onOpenIngredient={(id) => setOpenIngId(id)}
          onOpenAddRecipe={() => setView({ name: 'add-recipe' })}
          onOpenFridgeSearch={() => setView({ name: 'fridge-search' })}
          onOpenBrowse={() => setView({ name: 'browse' })}
        />
      )}

      {view.name === 'recipe' && activeRecipe && (
        <RecipeDetail
          recipe={activeRecipe}
          ingredients={ingredients}
          onBack={() => setView({ name: 'home' })}
          onAddMissingToBuy={addMissingToBuy}
        />
      )}

      {view.name === 'add-recipe' && (
        <AddRecipe onBack={() => setView({ name: 'home' })} onSave={saveRecipe} />
      )}

      {view.name === 'fridge-search' && (
        <FridgeSearch
          onSearch={searchRecipesByIngredients}
          onBack={() => setView({ name: 'home' })}
          onOpenRecipe={(id) => setView({ name: 'recipe', id })}
        />
      )}

      {view.name === 'browse' && (
        <BrowseRecipes
          recipes={recipes}
          recipeMatchesById={recipeMatchesById}
          onBack={() => setView({ name: 'home' })}
          onOpenRecipe={(id) => setView({ name: 'recipe', id })}
        />
      )}

      <BottomSheet
        ingredient={openIngredient}
        recipes={recipes}
        onClose={() => setOpenIngId(null)}
        onSetState={setState}
        onRemove={removeIngredient}
        onOpenRecipe={(id) => {
          setOpenIngId(null)
          setView({ name: 'recipe', id })
        }}
      />
    </>
  )
}

export default App
