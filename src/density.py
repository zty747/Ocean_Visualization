from __future__ import annotations

import numpy as np


def compute_density(temp_c: np.ndarray, salt_psu: np.ndarray) -> np.ndarray:
    """
    Compute seawater density at atmospheric pressure using the UNESCO 1983 EOS-80 polynomial.

    Parameters
    ----------
    temp_c:
        Seawater temperature in degree Celsius.
    salt_psu:
        Practical salinity in psu.

    Returns
    -------
    np.ndarray
        Density in kg/m^3 with the same shape as the input arrays.
    """

    temp_c = np.asarray(temp_c, dtype=np.float64)
    salt_psu = np.asarray(salt_psu, dtype=np.float64)

    rho_w = (
        999.842594
        + 6.793952e-2 * temp_c
        - 9.095290e-3 * temp_c**2
        + 1.001685e-4 * temp_c**3
        - 1.120083e-6 * temp_c**4
        + 6.536332e-9 * temp_c**5
    )

    a = (
        0.824493
        - 4.0899e-3 * temp_c
        + 7.6438e-5 * temp_c**2
        - 8.2467e-7 * temp_c**3
        + 5.3875e-9 * temp_c**4
    )
    b = -5.72466e-3 + 1.0227e-4 * temp_c - 1.6546e-6 * temp_c**2
    c = 4.8314e-4

    density = rho_w + a * salt_psu + b * salt_psu ** 1.5 + c * salt_psu**2
    return density.astype(np.float32)
