# Local Setup Inconveniences

Problems hit while setting up `wi-experimental-ms` locally (macOS, Apple Silicon) with `make init` and `docker compose up`.
Each entry lists the symptom, cause and fix.

---

## 1. `make init` can't find internal packages

- **Symptom:** `ERROR: Could not find a version that satisfies the requirement wiconsulpythonadapter==1.1.0 (from versions: none)`
- **Cause:** Internal packages live only on the private index `pypi.workindia.in`. The Dockerfiles set `PIP_EXTRA_INDEX_URL`, but the `Makefile`'s `init` target only passed `--trusted-host` and never said where the index is.
- **Fix:** Added `--extra-index-url http://admin:admin@pypi.workindia.in:8081/simple/` to the `init` target in `Makefile`.


## 2. Unresolvable dependency conflict in `development.txt`

- **Symptom:** `ResolutionImpossible`: `black 24.10.0 depends on packaging>=22.0` vs `wikafkaadapter 1.8.0 depends on packaging<22 and >=21.3`.
- **Cause:** `development.txt` pins two packages that can never be installed together.
- **Fix:** Downgraded `black` to `22.12.0` (the last version with no `packaging` dependency) in `app/requirements/development.txt`.
- **Side effect:** `.pre-commit-config.yaml` still uses black `24.10.0`, so running `black` by hand can format code differently from the pre-commit hook.

## 3. Middleware module missing from an unpinned internal package

- **Symptom:** The app still won't start: `ModuleNotFoundError: No module named 'wiutils.utils.requestmetadata'`, then `WSGI application ... could not be loaded`.
- **Cause:** `settings/base.py` uses `wiutils.utils.requestmetadata.RequestMetadataMiddleware` from `wi-utils-py`. That package isn't in the requirements; it only gets installed as a dependency of `wi-logkit-py`, which accepts any version from `>=0.2.0` up to `<2.0.0`. pip installs `1.0.0`, which removed `requestmetadata.py` (`0.26.0` still has it). Production builds could hit this too.
- **Fix:** Pinned `wi-utils-py==0.26.0` in `app/requirements/base.txt`. Then rebuild and restart: `make build-image && docker compose up -d experimental`.
