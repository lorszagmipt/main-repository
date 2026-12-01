"""Посмотреть сигналы; отметить по одному одинаковому признаку на каналах 0 и 1."""
import argparse
from pathlib import Path
import sys
from soundSignals import ROOT, draw_pair, load_pair


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('name', help='Имя записи без суффикса _0.txt или _1.txt')
    p.add_argument('--demo', action='store_true', help='Открыть пример из методички')
    p.add_argument('--save', type=Path, help='Сохранить PNG вместо открытия окна')
    args = p.parse_args()
    pair = load_pair(ROOT / ('example' if args.demo else 'data'), args.name)
    import matplotlib
    if args.save:
        matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(layout='constrained', figsize=(10, 5))
    draw_pair(ax, pair)
    ax.set_title(args.name + ': сравните начало двух импульсов')
    if args.save:
        fig.savefig(args.save, dpi=160)
    else:
        print('Увеличьте начало каждого импульса. Координата x внизу окна — время в мс.')
        print('Вычтите t₀ из t₁. Поправка +0,002 мс уже включена в ось канала 1.')
        plt.show()


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError) as exc:
        sys.exit(f'Ошибка: {exc}')
