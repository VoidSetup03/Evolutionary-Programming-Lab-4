"""30 парных запусков двух алгоритмов с одинаковым бюджетом оценок."""

import csv
from pathlib import Path
import statistics

from ga import BUDGET, TARGET, fitness, run, score_parts, svg_poster


HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
SEEDS = range(202617001, 202617031)
CHECKPOINTS = [30] + list(range(100, BUDGET + 1, 100))
SUCCESS_LIMIT = 0.05


def write_csv(name, columns, rows):
    with (RESULTS / name).open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(columns)
        writer.writerows(rows)


def at_checkpoint(history, checkpoint):
    return next(value for evaluations, value in reversed(history)
                if evaluations <= checkpoint)


def main():
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "target.svg").write_text(svg_poster(TARGET, "Образец"), encoding="utf-8")
    assert fitness(TARGET) == 0.0

    runs = []
    trajectories = []
    best_examples = {}
    for seed in SEEDS:
        for method, memetic in (("ga", False), ("memetic", True)):
            genome, value, history = run(seed, memetic)
            color, edges = score_parts(genome)
            runs.append((method, seed, BUDGET, value, color, edges,
                         " ".join(map(str, genome))))
            trajectories.extend((method, seed, checkpoint,
                                 at_checkpoint(history, checkpoint))
                                for checkpoint in CHECKPOINTS)
            if method not in best_examples or value < best_examples[method][1]:
                best_examples[method] = genome, value, seed
            print(f"{method:7} seed={seed} error={value:.5f}")

    write_csv("runs.csv", ("method", "seed", "evaluations", "fitness",
                           "color_error", "edge_error", "genome"), runs)
    write_csv("trajectories.csv", ("method", "seed", "evaluations", "best_fitness"),
              trajectories)

    summaries = []
    for method in ("ga", "memetic"):
        scores = [row[3] for row in runs if row[0] == method]
        summaries.append((method, len(scores), BUDGET, statistics.mean(scores),
                          statistics.median(scores), statistics.stdev(scores),
                          min(scores), max(scores),
                          sum(score <= SUCCESS_LIMIT for score in scores)))
        genome, value, seed = best_examples[method]
        (RESULTS / f"best_{method}.svg").write_text(
            svg_poster(genome, f"{method}: seed {seed}, ошибка {value:.5f}"),
            encoding="utf-8")
    write_csv("summary.csv", ("method", "runs", "evaluations_per_run",
                              "mean", "median", "sample_std", "best", "worst",
                              "successes_le_0_05"), summaries)

    scores_by_seed = {method: {row[1]: row[3] for row in runs if row[0] == method}
                      for method in ("ga", "memetic")}
    improvements = [scores_by_seed["ga"][seed] - scores_by_seed["memetic"][seed]
                    for seed in SEEDS]
    write_csv("paired.csv", ("seed", "ga_fitness", "memetic_fitness", "ga_minus_memetic"),
              ((seed, scores_by_seed["ga"][seed], scores_by_seed["memetic"][seed],
                improvement) for seed, improvement in zip(SEEDS, improvements)))
    print(f"Mean paired improvement: {statistics.mean(improvements):.5f}; "
          f"memetic wins: {sum(value > 0 for value in improvements)}/30")
    for row in summaries:
        print(f"{row[0]}: mean={row[3]:.5f}, median={row[4]:.5f}, "
              f"std={row[5]:.5f}, successes={row[8]}/30")


if __name__ == "__main__":
    main()
