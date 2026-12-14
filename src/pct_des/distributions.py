"""Small distribution classes with a `.sample()` method.

These mirror the `sim_tools.distributions` interface the HSMA book recommends
(one object per event type, each with its own seeded generator), so they can be
swapped for sim_tools later without changing the model.
"""

import math
from statistics import NormalDist

import numpy as np

_STD_NORMAL = NormalDist()


class Exponential:
    def __init__(self, mean, rng: np.random.Generator):
        self.mean, self.rng = mean, rng

    def sample(self):
        return self.rng.exponential(self.mean)


class Lognormal:
    """Lognormal given its MEDIAN and sigma (SD of the log)."""

    def __init__(self, median, sigma, rng: np.random.Generator):
        self.mu, self.sigma, self.rng = math.log(median), sigma, rng

    def sample(self):
        return self.rng.lognormal(self.mu, self.sigma)


class Uniform:
    def __init__(self, low, high, rng: np.random.Generator):
        self.low, self.high, self.rng = low, high, rng

    def sample(self):
        return self.rng.uniform(self.low, self.high)


def bernoulli(rng: np.random.Generator, p: float) -> bool:
    if p <= 0:
        return False
    if p >= 1:
        return True
    return rng.random() < p


def truncated_lognormal_from_u(u, median, sigma, lower=None, upper=None):
    """Inverse-CDF draw from a lognormal truncated to [lower, upper).

    Takes a uniform `u` so the caller controls the random stream (this keeps
    the number of draws per patient fixed, which keeps scenarios comparable).
    """
    mu = math.log(median)

    def cdf(x):
        return _STD_NORMAL.cdf((math.log(x) - mu) / sigma)

    lo = cdf(lower) if lower else 0.0
    hi = cdf(upper) if upper else 1.0
    p = lo + u * (hi - lo)
    p = min(max(p, 1e-12), 1 - 1e-12)
    return math.exp(mu + sigma * _STD_NORMAL.inv_cdf(p))
