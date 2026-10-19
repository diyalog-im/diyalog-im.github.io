## Skill routing

When the user's request matches an available skill, invoke it via the Skill tool. Route only to skills in the session's available-skills list; answer directly for quick questions or small scoped edits.

Key routing rules:
- Product ideas/brainstorming → invoke /office-hours
- Strategy/scope → invoke /plan-ceo-review
- Architecture → invoke /plan-eng-review
- Design system/plan review → invoke /design-consultation or /plan-design-review
- Full review pipeline → invoke /autoplan
- Bugs/errors → invoke /investigate
- QA/testing site behavior → invoke /qa or /qa-only
- Code review/diff check → invoke /review
- Visual polish → invoke /design-review
- Ship/deploy/PR → invoke /ship or /land-and-deploy
- Save progress → invoke /context-save
- Resume context → invoke /context-restore
- Author a backlog-ready spec/issue → invoke /spec

## Building the site

This repo is the published GitHub Pages site and its own source (it is no longer Docusaurus output).

- Edit sources under `_src/` (Jekyll does not publish folders starting with `_`):
  - `_src/pages/*.html`: Home, About, Contact, 404 bodies
  - `_src/content/docs/**.html`: one fragment per doc page (`docs/tr/...` for Turkish), JSON `<!--meta ... -->` header with title, description, prev/next
  - `_src/sidebar.json`: docs sidebar (the TR sidebar is derived from it)
- Shared styles and behaviour: `assets/site/site.css`, `assets/site/site.js`
- Rebuild: `python3 _src/build.py` (regenerates every `index.html` plus `assets/site/search-index.json`). Commit sources and output together.
- Preview: `python3 -m http.server 4173` then open http://127.0.0.1:4173/
