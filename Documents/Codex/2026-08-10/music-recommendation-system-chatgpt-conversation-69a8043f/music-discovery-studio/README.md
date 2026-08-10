# Resonance — Music Discovery Studio

Resonance is a portfolio-quality, intent-based music discovery experience. It is deliberately **not** a streaming-platform clone: a listener describes a moment, controls how unfamiliar the results feel, gets a transparent reason for every recommendation, and can save their evolving taste profile.

The app ships with a small fictional demo catalog. It does not play music, scrape platforms, use copyrighted lyrics, or claim a machine-learning model that is not present.

## Highlights

- Premium responsive dark interface with subtle 3D vinyl/orb atmosphere, card depth, ambient lighting, and reduced-motion support.
- Landing, sign-up/sign-in, skippable onboarding, discovery, dashboard, library, and profile/password pages.
- Secure member sessions through HTTP-only, signed cookies; passwords are hashed with bcrypt through `passlib`.
- Mutation requests use a same-origin CSRF token, credential routes are throttled, and API responses include defensive browser security headers.
- Real guest mode: an opaque HTTP-only cookie is generated server-side, and only its keyed digest is stored. Guest preferences, feedback, library, and history are scoped to that browser session.
- Optional guest-to-account migration during registration.
- Explainable content-based ranking using TF-IDF/cosine similarity plus clearly named intent, context, feedback, familiarity, novelty, recent-exposure, and diversity signals.
- Listening paths that sequence selected tracks from familiar to more adventurous; likes, skips, dislikes, saved songs, history, and artist exclusions persist. Recent exposure is softly rotated down when alternatives exist.
- Accessible semantic controls, keyboard focus, labeled inputs, visible focus states, touch-friendly cards, and graceful empty/loading/error states.

## Architecture

```text
FastAPI + Jinja templates + vanilla JavaScript/CSS
                 |
          session / guest actor
                 |
       SQLAlchemy ownership filter
                 |
SQLite locally  <--- DATABASE_URL ---> PostgreSQL later
                 |
fictional local catalog -> TF-IDF retrieval -> weighted reranking -> explanation payload
```

The recommendation baseline remains intentionally understandable. `app/recommender.py` builds a TF-IDF representation from the catalog’s genre, mood, language, BPM/tempo-oriented descriptors, tags, and descriptions. It retrieves candidates from the listener’s intent, applies explicit metadata/feedback weights, then performs a small diversity-aware rerank. The UI displays those components under “Why this?”. It is a transparent content-ranking system, not an ML-personalization claim.

## Recommendation pipeline

The catalog contains 72 hand-authored, fully fictional tracks. Each record contains title, fictional artist, genre, mood, energy (0–1), tempo/BPM, language, popularity, year, tags, and a short descriptive field. `local_catalog()` is the intentionally small catalog-adapter seam for a future licensed provider.

At request time the pipeline is:

1. TF-IDF/cosine retrieval over catalog text (genre, mood, language, tags, description).
2. Transparent weighted reranking using actual catalog and account signals: intent relevance, selected mood/language/activity, genre-family overlap, energy alignment, favorite artists, feedback affinity, familiarity/novelty, and recent exposure.
3. A greedy diversity pass discourages repeated artist, genre, and mood combinations in one result set.
4. Artist exclusions and disliked/skip feedback filter candidates before ranking.

Every explanation is assembled from positive or negative signals that were actually applied to that track. Excluded artists never appear in a result set, so the product does not invent an exclusion explanation for a track it did not rank.

## Offline evaluation

`app/evaluation.py` evaluates the same public recommender against three hand-labelled local cases: calm acoustic reading, energetic workout, and instrumental study. This is an offline behavior check on the fictional dataset—not evidence of real listener satisfaction or production performance.

Current deterministic results at K=5:

| Metric | Result |
| --- | ---: |
| Precision@5 | 0.867 |
| Recall@5 | 0.735 |
| Intra-list diversity | 0.525 |
| Catalog coverage across cases | 0.208 |

The accompanying tests validate ranking metadata, exclusions, history rotation, explanation components, diversity, and metric calculations. A real evaluation later should use consented interaction data, temporal splits, and online product metrics.

## Main files

