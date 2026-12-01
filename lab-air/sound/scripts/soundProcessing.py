"""Пакетная обработка опытов air* и breath*; задержки в миллисекундах."""
import argparse
import csv
import re
import sys
import numpy as np
import soundFunctions as model
from soundSignals import ROOT, L, auto_delay, load_pair


def conditions(folder):
    text = (folder / 'conditions.txt').read_text(encoding='utf-8-sig')
    def get(label):
        match = re.search(rf'{label}\s*=\s*(-?\d+(?:[.,]\d+)?)', text, re.I)
        if not match:
            raise ValueError(f'В conditions.txt нет значения {label}.')
        return float(match[1].replace(',', '.'))
    return get('Temperature'), get('Relative humidity')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--demo', action='store_true', help='Пример из методички вместо своих записей')
    p.add_argument('--manual', action='append', default=[], metavar='ИМЯ=МС',
                   help='Заменить автозадержку для одной записи; можно указать несколько раз')
    args = p.parse_args()
    overrides = {}
    for spec in args.manual:
        name, sep, delay = spec.partition('=')
        if not sep or name in overrides:
            p.error(f'Укажите уникальную запись в формате air1=3.366: {spec}')
        overrides[name] = float(delay.replace(',', '.'))
        if not np.isfinite(overrides[name]) or overrides[name] <= 0:
            p.error('Задержка должна быть положительным числом в мс.')
    data = ROOT / ('example' if args.demo else 'data')
    temp, rh = conditions(data)
    groups = [('air', 'Комнатный воздух', rh), ('breath', 'Выдох', 100)]
    recordings = {prefix: sorted({f.stem[:-2] for ch in [0, 1]
                                  for f in data.glob(f'{prefix}*_{ch}.txt')})
                  for prefix, _, _ in groups}
    unknown = set(overrides) - set(sum(recordings.values(), []))
    if unknown:
        p.error(f'Записи не найдены: {", ".join(sorted(unknown))}')
    if not all(recordings.values()):
        p.error('Нужны пары файлов air*_0/1.txt и breath*_0/1.txt. Для пробы добавьте --demo.')
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(layout='constrained', figsize=(8, 5))
    rows = []
    for (prefix, label, humidity), color in zip(groups, ['tab:blue', 'tab:orange']):
        x, speeds = model.speedOfSound(temp, model.h2oFraction(temp, humidity))
        a, b = np.polyfit(speeds, x, 1)
        print(f'\n{label} ({temp:g} °C, RH {humidity:g} %): CO₂ [%] = {a:.4f} c + {b:.3f}')
        delays = []
        for name in recordings[prefix]:
            try:
                pair = load_pair(data, name)
                if name in overrides:
                    delay, quality = overrides[name], None
                else:
                    if any(np.any((v == 0) | (v == 4095)) for v in pair):
                        raise ValueError('Возможное насыщение АЦП; проверьте график.')
                    delay, quality = auto_delay(pair)
            except (OSError, ValueError) as exc:
                raise ValueError(f'{name}: {exc}') from exc
            delays.append(delay)
            speed = L * 1000 / delay
            method = 'ручной' if quality is None else f'корр. {quality:.2f}'
            print(f'  {name}: τ = {delay:.3f} мс; c = {speed:.2f} м/с ({method})')
            rows.append([name, prefix, delay, speed, a * speed + b, quality])
        mean = float(np.mean(delays))
        c = L * 1000 / mean
        co2 = a * c + b
        print(f'  По средней задержке: {mean:.3f} мс, {c:.2f} м/с, CO₂ = {co2:.2f} % сухой смеси.')
        if len(delays) > 1:
            scatter = np.std(delays, ddof=1)
            dc = c * scatter / mean
            print(f'  Разброс повторов: {scatter:.3f} мс; ≈ {dc:.2f} м/с; ≈ {abs(a)*dc:.2f} п.п. CO₂.')
        else:
            print('  Для оценки разброса нужна серия повторов.')
        if not 0 <= co2 <= 5:
            print('  Вне диапазона 0–5 %: это экстраполяция, а не надёжная оценка.')
        ax.plot(x, speeds, color=color, label=f'{label}: модель, RH {humidity:g} %')
        ax.scatter(co2, c, marker='*', s=140, color=color,
                   label=f'{label}: {co2:.2f} %' + (' (вне диапазона)' if not 0 <= co2 <= 5 else ''))
    ax.set(xlabel='Доля CO₂ в сухом газе, %', ylabel='Скорость звука, м/с')
    ax.grid(alpha=.25)
    ax.legend()
    out = ROOT / ('demo-plots' if args.demo else 'plots')
    out.mkdir(exist_ok=True)
    fig.savefig(out / 'speed-of-sound.png', dpi=180)
    with (out / 'results.csv').open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['name', 'medium', 'delay_ms', 'speed_m_s', 'CO2_dry_percent', 'correlation'])
        writer.writerows(rows)
    print(f'\nФайлы: {out / "speed-of-sound.png"}, {out / "results.csv"}')


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError) as exc:
        sys.exit(f'Ошибка: {exc}')
