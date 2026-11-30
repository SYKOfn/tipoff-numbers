# Literature pass, 2026-11-30 (no code changed, nothing run)

Honest caveat first: public sources on NBA prop modelling are thin. I found no peer-reviewed paper that benchmarks a
player-points model against closing prop lines, and no published MAE/R-squared for sportsbook NBA lines. Betting-site
articles are affiliate content with no backtests. So the evidence below is mostly theory plus a few solid papers, and
the sizes of gain are my own estimates from our numbers (marked "est.").

## Where the literature says we are near the ceiling
- Our miss is level with Pinnacle's close on 4 of 5 stats (pts 5.05/5.03, reb 2.16/2.15, ast 1.96/2.05, 3PM 1.14/1.17,
  PRA 7.65/7.49). The closing line is the best public proxy for the ceiling. Only PRA (+0.16) shows a visible gap.
- Our error map (54% normal shooting nights, 27% unexplained 4-8 min swings) matches the literature view that
  single-game box-score counts are dominated by noise; 3P% needs about 750 attempts to stabilise
  (Blackport 2014, cited by https://ar5iv.arxiv.org/html/1808.04871 and https://fansided.com/2014/08/29/long-take-three-point-shooting-stabilize).
  Even with known minutes we only reach 3.53 on points. Realistic remaining room: about 0-2% on points, 1-3% on PRA.

## Candidate techniques (code checked)

| Technique | Source | Do we have it? |
|---|---|---|
| Shrink 3P% / rates to a prior (empirical Bayes) | https://arxiv.org/pdf/1609.09830 (Meta-analytics: raw 3P% unbiased but very unreliable, EB lowers MSE) | Yes: K_3P=60 attempts, K_PRIOR per stat, P3_HL=250 (model/players.py 36-42) |
| Preseason/prior-weighted minutes (538 uses 12.6-game prior weight on minutes) | https://fivethirtyeight.com/methodology/how-our-nba-predictions-work/ | Yes (m8, m3, season, last, started regression) |
| Kalman / state-space skill with drift and growing uncertainty (DARKO style) | https://medium.com/draftkings-engineering/kalman-filters-for-nba-player-ratings-d3bb9365221b ; https://wsb.wharton.upenn.edu/wp-content/uploads/2023/12/Brill_2023_Q.pdf (DARKO described as Bayesian + ML; no public equations found) | Partly: fixed-half-life EW (RATE_HL 30, reb 80) plus fixed-size prior; no age/experience drift, no uncertainty growth after absences |
| Negative binomial for counts | https://scitepress.org/publishedPapers/2023/121591/pdf/index.html (team scoring) | Yes, per-player dispersion for pts/reb |
| Joint distribution across stats | none specific found | Yes, via sim.py (team points, minutes, correlated draws) |
| Linear pooling is uncalibrated; use beta-transform or spread adjustment | Ranjan and Gneiting 2010 https://econpapers.repec.org/RePEc:bla:jorssb:v:72:y:2010:i:1:p:71-91 ; Gneiting and Ranjan 2013 https://ar5iv.arxiv.org/html/1106.1638 | Tested in effect: 50/50 model-market blend is flat optimal, tickets land as stated, no calibration lowered log loss (replay.json rejected list) |
| Quantile averaging gives lower-variance combined distribution than probability averaging | https://arxiv.org/html/2305.16735v2 | No; only matters if we blend distributions, we blend means or leg chances |
| Shot-quality (Rao-Blackwellised) 3P% | https://arxiv.org/abs/1808.04871 (RB-FG% beats raw FG% at predicting 3P%) | Needs optical tracking: not available. Closest free proxy: play-by-play shot distance/type 2024-27 (check we have it) |
| Teammate-out usage, pace, line-shopping | betting articles, e.g. https://www.deucescracked.com/blog/nba-player-prop-betting-guide-minutes-usage-matchups (no data, claims only: "market adjusts to stars, misses smaller role changes") | Teammates out: yes, small. Pace: not in per-minute rates (see 3) |

## Ranked missing ideas (expected gain in average miss per player-game, est.)

1. Market-implied minutes (use the Pinnacle line to update MINUTES, not the output).
   Mechanism: the book sees late news (starting five, role change) that we cannot get legally. A point line divided by
   our per-minute rate (and the same for reb/ast/PRA) gives an implied-minutes ratio; it can enter the minutes model as
   a feature. This differs from the rejected blend: it keeps our rates and takes only the minutes information.
   Evidence: PRA gap to Pinnacle (0.16) is mostly minutes-driven; points gap is ~0, so upper bound is small.
   Est. gain: PRA 0.05-0.15, points 0.00-0.04. Data: data/props/lines.csv (Nov 2026 on, ~3k player-games) plus ESPN free
   past lines 2022-24 (memory: espn-free-props) for a bigger fit. Caveat: the 2022-23 DK "current" lines look
   post-news, so only the live Pinnacle lines are leak-clean for lock time.
   Cheap check: join lines to the frozen 3,163 player-games; regress (actual min - projected min) on
   log(line_pts/proj_pts) and log(line_pra/proj_pra); report R2 and out-of-sample (fit first half, score second) MAE of
   points with minutes shifted by that coefficient. Under ~0.02 points, drop.
2. Publish the median, not the mean (MAE-optimal point).
   Mechanism: the site's miss is absolute error; for skewed counts the MAE minimiser is the median. Pinnacle's x.5 line is
   a median by construction, so it has a built-in edge on MAE versus our mean. Skew for points is ~0.5, so
   mean minus median is ~0.5-0.7 points; MAE loss from the gap ~ density x shift^2 ~ 0.02 points (est.), similar for PRA,
   ~0.01 for 3PM and assists. Changes what the site calls "projection" (display), not tickets.
   Cheap check: on the frozen set compute MAE of mu vs MAE of the NB median (model.players.quant_range with lo=hi=0.5
   logic, or scipy nbinom.median) per stat. Costs 10 lines.
3. Pace / possessions conditioning.
   Mechanism: per-minute rates are opponent-adjusted by points allowed per minute, but no explicit team-pace x opponent-
   pace term (grep: no pace in players.py / player_engine.py; sim.py uses a game total only for simulation). A fast game
   gives more attempts to everyone. Replay rejected "market spreads and totals" but judged on tickets, which cannot see
   a 0.02 change. Est. 0.00-0.05 points. Data: box scores (possessions = FGA + 0.44 FTA + TOV - OREB), free.
   Cheap check: per-minute residual (actual - projected pts per min) vs (team pace + opp pace - 2 x league pace), last 10
   games each, on the frozen set; corr below 0.04 = drop.
4. Age / experience drift and state-space uncertainty.
   Mechanism: Kalman-type models let young players' skill drift upward and widen after absences; fixed half-life EW
   lags a rising or falling player. Both 538 and DARKO use age. Est. 0.01-0.04 overall, concentrated in under-23 and
   over-34 players. Data: birth dates free from ESPN athlete endpoint (or career-seasons-in-data as a proxy). Cheap
   check: residual per-minute miss by age bucket on the frozen set, and by games-since-return; a bucket |bias| above 0.3
   points with 200+ games is worth a drift term.
5. Three-point make rate prior: refit K_3P and add free-throw rate as a covariate.
   Mechanism: with true talent sd ~3.5 points of 3P% and binomial noise, the optimal prior is ~150-250 attempts,
   while K_3P = 60 (chosen on shorter tests). FT% carries real signal about shooting touch for low-volume shooters
   (https://medium.com/@scricca1/so-can-ncaa-free-throws-really-predict-nba-3-point-shooting-ability-21cee782859e, informal;
   no peer-reviewed test found). Est. 3PM miss 0.003-0.01; PRA/pts ~0.01. Cheap check: grid K_3P in {60,120,200,300}
   and a prior = position mean + b x (FT% - mean) fitted on 2018-23, scored on 2024-26 3PM MAE and log loss.
6. Opponent's missing defenders / rim protector (not just generic defence).
   Mechanism: the rejected opponent-defence check used points allowed before the game; it does not see who is out on the
   other side. Evidence: none quoted in sources; speculative. Est. below 0.02. Cheap check: residual of rebounds and
   points per minute vs opponent's out minutes (from injury history), as done for teammates out.

## Not worth pursuing (literature gives no support or already covered)
- Extra probability recalibration (beta pool): flat 50/50 blend and calibration already tested.
- More ensembling of our mean with raw moving averages: the shooting-form check (|corr| < 0.03) says no signal.
- Shot-quality 3P% from tracking: data not available.
- Heteroscedastic spread by minutes uncertainty: would improve ranges and leg chances, not the miss; K_DISP already
  gives per-player spread. Calibration-only; lower priority for this task.

## Anything wrong in our approach?
Nothing clearly wrong. Two flags: (a) mean vs median (point 2) is a metric mismatch rather than an error; (b) K_3P = 60
is lighter than the shrinkage theory suggests, though it was picked on out-of-sample tests, so weigh the test over the
theory. The 40/60 Pinnacle game blend and the NB spread agree with the sources.
