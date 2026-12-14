# Roadmap

**Version:** 0.3.1
**Status:** active
**Last updated:** 2026-12-14

This document tracks phases, deliverables, and exit criteria. Scientific decisions
live in `docs/model.md`, Section 8. Artifact details live in
`docs/data-contracts.md`.

## 1. Principles

- Flat package `src/bah_cascade/`: no subpackages, no per-directory READMEs.
- Functions and frozen dataclasses. No class hierarchies, plugin systems, or
  service layers.
- Python API only. There is no command-line interface and no `__main__.py`.
  Execution happens from scripts or notebooks.
- `config.py` holds named, immutable configurations. No external config parser.
- `numpy` and `pandas` may be used across the core, storage, runner, and
  analysis layers; `matplotlib` is used for reporting and notebooks;
  `networkx` is used for drawing and test cross-checks; `scipy.sparse` provides
  the batched cascade kernel.
- Current dependencies are kept. New dependencies require explicit approval.
- The runner is the only writer of `results/`; analysis writes only to `reports/`.
- Notebook execution outputs are committed only with explicit authorization for
  that notebook. Otherwise they are cleared before commit.
- One commit per phase, Conventional Commits, one topic per commit.

## 2. Target layout

```
bah-cascade-intervention/
├── AGENTS.md
├── README.md
├── pyproject.toml
├── uv.lock
├── .python-version
├── docs/
│   ├── model.md
│   ├── data-contracts.md
│   └── roadmap.md
├── notebooks/
│   ├── benchmark.ipynb
│   └── demo.ipynb
├── src/bah_cascade/
│   ├── __init__.py
│   ├── config.py
│   ├── rng.py
│   ├── growth.py
│   ├── cascade.py
│   ├── metrics.py
│   ├── storage.py
│   ├── runner.py
│   └── benchmark.py
├── tests/
│   ├── test_config.py
│   ├── test_growth.py
│   ├── test_cascade.py
│   ├── test_metrics.py
│   ├── test_storage.py
│   ├── test_runner.py
│   ├── test_rng.py
│   └── test_benchmark.py
├── results/.gitignore
└── reports/.gitignore
```

`analysis.py` and `notebooks/analysis.ipynb` are added in Phase 4. `notebooks/` is
a new top-level directory approved by this plan. The notebooks are committed
without execution outputs unless an explicit authorization keeps them.

## 3. Phases

| Phase | Status | Goal | Exit criterion |
|---|---|---|---|
| 0. Repository baseline | completed | Coherent repo, no stale artifacts | `uv sync` works; clean tree |
| 1. Deterministic core | completed | Correct networks and cascades | `ruff` and `pytest` green |
| 2. Minimum functional pipeline | completed | Contract-valid run plus demo notebook | Smoke run validates; notebook runs |
| 3. Scale and final run | completed | Make 375M cascades viable | Throughput measured; full run validates |
| 4. Descriptive analysis | pending | Answer the study questions | Reports generated from a validated run; precision report |

### Phase 0 — Repository baseline

**Status:** completed.

Tasks:

- [x] Delete stale artifacts from the previous architecture:
  `results/calibration__*/`, `results/calibration_*.log`, and
  `results/benchmark.csv`.
- [x] Create `src/bah_cascade/__init__.py` so the declared package builds.
- [x] Update `AGENTS.md`: remove `docs/decisions/` from the source-of-truth list
  and renumber the remaining entries.
- [x] Update `README.md`: replace the planned ADR line with a reference to
  `docs/roadmap.md`.
- [x] Write this roadmap.
- [x] Commit the current documentation set: `model.md`, `data-contracts.md`,
  `roadmap.md`, and the cleaned tree.

Exit criteria:

- `uv sync` completes.
- `git status` is clean after the commit.
- No generated artifacts remain outside the ignored directories.

### Phase 1 — Deterministic core

**Status:** completed.

Tasks:

- `config.py`: frozen dataclasses for network, cascade, and design parameters;
  named configurations `SMOKE`, `DEMO`, and `PILOT`; validation; canonical JSON
  hash.
- `rng.py`: `SeedSequence` derivation with explicit keys per stream.
- `growth.py`: three seed-graph regimes, degree bag, homophily rejection, two-phase
  growth.
