# Accounts and the predictions game (design, 2026-12-19)

## Intent
Owner picked approach A: free accounts that bring readers back, without open posting (no moderation job, no tips
board). Retention first; a paid tier can come later on the same accounts.

## Goals
- Email sign-in (magic link, no passwords). Profile = public handle + 18+ confirmation.
- Sync across devices: My players, followed teams, alert settings (today in localStorage only).
- "Your calls": before tip-off, pick the winner of tonight's games and over/under on the main player lines we show.
  Locked at tip by the database. Scored automatically after the final.
- Your record page (hits, hit rate, against our model on the same calls) and a public leaderboard (handles only,
  min 20 calls, last 30 days and season).

## Non-goals / anti-goals
- No free-text posts, comments or DMs. No prizes or money of any kind (keeps it out of gambling/lottery rules).
- No odds, bookmaker names or links anywhere in it. No analytics, no tracking, no ads.
- Must not slow the site: the account code loads only on account pages.

## Approach
Static site stays on GitHub Pages. Supabase (free tier, EU region) gives sign-in and Postgres:
- Tables: profiles(id, handle unique, over18, created), prefs(user, json), calls(user, game_id, market, side,
  made_at, result), games(game_id, tip, lines json, final) written only by the data update.
- Row-level security: a user reads/writes only their own rows; a call insert is refused once now() >= games.tip.
- The 15-minute data update (service key in a GitHub secret) upserts tonight's games and lines, scores finished
  calls and writes site/data/leaders.json (static, cached).
- Delete account removes every row and the sign-in (one button). Export = download your calls as CSV.
- Handles: 3-20 letters/digits/_, filtered for bookmaker names, links and slurs.

## Owner steps (Claude can't create accounts or handle secrets)
1. Create a Supabase project (EU, Frankfurt), enable Email sign-in, set Site URL to the site address.
2. Paste docs/plans/accounts_schema.sql (Claude writes it) in the SQL editor.
3. Send Claude the project URL and the publishable (anon) key; these are public by design.
4. Add SUPABASE_SERVICE_KEY as a GitHub secret and commit the workflow step Claude prepares in tools/workflows/.

## Legal
Privacy notice update (what's stored, Supabase as processor, EU region, deletion), short terms (18+, no prizes, handle
rules, contact). Free tier: 50k monthly users; the update's runs keep the project from pausing.

## Builder's calls (Claude)
supabase-js from a pinned CDN build, lazy-loaded; pages #/account, #/calls, #/leaders; call buttons on game cards
and the Props main lines only when signed in.
