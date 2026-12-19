# Model plan (written 2026-11-30, owner-approved before any further model work)

## Goal
Projections at least as accurate as Pinnacle's closing player lines, with honest ranges. Measured by one scoreboard:
`python -m tools.vs_pinnacle_split` (average miss per stat, us vs Pinnacle) plus the range check (share of results
inside the likely range, target 90%+ since 2026-12-02 (owner); 80% before).

## Where we are (2026-11-30, after-fix games only, about 5 days)
- Points: us 5.05, Pinnacle 5.03. Rebounds: 2.16 vs 2.15. Assists: 1.96 vs 2.05. 3PM: 1.14 vs 1.17. PRA: 7.65 vs 7.49.
- Ranges: points 82%, PRA 80%, rebounds 81%, assists 86%.
- Live since 2026-11-30: stars' minutes trimmed in lopsided games (item 12); rebounds and assists ranges (nearest-tail bounds).

## Rules for every item
1. Cheap check first, run by me with a script on stored data, no agent. If the check does not show a gap, stop.
2. Write the expected gain before testing. No agent run if it is under 0.02 average points miss for all players,
   or under 0.5 minutes for a targeted group.
3. One agent run per item at most, with a pass/fail rule written before the run. Skeptic before anything goes live.
4. At most 2 model agent runs a month without the owner's approval.
5. Verify the live path first: the data the idea needs must actually reach the live site in time.

