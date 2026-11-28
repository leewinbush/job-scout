# Job Scout

Job Scout helps you find recent full-time or contract openings, check whether they’re still open, and track the ones you want to pursue. You can set it up and use it by talking to **Codex** or **Claude Code**.

## Start Job Scout

1. **[Download Job Scout](https://github.com/leewinbush/job-scout/archive/refs/heads/main.zip)** and unzip it.
2. **Open the extracted folder in your agent.** In Codex, select the folder containing this README as your project. If you use Claude Code in a terminal, launch Claude Code from that folder. Sign in to your chosen agent if prompted.
3. **Type this in the agent chat:**

   > Start Job Scout

The agent will ask what roles you want, whether you’re looking for full-time or contract work, and what would rule out a job. An answer like “Remote supply chain analyst roles in the US, full-time or contract” is enough to get started. You can share a résumé to help fill in your background or skip it. The agent summarizes your choices for you to confirm.

Job Scout uses Python 3.10 or newer behind the scenes. If the agent finds it’s missing, install it and type **Start Job Scout** again. The same prompt picks up saved progress if you stop midway.

## Run your first search

Once setup is complete, tell your agent:

> Run my first job search and show me the board. Tell me which sources you checked.

The agent uses its available web search to find roles, checks employer postings, and gives you a local HTML board. By default, jobs posted **0–3 days ago** get a **Fresh** badge. Jobs **4–7 days old** can still appear. Both windows are adjustable during setup. Recommendations require an open posting checked today and an employer-supported original posting date.

Keep using the chat to manage the board. For example: “Mark the analyst role at Example Company as Applied and refresh my board.” Job Scout keeps your decision when it sees the same posting again. Your saved profile and board live in the hidden `.job-scout` folder in your home directory.

Searches currently run when you ask. Scheduled sweeps and email delivery are planned. The chat setup has been tested end to end in Codex on macOS. Claude Code and Windows still need end-to-end verification.

<details>
<summary><strong>Optional: run Job Scout yourself from a terminal</strong></summary>

From the extracted folder, run the interactive setup:

```sh
python -m job_engine onboard
```

After checking an employer posting yourself, record its canonical URL, status and check date. Supply the original posting date when you can verify it. Replace the fictional values below with your own:

```sh
python -m job_engine observe --url https://example.org/jobs/123 --company Example --title Analyst --live open --checked 2026-11-28 --posted 2026-11-26
python -m job_engine board
```

Open the HTML path printed by the board command. To record a decision and refresh the board:

```sh
python -m job_engine decide https://example.org/jobs/123 Applied
python -m job_engine board
```

Decisions are `Review`, `Ready`, `Pass`, and `Applied`. Use the same canonical employer URL on each check. To choose a different private workspace, add `--workspace PATH` before the subcommand each time. Use `python3` on macOS or `py -3` on Windows if that’s your Python launcher.

</details>
