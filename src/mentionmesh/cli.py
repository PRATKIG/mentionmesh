from __future__ import annotations

import argparse
import json
import os
import sys
from dataclasses import asdict
from pathlib import Path

from . import __version__, brand_stats, by_engine, gaps, load_answers, load_brands, read, top_sources
from .collect import collect


def report(args) -> int:
    brands, answers = load_brands(args.brands), load_answers(args.answers)
    if not answers:
        raise ValueError(f"{args.answers} has no answers")
    readings = [read(a, brands) for a in answers]
    own = next(b.name for b in brands if b.own)
    stats, missing, engines = brand_stats(readings, brands), gaps(readings, own), by_engine(readings, own)
    sources = top_sources(readings)
    if args.json:
        print(json.dumps({
            "answers": len(answers),
            "brands": [{**asdict(s), "visibility": s.visibility} for s in stats],
            "engines": {e: {"mentioned": h, "answers": t} for e, (h, t) in engines.items()},
            "gaps": [asdict(g) for g in missing],
            "sources": dict(sources),
        }, indent=2, ensure_ascii=False))
        return 0
    print(f"{len(answers)} answers, {len({a.prompt for a in answers})} prompts, {len(engines)} engines\n")
    print(f"  {'Brand':<14}{'Visibility':>11}{'95% range':>13}{'Voice':>8}{'Position':>10}{'Cited':>7}")
    for s in stats:
        place = f"{s.average_position:.1f}" if s.average_position else "-"
        print(f"{'*' if s.own else ' '} {s.name:<14}{s.visibility:>11.0%}{f'{s.low:.0%}-{s.high:.0%}':>13}"
              f"{s.share_of_voice:>8.0%}{place:>10}{s.cited:>7}")
    print(f"\n{own} by engine")
    for engine, (hit, total) in engines.items():
        print(f"  {engine:<14}{hit}/{total}")
    print(f"\nPrompts where competitors appear and {own} does not")
    for gap in missing[:args.top]:
        print(f"  {gap.prompt}\n    {', '.join(gap.competitors)} on {', '.join(gap.engines)}")
    if not missing:
        print("  none")
    if sources:
        print("\nMost cited sites")
        for host, count in sources:
            print(f"  {host:<26}{count}")
    return 0


def gather(args) -> int:
    prompts = [p.strip() for p in args.prompts.read_text(encoding="utf-8").splitlines() if p.strip()]
    key = os.environ.get(args.key_env, "")
    # Written one by one, so an interrupted run keeps the answers already paid for.
    with args.output.open("a", encoding="utf-8") as file:
        for count, answer in enumerate(collect(args.base_url, args.model, prompts, key, args.repeat), 1):
            file.write(json.dumps(asdict(answer), ensure_ascii=False) + "\n")
            file.flush()
            print(f"{count}/{len(prompts) * len(args.model) * args.repeat} {answer.engine}", file=sys.stderr)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="mentionmesh", description="Measure brand visibility in AI answers.")
    parser.add_argument("--version", action="version", version=__version__)
    commands = parser.add_subparsers(required=True, metavar="command")
    r = commands.add_parser("report", help="analyse saved answers")
    r.add_argument("answers", type=Path, help="JSON Lines: engine, prompt, text, citations")
    r.add_argument("--brands", type=Path, required=True, help="JSON list of brands")
    r.add_argument("--top", type=int, default=5, help="most gaps to show (default 5)")
    r.add_argument("--json", action="store_true")
    r.set_defaults(run=report)
    c = commands.add_parser("collect", help="ask a chat API and append the answers to a file")
    c.add_argument("prompts", type=Path, help="text file, one prompt per line")
    c.add_argument("-o", "--output", type=Path, required=True)
    c.add_argument("--base-url", required=True, help="OpenAI-compatible URL, e.g. http://localhost:11434/v1")
    c.add_argument("--model", action="append", required=True, help="repeat for several models")
    c.add_argument("--repeat", type=int, default=1, help="ask each prompt this many times; answers vary")
    c.add_argument("--key-env", default="LLM_API_KEY", help="environment variable holding the API key")
    c.set_defaults(run=gather)
    args = parser.parse_args(argv)
    try:
        return args.run(args)
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(f"mentionmesh: {error}", file=sys.stderr)
        return 1
