import type { MatchResult, Recipe } from '../types'
import './RecipeRow.css'

type Props = {
  recipe: Recipe
  match?: MatchResult
  onOpen: () => void
  emphasize?: boolean
}

export function RecipeRow({ recipe, match, onOpen, emphasize }: Props) {
  const missing = match?.missing ?? []
  const usesSoonItems = match?.usesSoonItems ?? []
  const pct = match ? Math.round(match.matchPct * 100) : null

  let matchWord = 'Ready'
  if (!match) {
    matchWord = recipe.effort
  } else if (missing.length === 1) {
    matchWord = 'Missing 1'
  } else if (missing.length === 2) {
    matchWord = 'Missing 2'
  } else if (missing.length > 2) {
    matchWord = `Missing ${missing.length}`
  }

  const reason =
    usesSoonItems.length > 0
      ? `Good rescue for ${usesSoonItems
          .slice(0, 2)
          .map((s) => s.toLowerCase())
          .join(' and ')}`
      : missing.length > 0
        ? `needs ${missing
            .slice(0, 2)
            .map((m) => m.toLowerCase())
            .join(', ')}`
        : null

  return (
    <li className={`rec ${emphasize ? 'rec--emphasize' : ''}`}>
      <button className="rec__btn" onClick={onOpen}>
        <div className="rec__top">
          <span className="rec__title">{recipe.title}</span>
          <span className="rec__meta">
            {recipe.timeMinutes} min · {matchWord}
          </span>
        </div>
        <div className="rec__desc">{recipe.description}</div>
        <div className="rec__foot">
          {pct !== null && (
            <span
              className={`rec__bar rec__bar--${missing.length === 0 ? 'full' : missing.length <= 2 ? 'near' : 'far'}`}
              aria-hidden="true"
            >
              <span style={{ width: `${pct}%` }} />
            </span>
          )}
          {reason && <span className="rec__reason">{reason}</span>}
        </div>
      </button>
    </li>
  )
}
