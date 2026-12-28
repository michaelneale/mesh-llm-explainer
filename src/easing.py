def clamp(t):
    return max(0, min(1, t))


def linear(t):
    return t


def smoothstep(t):
    t = clamp(t)
    return t * t * (3 - 2 * t)


def smootherstep(t):
    t = clamp(t)
    return t * t * t * (t * (6 * t - 15) + 10)
