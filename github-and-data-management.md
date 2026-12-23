# GitHub and Data Management

## Status

**Complete.** This document describes Git collaboration, phase-gate authorization, dataset and model artifact management, secrets handling, and reproducibility policies for AgriScan. No files are created or modified by this document except itself.

## 1. Purpose and Scope

This document covers:

- Git repository workflow and collaboration.
- Branching, review, commits, and synchronization.
- Protected or locally maintained files.
- Dataset and model artifact management.
- Raw and processed dataset exclusions.
- Model artifact exclusions.
- Secrets, `.env`, `.env.example`, caches, logs, and temporary files.
- Recursive Git ignore behavior.
- Reproducibility and dataset/model provenance.
- How teammates independently obtain required datasets and model artifacts.
- Avoiding accidental large-file commits or sensitive data exposure.

**Important:** This documentation task does **NOT** create or modify `.gitignore`. No `.gitignore` file exists in the repository root or backend directory. Any Git exclusion rule described here is a recommendation for a separate repository-hygiene decision, not a currently enforced rule.

## 2. Repository and Branch

**Repository:** `https://github.com/binyam69dev/AgriScan.git`

**Default branch:** `backup/pre-flutter-development`

**Remote tracking:** `origin/backup/pre-flutter-development`

## 3. Collaboration Workflow

1. Clone the repository:

   ```powershell
   git clone https://github.com/binyam69dev/AgriScan.git
   cd AgriScan
   ```

2. Verify the branch:

   ```powershell
   git branch --show-current
   ```

   Expected: `backup/pre-flutter-development`

3. Create a feature branch for new work.

4. Implement and test changes.

5. Request review before committing.

6. Commit and push only after explicit owner authorization.

**Rules:**

- Do not force-push.
- Do not merge without approval.
- Do not switch branches during active work.
- Do not stage, commit, push, merge, reset, stash, or clean without authorization.

## 4. Phase Gates and Authorization

Per `development-roadmap.md` and `testing-and-acceptance.md`:

- A phase must not begin implementation until its required technical dependencies and contracts are satisfied and the user explicitly authorizes proceeding.
- Commit and push occur only after the user approves the exact file list and completed phase.
- A phase is not considered complete merely because implementation has started.
- No phase automatically authorizes the next phase.
- Phase 1 and Phase 2 have been reviewed and explicitly approved. Phases 3–7 remain planned.

## 5. Protected and Locally Maintained Files

The following files are protected and must not be modified, deleted, staged, or committed:

| File | Status | Hash | Size |
|------|--------|------|------|
| `development-roadmap.md` | Tracked, pre-existing modification, unstaged, uncommitted | `0fed4db6e13cd82eea987731c04adf6474f6180f` | N/A (text file) |
| `gitlog.txt` | Untracked, zero bytes | `e69de29bb2d1d6434b8b29ae775ad8c2e48c5391` | 0 |

## 6. Dataset and Model Artifact Management

**Dataset (Phase 5):**

- Source: PlantVillage tomato leaf images from `mohanty/PlantVillage` at approved revision `9e975...fa1e7`.
- Raw dataset images stored under `data/raw/`.
- Processed dataset images stored under `data/processed/`.
- Raw and processed images must **not** be committed to Git or publicly redistributed without appropriate licensing and approval (`NFR-P5-002`).
- Licensing is unresolved; assume the stricter applicable terms (`data-and-model.md` section 6).
- Preserve attribution to Hughes, Salathé, and Mohanty where required.

**Model artifacts (Phase 6):**

- Trained `.keras` model artifacts stored under `models/`.
- Model artifacts must not be committed to Git or publicly redistributed without approval.
- Artifacts include model file, mapping, metadata, configuration, seed, logs, metrics, duration, size, and SHA-256 checksum.

**Excluded classes:** `Target_Spot`, `Tomato_Yellow_Leaf_Curl_Virus`, `Tomato_mosaic_virus`, `Spider_mites` are outside the initial six-class scope and must not be treated as supported diagnoses.

## 7. Raw and Processed Dataset Exclusions

Raw and processed dataset images are large binary files that must not be casually committed.

**Recommended exclusion pattern (not yet created in `.gitignore`):**

