from color_measure import bt, np


def itp(xyz):
    rgb = np.linalg.solve(bt, xyz)
    lms = (
        np.array([[1688, 2146, 262], [683, 2951, 462], [99, 309, 3688]]) / 4096
    ) @ rgb
    assert min(lms) >= -1e-8
    x = (np.maximum(lms, 0) / 10000) ** (2610 / 16384)
    pq = ((3424 / 4096 + 2413 / 128 * x) / (1 + 2392 / 128 * x)) ** (2523 / 32)
    c = (
        np.array([[2048, 2048, 0], [6610, -13613, 7003], [17933, -17390, -543]]) / 4096
    ) @ pq
    c[1] *= 0.5
    return c
