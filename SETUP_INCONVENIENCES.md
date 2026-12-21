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

## 4. Host `.venv` still has `wi-utils-py` 1.0.0, so `pytest` can't serve any request

- **Symptom:** Every test that makes a request fails with `ModuleNotFoundError: No module named 'wiutils.utils.requestmetadata'`, including the existing health tests. A second error follows: `'djdt' is not a registered namespace`.
- **Cause:** Item 3 pinned `wi-utils-py==0.26.0` in `requirements/base.txt`, but the `.venv` on the host was installed before the pin and still has `1.0.0`. `wilogkit`'s own request-logging middleware imports the same missing module. With `DEBUG` off under pytest, the debug toolbar middleware is active but its URLs are not registered.
- **Fix:** Reinstall the pin in the venv: `.venv/bin/pip install wi-utils-py==0.26.0`. Until then, run tests with a throwaway settings module that drops the `requestmetadata`, `wilogkit` and `debug_toolbar` middleware.

## 5. Database has no tables and `api` has no migration files

- **Symptom:** `\dt` in `wiexperimentaldb` returns "Did not find any relations", and `app/api/migrations/` holds only `__init__.py`. Nothing can be seeded, and the auth endpoints can't run against Postgres.
- **Cause:** The models were written but `makemigrations` was never run. Because `AUTH_USER_MODEL = "api.User"`, the migration set must be created before the first `migrate`, or Django's own `auth` and `admin` tables depend on a missing app.
- **Fix:** From `app/`, run `python manage.py makemigrations api`, then `python manage.py migrate`, then `python manage.py seed_movies`.
