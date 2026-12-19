# GitHub publishing

Repository: https://github.com/shubinlabs/free-max-system

Recommended initial settings:
- Visibility: Public
- Default branch: `main`
- GitHub Pages: defer until the web UI (FREE MAX 1.2) exists.

This release is the Python CLI MVP 1.1.0. It does not yet contain a browser UI.

## Verify

```bash
python3 -m unittest discover -s tests -v
python3 -m freemax "Составь программу изучения Python"
python3 -m freemax "Разработай REST API на Python"
```