## Queue (in order)
| When | Item | Cost | Decision rule |
|---|---|---|---|
| 2026-12-14 | Scoreboard: re-run the Pinnacle split, the player-type split and the range check | 3 scripts, no agent | If any stat is behind Pinnacle by 0.1+ with 300+ lines, it becomes the next item |
| 2026-12-14 | Pinnacle blend retest (item 5), after-fix games only | 1 script, no agent | Ship if the blend is closer than us in 3+ of 5 stats, each in 90%+ of resamples; skeptic first |
| 2026-12-14 | Rebounds verdict | in the scoreboard | Act only if rebounds are behind with 300+ lines |
| Stage 3 | Stars resting on back-to-backs (item 3) | cheap check, then 1 run | Run only if the home / national-TV pattern still holds since the 2023 rule |
| 2026-12-01 to 12-14 | News trial (owner-approved 2026-12-01, 14 extra runs): scheduled task news-trial reads reputable news at 22:30 Madrid and writes rest / min_cap / start / bench facts to data/overrides/news.json | 1 short run a day | 2026-12-15 verdict by tools/news_check.py: keep only if rest/min_cap/start/bench facts (n >= 10) cut the minutes miss by 0.5+ minutes |
| 2026-12-21 | Betting-method test (owner, 2026-12-03; the X tipster's method): data/props/ours_at_lines.csv saves our projection when each line snapshot is taken. Bet our side only where our chance beats the best book's no-vig price by 5+ points, at that book's price | 1 script, no agent | Pass only with 300+ bets: win rate above break-even by 2+ standard errors AND the line moved our way by Pinnacle's close more often than not. Otherwise closed. The site stays predictions-only either way |
| 2027-01-15 | Prop-line movement (item 6) | 1 run | Needs 2 months of lines |

- **Betting-method test 2026-12-21 (final; run 2026-12-18 by the scheduled task, data to 2026-12-17):** rule as
  written 2026-12-03, same method as research/betting_method_2026-12-11.md. Priced lines (data/props/lines.csv, end
  with the Odds API on 2026-12-11; bets 2026-12-04 to 12-12): 1,601 qualifying, 1,232 settled (956 unders, 276 overs).
  Win rate 43.3% vs break-even 43.6% at the prices taken, SE 1.41 pts, -0.18 SE. Profit -9.5 units (-0.8% a bet) at the
  book's price. Line moved our way by the close 16.7% (206 of 1,232); close = Pinnacle's last line before tip-off for
  926 bets, the same book's last stored snapshot before tip-off for 306 where Pinnacle had no line on that prop.
  **Verdict: fails, closed** (300+ bets, but no gain over break-even and the market moved against us 5 times in 6).
  The site stays predictions-only.
  Supplement, does NOT change the verdict (DraftKings main line via ESPN, line only, 2026-12-15 to 12-17, 18 games):
  567 player-stat-games where our chance at DraftKings' line was 57.4%+ for one side; won 60.0% vs 52.4%, SE 2.1 pts
  (+3.6 SE, about +82 units at an assumed -110), but 567 bets in 18 games are correlated within games, so the real SE
  is larger and 3 days is too short to mean anything. DraftKings' line moved our way by its last snapshot 27.7%,
  against 3.7%, unchanged 68.6%. Calibration vs DraftKings' main line (last snapshot before tip-off, 860 rows, 18 games),
  said/happened over: <30% 26/52 (n 25), 30-40 36/35, 40-45 43/49, 45-50 47/50, 50-55 52/49, 55-60 57/54, 60-70 64/58
  (n 57); t over games of (outcome - our chance) +0.53 (mean +1.3 pts): no sign of bias; edges past 40/60 shrink.

- **Top 3 tonight (2026-12-03, shipped):** chance to lead the night, simulated from each player's negative binomial
  and p_play (pipeline/top3.py). On 23 frozen nights the leader was in the top 3: points 10 (said 9.5), rebounds 12
  (10.2), assists 10 (9.0), threes 6 (6.1): calibrated. Ranking by chance did not beat ranking by projection (9/14/9/5),
  so the gain is honest chances, not more hits. Ceiling about 40% (27% threes): night-to-night noise. Scored nightly
  on the accuracy page.

- **Opponent defence by position (2026-12-03, closed except rebounds):** 1,722 frozen 2026-27 player-games, defence
  from earlier days only, effect beyond the team-level factor already in the model. Points, assists, threes: no
  effect (corr -0.02 to +0.00), and adding it made average misses worse (pts 4.83 -> 4.85 at half weight). Rebounds:
  softest 20% beat projection by +4.4%, toughest -2.6%, average miss 1.780 -> 1.773 at half weight (0.4%): weak.
  Replay 2026-12-03 (rebounds only, half weight, all seasons): FAIL. 2024-25 1.8672 -> 1.8675, 2025-26 1.8395 ->
  1.8398 (worse); older seasons and 2026-27 better by at most 0.002. Closed; reopen only with a new mechanism (e.g.
  team defensive-rebound rate by position from tracking data).

- **Where rebound misses come from (2026-12-03, 3,683 frozen 2026-27 player-games):** average miss 1.886; with
  actual minutes 1.596; pure count luck (Poisson at the minutes-corrected projection) 1.547. So minutes 15%,
  per-minute rate 3%, luck 82%. Rebound-specific ideas can gain at most about 0.05; rebounds improve only through
  minutes (shared with every stat: news trial, market minutes, both judged 2026-12-14).

- **Pinnacle blend, item 5 (2026-12-03, built early at the owner's request):** tools/scoreboard/blend.py on 1,554
  lines, 7 after-fix days, leave-one-day-out: points 5.138 -> 5.078 (94% of resamples), rebounds 2.210 -> 2.192 (97%),
  PRA 82%; assists and threes keep ours (we beat Pinnacle). Passes 2 of 5 stats where the rule asked 3: shipped on the
  owner's call. Points 25% ours, rebounds 50%, latest Pinnacle line before tip (pipeline/vsmarket.py BLEND_W); raw
  model kept in players[].model. Ranges centred on the blend: points 92.9% -> 93.3%, rebounds 89.0% -> 88.7%.
  Re-judge 2026-12-14 with the raw model values; drop if the blend stops beating us.

## Parked (do not start without new data or owner approval)
- Tonight's starting five: no legal free source (RotoWire terms forbid scraping, NBA.com blocks scripts, ESPN only after tip).
- Chance-to-play for regulars (top 9 play 1.5-2 min more than expected): bigger job; needs a cheap check showing at least 0.02 points-miss gain.
- Coach-specific habits: mostly noise (item 14).

## Closed by cheap checks (2026-11-30, 3,163 frozen 2026-27 player-games)
- Error map since the fix (782): 54% of points error comes from normal shooting nights with minutes about right,
  27% from unexplained 4-8 minute swings, 7% blowouts, 7% in-game exits, 4% role changes, 1% fouls. Known minutes would
  cut the points miss from 4.31 to 3.53 at most.
- Minute swings are not predictable from last game's minutes, 5-game volatility, 3-vs-10-game trend or rest (all |corr| < 0.04).
- Shooting form (last 3 games' points or shots per minute vs season) does not predict the per-minute miss (|corr| < 0.03, every bin within ±0.32 points): the hot-streak layer is sized right.
- Teammates out (season points of out teammates): per-minute miss runs -0.28 with nobody out to +0.16 with 20+ points out
  (corr 0.04): a slight under-sized usage bump, worth about 0.02 average miss at best. Below the bar; re-check on 2026-12-14.
- Opponent defence (points allowed before the game): no pattern (bins -0.17 to +0.27, corr -0.03).
- Referees: crew-member effect sd 0.23 points per player with 8-15 games each, smaller than sampling noise. Not detectable yet.

- Man-to-man defenders (2026-12-01, tools/scoreboard/matchups.py, NBA.com matchups 2025-26, 11,356 scorer-games): even
  knowing each game's ACTUAL defenders in advance cuts the points miss only 4.195 -> 4.178 (+0.017, under the 0.02 bar;
  same at every shrinkage). A live model would gain less. Closed; defender ratings stay display-only.

- Injury type on return (2026-12-01, tools/scoreboard/injury_type.py, ESPN injury text exists only since 2026-11-09, 85
  first games back): players return to their usual minutes whatever the injury (soft tissue 1.00x, joint/foot 0.96x,
  illness 1.01x); minutes bias by type -1.3 to +1.1, within noise (about +-1.1 at n=20). Our return handling is already
  right on average (bias -0.39). Closed; recheck free on 2027-02-01 when the log has 4x the returns.

- Stars' rebounds (2026-12-02, tools/scoreboard/reb_tiers.py, 2,826 frozen player-games, per-minute so minutes errors
  drop out): big rebounders are projected right (11+ per 36: 12.98 vs 12.92); stars who rebound little are over-projected
  by about 0.3 per game, about one standard error, worth under 0.02 rebounds of average miss if fixed. The 0.04 gap to
  Pinnacle on 129 star lines is noise. Nothing to fix; the 2026-12-14 rebounds verdict stands.
- News trial verdict (2026-12-15): min_cap n=1 (31.00 vs 31.00), start n=1 (1.10 vs 1.10), rest 0, bench 0, returning n=11 (11.05 vs 11.05, not counted); 2 qualifying facts, below n >= 10 and no gain; closed.

## Literature pass (2026-11-30, research/literature_2026-11-30.md) and cheap checks
- Median instead of mean: season-wide it looked big (points miss 4.53 -> 4.42), but most of that was the old minutes
  over-projection. On after-fix Pinnacle lines it only helps 3PM clearly (1.139 -> 1.047, n 169; before the fix 1.236 -> 1.219,
  n 702) and rebounds a little (2.157 -> 2.145); it hurts points, assists and PRA. Skeptic 2026-11-30: a scoring convention, not better information (whole-number outcomes favour a whole-number guess; smooth median gains only 0.02, integer median biases low by 0.23). Not shipped.
- Market-implied minutes (minutes nudged by Pinnacle's points line vs ours, our rates kept): later-half test points
  miss 5.200 -> 5.125, PRA 6.558 -> 6.431, minutes 3.90 -> 3.74 (n 729). Fitted mostly on pre-fix days, so it may partly
  correct the old bias: re-judge on after-fix days at the 2026-12-14 scoreboard (tools/scoreboard/market_minutes.py).
- Pace (team + opponent possessions) and opponent missing players: no pattern (|corr| <= 0.02). Closed.
- Age drift and a heavier 3P% prior: small (<= 0.04) and need data we lack (birth dates) or a refit; parked.

## Shot zones vs opponent (cheap check 2026-12-03): CLOSED
- Idea: scale points by how the opponent defends the zones a player shoots from (relative to the opponent's overall defence, already in the model).
- 2,668 player-games this season, projections frozen before tip-off, only earlier games used.
- Effect is tiny (spread 2.1%), correlation with the projection miss 0.025. Points miss 4.868 → 4.869 (half weight) and 4.871 (full weight).
- Verdict: no gain. Zones stay on the player page as context only.

## Play types (owner's private NBA.com export, 2026-12-03): CLOSED for now
- Data: 10 offensive play-type tables saved by the owner in data/private/playtypes (gitignored, never on the site).
- 2,509 player-games. Style bias: self-created-heavy players beat our points projection by +1.6%, light ones by -0.7% (small, in-sample).
- Matchups (transition x opp pace, finishers x opp rim FG%, off-ball x opp 3P%, self-created x opp rim): every correlation is between -0.04 and 0.
- Fitted on the first half of the season, tested on the second: points miss 4.927 -> 5.012 (worse).
- Caveat: one season-to-date snapshot. Re-test only with NBA.com's team defensive play-type tables.

## Official NBA injury report as a second source (2026-12-04): SHIPPED (live data only)
- Cheap check, 10 days (2026-11-24 to 12-03), 226 regulars (15+ min, 5+ games) who sat. Known Out/Doubtful before tip:
  ESPN list 74%, official report 30 min before tip 77%, both 81% (+15 absences, +7 points).
- pipeline/injury_pdf.py: the newest report (public PDF, plain request) only adds or upgrades players to Out/Doubtful.
  It never softens ESPN. Replays already use official statuses (injury_status.csv.gz), so no replay change is needed.
- Re-measure coverage on 2027-01-04 from injury_log plus the reports.

## Margin blended with Pinnacle's spread (2026-12-04): SHIPPED at model weight 0.4
- 169 frozen games: raw margin miss 10.89, Pinnacle 10.73, blend 0.4 10.77 (better than raw in 88% of resamples).
  Any model weight is worse than Pinnacle alone (leave-one-day-out 10.76).
- The blend is shipped like the total blend: it keeps the margin in line with the blended win chance (both 0.4).
- Scoreboards (vsmarket.games_vs_pinnacle) now score the raw margin and total (margin_model / total_model).
- Re-judge at 300 games.

## Win-chance calibration map (2026-12-04): CLOSED, not needed
- Replay, 1,372 games with Pinnacle prices (2025-26 + this season): blend 0.4 Brier 0.1956 vs Pinnacle 0.1963.
- Bands: 55/55, 65/61, 75/80, 85/85, 93/98. The gaps go both ways, so they are noise. Best Platt slope 1.06.
- Walk-forward Platt is worse (0.1948 vs 0.1946). The live 179-game "71% said, 64% won" was noise (LODO Platt 0.2195 vs 0.2190).

## Assist and three ranges (2026-12-04): SHIPPED
- Tails 7% / 8% (from 5%): 94.1% / 95.2% inside -> 91.1% / 90.8% on 7,150 frozen rows; each half 90.7-91.4%.

## Regulars' chance-he-plays calibration (2026-12-04): SHIPPED (published chance only)
- Live, 4,830 frozen rows. Expected-minutes bias by projected rank, DNPs as 0: 1-5 +0.89, 6-9 +0.72.
  Stated play chances ran low (0.80 said -> 0.87 played, 0.60 -> 0.69, 0.40 -> 0.56).
  Minutes when playing ran about 1 high (31.3 vs 30.2).
- Walk-forward by day, map fitted on regulars (top 9): play Brier 0.1029 -> 0.0884;
  expected-minutes MAE 5.32 -> 4.86 (first half 5.08 -> 4.76, second 5.49 -> 4.92).
- pipeline/pplay_map.py applies it after the projections and win chance: minutes, points and win chances are unchanged.
  It changes the "plays in X%" chip, the >= 50% filters and the top-3 draw. The raw value is kept as p_play_model.
- Open (needs backtest/tickets.py replay): applying it before the team-minutes scale, so minutes-when-playing drop for
  regulars too. Scaling minutes alone by the walk-forward ratio over-corrects points (bias -0.33 -> +0.24).

## Every-bookmaker test, plan A4 (2026-12-04): consensus line SHIPPED; chances still trail the books
- Over/under chances at each book's last line before tip, frozen 2026-27 rows, players who played. Log loss, ours vs book:
  betmgm 0.699/0.688, betonline 0.698/0.687, betrivers 0.701/0.687, bovada 0.677/0.665, draftkings 0.703/0.688,
  fanduel 0.703/0.688, pinnacle 0.696/0.688, williamhill 0.704/0.690.
  We trail every book by about 0.011-0.014; consensus 0.677 vs ours 0.690.
- Ours is overconfident at book lines (said 0.30 -> 0.39, 0.70 -> 0.62). The cause is projection error where we disagree
  with the line: with our mean set to the consensus line, ours is still 0.682 vs the books' 0.676 (the books price the
  shape near the line better).
- Shipped: the projection blend uses the consensus line (every book's main line, median) instead of Pinnacle's last
  line, and adds assists at model weight 0.5.
  - On Pinnacle's rows the consensus beats Pinnacle's own line (pts 5.069 -> 5.053, reb 2.163 -> 2.161, ast 1.949 -> 1.935).
  - It covers more players (pts 2,144 vs 1,772; ast 1,697 vs 811).
  - Assists 1.644 -> 1.629. Threes no gain; PRA follows its parts.
- Honest bar: our chances do not beat any bookmaker yet. Next idea: use the books' de-vigged over chance at their own
  line as the published chance there (it is the market's, so it would be labelled), or fit the shape near the line.

## Live win chance (2026-12-04): calibrated, no change
- tools/live_wp_check.py 2025 2026: sigma 13.5 x 1.35 = 18.2 (the live chart's value), fitted on 2024-25 and judged on
  2025-26 (one point a minute, 10 bands of 3,400-9,500 points each). Worst band gap 2.8 points: pass (±3).
- Brier 0.1495 vs 0.1511 at k=1. The chart now says so.
- 2026-12-04 18:30Z: live site froze from about 16:00 because the safety check summed minutes with the recalibrated published p_play (pplay_map), up to 297 per side. Check now uses p_play_model (the engine's own budget; projections never used the map): failing sides back to 240.

## Regulars' minutes budget with the calibrated chance he plays (2026-12-05): SHIPPED
- The open item above. project_game scales each list to 240 expected minutes with the raw p_play, which undercounts
  regulars who play, so the scale-up ran too big (regulars who played: 31.3 projected vs 30.2 played).
- pipeline/pplay_map.rescale: each side x min(1, 240 / expected minutes with the calibrated chance for its top 9),
  minutes and every stat, before the market blend. Win chances use minute shares, so they do not move.
- Walk-forward (map fitted on earlier days only), 2,946 frozen 2026-27 player-games who played, raw model:
  minutes bias -1.0 -> +0.1 (regulars +0.19, target ±0.3). Average miss with the stats scaled:
  pts 4.533 -> 4.480, reb 1.898 -> 1.875, ast 1.346 -> 1.338, tpm 0.911 -> 0.903, PRA 5.920 -> 5.847; stat biases
  all within ±0.12. Both halves better (minutes 4.81 -> 4.70 and 4.39 -> 4.38; points 4.59 -> 4.52 and 4.50 -> 4.45).
  The earlier "over-corrects points" note came from one league-wide ratio; the per-side budget does not.
- Safety check now sums minutes x published p_play (about 240 at most); games frozen before this may pass on the raw sum.
- Re-judge on 2026-12-19 from frozen games after today (minutes bias by rank, points miss).
- Re-judge 2026-12-11 (early, interim): 593 frozen player-games who played, 5 game days after 2026-12-05 (published
  numbers). Minutes bias -0.33 overall (before: -0.91 on 3,786), regulars (top 9) +0.01 (target ±0.3): by rank 1-5 +0.51,
  6-9 -0.63, 10+ -1.94. Points miss 4.34 published / 4.43 model (before 4.56 / 4.56), points bias -0.10 (before -0.35).
  No regression: keep. Watch the top-5 vs 6-9 split (+0.5 / -0.6) at the 2026-12-19 re-judge.
- Re-judge 2026-12-19 (final): 1,476 frozen player-games who played, 70 games over 11 game days 2026-12-06..12-17
  (published numbers; bias = played - projected; 13 games tipping 12-14/12-15 had no player blend). Minutes bias -0.26
  overall, regulars (top 9) -0.10 (target ±0.3): rank 1-5 +0.06, 6-9 -0.29, 10+ -1.04. The 12-11 split closed (new
  games only, 931: 1-5 +0.11, 6-9 +0.15). Points miss 4.38 (before the fix 4.56), points bias +0.01. Verdict: keep.

## Prop chances at the books' lines (2026-12-05): no model fix exists; board scores what we publish
- a4c (59k book rows, fit before 2026-11-22, test after): the published chance (consensus-blended mean) beats the model
  alone (points 0.690 vs 0.697, rebounds 0.688 vs 0.693) but every book still wins (0.684 overall vs ours 0.690).
- Shape fixes: a wider spread helps only PRA (x3: 0.700 -> 0.697); shrinking toward 50% helps a little but the best
  shrink sits at the grid edge (0.5), i.e. our chance adds almost nothing near the line. Not shipped.
- Mixing our chance with the book's own de-vigged chance: the best weight on ours is 0 for every stat but PRA (0.1).
  Even the other books' consensus at the same line gives ours weight 0 (0.6873 vs each book 0.6876).
- Verdict: at the bookmakers' own lines their price already holds everything our model knows. The only way to "match"
  them would be to publish their number, which would not be a prediction of ours. The accuracy board now scores the
  chance we publish, and shows the model alone once they differ.

## M3 prop shape at alternate lines (cheap check 2026-12-05): CLOSED 2026-12-11 (no alt-line data; see the archive entry below)
- The stored book lines (data/props/lines.csv) hold one main line per book and player; there are no alternate lines,
  so "soft books' mechanical alt lines" cannot be scored. At main lines (test half) ours 0.690 vs soft books 0.684,
  Pinnacle 0.687 vs ours 0.687.
- Needs alternate-line markets (The Odds API player_*_alternate, extra credits under the daily cap). Owner decision.

## M2 role changes (cheap check 2026-12-05): CLOSED, below the bar
- 3,516 frozen 2026-27 player-games who played, with 10+ earlier games. Start switch = started last game minus his
  start rate over the 10 games before.
- New starters (switch > +0.2, 389 games) were over-projected more than the rest: minutes bias -1.6 vs -0.7, points
  -1.1 vs -0.2 (all games frozen before today's minutes-budget fix). Lost starts: no gap (-0.7). Correlation of the
  minutes miss with the switch -0.02, with last game's minutes jump -0.05.
- Half-split test (ratio fitted on one half, applied to the other): the ratio was 0.951 one way, 0.992 the other (not
  stable). Points miss for all players 4.716 -> 4.705 and 4.558 -> 4.555; new starters' minutes miss -0.10 and -0.06.
  Under both bars (0.02 points overall, 0.5 minutes for the group). Nothing ships.
- Re-check on 2026-12-19 with the minutes budget re-judge, on games frozen after the fix only.
- Re-check 2026-12-11 (early, interim): games frozen after the fix only, 531 player-games with 10+ earlier games. New
  starters (switch > +0.2, n=55) minutes bias -1.29, points -0.54; rest (n=476) -0.21 and -0.13. Half-split ratio
  0.979 (fit n=20) / 0.930 (fit n=35), not stable; points miss 4.359 -> 4.354 and 4.231 -> 4.257, new starters' minutes
  miss -0.06 and +0.64. Under both bars; nothing ships. Too small to judge: re-check 2026-12-19.
- Re-judge 2026-12-19 (final): games frozen after the fix only (2026-12-06..12-17), 1,462 player-games with 10+
  earlier games (13 no-blend games 12-14/15 included). New starters (switch > +0.2, n=125) minutes bias -1.01, points
  -0.55; rest (n=1,337) -0.19 and +0.06. Half-split ratio 0.938 (fit n=57) / 0.977 (fit n=68), not stable; points
  miss for all 4.389 -> 4.394 and 4.343 -> 4.341, new starters' minutes miss +0.19 and +0.00 (worse). Under both bars
  (0.02 points, 0.5 minutes). Verdict: stays closed, nothing ships.

## M3 alternate lines: archive started 2026-12-05 — CLOSED 2026-12-11
- Closed by the owner 2026-12-11: the Odds API subscription that supplied alt lines was cancelled, so the archive
  stops at about 6 days, far short of the 3 weeks and 300+ rungs the test needs. Reopen only if a paid odds feed returns.
- The alt fetch was already on (settings.json odds_api_alt, ceiling 15,000 credits a month), but only alt_latest.json
  (3 days, cross-book median) was kept. Now every fetch appends one row per rung to data/props/alt/<day>.csv.gz:
  median, lowest and highest over price, number of books, best-paying book, phase.
- Test when 3+ weeks are stored (about 2026-12-28): our over_prob at each rung vs the books' no-vig median and vs the
  best price, split by distance from the main line. Ship nothing; publish only if we beat the soft books on 300+ rungs.

## M5 margin and total blend re-fit on Pinnacle's past lines (2026-12-05): no change
- Pinnacle spread and total backfilled (tools.market_history --lines, ~5,100 credits): 1,543 games with a walk-forward
  replay margin/total (backtest.run, BT_DUMP), 1,236 in 2025-26 and 307 this season. One snapshot 30 min before each
  day's first tip, so Pinnacle is if anything understated for later games.
- Rule written before the run: change a weight only if the weight fitted on one season beats 0.4 on the other, in both
  directions, by 0.03+ points, in 80%+ of day-block resamples.
- Margin (average miss): 2025-26 model 10.98, Pinnacle 10.94, blend 0.4 10.92 (best); this season model 10.88,
  Pinnacle 10.62, blend 0.4 10.67. Fitted weights 0.4 and 0.0 do not beat 0.4 on the other season. MARGIN_BLEND_W stays 0.4.
- Total: 2025-26 model 14.96, Pinnacle 14.61, blend 0.4 14.64 (best 0.1); this season model 15.14, Pinnacle 14.59,
  blend 0.4 14.73 (best 0.0). 0.1 tested on this season: 14.73 -> 14.61 (97% of resamples); 0.0 tested on 2025-26:
  14.64 -> 14.61 (71%). Fails the 80% half of the rule in one direction: TOTAL_BLEND_W stays 0.4.
  The pattern is the same in both seasons (our total adds nothing over Pinnacle's), so re-judge on 2026-12-19 with
  ~100 more games this season; if 0.1 or lower again wins in both directions, it ships.
- Re-judge 2026-12-11 (early, interim): the Pinnacle backfill was not extended, so the replay+backfill test cannot
  be re-run. Proxy from frozen live games (est.total_model vs est.total_market = Pinnacle at freeze): after 2026-12-05
  n=26 total miss w0.0 12.73, 0.1 12.86, 0.2 12.99, 0.4 13.25, 1.0 14.08; all frozen this season n=190: 14.47 / 14.52 /
  14.58 / 14.71 / 15.21. 0.1 and 0.0 beat 0.4 by 0.03+ in 100% of day resamples (5 days only). Same direction as before
  but 26 games, not ~100, and only one direction can be tested: TOTAL_BLEND_W stays 0.4. Re-judge 2026-12-19.
- Re-judge 2026-12-19 (final, score only; weight already settled at 0.0 on 2026-12-15): games after 12-15 = 16 games,
  2 days (12-16, 12-17), Pinnacle 0, all DraftKings odds_last; no no-blend games. Published total = market (11.81
  miss); blends w0.1 11.85, w0.2 11.89, w0.4 11.97, model alone 12.21. Whole post-12-05 sample: Pinnacle-only n=25
  w0.0 12.78 vs w0.4 13.30; DraftKings-filled n=70 w0.0 12.39 vs w0.4 12.60 (w0.1 beats 0.4 by 0.03+ in 93% of day
  resamples). Consistent with 0.0; nothing changed.

## Lineups, most-used vs most efficient (owner idea, 2026-12-06): no gain, closed
- Table (drafts/lineups_2027.csv, tools/lineup_check.py): each team's most-used 5-man unit this season holds only 5-32% of
  team minutes (median ~10%); "most efficient" units (40+ min) are mostly noise (e.g. POR +44.7 per 48 in 50 min).
- Cheap check, rule set before the run (M5 style: fit on one season, test on the other, 0.03+ points and 80%+ resamples
  both ways). Feature = home minus away shrunk net per 48 of the most-used lineup so far (earlier games only, K=250 min),
  added to the replay margin. 2025-26 n=1,270, 2026-27 n=323.
  - Most-used lineup: corr with our margin miss +0.05 / -0.02; fit 25-26 -> test 26-27 10.862 -> 10.866 (47%);
    fit 26-27 -> test 25-26 11.084 -> 11.097 (8%). Fails.
  - Upper bound with the actual starting five (leaks starters): +0.005 / -0.010. Fails too.
- Why: player ratings (RAPM + per-minute game score, x expected minutes) already carry what lineups carry; lineup-level
  "synergy" is too thin to measure. Not re-tested unless confirmed starters (M1) change the minutes input.
- Follow-up, luck removed (owner question, tools/lineup_luck.py, drafts/lineups_2027_luck.csv): 3-point attempts valued at
  league 3P%, free throws at the shooter's season FT%, then empirical-Bayes shrink (true lineup spread sd 9.7 per 48,
  noise sd 11.8 at 48 min, K = 70 min). Shooting luck is large (BOS most-used +17.6 -> +4.7, CHA -17.9 -> +5.0,
  NO +2.6 -> -16.8); after it, only SA and DEN most-used units have 90% ranges above zero. Re-test with this feature:
  -0.012 / -0.012 points (37% / 16%); starting-five upper bound +0.006 / -0.000. Still fails; stays closed.
- Luck-free player ratings (owner, 2026-12-06): both plus-minus ratings (game RAPM from box scores, stint RAPM from
  play-by-play 2024+) fitted on scores with 3P and FT luck removed; everything else on real scores. Rule set before the
  run: margin miss 0.03+ better in 2025-26 and 2026-27, 80%+ resamples, Brier not worse. Replay: 2024-25 10.783 -> 10.840
  (worse, 7%), 2025-26 11.090 -> 11.071 (+0.019, 65%), 2026-27 10.853 -> 10.885 (worse, 35%). Fails; the ratings
  already average luck out over many games, and removing it also strips real shooting skill. Closed (script:
  scratch lr.py, not kept).

## Free game lines from ESPN (owner cancelling the Odds API, 2026-12-09): switched
- Check: ESPN's partner-book closing lines (DraftKings; ESPN BET in Oct-Nov 2025), fetched free for 1,647 replay games,
  against the replay's raw margin and total. 2025-26 (n=1,320): margin model 11.09 / book 11.01 / blend 0.4 11.00
  (beats model in 99% of resamples); total 14.88 / 14.51 / 14.53 (100%). 2026-27 (n=327): margin 10.85 / 10.65 / 10.68
  (97%); total 15.07 / 14.25 / 14.50 (100%). Same games as Pinnacle's history, blend 0.4: margin 10.90 vs 10.92 and
  10.68 vs 10.67, total 14.60 vs 14.64 and 14.62 vs 14.73. Win Brier (model chance approximated from its margin):
  blend 0.1960 vs model 0.1974, 0.2051 vs 0.2087. DraftKings' close does as well as Pinnacle's snapshot.
- Live: pipeline/espn_odds.py reads each pre-game game's ESPN line every 30 min (8 min in the last 75 min), stores it as
  book "draftkings" in the same snapshot; the blend (win, margin, total, weights unchanged) uses the freshest of
  Pinnacle and DraftKings. Lost with the Odds API: player lines (books board, our chance at the line, player
  projections vs Pinnacle, market share in player chances), the alt-line archive (M3) and the line-movement test (M4).
  The 12-19 total-weight re-judge can use the ESPN close instead.

## Player-line blend on free DraftKings lines (2026-12-11): SHIPPED (a fix, not a new idea)
- The projection blend, our chance at the line and the weekly settled-lines test read only the paid feed's
  data/props/lines.csv, which stopped with the Odds API (2026-12-11). They now also read data/props/espn_lines.csv
  (free ESPN/DraftKings main lines, taken at even money; first fetch = open, last = close).
- Check on 345 settled lines in both sources: same line 67%, within 1 94%, mean gap +0.05; miss against the result
  3.49 (DraftKings) vs 3.50 (paid feed). No loss. Pinnacle stays preferred where its older rows exist.

## Confirmed starters from NBA.com (probe 2026-12-11): CLOSED
- ESPN posts the starting five after our freeze (0 of 150 frozen games had it; backlog item 13). Probe of NBA.com's
  live feed as an earlier source: cdn.nba.com liveData scoreboard and schedule JSON return HTTP 403 to automated
  requests (headshot images still load). We do not get around access refusals, and RotoWire is off limits, so no free
  earlier lineup source exists. Item 13's switch (STARTERS_ROLE) stays off; live role changes keep using role_minutes().

### Cheap check 2026-12-12: pbpstats (lineups / possessions)
- pbpstats 1.3.11 fails on every NBA source for 2026-27 games: live and data_nba return 403, stats_nba returns no data
  (cdn.nba.com also 403s us). Verdict: not usable without getting around NBA's blocks, so dropped.
- Same goal, our own source: ESPN play-by-play has substitutions with athlete ids (game 401938680: 451 plays, 62 subs),
  so five-man lineups can be rebuilt from starters + subs. Next step if M2 needs real on/off splits: a small parser over
  the ESPN summaries we already fetch, then the replay.

### Cheap check 2026-12-14: favourite-longshot bias and "how sure" (idea from a statistics-for-prediction-markets guide)
- Script: scratchpad fl/fl.py (frozen 2026-27 predictions, last line before tip, game = unit for t statistics).
- Win chances, 198 games with Pinnacle: no favourite-longshot pattern beyond noise. 0.6-0.8 favourites won
  6-10 points less often than we said, but Pinnacle shows the same (-4 to -9), se ~0.06 per band. Brier ours 0.2233 vs
  Pinnacle 0.2243, t = +0.2: no difference provable (about 18,700 more games at this gap). No change.
- Props over chances, 115,790 book lines, 197 games: over the whole season ours were too extreme in both tails (said
  26% -> 36% happened; said 61% -> 55%), books calibrated. Since the 12-04 consensus blend (22,905 lines, 35 games)
  every band is within ~1.5 se (gaps +0.01 to +0.04). Walk-forward logit shrink (fit to 11-30, k=0.5) 0.6837 -> 0.6828,
  blend 80% book 0.6787 vs book 0.6794 (t +1.2, not proof). Verdict: the 12-04 change already fixed it; re-run at
  12-28 on post-blend lines only before any shrink.
- Books still ahead of ours on log loss, t -2.7 (Pinnacle) to -4.9 (FanDuel), season-long.
- Shipped (display only, no model change): t statistic and "how sure" words on the record page (market blend line,
  books table column "How sure").

### Player blend source after the Odds API (2026-12-15)
- Found: the player blend (BLEND_W) read only data/props/lines.csv, which ended with the Odds API on 2026-12-11; games
  tipping 2026-12-14 onward had no blend (0 of 333 players), so projections were the raw model again.
- Check, same weights, frozen games 12-12 to 12-15 (981 lines) with DraftKings' main line via ESPN (espn_lines.csv):
  pts 5.264 -> 5.239 (67% of day resamples), reb 2.139 -> 2.104 (96%), ast 1.596 -> 1.575 (100%); on rows where the old
  consensus existed: pts 5.335 vs 5.200, reb 2.161 vs 2.162, ast 1.628 vs 1.590. Small sample, but it restores a blend
  already proven on far more data, from a source that does as well where both exist. Shipped as a fallback.
- ESPN line snapshots now also save our projection (ours_at_lines.csv, phases open/close), so the 12-21 test gets a
  DraftKings supplement. 12-19 and 12-21 task prompts updated to use DraftKings where Pinnacle stopped.

### Measured-10 pass 2026-12-15 (rules written before running; walk-forward, fit on the earlier 60% of days, 500 day resamples)
- Published vs Pinnacle since 11-26: pts 4.961 vs 4.948, reb 2.183 vs 2.170, ast 1.942 vs 1.973, 3pm 1.221 vs 1.267,
  pra 6.623 vs 6.593; game margin 10.68 vs 10.81, total 13.61 vs 13.35 (raw model 14.02). Ranges 91% (target 90%+): pass.
- Bug: the game blend read odds_books only, empty since the Odds API ended; games tipping 12-13 on were model-only.
- Step 1, 31 unblended games, DraftKings line at current weights: total 12.76 -> 12.42 (restored); win Brier
  0.2065 -> 0.2107 and margin 9.49 -> 9.72 (worse, so not restored from DraftKings: rule "not worse on any").
- Step 2 weights (119 games: 88 Pinnacle, 31 DraftKings; test 48): total 0.4 -> 0.0 (13.44 -> 13.09, 100%): SHIPPED.
  Win 0.4 -> 0.7 (0.2246 -> 0.2239, 45%): keep. Margin 0.4 -> 1.0 (11.90 -> 11.84, 63%): keep. Players (Pinnacle rows,
  test pts 404 / reb 299 / ast 178): fitted pts 0.4, reb 0.55, ast 0.95, none beat current by 0.02 (0-1%): keep.
- Step 3, win temperature: k=0.65 fitted, test Brier 0.2246 -> 0.2276 (worse): rejected.
- Step 4, market minutes for points: not run. The published points already take 75% from the line, and the line alone
  differs from the blend by 0.003 on the test rows, so the 0.02 bar cannot be reached.
- Loop: only the total changed; a second pass has nothing left to re-fit on today's data. Time-gated: over/under chances
  vs books and closing-line value, re-scored in the 12-21 task.

## Scorecard pass 2026-12-19: C1 over/under chance pooled with the market (rule written before running)
- Data: frozen projections + each book's last priced line before tip-off (data/props/lines.csv, to 2026-12-11), players
  who played, pushes out; q = our published over chance, b = the book's de-vigged chance.
- Forms, one weight each, fitted on the earliest 60% of game days, scored on the later 40%:
  (i) logit pool p = sigmoid(w*logit(q) + (1-w)*logit(b)); (ii) shrink p = sigmoid(k*logit(q)) (no price needed).
- Ship rule: on the later days, log loss below the book's with t >= 2 over games (mean per-game difference), separately
  for Pinnacle and for all books. (i) can only ship where a live price exists; (ii) ships if it alone passes.
  Otherwise nothing ships and M8 stays scored as measured.
- C1 result (115,790 rows, game days 2026-11-11..12-13; fit < 11-30, test 11-30..12-13, 64 test games):
  Pinnacle (test n 2,553): ours 0.6897, book 0.6869, pool w0.25 0.6861 (t +1.01), shrink k0.40 0.6884 (t -0.94).
  All books (test n 41,823): ours 0.6837, book 0.6794, pool w0.05 0.6791 (t +1.74), shrink k0.50 0.6828 (t -2.15).
  Verdict: nothing ships. The pool is ahead of the book but under t 2, and it needs live side prices (none since the
  Odds API ended; DraftKings via ESPN gives no side labels). The shrink improves our own log loss but stays behind the
  book, and a global shrink this strong would break the X+ chances that are calibrated (90%+ said, 93-95% happened).
  Re-test the pool on 2026-01-05 only if a free source with side prices is found.
- C2 (published vs the market's last line before tip-off, games 2026-11-26..12-18, Pinnacle, DraftKings where missing;
  per-game mean of |line - result| - |ours - result|, + = ours closer): pts t -0.25 (1,758 lines), reb -0.90, ast
  +1.11, threes **+4.51 (1,310 lines, 143 games): proven ahead**, pts+reb+ast -0.73; margin +0.70 (149 games, about
  1,050 more to prove), total -1.15 (includes the 0.4 blend before 12-15; equals the market since). Note: the line is
  near the median, which absolute error favours, so the comparison leans to the market. No change: nothing to fit.
- C4 closing line (DraftKings via ESPN, 2026-12-15..12-19, 1,053 lines where our opening projection differed from the
  first line by 0.5+, 33 games): line moved our way 33.6%, against 10.6%, unchanged 55.7%, t +7.54 over games. Our
  projection was logged before the first line (median -0.1 min), so no look-ahead. Below the pre-set bar (20+ game
  days), so not scored yet; re-scored 2026-01-05. The 12-18 betting-method line "moved against us 5 times in 6" was a
  misreading: 16.7% our way, the rest unchanged or against, not split.
- M7 ranges (cheap check 2026-12-19, rule written before running): inside since 11-26 = pts 88.7%, reb 89.5%, ast
  91.1%, PRA 88.2%, threes 92.0% (12,854 results; target 90%+). Re-pick each stat's tail (RANGE_TAIL) on the earliest
  60% of game days from the frozen means and dispersions (largest tail that keeps 90%+ inside), then score the later
  40%. Ship only if every stat lands 90.0-92.5% inside on the later days; otherwise no change.
  Result: no change needed. The shortfall is all in games before 2026-12-05, frozen under the older range rule (72-87%
  of those ranges differ from the current rule; 0% since 12-05). Since 12-05 (current rule): pts 90.9%, reb 91.2%,
  ast 91.3%, threes 91.6%, PRA 90.5%, all 91.1% of 9,025. Recomputed with today's tails on the later 40% of days:
  90.0-92.0% for every stat (passes, so the tails stay). tools/rate.py scores M7 from 12-05 on.
