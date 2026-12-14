# Generator Sync: Auth Templates (`tools/make_assets.py`)

Synced `LOGIN` and `REGISTER` string blocks in `tools/make_assets.py` to match the current `app/login/templates/login.html` and `app/login/templates/register.html`. The generator was not executed.

## Block vs. Template Comparison

| Target | First line | Last line | Line count | Exact diff |
| --- | --- | --- | ---: | --- |
| `LOGIN` block (`tools/make_assets.py`) | `{% extends "base.html" %}` | `{% endblock %}` | 301 | Match |
| `app/login/templates/login.html` | `{% extends "base.html" %}` | `{% endblock %}` | 301 | Match |
| `REGISTER` block (`tools/make_assets.py`) | `{% extends "base.html" %}` | `{% endblock %}` | 310 | Match |
| `app/login/templates/register.html` | `{% extends "base.html" %}` | `{% endblock %}` | 310 | Match |

## File Size (`tools/make_assets.py`)

- Before: 44,931 bytes (697 lines)
- After: 53,276 bytes (953 lines)
- Delta: +8,345 bytes (+256 lines)

## Compile Check

- Command: `./.venv/Scripts/python.exe -m compileall -q tools/make_assets.py`
- Result: Passed (exit 0)
