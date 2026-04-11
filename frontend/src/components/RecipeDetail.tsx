import type { Ingredient, Recipe } from '../types';
import './RecipeDetail.css';

type Props = {
  recipe: Recipe;
  ingredients: Ingredient[];
  onBack: () => void;
  onAddMissingToBuy: (name: string) => void;
};

const norm = (s: string) => s.trim().toLowerCase();
const STAPLES = new Set(['salt', 'pepper', 'water']);

export function RecipeDetail({
  recipe,
  ingredients,
  onBack,
  onAddMissingToBuy,
}: Props) {
  const have = new Map<string, Ingredient>();
  for (const i of ingredients) {
    if (i.state !== 'out' && i.state !== 'excluded') have.set(norm(i.name), i);
  }

  const required = recipe.ingredients.filter((r) => !r.optional);
  const have_list = recipe.ingredients.filter(
    (r) => have.has(norm(r.name)) || STAPLES.has(norm(r.name))
  );
  const missing_list = required.filter(
    (r) => !have.has(norm(r.name)) && !STAPLES.has(norm(r.name))
  );

  const useSoonMatches = recipe.ingredients.filter((r) => {
    const h = have.get(norm(r.name));
    return h?.state === 'use_soon';
  });

  const pct = Math.round(
    (required.filter(
      (r) => have.has(norm(r.name)) || STAPLES.has(norm(r.name))
    ).length /
      required.length) *
      100
  );

  const whyLine =
    useSoonMatches.length > 0
      ? `A good rescue for ${useSoonMatches
          .slice(0, 2)
          .map((u) => u.name.toLowerCase())
          .join(' and ')} that should be used soon.`
      : have_list.length > missing_list.length
        ? `You already have ${have_list
            .slice(0, 3)
            .map((h) => h.name.toLowerCase())
            .join(', ')}.`
        : null;

  return (
    <article className="rd">
      <div className="rd__top">
        <button className="rd__back" onClick={onBack} aria-label="Back">
          <span aria-hidden="true">←</span>
          <span>Kitchen</span>
        </button>
        <span className="rd__eyebrow">
          {recipe.tags?.[0] ?? recipe.effort}
        </span>
      </div>

      <header className="rd__hdr">
        <h1 className="rd__title">{recipe.title}</h1>
        <p className="rd__desc">{recipe.description}</p>
        <div className="rd__meta">
          <span>
            <span className="rd__metaval">{recipe.timeMinutes}</span> min
          </span>
          <span className="rd__sep">·</span>
          <span>{recipe.effort}</span>
          <span className="rd__sep">·</span>
          <span>
            <span className="rd__metaval">{pct}%</span> match
          </span>
          {recipe.author && (
            <>
              <span className="rd__sep">·</span>
              <span>by {recipe.author}</span>
            </>
          )}
        </div>
      </header>

      {whyLine && (
        <>
          <div className="rule-faint" />
          <section className="rd__why">
            <span className="rd__whymark">Shown because</span>
            <p>{whyLine}</p>
          </section>
        </>
      )}

      <div className="rule-faint" />

      <section className="rd__sec">
        <h2>You already have</h2>
        <ul className="rd__list">
          {have_list.map((r, i) => (
            <li key={`h-${i}`} className="rd__item rd__item--have">
              <span className="rd__check" aria-hidden="true">
                ✓
              </span>
              <span className="rd__itemname">{r.name.toLowerCase()}</span>
              {r.amount && (
                <span className="rd__itemamount">{r.amount}</span>
              )}
            </li>
          ))}
        </ul>
      </section>

      {missing_list.length > 0 && (
        <>
          <div className="rule-faint" />
          <section className="rd__sec">
            <h2>What's missing</h2>
            <ul className="rd__list">
              {missing_list.map((r, i) => (
                <li key={`m-${i}`} className="rd__item rd__item--miss">
                  <span className="rd__miss-mark" aria-hidden="true">
                    —
                  </span>
                  <span className="rd__itemname">{r.name.toLowerCase()}</span>
                  {r.amount && (
                    <span className="rd__itemamount">{r.amount}</span>
                  )}
                  <button
                    className="rd__buy"
                    onClick={() => onAddMissingToBuy(r.name)}
                  >
                    add to buy
                  </button>
                </li>
              ))}
            </ul>
          </section>
        </>
      )}

      <div className="rule-faint" />

      <section className="rd__sec">
        <h2>Steps</h2>
        <ol className="rd__steps">
          {recipe.steps.map((s, i) => (
            <li key={i}>
              <span className="rd__stepnum">{String(i + 1).padStart(2, '0')}</span>
              <span className="rd__steptext">{s}</span>
            </li>
          ))}
        </ol>
      </section>

      {useSoonMatches.length > 0 && (
        <>
          <div className="rule-faint" />
          <section className="rd__reminder">
            <p>
              <span className="rd__reminderlabel">Use soon · </span>
              Cook this within a day or two to make the most of your{' '}
              {useSoonMatches.map((u) => u.name.toLowerCase()).join(' and ')}.
            </p>
          </section>
        </>
      )}

      <div className="rd__foot" />
    </article>
  );
}
