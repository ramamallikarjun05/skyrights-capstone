"""Command line interface:  python -m skyrights.cli {ask,evaluate,ingest,demo,chat}"""
from __future__ import annotations

import argparse
import json
import sys

from .config import load_config
from .evaluate import evaluate, load_gold, save_report
from .pipeline import SkyRightsPipeline

DEMO_QUESTIONS = [
    "My flight was cancelled and I do not want the voucher. Do I get my money back?",
    "How much compensation do I get if I am involuntarily denied boarding?",
    "What is the maximum tarmac delay before passengers must be allowed to deplane on a domestic flight?",
    "Can an airline charge extra for carrying my wheelchair?",
    "What is the best restaurant near Mumbai airport?",
]


def _print_result(res: dict) -> None:
    print(f"\nQ: {res['question']}\nA: {res['answer']}")
    if res["citations"]:
        print("Cited sections:", ", ".join(res["citations"]))
    print(f"(refused={res['refused']}, {res['latency_s']}s)")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="skyrights", description="SkyRights baseline (v1)")
    p.add_argument("--config", help="path to a config YAML (default: config/config.yaml)")
    p.add_argument("--backend", choices=["extractive", "ollama"], help="override generation backend")
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("ask", help="ask one question")
    a.add_argument("question")
    a.add_argument("--show-sources", action="store_true")
    sub.add_parser("evaluate", help="run the gold question set and write outputs/eval_*.{json,csv}")
    sub.add_parser("demo", help="answer a few example questions")
    sub.add_parser("chat", help="interactive prompt")
    sub.add_parser("ingest", help="rebuild data/processed/airline_rules.csv from data/raw/ECFR-title14.xml")
    args = p.parse_args(argv)

    cfg = load_config(args.config)
    if args.backend:
        cfg["generation"]["backend"] = args.backend

    if args.cmd == "ingest":
        from . import ingest
        print(f"Wrote {ingest.run(cfg)} sections to {cfg['paths']['sections_csv']}")
        return 0

    pipe = SkyRightsPipeline(cfg)
    if args.cmd == "ask":
        res = pipe.ask(args.question)
        _print_result(res)
        if args.show_sources:
            for h in res["hits"]:
                print(f"  - {h['chunk_id']} score={h['score']:.2f} {h['heading']}")
    elif args.cmd == "demo":
        for q in DEMO_QUESTIONS:
            _print_result(pipe.ask(q))
    elif args.cmd == "chat":
        print("SkyRights - type a question, or 'quit'.")
        while True:
            try:
                q = input("\n> ").strip()
            except EOFError:
                break
            if q.lower() in {"quit", "exit", ""}:
                break
            _print_result(pipe.ask(q))
    elif args.cmd == "evaluate":
        report = evaluate(pipe, load_gold(cfg["paths"]["gold_questions"]))
        jp, cp = save_report(report, cfg["paths"]["outputs_dir"])
        print(json.dumps(report["metrics"], indent=2))
        print(f"\nSaved: {jp}\nSaved: {cp}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
