# 💻 Development

## 0. Zero-to-Hero Guide: Contributing & Testing

This guide explains how VeraGrid's open-source contribution model works, how to configure your Git remotes and branches, and how to write and run automated `pytest` unit tests before opening a pull request.

### 0.1 Conceptual & Technical Foundations

#### Level 1 — Why Forks, `devel`, and Community Coordination?
VeraGrid is developed openly on GitHub with design discussions taking place on the [issue board](https://github.com/SanPen/VeraGrid/issues) and in the [community chat](https://matrix.to/#/#veragrid:matrix.org). Because contributors cannot push directly to the official `SanPen/VeraGrid` repository, all changes flow through personal GitHub forks and pull requests. Discussing larger ideas in an issue first avoids wasted effort and keeps pull requests focused and reviewable.

#### Level 2 — Core Git Architecture (`origin` vs. `upstream`, `master` vs. `devel`)
A clean contributor setup separates two remotes and two main branches:
- **`origin` remote**: Points to your personal GitHub fork (`https://github.com/YOUR-USERNAME/VeraGrid.git`), where `git push` routes your commits.
- **`upstream` remote**: Points to the official repository (`https://github.com/SanPen/VeraGrid.git`), from which you pull updates.
- **`master` vs. `devel`**: Keep `master` synced with `upstream/master` as your clean reference, and target **`devel`** for all pull requests (either from your fork's `devel` branch for small one-time changes, or from dedicated feature branches when working on multiple issues in parallel).

| Branch / Remote | Role | Push / PR Target |
| :--- | :--- | :--- |
| `origin` | Your personal GitHub fork | Push your `master`, `devel`, and feature branches here |
| `upstream` | Official `SanPen/VeraGrid` repository | Read-only fetch/merge source; never push directly |
| `master` | Stable mirror of `upstream/master` | Keep synced; do **not** target with PRs |
| `devel` | Active integration branch | Target **all** pull requests here |

#### Level 3 — VeraGrid Contribution & `pytest` Lifecycle
Every code contribution follows a 4-stage lifecycle:
1. **Sync & branch**: Fetch `upstream`, update `master` (or branch directly off `upstream/devel`), and isolate your changes on a feature branch.
2. **Implement & test**: Add or update unit tests in `src/tests`. As configured in `pytest.ini`, `pytest` automatically discovers every file matching `test_*.py` and executes every function starting with `test_` (whereas `*_test.py` files are reserved for manual testing/documentation and are skipped).
3. **Verify locally**: Run `pytest` before every commit to prevent easily detectable bugs and confirm existing behavior is intact.
4. **Push & open a PR**: Push to `origin` and open a pull request targeting `devel` in `SanPen/VeraGrid` only once the work is ready to be merged.

#### Level 4 — Common Pitfalls & Best Practices
| Pitfall | Root Cause | Best Practice |
| :--- | :--- | :--- |
| **Opening a PR against `master`** | Defaulting to `master` instead of the integration branch | Always target **`devel`** for pull requests. |
| **Opening premature/WIP PRs** | Using a PR for early discussion | Open an **issue** linking to your fork for early feedback; only open PRs that are ready to merge. |
| **New tests not discovered by `pytest`** | Naming the file `*_test.py` instead of `test_*.py` | `*_test.py` files are reserved for manual testing/docs and are skipped by `pytest`; name unit test files `test_<feature>.py` with `test_*` functions. |
| **Mixing multiple features on `devel`** | Working directly on one branch for unrelated changes | Use a dedicated feature branch per issue so each PR stays independent. |

---

### 0.2 Step-by-Step Practical Guide

#### Prerequisites Checklist
1. `git` installed locally and a GitHub account.
2. A personal fork of `SanPen/VeraGrid` created via **Fork** on GitHub.
3. A working Python environment capable of running `pytest` from the repository root.

#### Path A: Git & CLI Workflow (Fork, Remotes, Branch, Test, PR)
1. **Clone your fork and configure `upstream`**:
   ```bash
   git clone https://github.com/YOUR-USERNAME/VeraGrid.git
   cd VeraGrid
   git remote add upstream https://github.com/SanPen/VeraGrid.git
   ```
2. **Sync `master` with `upstream/master`**:
   ```bash
   git checkout master
   git fetch upstream
   git merge upstream/master
   git push
   ```
3. **Create a feature branch off `upstream/devel`**:
   ```bash
   git checkout -b my-feature upstream/devel
   ```
4. **Run the full test suite before committing**:
   ```bash
   pytest
   ```
5. **Push and open your PR**:
   ```bash
   git push -u origin my-feature
   ```
   Then open a pull request on GitHub targeting **`devel`** in `SanPen/VeraGrid`.

#### Path B: Adding a `pytest` Unit Test (Code Workflow)
Place new automated tests in `src/tests/test_<feature>.py` using `test_*` function names so `pytest` discovers them automatically:

```python
# src/tests/test_my_feature.py
def test_my_feature_basic():
    """Verify the expected behavior of the new feature."""
    result = 1 + 1
    assert result == 2
```

Run just your new test file during iteration, then run the full suite before committing:

```bash
pytest src/tests/test_my_feature.py
pytest
```

#### Verification & Next Steps
- Confirm `pytest` reports all tests passing with no regressions.
- Check `git status` and `git branch` to ensure only intended files are committed on your feature branch.
- If you want feedback before the PR is ready to merge, open an issue on the [issue board](https://github.com/SanPen/VeraGrid/issues) linking to your fork, or ask in the [Matrix community chat](https://matrix.to/#/#veragrid:matrix.org).

---

## Contributing

Have you found a bug in **VeraGrid** or have a suggestion for a new functionality? Then
get in touch with us by opening up an issue on the 
[issue board](https://github.com/SanPen/VeraGrid/issues) 
or [join the community chat](https://matrix.to/#/#veragrid:matrix.org) 
to discuss possible new
developments with the community and the maintainers.

### Setup your git repository

**Note**: *The following setup is just a suggestion of how to setup your repository*
*and is supposed to make contributing easier, especially for newcomers. If you have a*
*different setup that you are more comfortable with, you do not have to adopt this*
*setup.*

If you want to contribute for the first time, you can set up your environment like
this:

- If you have not done it yet: install git and create a GitHub account;
- Create a fork of the official **VeraGrid** repository by clicking on "Fork" in the official repository;
- Clone the forked repository to your local machine: `git clone https://github.com/YOUR-USERNAME/VeraGrid.git`
- Copy the following configuration at the bottom of to the `veragrid/.git/config` file (the .git folder is hidden, 
so you might have to enable showing hidden folders) and insert your github username:

```
[remote "origin"]
    url = https://github.com/YOUR-USERNAME/VeraGrid.git
    fetch = +refs/heads/*:refs/remotes/origin/*
    pushurl = https://github.com/YOUR-USERNAME/VeraGrid.git
[remote "upstream"]
    url = https://github.com/SanPen/VeraGrid.git
    fetch = +refs/heads/*:refs/remotes/upstream/*
[branch "master"]
    remote = origin
    merge = refs/heads/master
```
    

The `master` branch is now configured to automatically track the official **VeraGrid**
master branch. So if you are on the `master` branch and use:

```bash
git fetch upstream
git merge upstream/master
```

...your local repository will be updated with the newest changes in the official
**VeraGrid** repository.

Since you cannot push directly to the official **VeraGrid** repository, if you are on
`master` and do:

```bash
git push
```

...your push is by default routed to your own fork instead of the official **VeraGrid**
repository with the setting as defined above.

### Contribute

All contributions to the **VeraGrid** repository are made through pull requests to the
`devel` branch. You can either submit a pull request from the develop branch of your
fork or create a special feature branch that you keep the changes on. A feature branch
is the way to go if you have multiple issues that you are working on in parallel and
want to submit with separate pull requests. If you only have small, one-time changes
to submit, you can also use the `devel` branch to submit your pull request.

If you wish to discuss a contribution before the pull request is ready to be officially
submitted, create an issue in the official repository and link to your own fork. **Do**
**not create pull requests that are not ready to be merged!**

**Note**: *The following guide assumes the remotes are set up as described above. If*
*you have a different setup, you will have to adapt the commands accordingly.*

### Test Suite

**VeraGrid** uses pytest for automatic software testing.

If you make changes to **VeraGrid** that you plan to submit, first make sure that all
tests are still passing. You can do this locally with:

```bash
pytest
```

If you have added new functionality, you should also add a new function that tests this
functionality. pytest automatically detects all functions in the `src/tests` folder
that start with `test_` and are located in a file that also starts with `test_` as
relevant test cases.

## Testing with pytest

Unit test (for pytest) are included in `src/tests`. As defined in `pytest.ini`, all
files matching `test_*.py` are executed by running:

```bash
pytest
```

Files matching `*_test.py` are not executed; they were not formatted specifically for
`pytest` but were mostly done for manual testing and documentation purposes.

Additional tests should be developed for each new and existing feature. `pytest`
should be run before each commit to prevent easily detectable bugs.