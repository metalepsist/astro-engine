# sky-machine: Claude skill bundle

This folder is the part of the project an agent reads. [SKILL.md](SKILL.md) tells the
agent how to gather birth data, run the engine and base its reading on the
rulesets. The engine itself is the `sky_machine` package
([../src/sky_machine](../src/sky_machine)). See the [root README](../README.md)
for layout, install, CLI, MCP and REST usage.

```
sky-machine/
├── SKILL.md                  # orchestration + trust discipline
├── assets/profile-template.md
├── references -> ../src/sky_machine/references   # interpretation rulesets (shipped in the package)
└── scripts/sky_machine.py   # thin wrapper behind `python3 scripts/sky_machine.py --json '…'`
```

| Layer | Entry point | Surface |
|-------|-------------|---------|
| CLI | `sky-machine --json` / `scripts/sky_machine.py --json` | 36 modes |
| Python | `from sky_machine import calculate_full_profile` | all modes + building blocks |
| MCP | `sky-machine-mcp` (`pip install -e '.[mcp]'`) | 35 tools, stdio / SSE / Streamable HTTP |
| REST | `sky-machine-api` (`pip install -e '.[api]'`) | FastAPI, `/docs` |

The engine has no dependencies (Python 3.10+) and computes every position with its
built-in standard-library ephemeris.
