"""Модель идеальной газовой смеси из т4.2–т4.3 и п4.5."""
import numpy as np

R, PA = 8.314, 101325
TEMPS = [20, 22, 24, 26, 28, 30]
PW0 = [2336.8, 2642.4, 2982.4, 3360.0, 3778.5, 4241.7]
M = np.array([0.02801, 0.03200, 0.03995, 0.04401, 0.01802])  # кг/моль
DOF = np.array([5, 5, 3, 6, 6])


def h2oFraction(temperature, rh):
    """Температура в °C, относительная влажность в %. Результат — доля 0–1."""
    if not (0 <= rh <= 100 and -20 <= temperature <= 50):
        raise ValueError('Ожидаются влажность 0–100 % и температура от −20 до +50 °C.')
    if TEMPS[0] <= temperature <= TEMPS[-1]:
        pw = np.interp(temperature, TEMPS, PW0)
    else:
        # Вне таблицы — приближение Магнуса над водой, а не обрезка np.interp.
        pw = 610.94 * np.exp(17.625 * temperature / (243.04 + temperature))
    return rh / 100 * pw / PA


def speedOfSound(temperature, h2oX, co2Max=5):
    """Вернуть сетку долей CO₂ в сухом газе (%) и скорости (м/с)."""
    if not (0 <= h2oX < 1 and 0 < co2Max <= 20.98 and temperature > -273.15):
        raise ValueError('Недопустимый состав смеси или температура.')
    co2 = np.linspace(0, co2Max / 100, 51)
    dry = 1 - h2oX
    fractions = np.array([np.full_like(co2, 0.7809 * dry), (0.2098 - co2) * dry,
                          np.full_like(co2, 0.0093 * dry), co2 * dry,
                          np.full_like(co2, h2oX)])
    molar_mass = M @ fractions
    cv = (DOF @ fractions) * R / 2
    gamma = (cv + R) / cv
    return co2 * 100, np.sqrt(gamma * R * (temperature + 273.15) / molar_mass)
