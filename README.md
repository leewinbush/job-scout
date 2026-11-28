# Job Scout

A personal job search board for full-time and contract opportunities. This first development milestone supports an agent-assisted manual search, dated employer-source observations, and a local HTML board. The agent supplies web search. The CLI stores evidence and decisions.

## Start

1. Download the ZIP from GitHub and extract it (or clone this repo).
2. Open the extracted folder containing this README in Claude Code or Codex.
3. Type **Start Job Scout** in the agent chat.

Claude Code also has the project skill `/job-scout-init`. In Codex, invoke `$job-scout-init` or use the plain-language prompt. With another coding agent, say **Read AGENTS.md and start Job Scout**. The agent asks about your target jobs and constraints, confirms your settings, and saves your private profile. The same prompt resumes setup or recognizes an existing profile.

Python 3.10+ is required. For terminal-only setup use `python -m job_engine onboard`. The default private workspace is .job-scout in your home folder. To use another folder, put --workspace PATH before the command on every invocation. The board and profile can contain personal data.

## Review a job

After checking a posting, record its canonical URL, company, title, current status and actual check date. Include the original posting date when supported by employer evidence. Example with fictional data:

    python -m job_engine observe --url https://example.org/jobs/123 --company Example --title Analyst --live open --checked 2026-11-28 --posted 2026-11-26
    python -m job_engine board

Open the printed HTML path. Regenerate the board for an up-to-date view. Dates use the local calendar. Only open jobs checked today with a known original date enter recommendations. Days 0–3 are Fresh and days 4–7 are eligible by default. Onboarding controls both limits. A later posting date observed at the same URL preserves the earliest known date.

Record a decision and regenerate the board:

    python -m job_engine decide https://example.org/jobs/123 Applied
    python -m job_engine board

Decisions include Review, Ready, Pass and Applied. Previously tracked jobs remain available as they age. This milestone identifies jobs by canonical URL. Always reuse the employer URL without tracking parameters.

## Development status

Run the tests with python -m unittest discover -s tests. Planned milestones include automated discovery, requisition-ID matching, secure provider integration, scheduled sweeps, delivery, résumé preparation, and mailbox reconciliation. Windows and both harnesses require end-to-end pilot testing.
