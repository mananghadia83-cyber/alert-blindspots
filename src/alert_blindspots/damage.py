import numpy as np


def nights_with_alerts(observations):
    return sorted(observations.loc[observations["sends_alert"], "night"].unique())


def remove_night(observations, night):
    return observations[observations["night"] != night]


def remove_random_nights(observations, probability, random):
    nights = observations["night"].unique()
    lost = nights[random.random(len(nights)) < probability]
    return observations[~observations["night"].isin(lost)]


def remove_reading(observations, position):
    return observations.drop(observations.index[position])


def remove_random_readings(observations, probability, random):
    return observations[random.random(len(observations)) >= probability]


def enlarge_errors(observations, multiplier, random):
    errors = observations["sigmapsf"].astype(float) * multiplier
    shifts = random.standard_normal(len(observations)) * errors
    shifted = observations["magpsf"].astype(float) + shifts
    return observations.assign(sigmapsf=errors, magpsf=shifted)


def error_multiplier(magnitudes_shallower):
    return float(10 ** (0.4 * np.asarray(magnitudes_shallower)))
