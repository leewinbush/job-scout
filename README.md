# Job Scout

A personal job search board for full-time and contract opportunities. This first development milestone supports an agent-assisted manual search, dated employer-source observations, and a local HTML board. The agent supplies web search. The CLI stores evidence and decisions.

## Start

Use Python 3.10 or newer. Open this checkout in Codex or Claude Code. Ask it to read AGENTS.md and guide your first search. From the checkout, run:

    python -m job_engine onboard

Use python3 on macOS or py -3 on Windows if needed. The default private workspace is .job-scout in your home folder. To use another folder, put --workspace PATH before the command on every invocation. The board and profile can contain personal data.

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
