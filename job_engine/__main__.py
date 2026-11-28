import argparse
import json
import sys
from contextlib import closing
from datetime import date
from pathlib import Path

from .board import DECISIONS, connect, record, render
from .onboarding import NextQuestion, onboarding


def main(argv=None):
    parser = argparse.ArgumentParser(prog="job-scout")
    parser.add_argument("--workspace", type=Path, default=Path.home() / ".job-scout")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("onboard")
    init = commands.add_parser("init", help="Start or resume setup inside your agent")
    init.add_argument("--answers", action="store_true", help="Read a JSON object from stdin")
    init.add_argument("--accept-defaults", action="store_true")
    observe = commands.add_parser("observe", help="Record a dated employer-source check")
    for field in ("url", "title", "company"):
        observe.add_argument("--" + field, required=True)
    observe.add_argument("--posted", type=date.fromisoformat, help="Original employer posting date")
    observe.add_argument("--checked", type=date.fromisoformat, required=True)
    observe.add_argument("--live", choices=("open", "closed", "unknown"), required=True)
    decide = commands.add_parser("decide")
    decide.add_argument("url")
    decide.add_argument("decision", choices=DECISIONS)
    commands.add_parser("board")
    args = parser.parse_args(argv)
    workspace = args.workspace.expanduser().resolve()
    source = Path(__file__).resolve().parent.parent
    if (source / "pyproject.toml").exists() and (workspace == source or source in workspace.parents):
        parser.error("Choose a private workspace outside the source checkout.")
    workspace.mkdir(parents=True, exist_ok=True)
    profile = workspace / "profile.json"
    if args.command == "init":
        try:
            answers = json.load(sys.stdin) if args.answers else {}
            if not isinstance(answers, dict) or not all(isinstance(v, str) for v in answers.values()):
                raise ValueError("Use a JSON object of text answers.")
            onboarding(profile, answers=answers, accept_defaults=args.accept_defaults, output_fn=lambda _: None)
            print(json.dumps({"status": "complete", "profile": str(profile)}))
        except NextQuestion as question:
            print(json.dumps({"status": "in_progress", **question.question}))
        except ValueError as error:
            parser.error(str(error))
        return
    if args.command == "onboard":
        try:
            onboarding(profile)
        except (KeyboardInterrupt, EOFError):
            parser.exit(130, 'Setup paused. Run onboard again to resume.\n')
        return
    if not profile.exists():
        parser.error("Run onboard first.")
    config = json.loads(profile.read_text(encoding="utf-8"))
    if not config.get("onboarding_complete"):
        parser.error("Finish onboarding before using the board.")
    today = date.today()
    with closing(connect(workspace / "jobs.sqlite")) as db:
        if args.command == "observe":
            try:
                record(db, url=args.url, company=args.company, title=args.title,
                       posted=args.posted, checked=args.checked, live=args.live, today=today)
            except ValueError as error:
                parser.error(str(error))
        elif args.command == "decide":
            with db:
                if not db.execute("UPDATE jobs SET decision=? WHERE url=?", (args.decision, args.url)).rowcount:
                    parser.error("Unknown job URL.")
        elif args.command == "board":
            path = workspace / "board.html"
            path.write_text(render(db, today, config["fresh_days"], config["cutoff_days"]), encoding="utf-8")
            print(path)


if __name__ == "__main__":
    main()
