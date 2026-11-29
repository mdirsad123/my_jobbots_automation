# JobBots International Upgrade Report

**Final status: PARTIALLY COMPLETED**

The three-profile international classification and local CV/package pipeline has been implemented and locally tested. The existing LinkedIn scraper has been wired to the central search/profile configuration, and the main n8n import has been replaced with a safe local-packaging flow. A real LinkedIn/Chrome scrape, a live n8n run, and the separate legacy Naukri/NaukriGulf bots could not be fully executed in this environment; those items are explicitly marked as blocked below.

## A. Original project architecture

The uploaded repository contained a LinkedIn Selenium feed scraper, a FastAPI subprocess/orchestration layer, dated scraper JSON outputs, several legacy ChatGPT/browser n8n stages for four role folders, recruiter-email tooling, and separate Naukri/NaukriGulf bots. An initial international module and three draft master CVs were already present, but the central configuration was not yet driving the LinkedIn query/title settings end to end.

## B. Initial audit and baseline tests

- Repository size at extraction: approximately 572 archive entries; 47 Python source files.
- Existing international-module test suite: 7 tests passed using `python -m pytest`.
- Plain `pytest` initially failed to resolve the project package. Added `pytest.ini` with the repository root on the test path.
- Found a local `.env` file in the uploaded archive. It is excluded from the updated ZIP; `.env.example` is retained.
- Found an old n8n flow configured for four legacy role buckets and a send-email option. It is preserved as an inactive legacy workflow, not retained as the primary workflow.

## C. Main files updated

- `job_profile/international/config.json` — single source for the three profiles, candidate evidence, countries/cities, allocations, score weights, thresholds, and output paths.
- `job_profile/international/config.py` — configuration validation and weighted query generation; runtime adapter for the LinkedIn scraper.
- `job_profile/international/workflow.py` — JD extraction, matching/scoring, mandatory/preferred experience, salary/visa evidence, master CV generation, tailored packages, daily reports, and ZIP validation.
- `linkedin/services/scraper_service.py` — imports project packages from the resolved repository root and applies central profile/search configuration at scrape startup; retains the existing Selenium collection path, with Selenium loaded only when a live scrape starts so deterministic rules can be tested without Chrome.
- `linkedin/services/scraper_config.json` — retains scraper behavior/blocklists/pacing while role aliases and search queries are now loaded centrally; adds explicit blocked phrases for verifiably closed/filled vacancies and clearly non-vacancy posts.
- `linkedin/services/international_job_processor.py` — reads the dated scraper JSON and creates local packages/reports without editing the source JSON or sending email.
- `linkedin/linkedin_fastapi.py` — loads `.env` where available, retains existing routes, and protects the new pipeline endpoints with the API-key/loopback rule.
- `linkedin/runners/run_scraper.py` — attaches to an existing Chrome remote-debug session and supports optional post-scrape packaging.
- `linkedin/bat_file/start_linkedin_fastapi.bat` and `.sh` — launcher settings; the Windows launcher resolves the repository root relative to itself and allows explicit overrides.
- `linkedin/runners/LinkedIn_JobBot_Master_Orchestrator_FIXED_n8n.json` — replaced with the new inactive three-profile local-generation chain.
- `pyproject.toml`, `pytest.ini`, `.env.example`, root `README.md`, `linkedin/README.md`, and `job_profile/international/README.md` — dependencies, test discovery, configuration examples and run documentation.

## D. New files and generated deliverables

- `linkedin/runners/LinkedIn_JobBot_Master_Orchestrator_Legacy_4_Role_ChatGPT.json` — preserved legacy workflow, renamed and marked inactive.
- `UPGRADE_REPORT.md` — this implementation and verification report.
- `job_profile/international/master_cvs/` — three master CVs in Markdown, PDF and DOCX:
  - `md_irsad_cv_python_fintech.md`, `.pdf`, `.docx`
  - `md_irsad_cv_aws_financial_data.md`, `.pdf`, `.docx`
  - `md_irsad_cv_ai_automation.md`, `.pdf`, `.docx`

