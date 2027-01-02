# Shopper Spectrum engineering roadmap

[Application and setup](README.md)

## Current scope

The offline build fits RFM clusters and product co-purchase scores. `hosted/main.py` reads the resulting SQLite catalog. The current export has four segments, 2,853 products and 14,215 directed recommendations.

The phases below are planned. Each exit check must pass before the next phase. Performance thresholds are proposed release criteria.

## Phase 1 · Immediate hardening and technical debt

**Handle incomplete catalogs and unsupported selections**

- [x] Validate the scaler order and three positive scales in `prepare_catalog.py`. Add checks for duplicate or orphaned product links, self-recommendations, nonfinite centers and scores outside the unit interval. Publish the catalog only after all checks succeed.
- [x] `/api/analyse` currently returns the same 404 when no match exists. Separate an unknown product from a known one with no supported peer. Return the valid segment with an empty recommendation list for the latter.

**Exit check** — Replace the fixed product ID 0 in `check_catalog.py` with a product from the exported catalog. Test a CSV where the first eligible product has no supported peer. Run against the approved CSV and a small boundary fixture. Match the reference segment and distance. Require ten distinct buyers per product and five shared buyers per recommended pair.

**Phase 1 verification** — Validated catalog relationships and scaler inputs. Distinguished unknown products from those without supported peers. Catalog tests, both peer states and a live mobile form.

## Phase 2 · Production infrastructure and CI/CD

**Release one catalog with both clients**

- [x] Add a multi-stage Dockerfile. Fit and validate with `retail.py` in a protected builder. Copy only the prepared `hosted/` directory into a slim runtime. Use Docker Compose to mount a read-only fixture catalog for API tests.
- [x] In GitHub Actions run Ruff, catalog checks on a small fixture, and HTTP tests for `/api/catalog` and `/api/analyse`. Keep the actual transaction file off public runners. Build the approved release in a protected job.

**Exit check** — Promote Vercel first and verify the Pages origin with the same release ID. A stale product ID must trigger a catalog refresh. Keep the previous client and database pair for rollback.

**Phase 2 delivery** — See [container release](README.md#container-release) for reproducible checks, deployment gates and rollback.

## Phase 3 · Observability and benchmarking

**Measure recommendation coverage and drift**

- [ ] Add structured ingestion counters for accepted, excluded and malformed rows. Log API route, status, catalog version, match count and latency without storing customer IDs, shopping inputs or order histories.
- [ ] Use a chronological holdout. Fit on earlier invoices, then report hit rate at five, catalog coverage and empty-result rate on later baskets. Compare with an item-popularity baseline and store the date boundary.

**Exit check** — Publish p95 analysis time and per-segment proportions with each build. Block unexplained support violations and flag a drop in coverage greater than five percentage points against the prior approved catalog.

## Phase 4 · Advanced feature expansion

**Explore segment movement over time**

- [ ] After chronological evaluation is stable, build monthly aggregate snapshots from independently authorized exports. Match segments by profile characteristics rather than numeric cluster IDs. Display counts and date ranges with each trend.
- [ ] Allow opt-in relevance feedback as aggregate helpful and unhelpful counts by catalog version. Keep source transactions and individual histories out of the hosted store.

**Exit check** — Show two months side by side and verify totals against an offline query. Suppress small cohorts. Promote a reranker only if it beats the baseline on held-out hit rate without reducing support or coverage below the agreed floor.
