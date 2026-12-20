# JobBots

## New flow (PostgreSQL and five AI providers)

```text
scraper -> import-jobs -> ai-job-grouping -> ai-cv-match -> ai-cv-generator -> email-sender
```

| Step | What it does |
|---|---|
| `scraper` | The existing LinkedIn scraper, unchanged. Needs Chrome on port 9222, logged in. |
| `import-jobs` | Stores the scraped JSON in PostgreSQL. A job seen before is skipped. |
| `ai-job-grouping` | Puts each job into one of the four roles and writes `<role>_jd.txt`. |
| `ai-cv-match` | Scores all roles in one AI question and writes `cv_match_result.json`. JD and ATS scores of 80 or more reuse that CV. |
| `ai-cv-generator` | Writes a new CV, e-mail text and interview guide for the other roles. |
| `email-sender` | The existing sender. `EMAIL_SEND_ENABLED=false` in `.env` makes it a preview. |

**Providers, in this order:** Claude Web, ChatGPT Web, Claude API, ChatGPT API, Cohere API. Switch one off with
`USE_..._=false` in `.env`.

**Files per role** in `job_profile/specific/company/<date>/<role>/`: CV as `.md`, `.pdf` and `.docx`,
`jd_email_reply_<date>.txt`, `interview_prep_<role>_<date>.md`.

**CV layout:** `CV_TEMPLATE=single-column` or `two-column` in `.env`, for all roles. The AI writes text only; Python
builds the files. After changing the layout or editing a CV `.md`, run `POST /api/v1/build-cvs`.

**Facts:** new CVs use only what `job_profile/specific/md_irsad.md` contains. Add real new skills and projects there
first; Python removes or rejects the rest.

**No repeated work:** finished scraping, grouping, scores and CVs are kept, and an AI question that was answered before is
not asked again. `?force=true` on a step asks again.

### Start

1. `docker-services\start_services.bat` starts PostgreSQL and n8n.
2. `linkedin\bat_file\start_linkedin_fastapi.bat` starts Chrome and the API on port 8081.
   In that Chrome, log in to LinkedIn, Claude and ChatGPT.
3. http://127.0.0.1:8081/api/v1/ai-health shows what is ready.
4. In n8n, open **JobBots AI Flow (PostgreSQL)** and check **Workflow Options**. `send_emails` is off by default.

### One JD on demand

In n8n, open **JobBots AI Flow (PostgreSQL)** and run it from the **On-Demand CV Form** node: choose the role and paste
the JD. Nothing is scraped and no e-mail is sent. The same without n8n:

http://127.0.0.1:8081/docs, `POST /api/v1/on-demand` with `role`, `jd_text` and an optional `tag`. The files go to
`company/<today>/ondemand_<role>_<tag>/`. No e-mail is sent.

### Tests

`.venv\Scripts\python.exe -m pytest tests`

---

# Old flow (ChatGPT ZIP files)

Its endpoints still work until the new flow has proven itself. The old n8n workflow calls port 8000, while the API now
runs on 8081: change the port in its nodes if you want to use it.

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

`linkedin/services/manual_email_sender.py` stores successful sends in the PostgreSQL table `recruiter_email_send_log`.

When a recruiter email address has received an application for a DIFFERENT role in the preceding 30 days the sender skips that recipient. A recruiter who already received the SAME role in the preceding 30 days is skipped too, so a rerun sends only what is missing. Only SMTP-confirmed sends are recorded; failed sends and drafts are not. Matching is case-insensitive. If PostgreSQL is not reachable, nothing is sent.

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
