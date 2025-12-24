# Repository Guidelines

## Project Structure & Module Organization

- Top-level folders are numbered chapters (e.g., `01-computer-abstractions/` … `08-performance/`).
- Each chapter contains numbered subtopics (e.g., `05-memory-hierarchy/01-cache-basics/`).
- Each subtopic is self-contained and typically includes:
  - `README.md` for concept notes (Chinese-first, with English terms where helpful)
  - `python/` for runnable scripts
  - `c/` for small compiled experiments

## Build, Test, and Development Commands

- Run Python experiments directly:
  - `python3 05-memory-hierarchy/01-cache-basics/python/cache_simulator.py`
- Build and run C experiments from the subtopic directory:
  - `gcc -O2 -std=c11 -Wall -Wextra -o cache_timing cache_timing.c && ./cache_timing`
- There is no repo-wide build step; the local `README.md` in each subtopic is the source of truth.

## Coding Style & Naming Conventions

- Indentation: 4 spaces for Python and C.
- Keep folder naming consistent: `NN-chapter-name/NN-subtopic-name/`.
- Use descriptive filenames (`cache_simulator.py`, `cache_timing.c`) and keep examples small and focused.
- Prefer minimal dependencies (standard library for Python unless a subtopic justifies more) and keep explanations close to the code (docstrings/comments).

## Testing Guidelines

- No centralized automated test suite currently.
- Verify changes by running the affected script/binary and checking that behavior matches the subtopic `README.md`.
- If you add tests, introduce a `tests/` folder and document how to run them in the relevant chapter/subtopic README.

## Commit & Pull Request Guidelines

- Git history is currently minimal (single commit message: `first commit`); use clear, scoped, imperative messages going forward (e.g., `05-cache: add set-associative simulator`).
- PRs should include: a short learning goal, the commands used to verify (`python3 …`, `gcc …`), and any reference (book section / lecture link) that motivated the change. Include sample output when it helps reviewers.
