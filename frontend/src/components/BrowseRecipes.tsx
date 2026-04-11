import { useMemo, useState } from 'react';
import type { Ingredient, Recipe } from '../types';
import { matchRecipes } from '../lib/match';
import { RecipeRow } from './RecipeRow';
import './BrowseRecipes.css';

type Props = {
  recipes: Recipe[];
  ingredients: Ingredient[];
  onBack: () => void;
  onOpenRecipe: (id: string) => void;
};

export function BrowseRecipes({
  recipes,
  ingredients,
  onBack,
  onOpenRecipe,
}: Props) {
  const [q, setQ] = useState('');
  const matched = useMemo(
    () => matchRecipes(recipes, ingredients),
    [recipes, ingredients]
  );

  const filtered = useMemo(() => {
    if (!q.trim()) return matched;
    const n = q.trim().toLowerCase();
    return matched.filter(
      (m) =>
        m.recipe.title.toLowerCase().includes(n) ||
        m.recipe.description.toLowerCase().includes(n) ||
        m.recipe.tags?.some((t) => t.toLowerCase().includes(n)) ||
        m.recipe.ingredients.some((i) => i.name.toLowerCase().includes(n))
    );
  }, [matched, q]);

  return (
    <div className="br">
      <div className="br__top">
        <button className="br__back" onClick={onBack}>
          <span aria-hidden="true">←</span> Kitchen
        </button>
        <span className="br__eyebrow">
          {recipes.length} in the book
        </span>
      </div>

      <header className="br__hdr">
        <h1 className="br__title">The recipe book</h1>
        <p className="br__lede">
          Everything shared here, sorted by what your kitchen already has.
        </p>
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
          {filtered.map((m) => (
            <RecipeRow
              key={m.recipe.id}
              match={m}
              onOpen={() => onOpenRecipe(m.recipe.id)}
            />
          ))}
        </ul>
        {filtered.length === 0 && (
          <p className="br__empty">Nothing matches that.</p>
        )}
      </section>
    </div>
  );
}
