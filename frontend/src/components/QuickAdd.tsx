import { useState } from 'react';
import './QuickAdd.css';

const SUGGESTED = ['Eggs', 'Yogurt', 'Spinach', 'Tomato', 'Pasta', 'Rice', 'Onion', 'Cheddar'];

type Props = {
  onAdd: (name: string) => void;
};

export function QuickAdd({ onAdd }: Props) {
  const [value, setValue] = useState('');

  function submit(name: string) {
    const n = name.trim();
    if (!n) return;
    onAdd(n);
    setValue('');
  }

  return (
    <div className="qa">
      <form
        className="qa__form"
        onSubmit={(e) => {
          e.preventDefault();
          submit(value);
        }}
      >
        <span className="qa__plus" aria-hidden="true">＋</span>
        <input
          className="qa__input"
          type="text"
          value={value}
          placeholder="Add what you have"
          onChange={(e) => setValue(e.target.value)}
          aria-label="Add ingredient"
        />
        {value && (
          <button
            type="submit"
            className="qa__go"
            aria-label={`Add ${value}`}
          >
            add
          </button>
        )}
      </form>
      <div className="qa__sugs" aria-label="Suggested">
        {SUGGESTED.map((s) => (
          <button key={s} className="qa__sug" onClick={() => submit(s)}>
            {s.toLowerCase()}
          </button>
        ))}
      </div>
    </div>
  );
}
