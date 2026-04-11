import type { Ingredient, MatchResult, Recipe } from '../types'

const STAPLES = new Set(['salt', 'pepper', 'water'])

const norm = (s: string) => s.trim().toLowerCase()

/**
 * Match recipes against current kitchen state.
 * Returns the list sorted by useful-now-ness:
 *   1. can cook now (zero missing) — ranked by how many "use_soon" items it uses
 *   2. almost there (1–2 missing)
 *   3. the rest (3+ missing)
 */
export function matchRecipes(recipes: Recipe[], ingredients: Ingredient[]): MatchResult[] {
  const have = new Map<string, Ingredient>()
  const excluded = new Set<string>()
  for (const i of ingredients) {
    const key = norm(i.name)
    if (i.state === 'excluded') {
      excluded.add(key)
      continue
    }
    if (i.state === 'out') continue
    have.set(key, i)
  }

  const results: MatchResult[] = recipes
    .filter((r) => !r.ingredients.some((ri) => excluded.has(norm(ri.name))))
    .map((recipe) => {
      const required = recipe.ingredients.filter((ri) => !ri.optional)
      const matched: string[] = []
      const missing: string[] = []
      const usesSoonItems: string[] = []

      for (const ri of required) {
        const key = norm(ri.name)
        if (STAPLES.has(key)) {
          matched.push(ri.name)
          continue
        }
        const h = have.get(key)
        if (h) {
          matched.push(ri.name)
          if (h.state === 'use_soon') usesSoonItems.push(h.name)
        } else {
          missing.push(ri.name)
        }
      }

      const matchPct = required.length ? matched.length / required.length : 1

      return { recipe, matched, missing, matchPct, usesSoonItems }
    })

  results.sort((a, b) => {
    // Primary: by missing count ascending
    if (a.missing.length !== b.missing.length) return a.missing.length - b.missing.length
    // Secondary: recipes that rescue "use soon" items first
    if (a.usesSoonItems.length !== b.usesSoonItems.length)
      return b.usesSoonItems.length - a.usesSoonItems.length
    // Tertiary: shorter time first
    return a.recipe.timeMinutes - b.recipe.timeMinutes
  })

  return results
}

export function matchLabel(m: MatchResult): string {
  if (m.missing.length === 0) return 'Ready'
  if (m.missing.length === 1) return 'Missing 1'
  if (m.missing.length === 2) return 'Missing 2'
  return `Missing ${m.missing.length}`
}

/** "Buy for leverage": items that, if bought, would unlock the most new recipes. */
export function leverageBuys(
  recipes: Recipe[],
  ingredients: Ingredient[],
  top = 4,
): { name: string; unlocks: number }[] {
  const state = matchRecipes(recipes, ingredients)
  const blocked = state.filter((m) => m.missing.length > 0 && m.missing.length <= 3)
  const counts = new Map<string, number>()
  for (const m of blocked) {
    for (const name of m.missing) {
      counts.set(name, (counts.get(name) ?? 0) + 1)
    }
  }
  return Array.from(counts.entries())
    .map(([name, unlocks]) => ({ name, unlocks }))
    .sort((a, b) => b.unlocks - a.unlocks)
    .slice(0, top)
}
