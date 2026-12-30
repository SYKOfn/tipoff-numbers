"""Who was on the floor: per game, each player's seconds, points, rebounds and assists while each opponent was on the court
(research/model_plan.md 2026-12-30).  Run: python backtest/onfloor.py SEASON OUT.pkl [mates]"""
import sys
import pandas as pd


def build(y, mates=False):
    ext = ".csv" if y == 2027 else ".csv.gz"
    st = pd.read_csv(f"data/history/stints_{y}{ext}", dtype={"game_id": str}).reset_index().rename(columns={"index": "sid"})
    ev = pd.read_csv(f"data/history/events_{y}.csv.gz", dtype={"game_id": str, "pid": str, "ast": str}, usecols=["game_id", "t", "kind", "pid", "made", "val", "ast"])
    ev = ev[ev.game_id.isin(set(st.game_id))].sort_values("t", kind="stable")
    ev = pd.merge_asof(ev, st[["game_id", "start", "sid"]].sort_values("start"), left_on="t", right_on="start", by="game_id")
    sc = ev[ev.kind.isin(["fg", "ft"]) & (ev.made == 1)]
    rows = pd.concat([sc.assign(pts=sc.val.where(sc.kind == "fg", 1))[["sid", "pid", "pts"]],
                      ev[ev.kind.isin(["dreb", "oreb"])].assign(reb=1)[["sid", "pid", "reb"]],
                      sc[sc.ast.notna()].assign(pid=lambda d: d.ast, ast=1)[["sid", "pid", "ast"]]]).dropna(subset=["pid"]).fillna(0)
    agg = rows.groupby(["sid", "pid"])[["pts", "reb", "ast"]].sum().reset_index()
    def side(c, s):
        d = st[["sid", "game_id", "dur", c]].assign(pid=st[c].str.split(";")).explode("pid").drop(columns=c)
        return d.merge(agg, on=["sid", "pid"], how="left").fillna({"pts": 0, "reb": 0, "ast": 0}).assign(side=s)
    h, a = side("home_ids", "h"), side("away_ids", "a")
    tot = pd.concat([h, a]).groupby(["game_id", "pid", "side"])[["dur", "pts", "reb", "ast"]].sum().reset_index()
    pr = pd.concat([x.merge(o[["sid", "pid"]].rename(columns={"pid": "opp"}), on="sid") for x, o in ((h, a), (a, h))])
    pr = pr.groupby(["game_id", "pid", "opp"])[["dur", "pts", "reb", "ast"]].sum().reset_index()
    if mates:  # the same with each TEAMMATE on the floor
        mt = pd.concat([x.merge(x[["sid", "pid"]].rename(columns={"pid": "mate"}), on="sid") for x in (h, a)])
        mt = mt[mt.pid != mt.mate].groupby(["game_id", "pid", "mate"])[["dur", "pts", "reb", "ast"]].sum().reset_index()
        return tot.assign(season=y), pr.assign(season=y), mt.assign(season=y)
    return tot.assign(season=y), pr.assign(season=y)


if __name__ == "__main__":
    r = build(int(sys.argv[1]), mates=len(sys.argv) > 3); pd.to_pickle(r, sys.argv[2]); print(sys.argv[1], [len(x) for x in r])
