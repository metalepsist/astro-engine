# astrology: Claude skill bundle

This folder is the part of the project an agent reads. [SKILL.md](SKILL.md) tells the
agent how to gather birth data, run the engine and base its reading on the
rulesets. The engine itself is the `astro_engine` package
([../src/astro_engine](../src/astro_engine)). See the [root README](../README.md)
for layout, install, CLI, MCP and REST usage.

```
astrology/
├── SKILL.md                  # orchestration + trust discipline
├── assets/profile-template.md
├── references -> ../src/astro_engine/references   # interpretation rulesets (shipped in the package)
└── scripts/astro_engine.py   # thin wrapper so `python3 scripts/astro_engine.py --json '…'` still works
```

| Layer | Entry point | Surface |
|-------|-------------|---------|
| CLI | `astro-engine --json` / `scripts/astro_engine.py --json` | 29 modes |
| Python | `from astro_engine import calculate_full_profile` | all modes + building blocks |
| MCP | `astro-engine-mcp` (`pip install -e '.[mcp]'`) | 28 tools, stdio / SSE / Streamable HTTP |
| REST | `astro-engine-api` (`pip install -e '.[api]'`) | FastAPI, `/docs` |

The engine has no dependencies (Python 3.10+) and computes every position with its
built-in standard-library ephemeris.
