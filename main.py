from __future__ import annotations

import argparse

from experiments.run_hierarchical_codegen import STRATEGIES, run_experiment


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run role-aware prompt adaptation experiments.")
    parser.add_argument("--strategy", choices=[*STRATEGIES, "all"], default="all")
    parser.add_argument("--provider", choices=["mock", "openai"], default="mock")
    parser.add_argument("--limit", type=int, default=10)
    parser.add_argument("--output_dir", default="results")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    result = run_experiment(args.strategy, args.provider, args.limit, args.output_dir)
    print(f"Experiment finished. Results written to {result['output_dir']}.")
    for row in result["summary"]:
        print(f"- {row['strategy']}: success_rate={row['success_rate']}, avg_tokens={row['avg_tokens']}")


if __name__ == "__main__":
    main()
