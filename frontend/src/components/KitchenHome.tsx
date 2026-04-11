import { useMemo, useState } from 'react';
import type { Ingredient, IngredientState, Recipe } from '../types';
import { leverageBuys, matchRecipes } from '../lib/match';
import { RecipeRow } from './RecipeRow';
import { IngredientRow } from './IngredientRow';
import { QuickAdd } from './QuickAdd';
import './KitchenHome.css';

type Props = {
  ingredients: Ingredient[];
  recipes: Recipe[];
  onOpenRecipe: (id: string) => void;
  onAddIngredient: (name: string) => string | null;
  onCycleState: (id: string) => void;
  onOpenIngredient: (id: string) => void;
  onOpenAddRecipe: () => void;
  onOpenFridgeSearch: () => void;
  onOpenBrowse: () => void;
};

export function KitchenHome(props: Props) {
  const {
    ingredients,
    recipes,
    onOpenRecipe,
    onAddIngredient,
    onCycleState,
    onOpenIngredient,
    onOpenAddRecipe,
    onOpenFridgeSearch,
    onOpenBrowse,
  } = props;

  const [rescueMode, setRescueMode] = useState(false);
  const [flash, setFlash] = useState<string | null>(null);

  const matches = useMemo(
    () => matchRecipes(recipes, ingredients),
    [recipes, ingredients]
  );

  const cookNow = matches.filter((m) => m.missing.length === 0);
  const almostThere = matches.filter(
    (m) => m.missing.length >= 1 && m.missing.length <= 2
  );

  const useSoon = ingredients
    .filter((i) => i.state === 'use_soon')
    .sort((a, b) => (a.useByDays ?? 99) - (b.useByDays ?? 99));

  const inStock = ingredients.filter(
    (i) => i.state === 'in_stock' || i.state === 'low'
  );

  const leverage = useMemo(
    () => leverageBuys(recipes, ingredients, 4),
    [recipes, ingredients]
  );

  const sortedCookNow = rescueMode
    ? [...cookNow].sort((a, b) => b.usesSoonItems.length - a.usesSoonItems.length)
    : cookNow;

  const now = new Date();
  const hour = now.getHours();
  const greeting =
    hour < 11 ? 'Good morning' : hour < 16 ? 'Good afternoon' : hour < 21 ? 'Good evening' : 'Late night';

  const summary =
    cookNow.length > 0
      ? `You can cook ${cookNow.length} ${cookNow.length === 1 ? 'dish' : 'dishes'} right now.`
      : `Add a few ingredients to see what you can cook.`;

  const subSignals = [
    useSoon.length > 0
      ? `${useSoon.length} ${useSoon.length === 1 ? 'ingredient' : 'ingredients'} to use soon`
      : null,
    leverage.length > 0 && almostThere.length > 0
      ? `${leverage.slice(0, 2).map((l) => l.name.toLowerCase()).join(' + ')} would unlock ${almostThere.length} more`
      : null,
  ].filter(Boolean) as string[];

  function handleAdd(name: string) {
    const kind = onAddIngredient(name);
    if (kind === 'added') {
      setFlash(`Added ${name.toLowerCase()}`);
    } else if (kind === 'restocked') {
      setFlash(`${name} moved back in stock`);
    } else if (kind === 'exists') {
      setFlash(`${name} is already here`);
    }
    if (kind) {
      window.setTimeout(() => setFlash(null), 2200);
    }
  }

  return (
    <div className={`home ${rescueMode ? 'home--rescue' : ''}`}>
      <header className="home__hdr">
        <div className="home__hdrtop">
          <span className="brand">
            <span className="brand__dot" />
            DormChef
          </span>
          <button
            className="home__hdrbtn"
            onClick={onOpenBrowse}
            aria-label="Browse all recipes"
          >
            All recipes
          </button>
        </div>
        <p className="home__greeting">{greeting}.</p>
        <h1 className="home__summary">{summary}</h1>
        {subSignals.length > 0 && (
          <ul className="home__signals">
            {subSignals.map((s, i) => (
              <li key={i}>{s}</li>
            ))}
          </ul>
        )}

        <div className="home__modes" role="tablist" aria-label="Kitchen mode">
          <button
            role="tab"
            aria-selected={!rescueMode}
            className={`mode ${!rescueMode ? 'mode--on' : ''}`}
            onClick={() => setRescueMode(false)}
          >
            Kitchen
          </button>
          <button
            role="tab"
            aria-selected={rescueMode}
            className={`mode ${rescueMode ? 'mode--on' : ''}`}
            onClick={() => setRescueMode(true)}
          >
            Rescue
          </button>
          <button
            role="tab"
            className="mode"
            onClick={onOpenFridgeSearch}
          >
            What's in my fridge?
          </button>
        </div>
      </header>

      <div className="rule" />

      <section className="sec">
        <QuickAdd onAdd={handleAdd} />
        {flash && <p className="flash">{flash}</p>}
      </section>

      {useSoon.length > 0 && (
        <>
          <div className="rule-faint" />
          <section className="sec sec--usesoon">
            <div className="sec__head">
              <h2>Use soon</h2>
              <span className="sec__note">
                {useSoon[0].useByDays === 1 ? 'Best today' : 'In a day or two'}
              </span>
            </div>
            <ul className="ing-list">
              {useSoon.map((ing) => (
                <IngredientRow
                  key={ing.id}
                  ingredient={ing}
                  onCycle={() => onCycleState(ing.id)}
                  onOpen={() => onOpenIngredient(ing.id)}
                />
              ))}
            </ul>
          </section>
        </>
      )}

      <div className="rule-faint" />
      <section className="sec">
        <div className="sec__head">
          <h2>In stock</h2>
          <span className="sec__note">{inStock.length} items</span>
        </div>
        <ul className="ing-list">
          {inStock.map((ing) => (
            <IngredientRow
              key={ing.id}
              ingredient={ing}
              onCycle={() => onCycleState(ing.id)}
              onOpen={() => onOpenIngredient(ing.id)}
            />
          ))}
        </ul>
      </section>

      <div className="rule-faint" />
      <section className="sec sec--cook">
        <div className="sec__head">
          <h2>Cook now</h2>
          <span className="sec__note">
            {cookNow.length} {cookNow.length === 1 ? 'dish' : 'dishes'}
          </span>
        </div>
        {sortedCookNow.length === 0 ? (
          <p className="sec__empty">
            Add a few more ingredients and dishes will appear here.
          </p>
        ) : (
          <ul className="rec-list">
            {sortedCookNow.map((m) => (
              <RecipeRow
                key={m.recipe.id}
                match={m}
                onOpen={() => onOpenRecipe(m.recipe.id)}
                emphasize={rescueMode && m.usesSoonItems.length > 0}
              />
            ))}
          </ul>
        )}
      </section>

      {almostThere.length > 0 && (
        <>
          <div className="rule-faint" />
          <section className="sec">
            <div className="sec__head">
              <h2>Almost there</h2>
              <span className="sec__note">1–2 items away</span>
            </div>
            <ul className="rec-list">
              {almostThere.map((m) => (
                <RecipeRow
                  key={m.recipe.id}
                  match={m}
                  onOpen={() => onOpenRecipe(m.recipe.id)}
                />
              ))}
            </ul>
          </section>
        </>
      )}

      {leverage.length > 0 && (
        <>
          <div className="rule-faint" />
          <section className="sec sec--buy">
            <div className="sec__head">
              <h2>Worth buying</h2>
              <span className="sec__note">small adds, big payoff</span>
            </div>
            <ul className="buy-list">
              {leverage.map((b) => (
                <li key={b.name} className="buy-row">
                  <span className="buy-row__name">{b.name}</span>
                  <span className="buy-row__gain">
                    unlocks {b.unlocks} {b.unlocks === 1 ? 'dish' : 'dishes'}
                  </span>
                </li>
              ))}
            </ul>
          </section>
        </>
      )}

      <div className="rule-faint" />
      <footer className="home__foot">
        <button className="home__add" onClick={onOpenAddRecipe}>
          <span className="home__add-mark">＋</span>
          Share a recipe
        </button>
        <p className="home__footnote">
          A small kitchen helper for dorms. Built with what's already on the shelf.
        </p>
      </footer>
    </div>
  );
}

export type { IngredientState };
