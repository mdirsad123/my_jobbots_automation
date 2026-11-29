# Current JobBots Workflow (four ChatGPT-led roles)

The active workflow is the existing LinkedIn scraper + ChatGPT full-JD grouping + ChatGPT role-CV generation + recruiter email sender. The previous local three-profile/international CV generator has been removed.

## Four job groups

1. `pythondeveloper` — Python backend, APIs, software development and Python automation.
2. `dataengineer` — all Data Engineer jobs, including AWS, Azure, GCP and multi-cloud; AWS is no longer a separate group.
3. `aiengineer` — AI/ML, GenAI, LLM applications and AI automation.
4. `fintech_algotrading` — FinTech software, Python trading systems, AlgoTrading, broker APIs, market data and execution automation.

Each eligible job is assigned to exactly one group by the ChatGPT LLM using `linkedin/services/chatgpt_job_grouping_master_prompt.md`. The LLM is instructed to inspect the complete JD, not only the search title. Unrelated vacancies are excluded rather than sent to an `others` group.

## India / international switch

Edit `linkedin/services/scraper_config.json` and set:

- `"job_market_mode": "INTERNATIONAL_ONLY"` — exclude India-based jobs and jobs whose location cannot be confirmed as outside India.
- `"job_market_mode": "ALL_MARKETS"` — include both India and international jobs.

The scraper collects matching title posts across India and the configured international locations. The market filter is applied later by ChatGPT during grouping, so one scrape can be re-grouped in either mode. The default is `INTERNATIONAL_ONLY`. The ChatGPT grouping CLI also supports `--market-mode` as a one-run override.

**Model selection:** the existing Selenium script does not change the model selector in ChatGPT. It submits the prompt to the existing Grouping Project and tells ChatGPT to use the newest model selected/available there. Before a run, confirm the Project's model selector in ChatGPT is set to the latest model available to your account; the prompt itself cannot upgrade a model or bypass plan limits.

## Daily folder structure

The grouping ZIP downloader creates/imports the files under:

```text
job_profile/specific/company/YYYY-MM-DD/
    pythondeveloper/
    dataengineer/
    aiengineer/
    fintech_algotrading/
```

Only role folders with at least one eligible job are created. For example, for 28 November 2026 the date folder is `job_profile/specific/company/2026-11-28/`. The ChatGPT CV submission/download scripts and email sender use these same role names.

## ChatGPT Project mapping

The existing Python, Data Engineer and AI Engineer Projects are retained. The previous AWS Data Engineer Project URL slot is re-used for `fintech_algotrading`; before the first FinTech CV run, rename that Project and refresh its Project Sources/instructions using `job_profile/specific/chatgpt_cv_context.zip`. The Data Engineer Project handles both AWS and other cloud data vacancies. Selenium navigation/attachment/send logic is otherwise unchanged.

## 30-day recruiter cross-role email protection

`linkedin/services/manual_email_sender.py` stores successful sends in:

```text
job_profile/specific/company/email_send_history.json
```

When a recruiter email address has received an application for a DIFFERENT role in the preceding 30 days and has no recorded send for the current role in that window, the sender skips that recipient. A repeat application for the SAME role is allowed (even if an older legacy record also shows another role). Only SMTP-confirmed sends are recorded; failed sends and drafts are not. Matching is case-insensitive. The history file is private/local and is excluded from source control. The supplied ZIP is pre-seeded from the archived FastAPI email-sender logs with **292 confirmed send records (273 unique recipient addresses)** covering 30 October–12 November 2026; old `awsdataengineer` sends are mapped to `dataengineer`. The uploaded archive contains no later email-sender logs after 12 November, so any emails you sent from 13–28 November outside those archived logs are not represented. Add those confirmed sends to the JSON before the first new sending run if they exist. If the JSON is damaged, sending stops safely until it is repaired.

## Usual run order

1. Run the LinkedIn scraper.
2. Submit the dated JSON and `chatgpt_job_grouping_master_prompt.md` to the ChatGPT Job Grouping Project. Choose the market mode via `scraper_config.json` or `--market-mode`.
3. Download/import the grouping ZIP. It populates `specific/company/YYYY-MM-DD/<role>/`.
4. Submit one JD per non-empty role to its ChatGPT CV Project.
5. Download the CV ZIPs into the same role folders.
6. Run the email sender. Its 30-day cross-role guard runs automatically.

Use the existing BAT files / FastAPI / n8n orchestration as before. Do not run both the obsolete local international packager and this ChatGPT-led pipeline. The `regex-grouping` and `copy-grouped-jobs` API routes are retained only as legacy utilities; do not use them in the primary LLM workflow.

---

# JobBots Ubuntu ARM64 – clean Poetry environment

This is a lightweight **baseline** for the LinkedIn FastAPI and browser automation project, derived from the supplied `pyproject.toml`. It is not a verified full import audit for every script in the repository (the full repository was not supplied).

## Contents
- `pyproject.toml`: intended replacement for the existing project-root `pyproject.toml` (NOT `poetry.toml`).
- `reset_jobbots_venv_ubuntu.sh`: opt-in reset script; it verifies the exact project path, asks for `RESET`, backs up `poetry.lock` outside the project, deletes only this project's `.venv`, regenerates the lock, installs only core dependencies and validates imports.

## How to use
1. Stop `start_linkedin_fastapi.sh` / any running API using this `.venv`.
2. Back up the original `pyproject.toml` somewhere outside the repository.
3. Copy both files to `/home/ubuntu/ird-projects/my_jobbots_automation/`. The replacement file must be named exactly **pyproject.toml**.
4. Run:

```bash
cd ~/ird-projects/my_jobbots_automation
chmod +x reset_jobbots_venv_ubuntu.sh
./reset_jobbots_venv_ubuntu.sh
```

5. Check API on port 8010:

```bash
cd ~/ird-projects/my_jobbots_automation/linkedin/bat_file
./start_linkedin_fastapi.sh
# In another terminal:
curl -s http://127.0.0.1:8010/health
```

## Optional dependencies
If your specific LinkedIn scripts need GUI mouse/keyboard automation, run from project root:

```bash
poetry install --with desktop --no-root
```

For tests:

```bash
poetry install --with dev --no-root
```

System programs such as Chromium, Pandoc, Tesseract, or X display libraries require separate system installation when the corresponding scripts need them. They are not installed by Poetry.

**Removed from default dependency set:** torch, transformers, SageMaker, PySpark, Jupyter, notebook, Redshift, AWS data SDK, Azure DevOps, docx2pdf, CUDA and several other packages not demonstrated as needed for the LinkedIn API. If some other scripts import these, add only the necessary package after identifying it.

Poetry dependency groups still participate in resolution, but optional groups are not installed unless selected. The default dependency set contains no direct Torch/CUDA dependencies; third-party transitive packages depend on the resolver result, so check the lock for unexpected NVIDIA entries (`grep -i nvidia poetry.lock`).

Do not remove the separate Recruiter Email `.venv` or the `.env` configuration files.


# my_pyautomation
This project would be for ongoing researches on desktop/test/ui/rest automations

# Switch python versions
pyenv versions
PS D:\tge\2025\ird-projects\my_pyautomation\aws> pyenv versions
  3.10.11
* 3.12.9 (set by C:\Users\erirs\.pyenv\pyenv-win\version)

pyenv global 3.12.9

# debuger port
"C:\Program Files\Google\Chrome\Application\chrome.exe" --remote-debugging-port=9222 --user-data-dir="C:\chromedebug"

D:/ird-projects/sahil_projects/my_jobbots_automation/.venv/Scripts/activate.bat
