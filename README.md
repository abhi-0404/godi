# Godi: no newborn left cold tonight

On the coldest nights of the year, Godi tells every ASHA worker which newborn in her village to check first, and coaches the mother in Hindi before the baby gets cold.

Built for WeMakeDevs x AWS Winter Hacks (Dec 17-20, 2026).

- Idea and evidence: [docs/idea.md](docs/idea.md)
- Architecture and API: [docs/architecture.md](docs/architecture.md)
- Sources: [research/findings.md](research/findings.md)

All people and data in the demo are fictional. Godi is not a medical device: a deterministic rules engine based on IMNCI danger signs makes every decision, and every red case goes to a human health worker.

## Run the backend tests
```
cd src/backend
uv sync
uv run pytest
```

Setup and deploy instructions will be added as the build lands.
