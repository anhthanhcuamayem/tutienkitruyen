# Tu Tiên Ký Truyện

## Local development

Install the Python dependency once, configure `.env`, then run `python3 server.py`.
The local Python server handles static files, proxies Neon Auth, and exposes `/api/game`.

## Vercel deployment

The repository includes Python Functions under `api/`. Set these server-side project
environment variables in Vercel before redeploying:

- `DATABASE_URL`: Neon Postgres connection string.
- `NEON_AUTH_URL`: Neon Auth base URL ending in `/neondb/auth`.

`/api/neon-auth/*` proxies authentication on the Vercel origin so the game API can
verify the same session cookie. `/api/game` stores command state and command receipts
in Neon; its tables are created automatically on first use. No SQL Editor setup is
needed.

The authoritative command API currently owns character creation, timed cultivation and
game clock progression, active Qi gathering, breakthrough outcomes, market purchases
and sales, supported healing/stat consumables and treasure containers, resource
gathering, region travel, yearly sign-in rewards, and gacha draws. Item effects without
a server implementation are rejected for signed-in users. Alchemy, forging, and
equipment refining validate ingredients and outcomes on the server. Exploration encounter type
and loot are server-selected; event choices are validated against the active server
event and resolved there. Exploration and dungeon combat run turn by turn on the
server, including drops, room progress, and win/loss rewards. Sect membership, salary,
quests, manuals, patrol combat, paid skill upgrades, and player-world faction,
residence, alliance, traveler actions, skill mastery, equipment changes, and
reincarnation also use server commands. Client saves are ignored for gameplay; the
manual save action confirms a server heartbeat. The migration still needs an end-to-end
runtime audit against Neon and a complete command-by-command review before claiming
that every gameplay mutation is authoritative.