- `app/main.py` — FastAPI routes, session/guest identity boundary, validation, and application services.
- `app/database.py` — SQLAlchemy models and local schema initialization/migration support.
- `app/security.py` — bcrypt password handling and keyed guest-token digests.
- `app/recommender.py` — explainable content ranking and taste summary.
- `app/templates/` and `app/static/` — responsive UI with no frontend build step.
- `tests/` — API, auth, isolation, feedback, and ranking coverage.

## Local setup

Requires Python 3.11+.

```powershell
cd music-discovery-studio
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload
```

Visit `http://127.0.0.1:8000`.

## Environment variables

Copy `.env.example` to `.env`; never commit the real `.env` file.

| Variable | Local default | Purpose |
| --- | --- | --- |
| `DATABASE_URL` | project-local SQLite database | SQLAlchemy database URL. Set to a PostgreSQL URL when deploying. |
| `SESSION_SECRET` | development placeholder | Long random value used to sign member sessions and derive guest-token digests. Must be replaced in production. |
| `SESSION_HTTPS_ONLY` | `false` | Set `true` behind HTTPS to mark cookies `Secure`. |
| `APP_ENV` | `development` | Set to `production`/`prod` to require a 32+ character session secret and HTTPS-only cookies at startup. |

For PostgreSQL, install requirements (including the supplied `psycopg` driver), provision an empty database, and set for example:

```text
DATABASE_URL=postgresql+psycopg://resonance:password@localhost:5432/resonance
SESSION_HTTPS_ONLY=true
APP_ENV=production
```

The models use portable SQLAlchemy types. A small startup migration preserves the original prototype’s **SQLite** `feedback(visitor_id, ...)` records by converting them into historical guest sessions. It also normalizes excluded-artist keys, safely removes pre-existing duplicate actor/item rows, and creates actor-scoped unique/query indexes. Fresh databases additionally receive database-level owner and feedback-action checks. For a non-empty production PostgreSQL database, use a reviewed migration tool such as Alembic before deployment; the lightweight compatibility migration intentionally refuses to alter a legacy PostgreSQL schema automatically.

### Security controls

- All JSON mutations require an `X-CSRF-Token` header matching the `md_csrf` same-site cookie. The browser client obtains that cookie from the initial page/API GET; it is not stored in local storage.
- Member and guest identifiers remain HTTP-only cookies. API responses are marked `no-store` and include CSP, frame, MIME-sniffing, referrer, and permissions-policy headers.
- Registration, sign-in, and password changes are protected by a conservative in-process sliding-window limit. For multi-worker production deployments, replace that limiter with a shared Redis/API-gateway limit before scaling horizontally.

## Tests and verification

```powershell
pytest -q
```

The test pyramid is deliberately weighted toward fast API/integration coverage:

| Area | Test type | Coverage |
| --- | --- | --- |
| Ranking | Unit/API | content ranking, disliked-track removal, high-discovery behavior, explanation components, listening path |
| Auth | API integration | registration validation, duplicate prevention, sign-in/sign-out, protected account route |
| Security/integrity | API integration | CSRF enforcement, security headers, login throttling, actor-scoped uniqueness |
| Guest privacy | API integration | separate browser clients cannot read each other’s feedback; legacy visitor-id URL is retired |
| Persistence | API integration | like/skip updates, recommendation history, saved actor-scoped records |
| UI | Manual smoke | desktop and narrow mobile layout, keyboard focus, non-hover controls, reduced motion |

## Screens / visual direction

The product uses abstract gradient “album” artwork instead of copied brand assets. The landing page’s animated vinyl and the app’s card parallax are atmospheric only; both are disabled or effectively static when `prefers-reduced-motion` is enabled.

## Honest limitations and next integration point

- The 72-track catalog in `app/catalog.py` is fictional, hand-authored, and intentionally limited.
- No real playback, audio analysis, explicit-content metadata, or licensed music API is wired in.
- Replace `app/catalog.py` with a licensed catalog adapter, preserving its metadata normalization and using only the provider’s approved attribution/playback paths.
- The current development schema is created with SQLAlchemy at startup. Add Alembic revision files before multi-environment or team production deployment.
- There is no account recovery/email-verification flow yet; add a transactional email provider and rate limiting before public deployment.
