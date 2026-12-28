"""Fit the Part III Bayesian MMMs once and cache the posteriors (run: python fit_models.py)."""
import os, sys, time, warnings
import numpy as np, pymc as pm
warnings.filterwarnings("ignore")
from pms_sim import simulate, CHANNELS
from pms_mmm import build_mmm

df, truth = simulate()
LIFT_WINDOW = (120, 132)
s, e = LIFT_WINDOW
true_w = truth["contrib"]["search"].iloc[s:e].sum() / df["search"].iloc[s:e].sum()
LIFT = {"channel": "search", "start": s, "end": e, "roi": round(true_w + 0.15, 2), "se": 0.4}

SPECS = {"base": dict(), "calibrated": dict(lift=LIFT),
         "proxy": dict(controls=["category_demand"]),
         "proxy_calibrated": dict(lift=LIFT, controls=["category_demand"])}
if __name__ == "__main__":      # needed on macOS and Windows, where workers re-import this file
    os.makedirs("_cache", exist_ok=True)
    which = sys.argv[1:] or list(SPECS)
    for name in which:
        model, _ = build_mmm(df, CHANNELS, **SPECS[name])
        t0 = time.time()
        with model:
            idata = pm.sample(1000, tune=1500, chains=4, cores=4, target_accept=0.95,
                              random_seed=3, progressbar=False)
            pm.sample_posterior_predictive(idata, extend_inferencedata=True, random_seed=3, progressbar=False)
        idata.to_netcdf(f"_cache/mmm_{name}.nc")
        print(name, round(time.time() - t0), "s, divergences:", int(idata.sample_stats.diverging.sum()), flush=True)
    print("LIFT", LIFT, flush=True)
