"""Points, assists and rebounds by their parts (research/model_plan.md 2026-12-27).  Run: python backtest/parts.py PG.pkl"""
import glob, os, sys, warnings
warnings.filterwarnings("ignore"); os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, pandas as pd
S = ["min", "pts", "reb", "oreb", "ast", "fgm", "fga", "tpm", "tpa", "ftm", "fta"]
P = pd.concat([pd.read_csv(f, dtype={"game_id": str, "player_id": str}, usecols=["game_id", "team", "player_id", "pos", *S]) for f in sorted(glob.glob("data/history/players_20*.csv*"))]).drop_duplicates(["game_id", "player_id"])
G = pd.concat([pd.read_csv(f, dtype={"game_id": str}, usecols=["game_id", "date"]) for f in ["data/history/games.csv", *sorted(glob.glob("data/history/games_archive_*.csv.gz"))]]).drop_duplicates("game_id")
P = P[P["min"].fillna(0) > 0].merge(G, on="game_id"); P[S] = P[S].fillna(0); P = P.sort_values(["date", "game_id"], kind="stable")
# ---- teams: per 240 minutes, what each made and what each allowed, from earlier games only
T = P.groupby(["date", "game_id", "team"], sort=False)[S].sum().reset_index(); T = T[T["min"] > 200]
k = 240 / T["min"]
for c in S[1:]: T[c] *= k
T["dreb"], T["miss"], T["two"], T["apm"] = T.reb - T.oreb, T.fga - T.fgm, T.fga - T.tpa, T.ast / T.fgm.clip(lower=1)
C = ["pts", "reb", "oreb", "dreb", "ast", "miss", "two", "tpa", "fta", "apm"]
O = T[["game_id", "team", *C]].rename(columns={"team": "opp"}); T = T.merge(O, on="game_id", suffixes=("", "_al")); T = T[T.team != T.opp].sort_values("date", kind="stable")
lg = T[C].shift(2).rolling(400, min_periods=100).mean()  # league level of the last 400 team-games, before this game
for c in C:
    for own in (c, c + "_al"):
        T["i_" + own] = T.groupby("team")[own].transform(lambda x: x.shift().ewm(halflife=20, min_periods=8).mean()) / lg[c]
T["fgp"] = T.fgm / T.fga
# ---- players: shares and recent form, from earlier games only
P = P.merge(T[["game_id", "team", "fgm", "fga"]].rename(columns={"fgm": "t_fgm", "fga": "t_fga"}), on=["game_id", "team"])
P["o_fgm"], P["o_fga"] = P.t_fgm - P.fgm, P.t_fga - P.fga
g = P.groupby("player_id", sort=False)
ew = lambda c, hl: g[c].transform(lambda x: x.shift().ewm(halflife=hl, min_periods=8).mean())
P["two"], P["twm"] = P.fga - P.tpa, P.fgm - P.tpm; g = P.groupby("player_id", sort=False)
L = {c: ew(c, 40) for c in ("reb", "oreb", "pts", "twm", "two", "tpm", "tpa", "ftm", "fta", "o_fgm", "o_fga")}
R = {c: ew(c, 8) for c in ("pts", "two", "tpa", "fta", "o_fgm", "o_fga")}
P["so"] = ((L["oreb"] + .25 * 2) / (L["reb"] + 2)).clip(0, 1)
tot = 2 * L["twm"] + 3 * L["tpm"] + L["ftm"] + 1e-9
P["s2"], P["s3"], P["sf"] = 2 * L["twm"] / tot, 3 * L["tpm"] / tot, L["ftm"] / tot
acc = lambda m, a, p, k: (L[m] + p * k) / (L[a] + k)
comp = 2 * R["two"] * acc("twm", "two", .54, 1.5) + 3 * R["tpa"] * acc("tpm", "tpa", .36, 2.5) + R["fta"] * acc("ftm", "fta", .78, .8)
P["f_P2"] = (comp / R["pts"].clip(lower=2) - 1).clip(-.5, .5)
P["f_A1"] = -((R["o_fgm"] / R["o_fga"]) / (L["o_fgm"] / L["o_fga"]) - 1).clip(-.2, .2)
D = pd.read_pickle(sys.argv[1]).rename(columns={"gid": "game_id", "pid": "player_id"}); D["game_id"] = D.game_id.astype(str)
D = D[(D["min"] > 0) & (D.pmin >= 12)]
D = D.merge(P[["game_id", "player_id", "so", "s2", "s3", "sf", "f_P2", "f_A1"]], on=["game_id", "player_id"])
al = [f"i_{c}_al" for c in C]
D = D.merge(T[["game_id", "team", "opp", "i_miss"]].rename(columns={"i_miss": "own_miss"}), on=["game_id", "team"])
D = D.merge(T[["game_id", "team", "i_miss", *al]].rename(columns={"team": "opp", "i_miss": "opp_miss"}), on=["game_id", "opp"])
D["f_R1"] = D.so * D.i_oreb_al + (1 - D.so) * D.i_dreb_al - D.i_reb_al
D["f_R2"] = D.so * D.own_miss + (1 - D.so) * D.opp_miss - 1
D["f_P1"] = D.s2 * D.i_two_al + D.s3 * D.i_tpa_al + D.sf * D.i_fta_al - D.i_pts_al
D["f_A2"] = D.i_apm_al - D.i_ast_al
if __name__ == "__main__":
    print(len(D), "projections")
    for n, st in (("R1", "reb"), ("R2", "reb"), ("P1", "pts"), ("P2", "pts"), ("A1", "ast"), ("A2", "ast")):
        x = D.dropna(subset=["f_" + n]); p, y, f = x["p" + st], x[st], x["f_" + n]; tr = x.season <= 2025; f = f - f[tr].mean(); z = (p * f)
        b = (z * (y - p))[tr].sum() / (z ** 2)[tr].sum(); out = []
        for lab, s in (("fit years", tr), ("2025-26", x.season == 2026), ("2026-27", x.season == 2027)):
            d = ((y - p).abs() - (y - p * (1 + b * f)).abs())[s]; q = d.groupby(x.game_id[s]).mean()
            out.append(f"{lab} {(y - p).abs()[s].mean():.4f}->{(y - p * (1 + b * f)).abs()[s].mean():.4f} t {q.mean() / (q.std() / len(q) ** .5):+.1f}")
        print(f"{n} {st} weight {b:+.2f} (typical size {100 * abs(b) * f.std():.1f}%) | " + " | ".join(out))