Each generated master CV rendered to one page in both PDF and DOCX in the local validation environment. All three were rendered to images and visually inspected for clipping, overlap, legibility, and missing sections.

## E. Legacy role mapping

The legacy folders and historical files were not bulk-renamed or moved. Central mapping now routes:

- `pythondeveloper` → `python_fintech_trading`
- `dataengineer` and `awsdataengineer` → `aws_financial_data`
- `aiengineer` → `ai_automation_genai`

The migration helper produces a manifest and does not destructively move user data.

## F. Three active career profiles

1. `python_fintech_trading` — Python Backend Engineer – FinTech & Trading Systems; 40% search allocation.
2. `aws_financial_data` — AWS Data Engineer – Financial Data Platforms; 35% allocation.
3. `ai_automation_genai` — AI Automation Engineer – GenAI Backend Integration; 25% allocation.

The AI CV describes prompt-driven automation, LLM API integration, and RAG concepts as exposure. It does not claim advanced model training, fine-tuning, production RAG architecture, MLOps, or vector-database architecture. HCLTech/MOTOR remains freelance client work, and ALGOAGENTX remains an independent project.

## G. Master CV locations and verification

All nine outputs are under `job_profile/international/master_cvs/`. The three profiles have different headlines, summaries, skill emphasis and project ordering. PDFs and DOCXs were each rendered and visually inspected. Each output includes the required professional summary, core expertise, technical skills, professional experience, relevant projects, achievements, education, and additional relevant information.

Unsupported PostgreSQL was removed from candidate skill claims. Search/query terms remain separate from verified candidate capabilities; “Prompt Engineering” and “Agentic Workflows” are search terms, not asserted candidate competencies in the AI CV.

## H. Search configuration and allocation

The central configuration starts with UAE 70% (Dubai and Abu Dhabi), Saudi Arabia 15% (Riyadh), Singapore 10%, and Japan 5% (Tokyo). The default LinkedIn search-query budget is 24. Largest-remainder allocation results in 17 UAE, 4 Saudi, 2 Singapore, and 1 Japan query slots. The current UAE city rotation yields 9 Dubai and 8 Abu Dhabi queries. Profile slots are allocated 10 / 8 / 6 across the three career profiles. These figures are query allocation settings, not guaranteed job availability.

The configuration validates exactly three profile IDs, 40/35/25 profile weights, 100% enabled-location weights, and the 4-year mandatory-experience threshold.

## I. Classification, scoring and filters

- Match weights: technical skills 40%, experience 20%, responsibilities 20%, industry relevance 10%, location/relocation 10%.
- Exactly one best-scoring profile is selected per eligible vacancy.
- A mandatory experience requirement above 4 years is rejected; preferred experience above 4 years is not rejected.
- Missing mandatory experience or location is marked for manual review rather than invented.
- Relocation assistance alone does not imply visa sponsorship.
- Visa output is restricted to the four configured statuses and carries the source evidence line.
- Salary extraction preserves disclosed amount text, currency, period, gross/net wording, and source line; no market estimate or currency conversion is invented.
- The LinkedIn collector retains title/hiring-intent filters, blocked-post/title lists, pagination/scrolling, smart stopping, source URLs and deduplication.

## J–L. CV, document and ZIP generation

The local package generator creates one selected-profile CV package per vacancy. Each generated package includes Markdown, PDF, DOCX, original JD text, recruiter email draft, match explanation, JSON report, and ZIP. It does not send the email or submit applications.

A temporary end-to-end fixture run generated and inspected a package for each of the three career profiles. Each test archive contained all seven expected artifacts, and the reports retained the selected profile and application URL. The automated tests also verify duplicate suppression and daily report generation.

## M–N. Test and regression results

