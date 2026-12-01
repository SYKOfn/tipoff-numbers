"""Cheap check: does the injury type (from ESPN's text, this season only) predict our minutes miss in a player's
first game back? Groups by body-part keyword; compares actual minutes with the frozen projection."""
import glob, json, re
import pandas as pd
inj = pd.read_csv("data/history/injury_log.csv")
inj = inj[inj.status.isin(["Out", "Doubtful"])]
def kind(t):
    t = str(t).lower()
    for k, ws in (("rest", ["rest", "management", "maintenance"]), ("illness", ["illness", "sick", "flu", "personal"]),
                  ("soft tissue", ["hamstring", "calf", "groin", "adductor", "quad", "achilles", "hip", "back"]),
                  ("joint/foot", ["ankle", "knee", "foot", "toe", "heel", "plantar"]), ("hand/arm", ["hand", "wrist", "finger", "thumb", "shoulder", "elbow"]),
                  ("head", ["concussion", "nose", "eye", "face"])):
        if any(w in t for w in ws):
            return k
    return "other"
inj["kind"] = inj.detail.map(kind)
last = inj.sort_values("day").groupby("name").agg(day=("day", "last"), kind=("kind", "last"), first=("day", "first"))
pl = pd.read_csv("data/history/players_2027.csv")
g = pd.read_csv("data/history/games.csv", usecols=["game_id", "day"]).astype({"game_id": str})
pl["game_id"] = pl.game_id.astype(str); pl = pl.merge(g, on="game_id")
proj = {}
for f in glob.glob("data/predictions/2027/*.json"):
    d = json.load(open(f)); pls = (d.get("payload") or d).get("players") or {}
    for side in ("home", "away"):
        for x in pls.get(side, []) if isinstance(pls, dict) else []:
            proj[(str(d.get("game_id") or f.split("/")[-1][:-5]), str(x.get("name")))] = x.get("min")
rows = []
for name, r in last.iterrows():
    p = pl[(pl.name == name) & (pl["min"].fillna(0) > 0)].sort_values("day")
    back = p[p.day > r.day].head(1)
    if not len(back):
        continue
    b = back.iloc[0]; pm = proj.get((b.game_id, name))
    before = p[p.day < r["first"]].tail(10)["min"].mean()
    if pm is None or pd.isna(before):
        continue
    rows.append({"kind": r.kind, "actual": b["min"], "proj": pm, "before": before})
d = pd.DataFrame(rows); d["miss"] = d.actual - d.proj
print(d.groupby("kind").agg(n=("miss", "size"), bias=("miss", "mean"), abs_miss=("miss", lambda x: x.abs().mean()),
      back_vs_before=("actual", "sum")).assign(back_vs_before=lambda t: (d.groupby("kind").actual.sum() / d.groupby("kind").before.sum()).round(2)).round(2))
print(f"all returns n={len(d)} bias {d.miss.mean():+.2f} abs {d.miss.abs().mean():.2f}")
