# corewishlib 2.0.0

Release date: 2026-04-03

## Highlights

- Added FastAPI route authorization helper `authorized_route(...)` in `corewishlib.auth`.
- Kept `authorize(...)` and `require_roles(...)` for dependency-based authorization usage.
- Improved generated API template authorization ergonomics with:
  - `authorized(...)` dependency helper
  - `authorize_route(...)` decorator-style helper
- Generated template includes persisted refresh-token session revocation with optional Redis cache.
- Generated template README expanded with:
  - auth flow details
  - authorization usage examples
  - Docker and devcontainer scaffold notes

## Packaging

- Package version updated to `1.0.2` in:
  - `pyproject.toml`
  - `corewishlib/__init__.py`
