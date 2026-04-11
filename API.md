# DormChef — Backend API Contract

This document describes the REST API the frontend expects. The backend (FastAPI)
should implement these endpoints. The current frontend works against in-memory
mock data (`src/data/mockData.ts`) and will swap to real calls by pointing a
small client layer at these endpoints.

## Conventions

- Base URL: `/api`
- All requests/responses are `application/json; charset=utf-8`
- IDs are opaque strings (UUIDs or short slugs)
- Timestamps are ISO-8601 strings in UTC (`2026-04-05T19:30:00Z`)
- `snake_case` on the wire; the frontend maps to `camelCase` in its own layer
- Errors: standard HTTP status codes with a body `{ "detail": "…" }`

---

## Domain Model

### `Recipe`

| field           | type                                 | notes                                        |
| --------------- | ------------------------------------ | -------------------------------------------- |
| `id`            | string                               | server-assigned                              |
| `title`         | string                               | 1–80 chars                                   |
| `description`   | string                               | 0–240 chars                                  |
| `time_minutes`  | integer                              | total time to cook                           |
| `effort`        | `"easy" \| "medium" \| "involved"`   |                                              |
| `author`        | string \| null                       | display name                                 |
| `tags`          | string[]                             | free-form, e.g. `"vegetarian"`, `"rescue"`   |
| `ingredients`   | `RecipeIngredient[]`                 | ordered                                      |
| `steps`         | string[]                             | ordered, one action per item                 |
| `created_at`    | string                               | ISO-8601                                     |

### `RecipeIngredient`

| field      | type     | notes                          |
| ---------- | -------- | ------------------------------ |
| `name`     | string   | canonical lowercase preferred  |
| `amount`   | string \| null | free-text, e.g. `"2 tbsp"` |
| `optional` | boolean  | default `false`                |

### `Ingredient` (kitchen item — user's pantry state)

| field         | type                                                                    | notes                      |
| ------------- | ----------------------------------------------------------------------- | -------------------------- |
| `id`          | string                                                                  |                            |
| `name`        | string                                                                  | display name               |
| `state`       | `"in_stock" \| "low" \| "use_soon" \| "out" \| "excluded"`              |                            |
| `category`    | `"produce" \| "dairy" \| "pantry" \| "protein" \| "frozen" \| "other"` | optional                   |
| `amount`      | string \| null                                                          | free-text                  |
| `use_by_days` | integer \| null                                                         | days until urgent          |
| `updated_at`  | string                                                                  |                            |

---

## Endpoints

### Recipes

#### `GET /api/recipes`

List recipes.

Query params:

| name     | type   | notes                              |
| -------- | ------ | ---------------------------------- |
| `q`      | string | text search: title, desc, tags, ingredients |
| `tag`    | string | filter by tag                      |
| `limit`  | int    | default 50, max 100                |
| `cursor` | string | opaque pagination token            |

Response `200 OK`:

```json
{
  "items": [Recipe, ...],
  "next_cursor": "abc" | null
}
```

#### `POST /api/recipes`

Create a recipe.

Request body:

```json
{
  "title": "Shakshuka",
  "description": "Eggs poached in a warm tomato sauce.",
  "time_minutes": 25,
  "effort": "easy",
  "author": "You",
  "tags": ["breakfast", "vegetarian"],
  "ingredients": [
    {"name": "eggs", "amount": "3–4", "optional": false},
    {"name": "tomatoes", "amount": "3", "optional": false}
  ],
  "steps": [
    "Warm olive oil in a pan...",
    "Add garlic..."
  ]
}
```

Response `201 Created`: the created `Recipe` (with `id` and `created_at`).

Validation errors return `422 Unprocessable Entity`.

#### `GET /api/recipes/{id}`

Response `200 OK`: `Recipe`. `404` if not found.

---

### Ingredient-based search — **"What's in my fridge?"**

This is the core feature. Takes a list of ingredient names (as strings) and
returns recipes ranked by how closely they match.

#### `POST /api/search/by-ingredients`

Request body:

```json
{
  "have": ["eggs", "tomato", "onion", "garlic", "olive oil"],
  "exclude": ["mushrooms"],
  "max_missing": 2,
  "limit": 20
}
```

