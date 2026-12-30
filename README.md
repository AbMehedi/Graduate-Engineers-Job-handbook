# The Graduate Engineer's Handbook

Concepts, worked maths, tested code and interview questions for new software, AI, infrastructure and security engineers. By Mehedi.

The chapters are Markdown files in [`docs/`](docs/), published as a website with [Zensical](https://zensical.org).

## Work on it locally

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
zensical serve                       # preview at http://localhost:8000
```

| Command | What it does |
|---|---|
| `python tools/check_code.py` | Runs every Python example and compares its output with the page |
| `python tools/check_code.py --update` | Rewrites the output blocks after you change an example |
| `python tools/figures.py` | Redraws all charts |

## Publish on GitHub Pages

1. Push this folder to a GitHub repository on the `main` branch.
2. In **Settings → Pages**, set **Source** to **GitHub Actions**.
3. If you rename the repository, change `site_url`, `repo_url` and `repo_name` in `zensical.toml`.

Each push then checks the code and publishes the site. If an example fails, nothing is published.

## Licence

© 2026 Mehedi. [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). Drafted with the assistance of Claude, an AI assistant made by Anthropic.
