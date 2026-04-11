import { useMemo, useState } from 'react';
import type { Recipe } from '../types';
import { matchRecipes } from '../lib/match';
import { RecipeRow } from './RecipeRow';
import './FridgeSearch.css';

type Props = {
  recipes: Recipe[];
  onBack: () => void;
  onOpenRecipe: (id: string) => void;
};

export function FridgeSearch({ recipes, onBack, onOpenRecipe }: Props) {
  const [input, setInput] = useState('');
  const [items, setItems] = useState<string[]>([]);

  function addItem(name: string) {
    const n = name.trim();
    if (!n) return;
    if (items.some((i) => i.toLowerCase() === n.toLowerCase())) return;
    setItems((prev) => [...prev, n]);
    setInput('');
  }

  function removeItem(name: string) {
    setItems((prev) => prev.filter((i) => i !== name));
  }

  const results = useMemo(() => {
    if (items.length === 0) return [];
    const pseudo = items.map((name, idx) => ({
      id: `f${idx}`,
      name,
      state: 'in_stock' as const,
    }));
    return matchRecipes(recipes, pseudo).slice(0, 12);
  }, [recipes, items]);

  const ready = results.filter((r) => r.missing.length === 0);
  const almost = results.filter(
    (r) => r.missing.length >= 1 && r.missing.length <= 2
  );

  return (
    <div className="fs">
      <div className="fs__top">
        <button className="fs__back" onClick={onBack}>
          <span aria-hidden="true">←</span> Kitchen
        </button>
        <span className="fs__eyebrow">Quick match</span>
      </div>

      <header className="fs__hdr">
        <h1 className="fs__title">
          What's in <em>your fridge</em> right now?
        </h1>
        <p className="fs__lede">
          Type a handful of things. We'll tell you what you can make and what
          you're one trip away from.
        </p>
      </header>

      <div className="rule-faint" />

      <section className="fs__sec">
        <form
          className="fs__form"
          onSubmit={(e) => {
            e.preventDefault();
            addItem(input);
          }}
        >
          <input
            className="fs__input"
            type="text"
            value={input}
            placeholder="eggs, spinach, rice…"
            onChange={(e) => setInput(e.target.value)}
          />
          <button type="submit" className="fs__addbtn" disabled={!input.trim()}>
            add
          </button>
        </form>

        {items.length > 0 && (
          <ul className="fs__chips">
            {items.map((it) => (
              <li key={it} className="fs__chip">
                <span>{it.toLowerCase()}</span>
                <button
                  onClick={() => removeItem(it)}
                  aria-label={`Remove ${it}`}
                >
                  ×
                </button>
              </li>
            ))}
          </ul>
        )}
      </section>

      {items.length === 0 ? (
        <>
          <div className="rule-faint" />
          <div className="fs__empty">
            <p>Try “eggs, tomato, onion” or “rice, beans, cumin.”</p>
          </div>
        </>
      ) : (
        <>
          {ready.length > 0 && (
            <>
              <div className="rule-faint" />
              <section className="fs__sec">
                <div className="fs__sechead">
                  <h2>Ready to cook</h2>
                  <span className="fs__note">{ready.length} matches</span>
                </div>
                <ul className="fs__results">
                  {ready.map((m) => (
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
          {almost.length > 0 && (
            <>
              <div className="rule-faint" />
              <section className="fs__sec">
                <div className="fs__sechead">
                  <h2>Almost there</h2>
                  <span className="fs__note">1–2 items away</span>
                </div>
                <ul className="fs__results">
                  {almost.map((m) => (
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
          {ready.length === 0 && almost.length === 0 && (
            <>
              <div className="rule-faint" />
              <div className="fs__empty">
                <p>
                  Nothing matches yet. Try adding a few staples — pasta, rice,
                  eggs, or onion.
                </p>
              </div>
            </>
          )}
        </>
      )}
    </div>
  );
}
