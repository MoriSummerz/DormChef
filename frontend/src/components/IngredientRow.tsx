import type { Ingredient } from '../types';
import './IngredientRow.css';

type Props = {
  ingredient: Ingredient;
  onCycle: () => void;
  onOpen: () => void;
};

const stateLabel: Record<Ingredient['state'], string> = {
  in_stock: '',
  low: 'low',
  use_soon: 'use soon',
  out: 'out',
  excluded: 'excluded',
};

export function IngredientRow({ ingredient, onCycle, onOpen }: Props) {
  const { name, state, amount, useByDays } = ingredient;

  const note =
    state === 'use_soon'
      ? useByDays === 1
        ? 'best today'
        : useByDays === 2
          ? 'within 2 days'
          : 'soon'
      : amount;

  return (
    <li className={`ing ing--${state}`}>
      <button
        className="ing__mark"
        onClick={onCycle}
        aria-label={`Mark ${name} as next state`}
      >
        <span className={`ing__dot ing__dot--${state}`} />
      </button>
      <button className="ing__body" onClick={onOpen}>
        <span className="ing__name">{name.toLowerCase()}</span>
        {note && <span className="ing__note">{note}</span>}
      </button>
      {state !== 'in_stock' && (
        <span className={`ing__state ing__state--${state}`}>
          {stateLabel[state]}
        </span>
      )}
    </li>
  );
}
