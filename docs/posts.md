# X drafts for Solana DEX Leaderboard (not posted)

All numbers from the frozen snapshot at 15:59 UTC on 6 Dec 2026, the same one in the screenshots and clips. Not posted from this machine.

## Post 1 (clip: media/solana-dex-leaderboard-x-post1.mp4, 24.8s)

I built a Solana DEX leaderboard on the CoinGecko onchain API.

It ranks each DEX on its top 40 pools. It shows 24h volume two ways: counted, after a $10k reserve floor, and reported, with no floor.

Snapshot 15:59 UTC Dec 6.

Counted volume is $625M. Reported is $1.64B. 62% of the reported volume, $1.01B, sits in pools the floor left out.

Orca leads, with $233M. That's 37% of counted volume. 24 of the 40 DEXes the API lists make the board.

Note to self: a DEX's headline volume and the volume sitting in pools with real reserve are not the same number.

Built with @coingecko_api for the @superteam Long Tail hackathon.

superteam.fun/earn/hackathon/long-tail

NFA, just building in public.

## Post 2 (clip: media/solana-dex-leaderboard-x-post2.mp4, 24.6s)

PumpSwap looks huge until you open the row.

Same snapshot, 15:59 UTC Dec 6. It reports $597M of 24h volume across its top 40 pools. $80.0M passes a $10k reserve floor. 87% is left out. Only 5 of those 40 pools count.

FEPE / SOL is at the top of the list: $34.5M of volume, under $1 of reserve. MOTES / SOL is one of the five that pass: $20.7M on $144.3K reserve.

Buy share on the counted pools is 58%, by transaction count, not USD.

Note to self: open the pools before you trust a DEX's volume number.

Built with @coingecko_api for the @superteam Long Tail hackathon.

superteam.fun/earn/hackathon/long-tail

NFA, just building in public.

## Post 3 (clip: media/solana-dex-leaderboard-x-post3.mp4, 24.8s)

One pool can dominate a DEX's reported volume.

Meteora DAMM V2, same snapshot, 15:59 UTC Dec 6. It reports $412M of 24h volume. $7.2M counts. 98% is left out.

Almost all of that gap is one pool. It shows up as USDT / USDT, with $386M of 24h volume and $801M of reserve, and the board flags the reserve as not believable. Lookalike characters. 13 transactions in 24h. That's not a market. It's a number.

Live: solana-dex-leaderboard.vercel.app

Code: github.com/timaxbt/solana-dex-leaderboard

Note to self: sort by reported volume, then open the row. The first pool is often the whole story.

Built with @coingecko_api for the @superteam Long Tail hackathon.

superteam.fun/earn/hackathon/long-tail

NFA, just building in public.

## Form answers

Name: Solana DEX Leaderboard

Pitch: A one-page leaderboard that ranks Solana DEXes by the volume, liquidity, transactions and buy share of their top 40 pools, and shows that volume with and without a liquidity floor. Click a DEX to see the pools behind the number. Every figure comes from a cached CoinGecko onchain snapshot, with the time in UTC on the page.

CoinGecko role: Built only on the CoinGecko Pro onchain API. GET /onchain/networks/solana/dexes supplies the DEX list. GET /onchain/networks/solana/dexes/{dex}/pools, sorted by 24h volume, supplies each DEX's top 40 pools (volume, reserve, transactions, price change). About 80 calls per cold snapshot. The key stays on the server. The browser only receives the computed snapshot.

Solana use: Every pool and DEX on the board is on Solana. The network is fixed in the API path. Rankings, floors and drill-downs are computed from those Solana pools only.

Track: Analytics / Data / Media. It's a ranked, inspectable view of DEX activity, not an agent and not a trading tool.
