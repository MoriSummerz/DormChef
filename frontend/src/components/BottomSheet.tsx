import { useEffect } from 'react';
import type { Ingredient, IngredientState, Recipe } from '../types';
import './BottomSheet.css';

type Props = {
  ingredient: Ingredient | null;
  recipes: Recipe[];
  onClose: () => void;
  onSetState: (id: string, state: IngredientState) => void;
  onRemove: (id: string) => void;
  onOpenRecipe: (id: string) => void;
};

const STATES: { value: IngredientState; label: string; hint: string }[] = [
  { value: 'in_stock', label: 'In stock', hint: 'have plenty' },
  { value: 'low', label: 'Low', hint: 'running out' },
  { value: 'use_soon', label: 'Use soon', hint: 'a day or two' },
  { value: 'out', label: 'Out', hint: 'move to buy' },
  { value: 'excluded', label: 'Skip', hint: 'hide from recipes' },
];

const norm = (s: string) => s.trim().toLowerCase();

export function BottomSheet({
  ingredient,
  recipes,
  onClose,
  onSetState,
  onRemove,
  onOpenRecipe,
}: Props) {
  useEffect(() => {
    function onKey(e: KeyboardEvent) {
      if (e.key === 'Escape') onClose();
    }
    if (ingredient) window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [ingredient, onClose]);

  if (!ingredient) return null;

  const used = recipes.filter((r) =>
    r.ingredients.some((i) => norm(i.name) === norm(ingredient.name))
  );

  return (
    <div className="bs" onClick={onClose} role="dialog" aria-modal="true">
      <div
        className="bs__sheet"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="bs__handle" aria-hidden="true" />
        <header className="bs__hdr">
          <div>
            <h2 className="bs__eyebrow">Ingredient</h2>
            <h3 className="bs__title">{ingredient.name}</h3>
            {ingredient.amount && (
              <p className="bs__amount">{ingredient.amount}</p>
            )}
          </div>
          <button className="bs__close" onClick={onClose} aria-label="Close">
            ×
          </button>
        </header>

        <div className="rule-faint" />

        <section className="bs__sec">
          <h2 className="bs__sechead">State</h2>
          <div className="bs__states">
            {STATES.map((s) => (
              <button
                key={s.value}
                className={`bs__state ${ingredient.state === s.value ? 'bs__state--on' : ''}`}
                onClick={() => onSetState(ingredient.id, s.value)}
              >
                <span className={`bs__statedot bs__statedot--${s.value}`} />
                <span className="bs__statelabel">{s.label}</span>
                <span className="bs__statehint">{s.hint}</span>
              </button>
            ))}
          </div>
        </section>

        {used.length > 0 && (
          <>
            <div className="rule-faint" />
            <section className="bs__sec">
              <h2 className="bs__sechead">
                Shows up in {used.length} {used.length === 1 ? 'recipe' : 'recipes'}
              </h2>
              <ul className="bs__usedlist">
                {used.slice(0, 6).map((r) => (
                  <li key={r.id}>
                    <button
                      className="bs__usedbtn"
                      onClick={() => {
                        onOpenRecipe(r.id);
                      }}
                    >
                      <span>{r.title}</span>
                      <span className="bs__usedarrow" aria-hidden="true">
                        →
                      </span>
                    </button>
                  </li>
                ))}
              </ul>
            </section>
          </>
        )}

        <div className="rule-faint" />
        <div className="bs__foot">
          <button className="bs__remove" onClick={() => onRemove(ingredient.id)}>
            Remove from kitchen
          </button>
        </div>
      </div>
    </div>
  );
}