- `cascade.py`: synchronous threshold rule, exhaustive seeds, `S_N`, `S_A`, `S_B`,
  `t_s`, `is_global`.
- `metrics.py`: degrees, medians, components, cross and within edge counts.
- Unit tests with hand-computed values: `m=1`, `m0=4`, `h1=0` gives `K_{2,2}`;
  `h1=1` gives two `K_2`; intermediate `h1` gives `K_4`.

Exit criteria:

- Every node has degree at least `m`.
- No self-loops and no multiple edges.
- Bag multiplicity equals degree at every step.
- The same seed reproduces the same network exactly.
- A hand-built cascade reproduces the expected `S_N` and `t_s`.
- `uv run ruff check .`, `uv run ruff format --check .`, and `uv run pytest` pass.

### Phase 2 — Minimum functional pipeline

**Status:** completed.

Tasks:

- `storage.py`: deterministic `networks.csv` and cascade gzip writes (`LF`, UTF-8
  without BOM, gzip level 9 with `mtime=0`), readers, and
  `validate_run(run_dir)`. `metadata.json` may contain timestamps and is not
  required to be byte-identical.
- `runner.py`: `run(seed, config, output_dir) -> Path`; controls and interventions
  from a shared `G0`; direct writes to the final run directory with
  `metadata.status` tracking `running`, `completed`, or `failed`; resume by
  `network_id` using `networks.csv` as the manifest; one cascade partition per
  `baseline_id`.
- Integration test with `tmp_path` and a tiny configuration (`N1=20`, `N2=10`).
- `DEMO` configuration: 100 replicates, `m=2`, `N1=250`, `N2=250`, `h1=0.5`,
  `p1=0.25`, and phase-2 arms `(0.10, 0.25)`, the baseline `(0.5, 0.25)`, and
  `(0.90, 0.25)`. The demo notebook extends these arms locally to the full
  homophily grid without changing `config.py`.
- `notebooks/demo.ipynb`.

Exit criteria:

- A smoke run writes `metadata.json`, `networks.csv`, and
  `cascades/*.csv.gz`.
- `validate_run` accepts the smoke run and rejects a corrupted copy.
- The notebook runs end to end; its outputs are cleared before commit unless
  their retention is explicitly authorized.
- `ruff` and `pytest` pass.

**The minimum functional milestone is reached at the end of this phase.**

### Phase 2 notebook

**File:** `notebooks/demo.ipynb`.

**Configuration:** `DEMO` for the phase-1 parameters, sizes, and threshold, with
100 replicates, `m=2`, `N1=250`, `N2=250`, `N=500`, `h1=0.5`, `p1=0.25`, and
`phi=0.15`. The notebook extends the phase-2 arms locally to the full homophily
grid `h2 in {0.10, 0.25, 0.50, 0.75, 0.90}` with `p2 = p1 = 0.25`; the baseline
`(0.5, 0.25)` sits in the center. `config.py` is not modified by the notebook.

**Content:**

1. Derive 100 base seeds and generate 100 independent `G0` graphs from the
   phase-1 parameters.
2. From each `G0`, continue growth into the five phase-2 arms using independent
   intervention seeds.
3. Run one cascade per node at `phi=0.15` on all 500 networks, for 250,000
   cascades in total.
4. Draw a single 1x5 panel with one representative `G0` and its five final
   networks. Each panel uses its own `spring_layout` coordinates with a
   deterministic seed, so the layout is not shared across the arms. Nodes are
   colored by group and sized proportionally to their degree on a shared scale.
   The representative `G0` is the replicate whose baseline mean `S_N` is closest
   to the median baseline mean across the 100 replicates.
5. Draw a two-panel graph of per-`G0` summaries across the five arms. The left
   panel shows the per-network probability of a global cascade; the right panel
   shows the per-network mean `t_s` over global cascades only. The arms are
   ordered by `h2`, so the baseline `(0.5, 0.25)` sits in the center. A network
   with no global cascade has no conditional mean, so its line is broken at that
   arm; the black line is the mean across `G0` over the networks where the
   quantity is defined.