```gitignore
data/**
!data/.gitkeep
```

**Git behavior note:**

- `data/*` matches only immediate children of `data/` and does **not** recursively exclude nested subdirectories such as `data/raw/` or `data/processed/`.
- `data/**` recursively matches all files and directories under `data/`.
- `!data/.gitkeep` re-includes the placeholder file so the directory structure can be tracked.
- `data/**` is the more robust pattern for complete recursive exclusion.

This pattern is **recommended but not yet implemented**. No `.gitignore` file exists in the repository.

## 8. Model Artifact Exclusions

**Recommended exclusion pattern (not yet created in `.gitignore`):**

```gitignore
models/**
!models/.gitkeep
```

This excludes trained model artifacts under `models/` while allowing a `.gitkeep` placeholder. Not yet implemented.

## 9. Secrets, `.env`, and Environment Files

| Item | Policy |
|------|--------|
| `.env` | Must not be committed. Contains real secrets. |
| `.env.*` | Must not be committed. Environment-specific secrets. |
| `secrets.*` | Must not be committed. |
| `*.secret` | Must not be committed. |
| `.env.example` | Template only. Must not contain secrets. May be tracked. |

**Current state:** No `.env` or `.env.example` file exists in the repository. `technology-stack.md` states that `.env.example` is a template and must not contain secrets.

**Recommended exclusion (not yet created in `.gitignore`):**

```gitignore
.env
.env.*
secrets.*
*.secret

# Preserve example environment file
!.env.example
```

## 10. Caches, Logs, and Temporary Files

**Recommended exclusions (not yet created in `.gitignore`):**

| Pattern | Purpose |
|---------|---------|
| `.venv/`, `venv/`, `env/`, `ENV/` | Python virtual environments |
| `__pycache__/`, `*.py[cod]`, `*.pyo`, `*.pyd` | Python bytecode and caches |
| `.pytest_cache/`, `.coverage`, `htmlcov/`, `coverage.xml` | pytest and coverage caches |
| `*.log`, `logs/`, `tmp/`, `temp/` | Logs and temporary runtime files |
| `.idea/`, `.vscode/`, `*.swp`, `*.swo` | IDE files |
| `.DS_Store`, `Thumbs.db` | OS files |

None of these exclusions are currently enforced because no `.gitignore` exists.

**Patterns that could unintentionally exclude approved files:** None of the above patterns match source code, documentation, or approved configuration files. `data/**` and `models/**` only match under those specific directories which do not exist yet.

## 11. Flutter Build Outputs (Future)

Flutter is not part of the current repository. When Flutter is introduced, add:

```gitignore
build/
.dart_tool/
*.apk
```

This is a future consideration, not a current requirement.

## 12. Reproducibility and Provenance

- Record dataset source, revision, retrieval details, licensing evidence, and preparation configuration.
- Record training configuration, seed, data manifest, software environment, and training evidence.
- Record dependency versions (pinned exact versions in requirements files).
- Record test results and verification evidence.
- Teammates must be able to reproduce setup using project documentation on Windows 10/11 without physical robot hardware (`NFR-P7-004`).

## 13. Obtaining Datasets and Model Artifacts Independently

Teammates obtain required datasets and model artifacts only through approved processes:

- Dataset: Download from the approved source at the pinned revision. Verify file existence, decoding, class membership, and counts.
- Model artifacts: Produced in Phase 6 training. Not available for download until Phase 6 implementation is authorized.
- Neither datasets nor model artifacts are committed to the repository.

## 14. Avoiding Accidental Large-File Commits or Sensitive Data Exposure

- Review `git status` and `git diff --stat` before committing.
- Do not use `git add .` or `git add -A`. Stage only explicitly reviewed files.
- Check for large files before committing.
- Never commit secrets, API keys, passwords, or tokens.
- Verify that dataset, model, cache, log, and temporary files are not staged.

## 15. Decisions Requiring Owner Approval

| Decision | Status |
|----------|--------|
| Creation of `.gitignore` | Outside Phase 3; separate repository-hygiene decision |
| Exact `.gitignore` content | Proposed, not yet approved |
| Dataset download and redistribution | Licensing unresolved; requires approval before public redistribution |
| Model artifact redistribution | Requires approval |
