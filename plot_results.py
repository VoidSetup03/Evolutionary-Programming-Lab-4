"""Два SVG-графика по сохранённым CSV, без сторонних пакетов."""

import csv
from pathlib import Path
import statistics


RESULTS = Path(__file__).resolve().parent / "results"
COLORS = {"ga": "#287789", "memetic": "#d65d47"}


def read_csv(name):
    with (RESULTS / name).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def svg_start(title):
    return [f'<svg xmlns="http://www.w3.org/2000/svg" width="820" height="490" '
            f'viewBox="0 0 820 490"><title>{title}</title>',
            '<rect width="820" height="490" fill="#fffdf8"/>',
            f'<text x="60" y="38" font-family="Arial" font-size="23" '
            f'fill="#25343d">{title}</text>']


def axes(lines, max_x, max_y, x_label, x_ticks=True):
    lines.append('<path d="M70 420H775 M70 420V65" stroke="#55616b" stroke-width="2"/>')
    for i in range(6):
        y = 420 - 350 * i / 5
        value = max_y * i / 5
        lines.append(f'<path d="M70 {y:.1f}H775" stroke="#e7e5dc"/>')
        lines.append(f'<text x="58" y="{y + 4:.1f}" text-anchor="end" '
                     f'font-family="Arial" font-size="12" fill="#55616b">{value:.3f}</text>')
    if x_ticks:
        for i in range(6):
            x = 70 + 700 * i / 5
            lines.append(f'<text x="{x:.1f}" y="442" text-anchor="middle" '
                         f'font-family="Arial" font-size="12" fill="#55616b">{max_x * i // 5}</text>')
    if x_label:
        lines.append(f'<text x="425" y="475" text-anchor="middle" '
                     f'font-family="Arial" font-size="14" fill="#25343d">{x_label}</text>')


def convergence():
    rows = read_csv("trajectories.csv")
    values = {}
    for row in rows:
        key = row["method"], int(row["evaluations"])
        values.setdefault(key, []).append(float(row["best_fitness"]))
    max_y = 0.18
    lines = svg_start("Сходимость: средняя лучшая ошибка")
    axes(lines, 1200, max_y, "Число вычислений функции качества")
    for method in ("ga", "memetic"):
        points = []
        for checkpoint in sorted({key[1] for key in values if key[0] == method}):
            mean = statistics.mean(values[method, checkpoint])
            x = 70 + 700 * checkpoint / 1200
            y = 420 - 350 * mean / max_y
            points.append(f"{x:.1f},{y:.1f}")
        lines.append(f'<polyline points="{" ".join(points)}" fill="none" '
                     f'stroke="{COLORS[method]}" stroke-width="3"/>')
    for i, (method, label) in enumerate((("ga", "Обычный ГА"),
                                          ("memetic", "Меметический ГА"))):
        x = 470 + 150 * i
        lines.append(f'<path d="M{x} 55h22" stroke="{COLORS[method]}" stroke-width="3"/>')
        lines.append(f'<text x="{x + 26}" y="59" font-family="Arial" font-size="12" '
                     f'fill="#25343d">{label}</text>')
    lines.append('</svg>')
    (RESULTS / "convergence.svg").write_text("\n".join(lines), encoding="utf-8")


def distribution():
    rows = read_csv("runs.csv")
    by_method = {method: [float(row["fitness"]) for row in rows if row["method"] == method]
                 for method in ("ga", "memetic")}
    max_y = max(max(scores) for scores in by_method.values()) * 1.08
    lines = svg_start("Итоговая ошибка: 30 запусков каждого метода")
    axes(lines, 1, max_y, "", x_ticks=False)
    for method, x, label in (("ga", 295, "Обычный ГА"),
                             ("memetic", 550, "Меметический ГА")):
        scores = sorted(by_method[method])
        q1, _, q3 = statistics.quantiles(scores, n=4, method="inclusive")
        median = statistics.median(scores)
        y = lambda value: 420 - 350 * value / max_y
        color = COLORS[method]
        lines.append(f'<path d="M{x} {y(min(scores)):.1f}V{y(max(scores)):.1f}" '
                     f'stroke="{color}" stroke-width="2"/>')
        lines.append(f'<rect x="{x - 32}" y="{y(q3):.1f}" width="64" '
                     f'height="{y(q1) - y(q3):.1f}" fill="{color}" fill-opacity="0.3" '
                     f'stroke="{color}" stroke-width="2"/>')
        lines.append(f'<path d="M{x - 32} {y(median):.1f}H{x + 32}" '
                     f'stroke="{color}" stroke-width="3"/>')
        for i, score in enumerate(scores):
            jitter = ((i * 17) % 41) - 20
            lines.append(f'<circle cx="{x + jitter}" cy="{y(score):.1f}" r="3" '
                         f'fill="{color}" fill-opacity="0.6"/>')
        lines.append(f'<text x="{x}" y="460" text-anchor="middle" '
                     f'font-family="Arial" font-size="15" fill="#25343d">{label}</text>')
    lines.append('</svg>')
    (RESULTS / "distribution.svg").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    convergence()
    distribution()
