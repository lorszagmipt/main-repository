"""Общие параметры установки Pico 2 и обработка пар сигналов."""
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
L = 1.158
STEP, OFFSET = 0.004, 0.002  # мс; каналы АЦП чередуются
COUNT, BASELINE = 4096, 200


def load_pair(folder, name):
    pair = tuple(np.loadtxt(folder / f'{name}_{ch}.txt', dtype=float) for ch in (0, 1))
    validate_pair(pair)
    return pair


def validate_pair(pair):
    if any(v.shape != (COUNT,) or not np.isfinite(v).all() or
           np.any((v < 0) | (v > 4095)) for v in pair):
        raise ValueError('Ожидаются 4096 кодов АЦП от 0 до 4095 на каждый канал.')


def centered(v):
    return v - np.mean(v[:BASELINE])


def draw_pair(ax, pair):
    for ch, v in enumerate(pair):
        ax.plot(np.arange(len(v)) * STEP + ch * OFFSET, centered(v),
                label=f'Микрофон {ch}', lw=1)
    ax.set(xlabel='Время, мс', ylabel='Коды АЦП после вычитания фона')
    ax.legend()
    ax.grid(alpha=.25)


def auto_delay(pair):
    """Корреляция короткого фрагмента начала хлопка; результат в мс."""
    a, b = map(centered, pair)
    # Сравниваем участок вокруг триггера (отсчёт 512), где прямой сигнал
    # заметно выше фонового шума. Слабый фронт бывает неоднозначен.
    start, end = 448, 624
    if np.std(a[start:end]) < max(3, 3 * np.std(a[:BASELINE])):
        raise ValueError('Хлопок плохо виден около триггера. Проверьте график.')
    template = a[start:end]
    template = template - template.mean()
    # Широкое окно 3,0–3,8 мс: не навязываем значение 3,36 мс.
    shifts = np.arange(750, 950)
    windows = np.stack([b[start+n:end+n] for n in shifts])
    windows -= windows.mean(axis=1, keepdims=True)
    denom = np.linalg.norm(template) * np.linalg.norm(windows, axis=1)
    scores = np.divide(windows @ template, denom, out=np.full(len(shifts), -1.), where=denom > 0)
    best = int(np.argmax(scores))
    if best in (0, len(shifts)-1) or scores[best] < 0.65:
        raise ValueError('Ненадёжное автосовмещение. Определите задержку на графике и задайте её вручную.')
    return shifts[best] * STEP + OFFSET, scores[best]
