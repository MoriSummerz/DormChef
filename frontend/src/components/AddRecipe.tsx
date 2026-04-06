import { useState } from 'react';
import type { Recipe, RecipeIngredient } from '../types';
import './AddRecipe.css';

type Props = {
  onBack: () => void;
  onSave: (
    recipe: Omit<Recipe, 'id'>
  ) => void;
};

export function AddRecipe({ onBack, onSave }: Props) {
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [timeMinutes, setTimeMinutes] = useState('20');
  const [effort, setEffort] = useState<Recipe['effort']>('easy');
  const [ingredients, setIngredients] = useState<RecipeIngredient[]>([
    { name: '' },
  ]);
  const [steps, setSteps] = useState<string[]>(['']);

  function updateIngredient(i: number, patch: Partial<RecipeIngredient>) {
    setIngredients((prev) =>
      prev.map((p, idx) => (idx === i ? { ...p, ...patch } : p))
    );
  }

  function addIngredient() {
    setIngredients((prev) => [...prev, { name: '' }]);
  }

  function removeIngredient(i: number) {
    setIngredients((prev) => prev.filter((_, idx) => idx !== i));
  }

  function updateStep(i: number, value: string) {
    setSteps((prev) => prev.map((s, idx) => (idx === i ? value : s)));
  }

  function addStep() {
    setSteps((prev) => [...prev, '']);
  }

  function removeStep(i: number) {
    setSteps((prev) => prev.filter((_, idx) => idx !== i));
  }

  const canSave =
    title.trim() &&
    ingredients.some((i) => i.name.trim()) &&
    steps.some((s) => s.trim());

  function handleSave() {
    if (!canSave) return;
    onSave({
      title: title.trim(),
      description: description.trim(),
      timeMinutes: Number(timeMinutes) || 20,
      effort,
      ingredients: ingredients.filter((i) => i.name.trim()),
      steps: steps.filter((s) => s.trim()),
      author: 'You',
    });
  }

  return (
    <div className="ar">
      <div className="ar__top">
        <button className="ar__back" onClick={onBack}>
          <span aria-hidden="true">←</span> Kitchen
        </button>
        <span className="ar__eyebrow">New recipe</span>
      </div>

      <header className="ar__hdr">
        <h1 className="ar__title">
          Share <em>a dish</em> from
          <br />
          your kitchen.
        </h1>
        <p className="ar__lede">
          Keep it honest. If you made it in 15 minutes with what was on the shelf,
          say so.
        </p>
      </header>

      <div className="rule-faint" />

      <section className="ar__sec">
        <label className="ar__field">
          <span className="ar__label">Title</span>
          <input
            className="ar__input ar__input--big"
            type="text"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="e.g. late-night fried rice"
          />
        </label>
        <label className="ar__field">
          <span className="ar__label">Description</span>
          <textarea
            className="ar__input ar__textarea"
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder="One honest line about what this dish is."
            rows={2}
          />
        </label>
        <div className="ar__inline">
          <label className="ar__field ar__field--half">
            <span className="ar__label">Time (min)</span>
            <input
              className="ar__input"
              type="number"
              value={timeMinutes}
              onChange={(e) => setTimeMinutes(e.target.value)}
              min="1"
            />
          </label>
          <label className="ar__field ar__field--half">
            <span className="ar__label">Effort</span>
            <div className="ar__seg">
              {(['easy', 'medium', 'involved'] as const).map((e) => (
                <button
                  key={e}
                  type="button"
                  className={`ar__segbtn ${effort === e ? 'ar__segbtn--on' : ''}`}
                  onClick={() => setEffort(e)}
                >
                  {e}
                </button>
              ))}
            </div>
          </label>
        </div>
      </section>

      <div className="rule-faint" />

      <section className="ar__sec">
        <div className="ar__sechead">
          <h2>Ingredients</h2>
          <button className="ar__add" onClick={addIngredient}>
            + add line
          </button>
        </div>
        <ul className="ar__list">
          {ingredients.map((ing, i) => (
            <li key={i} className="ar__ingrow">
              <span className="ar__ingidx">{i + 1}.</span>
              <input
                className="ar__input ar__input--flush"
                type="text"
                value={ing.name}
                placeholder="ingredient"
                onChange={(e) => updateIngredient(i, { name: e.target.value })}
              />
              <input
                className="ar__input ar__input--flush ar__input--amount"
                type="text"
                value={ing.amount ?? ''}
                placeholder="amount"
                onChange={(e) => updateIngredient(i, { amount: e.target.value })}
              />
              {ingredients.length > 1 && (
                <button
                  className="ar__remove"
                  onClick={() => removeIngredient(i)}
                  aria-label="Remove"
                >
                  ×
                </button>
              )}
            </li>
          ))}
        </ul>
      </section>

      <div className="rule-faint" />

      <section className="ar__sec">
        <div className="ar__sechead">
          <h2>Steps</h2>
          <button className="ar__add" onClick={addStep}>
            + add step
          </button>
        </div>
        <ol className="ar__steplist">
          {steps.map((s, i) => (
            <li key={i} className="ar__steprow">
              <span className="ar__stepnum">{String(i + 1).padStart(2, '0')}</span>
              <textarea
                className="ar__input ar__textarea ar__input--flush"
                value={s}
                placeholder="what happens next"
                rows={2}
                onChange={(e) => updateStep(i, e.target.value)}
              />
              {steps.length > 1 && (
                <button
                  className="ar__remove"
                  onClick={() => removeStep(i)}
                  aria-label="Remove"
                >
                  ×
                </button>
              )}
            </li>
          ))}
        </ol>
      </section>

      <div className="rule-faint" />

      <div className="ar__foot">
        <button
          className="ar__save"
          onClick={handleSave}
          disabled={!canSave}
        >
          Save to the book
        </button>
      </div>
    </div>
  );
}