6. Draw a 2x5 grid of 10-bin step histograms of `S_N`, normalized to the fraction
   of cascades per bin, with one column per arm: the top row pools all `G0`
   (50,000 cascades per arm) and the bottom row shows the representative `G0`
   (500 cascades per arm). Draw an equivalent 2x5 grid for `t_s` restricted to
   global cascades, using integer-centered bins.
7. Show a summary table whose rows are the arms and whose columns are metrics:
   the mean, median, interquartile range, and global cascade fraction of `S_N`,
   the conditional global-cascade probabilities `P(global | seed in A)` and
   `P(global | seed in B)`, plus network topology metrics averaged over the 100
   networks of each arm (edges, mean and maximum degree, cross-group edge
   fraction, number of components, and largest component size).

The notebook is a descriptive micro-experiment for integration testing. It uses
the public functions directly, does not call the runner, and does not write a run.
It therefore does not require a new value in the `design` field of
`metadata.json`. The 500-node configuration is a demonstration outside the study
design defined in `docs/model.md`; it does not implement the Phase 4 analyses.

**Dependencies:** `jupyter`, `nbclient`, and `nbconvert` are development
dependencies for executing and validating the notebook. The notebook does not
import `scipy`: `networkx.spring_layout` uses its sparse solver and optimizer for
graphs with 500 or more nodes, which is the size used by the notebook. `scipy` is
now a runtime dependency because the batched cascade kernel uses `scipy.sparse`;
see Phase 3. All of them are recorded in `pyproject.toml` and `uv.lock`.

### Phase 3 — Scale and final run

**Status:** completed (2026-12-14).

Tasks:

- Use `src/bah_cascade/benchmark.py` and `notebooks/benchmark.ipynb` to measure
  the current kernel and project the full design. Re-run them after any change to
  the growth or cascade kernels.
- Choose the execution strategy from the measured throughput: current kernel,
  vectorized `numpy`, process-level parallelism, or a compiled kernel. A compiled
  kernel requires explicit dependency approval.
- Execute the full design with the provisional `R = 100` and record checksums and
  wall-clock time.
- Keep `R` provisional. The precision report in Phase 4 decides whether a second
  run with a larger `R` is needed.

**Measurements (2026-12-13, authoring machine: Python 3.14.0, numpy 2.5.4,
scipy 1.18.1, Windows 10, 4 logical CPUs and 2 physical cores):**

- Design revision before the scale run: `M = {2, 4, 8}` and `R = 100`, giving
  187,500 networks and 375 million cascades. `m = 1` was dropped because its
  tree-like networks produce mostly null cascades; `m = 8` adds a denser regime.
- Sample: 60 networks and 120,000 cascades, replicate 1 of every sampled
  stratum.
- Scalar kernel (previous grid, before the kernel change): 185.2 s, projected
  80.12 h on one process.
- Batched kernel: 9.1 s; projected full design 7.32 h on one process. The sample
  spent about 7.2 s on cascades, 0.6 s on phase 1, 0.7 s on phase 2, and 0.3 s on
  network metrics.
- Throughput by threshold with the batched kernel: 14,952, 17,174, 14,483, and
  19,577 cascades per second at `phi` = 0.10, 0.15, 0.20, and 0.25. Cost tracks
  the number of synchronous steps rather than cascade size, so it is not
  monotone in the threshold.
- Serialization is outside the benchmark. A probe measured about 92,700 cascade
  rows per second, so 375 million rows add about 1.1 h. `validate_run` re-reads
  and hashes every artifact, which adds roughly 20 min.
- Process scaling is linear in the projection: 3.66 h with 2 workers and 1.83 h
  with 4. With two physical cores, the realistic expectation is about 2 to 3 h
  with 4 workers.
- End-to-end check: `DEMO` (300 networks and 150,000 cascades) took 17.3 s
  serial, and a two-worker run produced byte-identical `networks.csv` and
  partitions.

**Decision:** replace the scalar cascade kernel with the batched multi-seed
kernel, move `scipy` to runtime dependencies, and parallelize by baseline
through the `workers` argument of `run`. A compiled kernel is not needed. The
scale run uses the revised grid `M = {2, 4, 8}` with `R = 100`.

