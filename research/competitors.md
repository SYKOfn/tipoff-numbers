# Other NBA models on X (tracking what they do that we don't)

Read-only scans from the site's X account. Update this file on each scan; add a row, don't rewrite history.

## Scan 2026-12-03 (X search: "NBA model" / "NBA projections" / "props model", 30+ likes, since 2026-11-01)

| Account | What they post | Proof of record | Money model |
|---|---|---|---|
| @danicrack18_ (Dani) | Single player props from a model built with Claude; nightly "4/6", calendar of daily profit | Screenshot of his own app: 635-503 (56%), +62.75 u, beat close 73% (unverifiable) | Free tool vs Props Cash; personal betting |
| @PropGeekZeke on OddsJam | OddsJam NBA projections: 4,000 sims per game, lines ready before injury news | Claimed: 10%+ edge plays 465-357, +125 u, 15% ROI, beat close 68% (253K views) | Paid tool (OddsJam) |
| @DanielKarpuc (Dan Karpuc) | Daily "NBA Model Projections": moneyline, spread, total, "projected value" picks | Season record in units in each post: ML 56-28 (+7.76u), ATS 41-43 (-5.48u), O/U 45-39 | Media / picks |
| @xEP_Network | "Top 3 in every market": points, rebounds, assists, threes, nightly | None shown | Site xep.ai |
| @MCAnalyticsHQ | "Projections vs odds": players projected over/under their line by several points | None shown | Parlay legs |
| @VinceWardHoops | "Frauds": teams winning while outscored (record vs point differential); model launching, "free forever" (85K views) | Not yet | Free model, audience |
| @PropsNetwork, @JuicedBetsEV, @Furnacepicks | Model parlays, PrizePicks 6x entries, "want these daily?" | Winning slips only | Paid groups (Whop), affiliate links |

## What they do that we don't

| Idea | Who | Fits predictions-only? | Cost | Status |
|---|---|---|---|---|
| Record against the spread and the total, in plain counts, in every post | Karpuc | Yes: we already project margin and total; scoring them is accuracy, not picks | small | built 2026-12-03 (accuracy page; at build: ours closer 68/156 margins, 63/156 totals, Pinnacle slightly ahead) |
| "Top 3 tonight" in points, rebounds, assists, threes | xEP | Yes: an X post and a home-page strip from data we have | small | built 2026-12-03 (home strip + daily X post) |
| Luck table: record vs point differential ("winning while outscored") | Ward | Yes: standings already have net rating | small | built 2026-12-03 (Luck column on standings) |
| Our number vs the market line, as a gap | MC Analytics, OddsJam, Dani | Borderline: showing book lines next to ours reads as picks; owner decides | small | owner's call |
| Closing-line value (beat the close %) | OddsJam 68%, Dani 73% | Only as a measure of the model, not as bets (see model_plan betting-method test) | needs ours_at_lines.csv pushed | waiting on push |
| Projections out before injury news | OddsJam | Yes: news trial running 2026-12-01 to 12-14 | running | running |
| Paid groups, parlays, affiliate links | many | No (predictions-only, no betting picks) | - | not for us |

## What we have that none of them showed
- Every estimate frozen at tip-off and scored after the game, misses included, on a public page.
- Ranges that are checked (90%+ of results inside), not just a single number.
- An average-miss comparison with Pinnacle's closing lines.
