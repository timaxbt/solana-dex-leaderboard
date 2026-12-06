# Solana DEX Leaderboard

One page that ranks Solana DEXes by the volume, liquidity, transactions and buy share of their top pools, with and without a liquidity floor. Built on the CoinGecko Pro onchain API for the CoinGecko × Superteam Long Tail hackathon.

Live: https://solana-dex-leaderboard.vercel.app

## What it shows
- Every DEX from `/onchain/networks/solana/dexes`, ranked by summed 24h volume (sortable by 1h volume, liquidity, txns, buy share).
- **Counted vs reported volume.** "Reported" sums each DEX's top 40 pools with no filter. "Counted" drops pools below the liquidity floor ($1k / $10k / $50k, default $10k) and any pool reporting more than $100M reserve. The bar splits the two, so you can see how much of a DEX's volume sits in near-empty pools.
- Click a DEX to open its top 8 pools inline, with greyed rows for pools the floor left out.
- Snapshot time in UTC, cached for 4 minutes.

## CoinGecko endpoints
| Endpoint | Used for |
|---|---|
| `GET /onchain/networks/solana/dexes` | the DEX list |
| `GET /onchain/networks/solana/dexes/{dex}/pools?sort=h24_volume_usd_desc&page=1..2` | each DEX's top 40 pools: `volume_usd` (h1, h24), `reserve_in_usd`, `transactions` (buys, sells), price change |

About 80 calls per cold snapshot. The key stays on the server (`x-cg-pro-api-key`); the browser only gets the computed snapshot.

## Run it
```bash
python -m venv .venv && .venv/bin/pip install -r requirements.txt
cp env.example .env        # put your COINGECKO_API_KEY in .env (gitignored)
.venv/bin/uvicorn app.main:app --port 8798
```
Or `KEY_VAR=SOME_ENV_VAR ./run_local.sh` to copy the key from another env var without printing it. Set `DL_SNAPSHOT_TTL=7200` to freeze one snapshot.

## Deploy
Vercel Python (FastAPI 0.140.13, entrypoint in `pyproject.toml`). Add `COINGECKO_API_KEY` as an environment variable on the project.

## Honest limits
- Top 40 pools per DEX, by 24h volume. A DEX with more active pools is undercounted, not totalled.
- Buy share is by transaction count, not USD.
- The $100M reserve cap is a hand-set sanity rule: some pools report reserves in the billions for unpriced or lookalike tokens.
- Descriptive only. Not financial advice.