**Full run (2026-12-14):**

- Run `PILOT__a6a1ffb9__s20261106`: master seed `20261106`, `config_hash`
  `a6a1ffb9`, 75 baselines, 24 interventions plus 1 control, `R = 100`, and
  4 workers.
- Wall-clock generation was 42,314.6 s (11 h 45 min), and `validate_run` took
  462.8 s (7 min 43 s). Two stall intervals appear in the log: four concurrent
  baselines accumulated 4,151–4,263 s in one interval and 24,973–25,108 s in
  another, against 900–1,100 s elsewhere. The second matches the machine
  sleeping during the run. Together they account for about 7.5 h, so the
  effective generation time was about 4.2 h. `metadata.json` records wall-clock
  duration, not active time.
- Output: 187,500 networks and 375,000,000 cascades in 75 partitions of
  5,000,000 rows each, plus `networks.csv`. The artifacts occupy 1.34 GiB
  (1,442,462,871 bytes of gzip partitions plus 36,750,378 bytes of manifest).
- `validate_run` accepted the run: 187,500 networks and 375,000,000 cascades
  matched `docs/data-contracts.md`.
- Checksums: `networks.csv` is
  `dbed9297d3e2f69bc9f35a8a98473b285d01f6e9b11cde4e59c94aa5db753b88`. The
  per-file SHA-256 of all 76 artifacts is recorded in `metadata.json`. A digest
  over the lexicographically sorted `<path>:<sha256>` lines is
  `c094e18f8fe1a1d03d440b5d8a2af580113c420abccc4e5a3f70a69e789fc2aa`.
- Provenance: launched from commit `dd8c71c`. `metadata.json` records
  `git_dirty: true` because `notebooks/demo.ipynb` had uncommitted local edits;
  the run does not read that notebook.
- Excluding those stalls, process parallelism scaled as projected: about 4.2 h
  with 4 workers versus the roughly 8.4 h serial estimate (7.32 h compute plus
  1.1 h serialization), close to 2x on two physical cores. Aggregate throughput
  was about 25,000 cascades per second.
- The result is a complete, validated run with the provisional `R = 100`. Any
  extension of `R` is a Phase 4 decision based on the precision report, and its
  cost should be budgeted at about 4 to 5 h of effective compute with this
  execution strategy.

Exit criteria:

- Measured throughput and estimated wall-clock time are documented.
- The full run validates against `docs/data-contracts.md`.
- Artifacts remain outside git.

### Phase 4 — Descriptive analysis

**Status:** pending.

Tasks:

- `analysis.py`: load and validate a run; `Delta P(global)`; two-part cascade-size
  summary; heatmaps; directional effects; Watts `rho` with explicit `NaN`
  handling; seed classes; `phi*` as a secondary summary.
- `notebooks/analysis.ipynb`: run the analyses over a validated run and write
  figures and tables to `reports/<run_id>/`.
- Precision and coverage report at the level of `G0`: decide whether `R = 100`
  supports the planned comparisons or whether an extension is required.
- `docs/analysis-contracts.md` only if derived tables are persisted.

Exit criteria:

- The six analyses run on a validated run.
- The precision report justifies `R = 100` or recommends an extension.
- Outputs go only to `reports/`.
- No generated artifacts are committed.

## 4. Feasibility gate

The full design is 375 million cascades. Phase 3 measures the real throughput of
the Phase 2 kernel with the benchmark committed in Phase 2. The decision tree is:

1. If the full run fits the available time, keep the current kernel.
2. If not, add process-level parallelism by network or baseline.
3. If more speed is still required, reduce `R` and record the deviation; the
   analysis phase will report the resulting precision.
4. Only then consider a compiled kernel, with explicit dependency approval.

## 5. Out of scope

- Command-line interface.
- `docs/decisions/` as a separate ADR directory.
- Cascade trajectories.
- Heterogeneous thresholds and mixed robustness subsets beyond the main grid.
- Formal inference.

## 6. Change control

Phases start only with explicit authorization. Changes to `docs/model.md`,
`docs/data-contracts.md`, or the RNG module require approval. No new dependencies
without approval. Phase status is updated in this document at the end of each
phase.
