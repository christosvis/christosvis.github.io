"""The classical MMM from Chapter 9, wrapped as a function for refitting."""
import numpy as np
from scipy.optimize import lsq_linear, differential_evolution
from pms_sim import geometric_adstock, logistic_saturation


def base_terms(n, promo, t0=0):
    t = np.arange(t0, t0 + n)
    return np.column_stack([np.ones(n), t / 156, np.sin(2*np.pi*t/52), np.cos(2*np.pi*t/52),
                            np.sin(4*np.pi*t/52), np.cos(4*np.pi*t/52), promo])


def fit_classical(X, y, promo, seed=1):
    """Returns nonlinear params, linear coefficients, and a predict(X_all, promo_all, n_fit) function."""
    n, k = X.shape
    x_max = X.max(0)
    B = base_terms(n, promo)

    def media(Xm, theta):
        return np.column_stack([logistic_saturation(geometric_adstock(Xm[:, i], theta[i]) / x_max[i],
                                                    theta[k + i]) for i in range(k)])

    def inner(theta):
        M = np.column_stack([media(X, theta), B])
        lower = np.r_[np.zeros(k), np.full(B.shape[1], -np.inf)]
        return lsq_linear(M, y, bounds=(lower, np.inf)), M

    opt = differential_evolution(lambda th: (inner(th)[0].fun ** 2).sum(),
                                 [(0, 0.9)] * k + [(0.2, 6)] * k, seed=seed, maxiter=80, tol=1e-8)
    fit, M = inner(opt.x)
    coef = fit.x

    def predict(X_all, promo_all):
        Mall = np.column_stack([media(X_all, opt.x), base_terms(len(X_all), promo_all)])
        return Mall @ coef, Mall[:, :k] * coef[:k]
    return opt.x, coef, predict
