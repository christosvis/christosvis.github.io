"""A compact Bayesian MMM in plain PyMC: geometric adstock + logistic saturation."""
import numpy as np
import pymc as pm
import pytensor.tensor as pt

L_MAX = 8


def lagged(X, l_max=L_MAX):
    """Array of shape (l_max, n_weeks, n_channels): X shifted by 0..l_max-1 weeks."""
    out = np.zeros((l_max,) + X.shape)
    for l in range(l_max):
        out[l, l:] = X[: len(X) - l]
    return out


def build_mmm(df, channels, lift=None, controls=()):
    """df: weekly data with revenue, promo and spend columns.
    lift: optional dict(channel, start, end, roi, se) from an experiment, used to calibrate.
    controls: optional extra control columns (standardized inside the model)."""
    n = len(df)
    t = np.arange(n)
    y_scale = df["revenue"].mean()
    y = df["revenue"].to_numpy() / y_scale
    X = df[channels].to_numpy()
    x_scale = X.max(0)
    Xlag = lagged(X / x_scale)
    fourier = np.column_stack([f(2 * np.pi * k * t / 52) for k in (1, 2) for f in (np.sin, np.cos)])
    spend_share = X.sum(0) / X.sum()

    coords = {"channel": channels, "week": t, "fourier": ["s1", "c1", "s2", "c2"]}
    with pm.Model(coords=coords) as model:
        # Carryover: TV is expected to last longer than digital channels
        decay = pm.Beta("decay", alpha=np.where(np.array(channels) == "tv", 3.0, 2.0),
                        beta=np.where(np.array(channels) == "tv", 2.0, 3.0), dims="channel")
        lam = pm.Gamma("lam", alpha=4, beta=2, dims="channel")
        # Effect sizes, parameterized as each channel's average weekly contribution
        # (share of mean revenue); prior scale proportional to the channel's share of spend
        beta = pm.HalfNormal("beta", sigma=0.12 * spend_share / spend_share.max(), dims="channel")

        weights = decay[None, :] ** np.arange(L_MAX)[:, None]           # (lag, channel)
        adstocked = (Xlag * weights[:, None, :]).sum(axis=0)             # (week, channel)
        sat = (1 - pt.exp(-lam * adstocked)) / (1 + pt.exp(-lam * adstocked))
        sat = sat / sat.mean(axis=0)            # rescale so that beta = average contribution
        contrib = pm.Deterministic("contrib", sat * beta, dims=("week", "channel"))

        # Prior on the overall level (intercept plus average media contribution), not on the
        # intercept alone: a near-constant channel can then trade off against the intercept
        # without moving the level, which removes a ridge the sampler otherwise struggles with
        level = pm.Normal("level", 0.9, 0.3)
        intercept = pm.Deterministic("intercept", level - beta.sum())
        trend = pm.Normal("trend", 0, 0.3)
        gamma = pm.Normal("gamma", 0, 0.2, dims="fourier")
        promo = pm.Normal("promo", 0, 0.2)
        mu = (intercept + trend * t / n + pt.dot(fourier, gamma)
              + promo * df["promo"].to_numpy() + contrib.sum(axis=1))
        if controls:
            Z = df[list(controls)].to_numpy()
            Z = (Z - Z.mean(0)) / Z.std(0)
            delta = pm.Normal("delta", 0, 0.2, shape=len(controls))
            mu = mu + pt.dot(Z, delta)
        sigma = pm.HalfNormal("sigma", 0.1)
        pm.Normal("y", mu, sigma, observed=y, dims="week")

        # ROI per channel over the whole period, in EUR revenue per EUR spend
        pm.Deterministic("roi", contrib.sum(axis=0) * y_scale / X.sum(0), dims="channel")

        if lift is not None:   # experiment-implied ROI over the test window, as an extra likelihood term
            i = channels.index(lift["channel"])
            w = slice(lift["start"], lift["end"])
            model_roi = contrib[w, i].sum() * y_scale / X[w, i].sum()
            pm.Normal("lift_obs", mu=model_roi, sigma=lift["se"], observed=lift["roi"])
    return model, {"y_scale": y_scale, "x_scale": x_scale}
