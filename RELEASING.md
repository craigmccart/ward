# Releasing Ward

Pushing a stable version tag from the history of `main` starts the
[Release workflow](.github/workflows/release.yml). Ward publishes the CLI as
[`ward-scanner`](https://pypi.org/project/ward-scanner/). The GitHub Action
uses the same tag and installs that CLI.

## Check access without publishing

In GitHub Actions, choose **Release**, then **Run workflow** on `main`.
This runs the release checks and asks PyPI to verify the GitHub Actions
identity. It discards the temporary credential. It does not upload to PyPI,
create a release or change the version.

If authentication fails, check the existing project's
[trusted publishers](https://pypi.org/manage/project/ward-scanner/settings/publishing/).
The GitHub owner must be `craigmccart`, the repository `ward`, the workflow
`release.yml` and the environment `pypi`. Check all four after a rename.
The GitHub environment allows the `main` branch and tags matching `v*.*.*`.
Keep the repository variable `PYPI_READY` set to `true` for releases.
Disabling it stops the workflow before publication.

The build checks the wheel and source archive with the versions of Twine
and packaging pinned by the PyPI upload action. When upgrading the action,
compare its `requirements/runtime.txt` with the check in `release.yml`.

## Cutting a release

1. Bump the version everywhere it appears. `tests/test_version_consistency.py`
   fails until all five agree, so `pytest` is the checklist:
   - `pyproject.toml` → `[project].version`
   - `src/ward/__init__.py` → `__version__`
   - `action.yml` → the `ward-scanner>=X.Y.Z,<MAJOR.MINOR+1` pip pin
   - `.pre-commit-hooks.yaml` → the `rev:` in the usage comment
   - `README.md` → `uses: craigmccart/ward@vX.Y.Z` and the pre-commit `rev:`
2. Move the `## [Unreleased]` entries in `CHANGELOG.md` under a new
   `## [X.Y.Z] - YYYY-MM-DD` heading and add the compare link at the
   bottom. The same test asserts a section exists for the current version.
3. Regenerate the benchmark reports and commit them (keeps the detection
   envelope auditable per release):
   ```bash
   ward bench --no-cache --output benchmark/vX.Y.Z-smoke.md
   ward bench --no-cache --format json --output benchmark/vX.Y.Z-smoke.json
   ward bench --download lakera_ignore_instructions \
              --download deepset_prompt_injections \
              --download spikee_jailbreaks \
              --download advbench_harmful_behaviors \
              --output benchmark/vX.Y.Z-full.md   # repeat with --format json
   ```
   `--no-cache` matters: without it, a machine that has ever run
   `--download` silently scores the full corpora and labels them smoke.
4. Merge the changes into `main`. Create and push an annotated tag on the
   merged commit. Replace `X.Y.Z` with the exact version.

   ```bash
   git tag -a vX.Y.Z -m "vX.Y.Z"
   git push origin vX.Y.Z
   ```

5. The workflow runs the tests, builds both distributions and publishes to
   PyPI. It checks PyPI's SHA-256 hashes before attaching those same files
   to the GitHub release. If only the GitHub step fails, rerun the failed
   job to reuse the original files.
6. Verify:
   ```bash
   pipx install ward-scanner==X.Y.Z
   pipx install "ward-scanner[judge]"     # with the optional LLM judge tier
   ward version
   ```

## GitHub Marketplace (the Action)

After a successful tag release, the read-only **marketplace** job checks
[Ward on Marketplace](https://github.com/marketplace/actions/ward-pre-agent-metadata-scanner).
GitHub can display a tag as **Latest** before it appears under **Choose a
version**. The job checks both for up to five minutes of indexing delay.
Dry runs skip it. There is no daily check.

If this job fails, PyPI and the GitHub release have already succeeded.
Check the listing and **Use latest version**. Confirm this is still the
latest stable release before following the edit link from the failed job.
If publication is missing, select **Publish this Action to the GitHub
Marketplace**, choose **Security** and **Code review** and save. If already
selected, check for an indexing delay or a change to GitHub's page format.
Rerun only the failed job. Do not push the tag again or republish to PyPI.

## Notes

- Ward ships **zero telemetry**. The only outbound calls the core makes are
  the GitHub API requests `ward scan-pr` triggers. The optional `[judge]`
  extra makes calls to your configured LLM provider only when you enable it.
- Coverage must stay ≥ 75% (enforced by `pyproject.toml`).
- All four gates must pass before tagging: `pytest`, `ruff check`,
  `ruff format --check`, `mypy src/ward`.
