import { useMemo, useState } from 'react'
import type { MatchResult, Recipe } from '../types'
import { RecipeRow } from './RecipeRow'
import './BrowseRecipes.css'

type Props = {
  recipes: Recipe[]
  recipeMatchesById: Record<string, MatchResult>
  onBack: () => void
  onOpenRecipe: (id: string) => void
}

export function BrowseRecipes({ recipes, recipeMatchesById, onBack, onOpenRecipe }: Props) {
  const [q, setQ] = useState('')

  const filtered = useMemo(() => {
    if (!q.trim()) return recipes
    const n = q.trim().toLowerCase()
    return recipes.filter(
      (recipe) =>
        recipe.title.toLowerCase().includes(n) ||
        recipe.description.toLowerCase().includes(n) ||
        recipe.tags.some((tag) => tag.toLowerCase().includes(n)) ||
        recipe.ingredients.some((ingredient) => ingredient.name.toLowerCase().includes(n)),
    )
  }, [recipes, q])

  return (
    <div className="br">
      <div className="br__top">
        <button className="br__back" onClick={onBack}>
          <span aria-hidden="true">←</span> Kitchen
        </button>
        <span className="br__eyebrow">{recipes.length} in the book</span>
      </div>

      <header className="br__hdr">
        <h1 className="br__title">The recipe book</h1>
        <p className="br__lede">Everything shared here, sorted by what your kitchen already has.</p>
      </header>

      <div className="rule-faint" />

      <section className="br__sec">
        <input
          className="br__search"
          type="text"
          value={q}
          onChange={(e) => setQ(e.target.value)}
          placeholder="search dishes, tags, ingredients"
        />
      </section>

      <div className="rule-faint" />

      <section className="br__sec">
        <ul className="br__list">
          {filtered.map((recipe) => (
            <RecipeRow
              key={recipe.id}
              recipe={recipe}
              match={recipeMatchesById[recipe.id]}
              onOpen={() => onOpenRecipe(recipe.id)}
            />
          ))}
        </ul>
        {filtered.length === 0 && <p className="br__empty">Nothing matches that.</p>}
      </section>
    </div>
  )
}
