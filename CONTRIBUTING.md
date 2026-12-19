# Contributing to AI Briefing

Thanks for helping improve AI Briefing. Bug reports, feature ideas, translations and pull requests are all welcome.

By participating you agree to follow the [Code of Conduct](CODE_OF_CONDUCT.md). Questions and bug reports are covered in [SUPPORT.md](SUPPORT.md), security issues in [SECURITY.md](SECURITY.md).

## Before you start

For anything larger than a small fix, please [open an issue](https://github.com/pixelspringer/ai-briefing-home-assistant/issues/new/choose) first so we can agree on the approach before you invest time.

## Development environment

Home Assistant and its test environment only run on Linux and macOS. On Windows, use the dev container or [WSL](https://learn.microsoft.com/windows/wsl/).

### Dev container or Codespaces

Open the repository in VS Code with the Dev Containers extension ("Reopen in Container") or start a GitHub Codespace. The container uses Python 3.14 and runs `scripts/setup` automatically.

### Local setup (Linux, macOS or WSL)

Requires Python 3.14.

```bash
python3 -m venv .venv
source .venv/bin/activate
scripts/setup
```

`scripts/setup` installs `requirements_dev.txt` (test dependencies, Ruff, mypy, pre-commit) and the pre-commit git hooks.

### Windows with WSL

The repository can stay on the Windows drive; only the virtual environment lives in WSL, which keeps it fast:

```bash
# in the WSL terminal, e.g. Ubuntu
cd /mnt/c/<path>/briefing-home-assistant
python3.14 -m venv ~/.venvs/briefing && source ~/.venvs/briefing/bin/activate
scripts/setup
scripts/lint && scripts/test
```

For the screenshots, install [Docker](https://docs.docker.com/engine/install/) in WSL (or Docker Desktop with WSL integration) and the browser libraries once with `sudo ~/.venvs/briefing-shots/bin/python -m playwright install-deps chromium`, see [below](#screenshots-and-documentation-build).

### Scripts

| Command | Purpose |
| --- | --- |
| `scripts/setup` | Install the development dependencies and the git hooks |
| `scripts/lint` | Format with Ruff, apply Ruff fixes, then run mypy |
| `scripts/lint --check` | Same checks without changing files (as in CI) |
| `scripts/test` | Run pytest with coverage; extra arguments are passed to pytest |
| `scripts/develop` | Start Home Assistant on <http://localhost:8123> with the integration and demo entities from `config/` |
| `scripts/install-ha minimum\|latest` | Install the minimum or the latest supported Home Assistant into the active environment (requires [uv](https://docs.astral.sh/uv/)) |
| `scripts/screenshots [en] [de]` | Check the examples and take the documentation screenshots with Home Assistant in Docker |

`scripts/develop` links `custom_components/ai_briefing` into `config/` and enables debug logging for the integration. To generate briefings, set up a real AI Task provider (e.g. OpenAI, Google Gemini, Anthropic or Ollama) in the UI.

## Coding standards

- **Formatting and linting:** [Ruff](https://docs.astral.sh/ruff/) with the rules in `pyproject.toml`. Docstrings follow the Google convention.
- **Typing:** mypy in strict mode for `custom_components/ai_briefing`.
- **Tests:** every change in behavior needs a test. Coverage must stay at 95 % or higher; `scripts/test` fails below that.
- **Snapshots:** some tests compare against [syrupy](https://github.com/syrupy-project/syrupy) snapshots in `tests/snapshots/`. After an intended change, update them with `scripts/test --snapshot-update` and review the diff before committing.
- **Home Assistant conventions:** follow the [developer documentation](https://developers.home-assistant.io/) and never block the event loop.
- **Compatibility:** only use APIs available in the minimum Home Assistant version from `hacs.json` (currently 2026.3.0). To check, run `scripts/install-ha minimum` followed by `scripts/test` in a separate virtual environment.
- **Test dependencies:** `gazetteer-matcher`, `hassil`, `home-assistant-intents` and `PyTurboJPEG` in `requirements_test.txt` are not updated by Dependabot. When a Dependabot pull request bumps `pytest-homeassistant-custom-component`, set them to the versions in the `camera` and `conversation` manifests of the new Home Assistant release.

Run `scripts/lint` and `scripts/test` before you push. The pre-commit hooks run Ruff and basic file checks on every commit.

## Translations

User-facing texts live in `custom_components/ai_briefing/`:

- `strings.json` is the source for English. `translations/en.json` must be an exact copy:

  ```bash
  cp custom_components/ai_briefing/strings.json custom_components/ai_briefing/translations/en.json
  ```

- Every file in `translations/` must contain the same keys; `tests/test_translations.py` checks this. If you change an English text and do not speak German, mention it in the pull request and it will be translated.
- New languages are welcome from native or fluent speakers: add `translations/<language>.json` with the same keys as `en.json`. Please do not submit purely AI- or machine-translated files—a personal briefing lives from natural greetings, proper addressing and exact Home Assistant terminology, which require real feel for the language.

The default prompts (`const.py`) and the data block (`prompt.py`) are part of the code and currently exist in English and German. For the same reason we do not pre-translate additional languages with AI; if you would like to contribute another language end to end, please open an issue first.

## Documentation

The documentation in `docs/en` and `docs/de` is published to [GitHub Pages](https://pixelspringer.com/ai-briefing-home-assistant/). Please update both languages when behavior or options change, and add new pages to the `nav` of both `mkdocs.yml` and `mkdocs.de.yml`. Screenshots are generated automatically by the `Docs` workflow; do not commit them.

### Screenshots and documentation build

The workflow [`docs.yaml`](.github/workflows/docs.yaml) runs on every pull request, on every push to `main` and every Monday:

1. [`screenshots/shoot.py`](screenshots/shoot.py) starts the current Home Assistant release in Docker, in English and German. Fixed test data comes from [`ai_briefing_fixtures`](screenshots/custom_components/ai_briefing_fixtures): persons, calendars, weather, sensors and a fake AI Task entity that returns fixed texts.
2. The script completes the onboarding, sets up two briefings like a user would and loads every example from [`examples/`](examples). It fails if a card shows an error, an automation does not load or AI Briefing logs an error.
3. It takes all screenshots in light and dark mode. On `main` the documentation in [`docs/`](docs) is built with Zensical and published on GitHub Pages; the README shows the light example screenshot from there.

To run it locally (Linux or WSL with Docker), in a separate virtual environment because the screenshot requirements conflict with the pins of Home Assistant:

```bash
python3.14 -m venv ~/.venvs/briefing-shots && source ~/.venvs/briefing-shots/bin/activate
pip install -r requirements_screenshots.txt && python -m playwright install chromium
scripts/screenshots          # en and de, or e.g. "scripts/screenshots de"
pip install -r requirements_docs.txt && zensical serve
```

`scripts/screenshots` starts Home Assistant on port 8124 (`HA_PORT`) and writes to `docs/<language>/assets/screenshots`. To run against an instance you started yourself, use `screenshots/shoot.py prepare` and `run` directly; the run can be repeated against the same instance, it logs in again and skips the setup.

The README is also shown inside Home Assistant by HACS, which does not support `<picture>` or relative links. Keep its links absolute and its images plain.

## Branches and pull requests

Name branches with a prefix so the pull request is labeled automatically:

| Prefix | Label | Use for |
| --- | --- | --- |
| `feat/` | `enhancement` | New features |
| `fix/` | `bug` | Bug fixes |
| `docs/` | `documentation` | Documentation only |
| `chore/` or `ci/` | `maintenance` | CI, tooling, tests, refactoring |

Changes to Markdown, `docs/`, `examples/` or the tooling files are labeled by path as well.

1. Fork the repository and create a branch from `main`.
2. Make your changes with tests, documentation and translations.
3. Run `scripts/lint` and `scripts/test`.
4. Open a pull request and fill in the template. Use a clear, imperative title; it becomes the line in the release notes.
5. CI (lint, tests, hassfest, HACS validation, documentation build) must pass before merging.

Labels decide where a change appears in the release notes and which part of the version is increased: `breaking-change` (major), `enhancement` (minor), everything else (patch). Use `skip-changelog` for changes that should not be listed.

## Releases (maintainers)

1. Merge the pull requests for the release. [Release Drafter](https://github.com/release-drafter/release-drafter) keeps a draft release with the notes and the next version derived from the labels.
2. Set `version` in `custom_components/ai_briefing/manifest.json` to that version (and `homeassistant` in `hacs.json` if the minimum changed) and merge it.
3. Review the draft release, adjust the version if needed (or run the `Release Drafter` workflow with an explicit version) and publish it with a tag `vMAJOR.MINOR.PATCH`.
4. The `Release` workflow checks that the tag matches `manifest.json`. HACS picks up the new release automatically.
