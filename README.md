# bah-cascade-intervention

Research project on how network growth mechanisms and group-level interventions
affect cascade dynamics in social networks.

The project combines stochastic network generation with homophily and group-size
interventions, threshold cascade simulations, Monte Carlo experiments, and
statistical analysis of the resulting cascades.

## Status

The deterministic core is implemented: network growth with homophily, the
two-phase growth intervention, the threshold cascade engine, and the network and
cascade metrics. The storage and runner layers of the minimum functional pipeline
are in place, and `notebooks/demo.ipynb` exercises the whole path, from 100 base
graphs to 250,000 cascades over five phase-2 arms.

The descriptive analysis and the scaled final run are still pending. Phase status
and exit criteria are tracked in `docs/roadmap.md`.

- `docs/model.md` — network growth, cascade model, experimental design, metrics,
  and analysis plan.
- `docs/data-contracts.md` — files, columns, keys, invariants, and serialization.
- `docs/roadmap.md` — phase order, deliverables, and feasibility gate.

**Next steps.** The analysis plan now uses `Delta P(global)` as the primary paired
outcome and summarizes cascade sizes with a two-part scheme. The scale run comes
before the descriptive analysis: choose the execution strategy from the benchmark,
execute the full design at the provisional `R = 100`, and then run the analyses and
the precision report. `notebooks/benchmark.ipynb` stores the current projection and
can be re-run when a kernel or configuration changes.

## Design at a glance

- Two groups `A` and `B`; a node joins `A` with probability `p`.
- Homophily weight `h`, with a degree bag and rejection sampling for attachment.
- Two-phase growth: `N1 = 250` nodes in phase 1 and `N2 = 250` in phase 2, so
  `N = 500`.
- Factor grids `H = P = {0.10, 0.25, 0.50, 0.75, 0.90}` and `M = {2, 4, 8}`
  crossed, giving 75 baselines `(h1, p1, m)`; `Phi` is applied to every network.
- Full intervention grid: 24 interventions plus one control per baseline.
- Provisional replication `R = 100`, that is, 187,500 networks and 375 million
  cascades.

## Structure

```
src/bah_cascade/   package
tests/             test suite
docs/              specification and contracts
notebooks/         demonstration and analysis notebooks
results/           generated datasets (ignored by git)
reports/           derived analyses and figures (ignored by git)
```

## Setup

```powershell
uv sync
uv run ruff check .
uv run ruff format --check .
uv run pytest
```

Python 3.14 is the reference interpreter, pinned in `.python-version` and required
by `pyproject.toml`. Dependencies are managed with `uv` and locked in `uv.lock`.

## Documentation

- `AGENTS.md` — working rules.
- `docs/model.md` — model specification.
- `docs/data-contracts.md` — CSV contracts.
- `docs/roadmap.md` — phase status and exit criteria.
