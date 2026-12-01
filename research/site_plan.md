# Site plan

## Player cards (added 2026-12-01, owner-approved; built 2026-12-01, fills on the next data update)
A ratings card on each player page, 1-99, as percentiles among rotation players this season (500+ minutes for a
qualified rank, otherwise shown greyed): threes (3PM per 36 and 3P%), finishing inside (2P%, shots near the rim),
free throws (FT% and trips per 36), rebounding (per 36), playmaking (AST per 36 and AST/TOV), defence (STL+BLK per 36;
man-to-man defender rating only if the matchup check in model_plan.md passes).
- Display only, not a model input; the card says "better than N% of players" so the number is measured, not an opinion.
- Data: computed in pipeline/player_pages.py from data/history/players_2027.csv into site/data/player/{id}.json
  (`ratings`: six rounded ints). Tests for the percentile maths; ux_check, site_check, pytest before shipping.
