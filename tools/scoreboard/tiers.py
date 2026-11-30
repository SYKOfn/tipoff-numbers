import runpy, io, contextlib, numpy as np, pandas as pd
with contextlib.redirect_stdout(io.StringIO()):
    d = runpy.run_module("tools.vs_pinnacle_split", run_name="x")["d"]
d = d[d.after].copy()
d["tier"] = pd.cut(d.pm, [0, 24, 32, 99], labels=["bench <24m", "starter 24-32m", "star 32m+"])
d["eu"], d["ep"] = (d.y - d.pr).abs(), (d.y - d.line).abs()
rng = np.random.default_rng(0)
for keys in (["tier"], ["tier", "st"]):
    for k, g in d.groupby(keys, observed=True):
        diff = (g.ep - g.eu).values
        p = np.mean([diff[rng.integers(0, len(diff), len(diff))].mean() > 0 for _ in range(2000)])
        print(f"{str(k):32} n={len(g):3} miss us {g.eu.mean():.2f} pin {g.ep.mean():.2f}  we closer in {p:.0%} of resamples")