| Check | Result |
|---|---|
| `pytest -q` | **14 passed** |
| `python -m pytest -q` | **14 passed** |
| `python -m compileall -q .` | Passed |
| `python -m linkedin.runners.run_scraper --mode easy` | Passed safe no-browser path; reports Easy Apply is not implemented |
| `python -m job_profile.international.cli --help` | Passed |
| All three representative JD classifications | Passed |
| LinkedIn scraper rule/config tests without browser | Passed; roles, job-seeker/closed/fake-post filters, experience extraction and canonical URL dedupe checked |
| All three vacancy package generation paths | Passed; seven artifacts per ZIP verified |
| Three master CV PDF/DOCX builds | Passed; one page each in this environment |
| FastAPI module import | Passed |
| FastAPI `GET /health` via TestClient | HTTP 200 |
| Protected API route without API key from TestClient | HTTP 403, as expected for a non-loopback test client with no key configured |
| Primary n8n JSON parse/static inspection | Passed; six nodes, inactive, no send-email/application/ChatGPT node |

## O. Remaining blockers and limitations

1. **Python runtime mismatch:** the project declares Python `>=3.12,<3.13`; this sandbox ran Python 3.13.5. The local tests passed on 3.13, but the required clean install and final runtime check must still be run on Python 3.12.
2. **Live LinkedIn scrape not executed:** Selenium is declared by the project but is not installed in this sandbox. No logged-in Chrome/LinkedIn remote-debug session is available. The actual browser collection loop, pagination against LinkedIn, and live search results therefore remain unverified here.
3. **Live n8n run not executed:** n8n/Docker are not available in this sandbox. The primary workflow JSON was parsed and statically checked, but it remains inactive until the host URL/API key are configured and it is tested in the user's n8n instance.
4. **Naukri/NaukriGulf legacy bots:** these are separate legacy scrapers and were not upgraded into the new international LinkedIn pipeline. Their imports reference absent project modules such as `utils.*` and `linkedin_job_bot.*`; their browser automation was not tested and they must not be assumed operational from this upgrade.
5. **External credentials/services:** the real `.env` was intentionally excluded from the deliverable. Configure local secrets from `.env.example` before connecting n8n or any external integration. No real emails or job applications were sent.

## P. Run instructions

### 1. Install and test on the supported runtime

Use Python 3.12, then from the repository root:

```bash
poetry env use 3.12
poetry install --with dev --no-root
python -m pytest -q
python -m compileall -q job_profile linkedin
```

### 2. Generate master CVs or process a JD manually

```bash
python -m job_profile.international.cli masters
python -m job_profile.international.cli package path/to/job_description.txt --title "Python Backend Engineer" --company "Example Company" --url "https://example.com/jobs/123"
python -m job_profile.international.cli daily path/to/scraped_jobs.json
```

### 3. Run the LinkedIn collector and post-scrape packaging

Sign in to LinkedIn in Chrome started with remote debugging on port 9222. Start the FastAPI service using `linkedin/bat_file/start_linkedin_fastapi.bat` (Windows) or `linkedin/bat_file/start_linkedin_fastapi.sh` (Ubuntu). The default bind is loopback-only. For Dockerized n8n, configure a strong `JOBBOTS_API_KEY` on the API host and n8n, set `JOBBOTS_FASTAPI_BASE_URL` to the host-reachable URL, and only then bind the API to a host-reachable interface using `LINKEDIN_API_HOST=0.0.0.0` with a restricted private firewall. Do not expose this API publicly.

Alternatively, with the browser session already available:

```bash
python -m linkedin.runners.run_scraper --mode feed --package-after-scrape
```

Or package an existing scraper date:

```bash
python -m linkedin.services.international_job_processor --date YYYY-MM-DD
```

The default primary n8n workflow is imported inactive. Verify the API URL/key and test it manually before activating the schedule. It only scrapes and creates local CV/email-draft packages; it does not send email or apply for jobs.

### 4. Output location

Master CVs: `job_profile/international/master_cvs/`

Dated job packages and reports: `job_profile/international/output/YYYY-MM-DD/`

**Acceptance conclusion:** the local international configuration, deterministic classification, CV generation, package outputs, and automated regression tests are implemented and verified in this sandbox. Live external browser/n8n validation and the unrelated legacy scraper dependencies remain outstanding; therefore the truthful final status is **PARTIALLY COMPLETED**, not “COMPLETED AND VERIFIED”.
