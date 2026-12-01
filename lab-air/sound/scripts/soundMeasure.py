"""Снять одну запись на Raspberry Pi с подключённой Pico 2."""
import argparse
import re
import sys
import numpy as np
from soundSignals import ROOT, draw_pair, validate_pair


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('name', help='Имя опыта, например test1, air1 или breath1')
    p.add_argument('--threshold', type=int, default=20, help='Порог триггера в кодах АЦП')
    p.add_argument('--show', action='store_true', help='Показать график в окне')
    args = p.parse_args()
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*', args.name):
        p.error('Имя может содержать латинские буквы, цифры, дефис и подчёркивание.')
    if not 1 <= args.threshold <= 4095:
        p.error('Порог должен быть от 1 до 4095.')
    data = ROOT / 'data'
    data.mkdir(exist_ok=True)
    paths = [data / f'{args.name}_{i}.txt' for i in range(2)]
    if any(path.exists() for path in paths):
        p.error('Такое имя уже есть. Используйте новое имя, чтобы сохранить исходные данные.')
    import soundPico as pico  # аппаратные зависимости не нужны другим скриптам
    pico.initPico()
    try:
        pair = pico.capture(args.threshold)
    finally:
        pico.deinitPico()
    validate_pair(pair)
    for path, values in zip(paths, pair):
        np.savetxt(path, values, fmt='%d')
        print(f'Записано: {path}')
    if any(np.any((v == 0) | (v == 4095)) for v in pair):
        print('Внимание: возможна перегрузка АЦП, проверьте график.', file=sys.stderr)
    import matplotlib
    if not args.show:
        matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(layout='constrained')
    draw_pair(ax, pair)
    ax.set_title(args.name)
    plots = ROOT / 'plots'
    plots.mkdir(exist_ok=True)
    fig.savefig(plots / f'{args.name}.png', dpi=150)
    if args.show:
        plt.show()


if __name__ == '__main__':
    try:
        main()
    except (ImportError, OSError, ValueError, RuntimeError) as exc:
        sys.exit(f'Не удалось выполнить опыт: {exc}')
