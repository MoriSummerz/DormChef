import { useState } from 'react';
import type { Ingredient, IngredientState, Recipe, View } from './types';
import { initialIngredients, initialRecipes } from './data/mockData';
import { KitchenHome } from './components/KitchenHome';
import { RecipeDetail } from './components/RecipeDetail';
import { AddRecipe } from './components/AddRecipe';
import { FridgeSearch } from './components/FridgeSearch';
import { BrowseRecipes } from './components/BrowseRecipes';
import { BottomSheet } from './components/BottomSheet';

const norm = (s: string) => s.trim().toLowerCase();

function nextState(s: IngredientState): IngredientState {
  const order: IngredientState[] = ['in_stock', 'low', 'use_soon', 'out'];
  const i = order.indexOf(s);
  if (i === -1) return 'in_stock';
  return order[(i + 1) % order.length];
}

function App() {
  const [view, setView] = useState<View>({ name: 'home' });
  const [ingredients, setIngredients] = useState<Ingredient[]>(initialIngredients);
  const [recipes, setRecipes] = useState<Recipe[]>(initialRecipes);
  const [openIngId, setOpenIngId] = useState<string | null>(null);

  function addIngredient(name: string): 'added' | 'restocked' | 'exists' | null {
    const n = norm(name);
    if (!n) return null;
    const existing = ingredients.find((i) => norm(i.name) === n);
    if (existing) {
      if (existing.state === 'out' || existing.state === 'excluded') {
        setIngredients((prev) =>
          prev.map((i) =>
            i.id === existing.id ? { ...i, state: 'in_stock' } : i
          )
        );
        return 'restocked';
      }
      return 'exists';
    }
    const id = 'u' + Math.random().toString(36).slice(2, 9);
    const display = name.trim().charAt(0).toUpperCase() + name.trim().slice(1);
    setIngredients((prev) => [...prev, { id, name: display, state: 'in_stock' }]);
    return 'added';
  }

  function cycleState(id: string) {
    setIngredients((prev) =>
      prev.map((i) => (i.id === id ? { ...i, state: nextState(i.state) } : i))
    );
  }

  function setState(id: string, state: IngredientState) {
    setIngredients((prev) =>
      prev.map((i) => (i.id === id ? { ...i, state } : i))
    );
  }

  function removeIngredient(id: string) {
    setIngredients((prev) => prev.filter((i) => i.id !== id));
    setOpenIngId(null);
  }

  function addMissingToBuy(name: string) {
    const n = norm(name);
    const existing = ingredients.find((i) => norm(i.name) === n);
    if (existing) {
      setState(existing.id, 'out');
    } else {
      const id = 'u' + Math.random().toString(36).slice(2, 9);
      const display = name.charAt(0).toUpperCase() + name.slice(1);
      setIngredients((prev) => [...prev, { id, name: display, state: 'out' }]);
    }
  }

  function saveRecipe(r: Omit<Recipe, 'id'>) {
    const id = 'r' + Math.random().toString(36).slice(2, 9);
    setRecipes((prev) => [{ ...r, id }, ...prev]);
    setView({ name: 'home' });
  }

  const activeRecipe =
    view.name === 'recipe' ? recipes.find((r) => r.id === view.id) : null;

  const openIngredient = openIngId
    ? ingredients.find((i) => i.id === openIngId) ?? null
    : null;

  return (
    <>
      {view.name === 'home' && (
        <KitchenHome
          ingredients={ingredients}
          recipes={recipes}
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
        <AddRecipe
          onBack={() => setView({ name: 'home' })}
          onSave={saveRecipe}
        />
      )}
      {view.name === 'fridge-search' && (
        <FridgeSearch
          recipes={recipes}
          onBack={() => setView({ name: 'home' })}
          onOpenRecipe={(id) => setView({ name: 'recipe', id })}
        />
      )}
      {view.name === 'browse' && (
        <BrowseRecipes
          recipes={recipes}
          ingredients={ingredients}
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
          setOpenIngId(null);
          setView({ name: 'recipe', id });
        }}
      />
    </>
  );
}

export default App;
