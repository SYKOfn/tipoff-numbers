"""'Without him' panel on player pages (2026-12-30): how a player produces per 36 minutes with each main teammate on the
floor and off it, from stints and play-by-play, this season and last, same team only. Description: the projection's own
teammate effects are separate. Points are scaled to his box-score total because the play-by-play misses some free throws.

page["floor"] = {"since": season, "mates": [[name, id, out tonight, minutes on, minutes off, [pts, reb, ast] on, [..] off, marks], ...]}
marks: +1 / -1 per stat when the gap is at least 2 standard errors, else 0. Checked 2026-12-30 on 3,794 pairs, odd games against
even: a marked gap pointed the same way in the other games 78% (points), 66% (rebounds), 71% (assists) of the time, and 17-36% of
its size repeated; unmarked gaps 55-60%. So the page marks them and says that gaps shrink.
"""
from model import onfloor as OF
from .store import load_events, load_stints

MATES = 5       # teammates shown
MIN_EACH = 100  # minutes together and apart before a teammate is shown
PHI = {"pts": 2.2, "reb": 1.05, "ast": 1.1}  # a game's spread against a plain count (measured 2025-26 and 2026-27)
MARK = 2.0      # standard errors before a gap is marked


def attach(pages, players, games, cur):
    st, ev = load_stints(min_season=cur - 1), load_events(seasons=range(cur - 1, cur + 1))
    if st is None or not len(st) or ev is None or not len(ev):
        return 0
    tot, mt = OF.game_tables(st, ev)
    box = players[players.game_id.astype(str).isin(set(tot.game_id.astype(str)))]
    T, M, U = OF._cum(tot, mt, box, games)
    bx = box.assign(pid=box.player_id.astype(str), game_id=box.game_id.astype(str))[["game_id", "pid", "pts", "name"]]
    Tb = T.merge(bx, on=["game_id", "pid"], suffixes=("", "_box"))
    scale = (Tb.groupby(["pid", "team"]).pts_box.sum() / Tb.groupby(["pid", "team"]).pts.sum().clip(lower=1)).clip(1.0, 1.25).to_dict()
    names = bx.groupby("pid").name.last().to_dict()
    Tl = T.groupby(["pid", "team"])[["c_dur", "c_pts", "c_reb", "c_ast"]].last()
    Ml = {k: v for k, v in M.groupby(["pid", "team"])}
    now = U[U.udate == U.groupby("team").udate.transform("max")].set_index(["team", "mate"]).usual.to_dict()
    n = 0
    for pid, page in pages.items():
        pid, tm = str(pid), page.get("team")
        if (pid, tm) not in Tl.index or (pid, tm) not in Ml:
            continue
        c, out, sc = Tl.loc[(pid, tm)], {a[0] for a in (page.get("absent") or [])}, scale.get((pid, tm), 1.0)
        rows = []
        for mate, m in Ml[(pid, tm)].groupby("mate"):
            m = m.iloc[-1]
            on, off = m.m_dur / 60, (c.c_dur - m.m_dur) / 60
            nm = (pages.get(mate) or {}).get("name") or names.get(mate)
            usual = now.get((tm, mate), 0.0)
            if on < MIN_EACH or off < MIN_EACH or not nm or (usual <= 0 and nm not in out):
                continue
            k = [sc, 1.0, 1.0]
            mark = []
            for s in OF.ST:
                a_, b_ = float(m["m_" + s]), float(c["c_" + s] - m["m_" + s])
                se = 36 * (PHI[s] * (a_ / on ** 2 + b_ / off ** 2)) ** 0.5
                z = (b_ / off - a_ / on) * 36 / se if se > 0 else 0.0
                mark.append(1 if z >= MARK else -1 if z <= -MARK else 0)
            rows.append((nm not in out, -usual, [nm, mate, nm in out, int(round(on)), int(round(off)),
                         [round(float(m["m_" + s]) / on * 36 * k[i], 1) for i, s in enumerate(OF.ST)],
                         [round(float(c["c_" + s] - m["m_" + s]) / off * 36 * k[i], 1) for i, s in enumerate(OF.ST)], mark]))
        if rows:
            page["floor"] = {"since": cur - 1, "mates": [r[2] for r in sorted(rows, key=lambda r: r[:2])[:MATES]]}
            n += 1
    return n