| field         | type       | default | notes                                                 |
| ------------- | ---------- | ------- | ----------------------------------------------------- |
| `have`        | string[]   | —       | required; ingredients available to the user           |
| `exclude`     | string[]   | `[]`    | hard filter: recipes containing any of these skipped  |
| `max_missing` | int        | `99`    | only return recipes missing ≤ N required ingredients  |
| `limit`       | int        | 20      | max results                                           |

Name matching is **case-insensitive**, trims whitespace, and normalises
common plurals on the backend (`eggs` ↔ `egg`, `tomatoes` ↔ `tomato`).
Staples (`salt`, `pepper`, `water`) are assumed available by default.

Response `200 OK`:

```json
{
  "results": [
    {
      "recipe": Recipe,
      "matched": ["eggs", "tomatoes", "onion", "garlic", "olive oil"],
      "missing": ["paprika"],
      "match_pct": 0.86,
      "uses_soon_items": []
    }
  ]
}
```

**Ranking** (server-side, matches what the UI expects):

1. Ascending by `missing` count
2. Descending by `uses_soon_items` count (used when the caller passes full
   kitchen state via `POST /api/search/from-kitchen`; see below)
3. Ascending by `time_minutes`

---

### Kitchen state (pantry)

The kitchen is treated as a single user's current pantry. For the MVP this can
be a single global kitchen; user auth can be layered in later.

#### `GET /api/kitchen/ingredients`

Response `200 OK`:

```json
{ "items": [Ingredient, ...] }
```

#### `POST /api/kitchen/ingredients`

Add an ingredient.

Request body:

```json
{
  "name": "Spinach",
  "state": "use_soon",
  "amount": "half a bag",
  "use_by_days": 1,
  "category": "produce"
}
```

If an ingredient with the same normalised name already exists, the server
should **upsert**: update the state instead of creating a duplicate.

Response `201 Created`: the `Ingredient`.

#### `PATCH /api/kitchen/ingredients/{id}`

Partial update. Body: any subset of `{state, amount, use_by_days, category, name}`.

Response `200 OK`: the updated `Ingredient`.

#### `DELETE /api/kitchen/ingredients/{id}`

Response `204 No Content`.

---

### Kitchen-aware recipe suggestions (convenience)

#### `POST /api/search/from-kitchen`

Server reads the current kitchen state and returns the same shape as
`/api/search/by-ingredients`. Frontend uses this to render the
**Cook now / Almost there / Worth buying** sections on the home screen
without shipping the whole pantry in each request.

Request body (optional):

```json
{ "max_missing": 3, "limit": 30 }
```

Response `200 OK`:

```json
{
  "results": [
    {
      "recipe": Recipe,
      "matched": [...],
      "missing": [...],
      "match_pct": 1.0,
      "uses_soon_items": ["spinach", "yogurt"]
    }
  ],
  "leverage_buys": [
    { "name": "lemon", "unlocks": 5 },
    { "name": "tortillas", "unlocks": 4 }
  ]
}
```

`leverage_buys` is the "Worth buying" list: items that, if purchased, would
unlock the most currently-blocked recipes (missing ≤ 3).

---

## HTTP Status summary

| code | meaning                                                |
| ---- | ------------------------------------------------------ |
| 200  | success                                                |
| 201  | created                                                |
| 204  | deleted                                                |
| 400  | malformed request                                      |
| 404  | resource not found                                     |
| 422  | validation failed (pydantic)                           |
| 500  | server error                                           |

## Example FastAPI route stubs

```python
@router.post("/search/by-ingredients", response_model=SearchResponse)
def search_by_ingredients(body: SearchRequest) -> SearchResponse: ...

@router.get("/recipes", response_model=RecipePage)
def list_recipes(q: str | None = None, tag: str | None = None,
                 limit: int = 50, cursor: str | None = None) -> RecipePage: ...

@router.post("/recipes", response_model=Recipe, status_code=201)
def create_recipe(body: RecipeCreate) -> Recipe: ...
```

## Notes for the backend implementer

- Normalise ingredient names on **write** (lowercase, trim, strip trailing
  punctuation). Keep a separate `display_name` if exact casing matters.
- Consider a simple alias table: `{"scallion": "green onion"}`.
- For matching at scale, maintain a reverse index: `ingredient -> [recipe_id]`.
- The frontend already knows how to compute matches locally against mock data,
  so the two implementations can be cross-checked.
