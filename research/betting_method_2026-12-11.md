# Betting-method test, 2026-12-11 (early run of the 2026-12-21 queue item)

Rule (research/model_plan.md queue, written 2026-12-03 before any data): bet our side only where our chance beats the
best book's no-vig price by 5+ points, at that book's price, one bet per player-stat-game (first qualifying snapshot).
Pass only with 300+ bets AND win rate above break-even by 2+ standard errors AND the line moved our way by the close
more often than not.

Data: data/props/ours_at_lines.csv (our mean and spread saved at each line snapshot, 2026-12-04 to 2026-12-11),
joined to the same snapshot in data/props/lines.csv; our chance = model.players.over_prob at each book's own line;
results from data/history/players_2027.csv (DNP and pushes void). Snapshots at or after tip-off excluded.
Where several books qualified, the one paying the highest price for our side was taken.

| | |
|---|---|
| Qualifying bets | 1,313 (1,283 settled: 978 unders, 305 overs) |
| Win rate | 43.7% (561 of 1,283) |
| Break-even at the prices taken | 43.8% |
| Standard error / distance from break-even | 1.39 pts / -0.08 SE |
| Profit at the book's price | -10.3 units (-0.8% per bet) |
| Line moved our way by the close | 17.1% (219 of 1,283) |

Close: Pinnacle's last line before tip-off; Pinnacle props kept coming after 2026-12-09, but for 440 bets Pinnacle had
no line on that player-stat, so the same book's last snapshot before tip-off was used. "Our way" = closing line moved
past ours on our side, or same line with a better no-vig chance for our side; an unchanged line counts as not our way.
Books taken: Bovada 805, BetMGM 110, BetRivers 104, FanDuel 71, DraftKings 71.

**Verdict: fails, closed.** 300+ bets were reached, but the win rate sits exactly at break-even and the market moved
against our side five times out of six. Our gaps against the books' prices are noise, not edge. The site stays
predictions-only.
