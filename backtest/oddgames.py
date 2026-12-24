"""Do projections miss after overtime, early exits, for growing players, early tips, repeat opponents? (research/model_plan.md 2026-12-24)
Run: python backtest/oddgames.py PG.pkl"""
import glob, os, sys
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, pandas as pd
D = pd.read_pickle(sys.argv[1]); D = D[D["min"] > 0].copy(); D["gid"] = D.gid.astype(str)
c = ["game_id", "date", "home", "away", "ot"]
G = pd.concat([pd.read_csv(f, dtype={"game_id": str}, usecols=lambda x: x in c) for f in ["data/history/games.csv", *sorted(glob.glob("data/history/games_archive_*.csv.gz"))]]).drop_duplicates("game_id")
D = D.merge(G.rename(columns={"game_id": "gid"}), on="gid", how="inner")
tz = {**dict.fromkeys("LAL LAC GS SAC POR PHX".split(), 8), **dict.fromkeys("DEN UTAH UTA".split(), 7), **dict.fromkeys("DAL HOU SA NO MEM OKC MIN MIL CHI".split(), 6)}
t = pd.to_datetime(D.date, utc=True); D["loc"] = (t.dt.hour + t.dt.minute / 60 - D.home.map(tz).fillna(5)) % 24
D["when"] = t; D = D.sort_values(["pid", "when"]); g = D.groupby("pid")
D["opp"] = np.where(D.side == "home", D.away, D.home)
gap = (D.when - g.when.shift()).dt.days
D["p_ot"], D["p_min"], D["p_pm"] = g.ot.shift(), g["min"].shift(), g.pmin.shift()
D["yr"] = D.season - g.season.transform("min") + 1; D.loc[g.season.transform("min") == 2018, "yr"] = 99
m = D.when.dt.month; D["n_opp"] = D.groupby(["pid", "season", "opp"]).cumcount() + 1; D["gn"] = D.groupby(["pid", "season"]).cumcount() + 1
ok = (D.pmin >= 15) & (gap <= 12)
C = {"after overtime, 34+ min": ok & (D.p_ot > 0) & (D.p_min >= 34), "after an early exit": ok & (D.p_pm >= 24) & (D.p_min < .5 * D.p_pm),
     "rookies Jan-Apr": ok & (D.yr == 1) & (m <= 4), "second year Jan-Apr": ok & (D.yr == 2) & (m <= 4), "tip before 17:00": ok & D["loc"].between(10, 16.99),
     "first game v this team": ok & (D.n_opp == 1) & (D.gn > 25), "third or later v team": ok & (D.n_opp >= 3)}
for k in ("min", "pts"): D["e_" + k] = D[k] - D["p" + k]


def st(x, col, base):
    q = (x[col] - base).groupby(x.gid).mean(); return q.mean(), q.mean() / (q.std() / np.sqrt(len(q))) if len(q) > 5 else 0


P = {"to 2024-25": D.season <= 2025, "2025-26": D.season == 2026, "2026-27": D.season == 2027}
print("miss = actual minus projected, compared with everyone in the same years; share = part of all rows")
for name, mk in C.items():
    print(f"{name:26s} share {mk.sum() / ok.sum():.1%}", end="")
    for lab, s in P.items():
        for col in ("e_min", "e_pts"):
            a, tt = st(D[mk & s], col, D.loc[ok & s, col].mean()); print(f" | {lab if col == 'e_min' else ''} {col[2:]} {a:+.2f} (t {tt:+.1f})", end="")
    print()
