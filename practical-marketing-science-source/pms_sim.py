"""Simulated weekly marketing data with a known ground truth (Part III)."""
import numpy as np
import pandas as pd

CHANNELS = ["tv", "social", "search", "display"]


def geometric_adstock(x, decay, l_max=8):
    """Carry over a share `decay` of each week's effect into the following weeks."""
    w = decay ** np.arange(l_max)
    return np.convolve(x, w)[: len(x)]


def logistic_saturation(x, lam):
    """Concave response: ~linear for small x, flattening out as x grows."""
    return (1 - np.exp(-lam * x)) / (1 + np.exp(-lam * x))


TRUTH = {  # per channel: adstock decay, saturation lambda (on spend / channel max), effect size (EUR)
    "tv":      {"decay": 0.60, "lam": 1.5, "beta": 140_000},
    "social":  {"decay": 0.30, "lam": 2.0, "beta": 90_000},
    "search":  {"decay": 0.10, "lam": 2.5, "beta": 85_000},
    "display": {"decay": 0.30, "lam": 1.0, "beta": 12_000},
}


def simulate(seed=2026, n_weeks=156):
    rng = np.random.default_rng(seed)
    t = np.arange(n_weeks)
    season = np.sin(2 * np.pi * t / 52) + 0.4 * np.cos(4 * np.pi * t / 52)
    shock = np.zeros(n_weeks)                       # unobserved demand shocks (AR(1))
    for i in range(1, n_weeks):
        shock[i] = 0.7 * shock[i - 1] + rng.normal(0, 0.35)
    promo = (rng.random(n_weeks) < 0.08).astype(float)

    spend = pd.DataFrame({
        # TV runs in flights: on for some weeks, off for others
        "tv": np.where((t // 6) % 3 == 0, rng.uniform(40_000, 80_000, n_weeks), 0.0),
        # Social is planned into the seasonal peak
        "social": np.clip(30_000 + 9_000 * season + rng.normal(0, 4_000, n_weeks), 5_000, None),
        # Search spend follows demand, including the unobserved shocks
        "search": np.clip(20_000 + 4_000 * season + 6_000 * shock + rng.normal(0, 1_500, n_weeks), 3_000, None),
        # Display is always on at an almost constant level
        "display": 10_000 + rng.normal(0, 400, n_weeks),
    })

    contrib = pd.DataFrame(index=t)
    for c in CHANNELS:
        p = TRUTH[c]
        x = geometric_adstock(spend[c].to_numpy(), p["decay"]) / spend[c].max()
        contrib[c] = p["beta"] * logistic_saturation(x, p["lam"])

    base = 300_000 + 400 * t + 45_000 * season + 30_000 * shock + 25_000 * promo
    revenue = base + contrib.sum(1) + rng.normal(0, 9_000, n_weeks)

    # Category-level search interest: a noisy, observable proxy for demand (not driven by our media)
    category_demand = 100 + 20 * season + 20 * shock + rng.normal(0, 4, n_weeks)

    df = pd.DataFrame({"week": pd.date_range("2023-01-02", periods=n_weeks, freq="W-MON"),
                       "revenue": revenue, "promo": promo, "category_demand": category_demand, **spend})
    roi = {c: contrib[c].sum() / spend[c].sum() for c in CHANNELS}
    return df, {"contrib": contrib, "roi": roi, "base": base}
