# JobBots Restoration Report — Four-Role ChatGPT Workflow

**Report date:** 28 November 2026  
**Scope:** Restore the existing ChatGPT-led job grouping and CV-generation workflow. This is a targeted rollback of the local three-profile/international CV generator, not a replacement application.

## 1. Restored operating model

The primary workflow is again:

1. Existing LinkedIn scraper collects posts and writes the daily JSON.
2. Existing ChatGPT Job Grouping Project receives the daily JSON and the local grouping master prompt through the existing Selenium automation.
3. ChatGPT classifies complete job descriptions and returns one grouped-JD ZIP.
4. The existing ZIP downloader imports non-empty role groups into the dated company folder.
5. Existing ChatGPT CV Projects generate the designed PDF/DOCX/Markdown CV and recruiter reply package for each role.
6. Existing CV ZIP downloader imports the generated files.
7. Existing email sender sends application emails, now protected by the 30-day cross-role history guard.

The primary n8n workflow continues to call the same scraper, grouping, grouping-download, CV-generation, CV-download, and email-sender endpoints. Selenium browser interaction logic was not rewritten.

## 2. Four canonical job groups

| Role folder | Scope |
|---|---|
| `pythondeveloper` | General Python backend, APIs, software development and Python automation |
| `dataengineer` | All data engineering, including AWS, Azure, GCP and multi-cloud; former AWS Data Engineer category merged here |
| `aiengineer` | AI/ML, GenAI, LLM applications and AI automation |
| `fintech_algotrading` | FinTech software, Python trading systems, AlgoTrading, broker APIs, market data and execution automation |

The ChatGPT grouping prompt requires exactly one best-fit group per vacancy. It excludes unrelated vacancies instead of creating an `others` folder. AWS Data Engineer is not a separate role.

## 3. Market-mode switch

The actual configuration file in the supplied project is:

`linkedin/services/scraper_config.json`

There is no `jobbot_config.json` in the supplied archive. The configuration now contains:

```json
"job_market_mode": "INTERNATIONAL_ONLY"
```

Supported values:

- `INTERNATIONAL_ONLY`: ChatGPT excludes India-based jobs and jobs whose location cannot be confirmed as outside India. Excluded descriptions/contact details are not written to the grouped JD files or exposed to the later CV-generation stage.
- `ALL_MARKETS`: ChatGPT includes India and international vacancies.

The scraper still collects across the configured locations; the grouping prompt applies the market filter before role grouping. This allows one scrape to be grouped in either mode. Change the value before the ChatGPT grouping step. The grouping CLI also supports `--market-mode` for a one-run override.

The grouping prompt asks ChatGPT to use the newest model selected/available in the Project. The Selenium script does not alter the ChatGPT model selector. Confirm the desired model in the ChatGPT Project UI before starting a run; a prompt cannot grant model access beyond the account's available options.

## 4. Scraper search configuration

`linkedin/services/scraper_config.json` now has 43 location-aware search strings and exactly four `target_roles` entries. Trading-related search coverage includes Algorithmic Trading Developer, Algo Trading Developer, Python Trading Developer, Trading Systems Engineer, Trading Platform Developer, Broker API Developer, Brokerage API Developer, Execution Systems Developer, Trading Automation Engineer, FinTech Python Developer, Financial Software Engineer and related titles.

The Data Engineer role aliases include AWS, Azure, GCP, cloud data, ETL, PySpark, Snowflake and Databricks terms. The original scraper implementation and its pagination/scrolling/deduplication logic were retained. The configured mandatory experience limit remains four years; the scraper does not pre-empt the full-JD ChatGPT eligibility decision.

## 5. Daily output folder contract

The grouping ZIP is internally dated with an underscore root, then the existing downloader imports it using a hyphenated date folder:

```text
job_profile/
└── specific/
    └── company/
        └── 2026-11-28/
            ├── pythondeveloper/
            ├── dataengineer/
            ├── aiengineer/
            └── fintech_algotrading/
```

Only non-empty role folders are emitted. The CV generator, CV downloader and email sender use the same four folder names.

## 6. Existing CV generation restored

The local `job_profile/international` three-profile CV engine, its local workflow package, the corresponding scraper packager and its tests were removed from the active project copy. The existing ChatGPT Projects and visually designed CV-generation process remain the CV-generation engine.

Project mapping:

- Python Developer: existing Python Project.
- Data Engineer: existing Data Engineer Project; it now handles AWS/Azure/GCP.
- AI Engineer: existing AI Project.
- FinTech & AlgoTrading: the former AWS Data Engineer Project URL slot is reused.

Before the first FinTech CV run, rename that former AWS Project to FinTech & AlgoTrading and replace its old AWS-specific Project Sources/instructions with the updated `job_profile/specific/chatgpt_cv_context.zip`. Refresh the candidate context/master prompt in the other CV Projects too if their uploaded Project Sources are older than this package. The CV automation itself still uploads only the current role JD and uses the Project's saved Sources.

The `job_profile/specific/master_prompt.txt` role contract now recognizes the four slugs, merges AWS/Azure/GCP into Data Engineer, and defines FinTech/AlgoTrading as software engineering rather than professional quant/trading experience. The canonical candidate profile remains the source of truth.

## 7. 30-day recruiter cross-role email guard

The existing sender now stores confirmed sends in:

`job_profile/specific/company/email_send_history.json`

Rules:

- A recent send to the same recruiter email for a different role blocks a new-role send for 30 days, unless there is also a recorded same-role send within that window.
- A same-role repeat is allowed.
- Email matching is case-insensitive.
- Recipients are de-duplicated case-insensitively within one run.
- Only SMTP-confirmed sends are recorded. Drafts and failed sends are not recorded.
- History is written immediately after each successful send. If the history cannot be saved after an email is sent, the sender stops rather than continuing without protection.
- Malformed history fails closed and requires repair before more sends.

The supplied archive contained explicit successful-send entries in the dated FastAPI email-sender logs. The initial JSON was seeded from those records: **292 confirmed send records across 273 unique recipient email addresses**, from 30 October through 12 November 2026. Former `awsdataengineer` sends were normalized to `dataengineer`.

**History limitation:** the latest email-sender log in the supplied archive is dated 12 November 2026. The archive contains no later email-sender logs through 28 November. Any emails sent from 13–28 November outside the archived logs are not represented in the seed JSON. Add those confirmed sends before the first live sending run if they exist. The file is ignored by source control and should be kept private.

## 8. Files changed/added/removed

The restoration changed 18 existing files, added 4 files and removed 19 files from the original archive snapshot.

Key changed files:

- `linkedin/services/scraper_config.json`
- `linkedin/services/scraper_service.py`
- `linkedin/services/chatgpt_job_grouping_master_prompt.md`
- `linkedin/services/chatgpt_job_grouping.py`
- `linkedin/services/chatgpt_job_grouping_zip_downloader.py`
- `linkedin/services/chatgpt_cvs_generator.py`
- `linkedin/services/chatgpt_cv_zip_downloader.py`
- `linkedin/services/manual_email_sender.py`
- `linkedin/linkedin_fastapi.py`
- `linkedin/services/copy_group_role_specific_data.py`
- LinkedIn connection/message role maps
- `job_profile/specific/master_prompt.txt`
- `job_profile/specific/md_irsad.md`
- `job_profile/specific/chatgpt_cv_context.zip`
- `README.md` and role/project documentation

Added:

- `job_profile/specific/company/email_send_history.json`
- `tests/test_email_send_history.py`
- `tests/test_four_role_contract.py`

Removed from the active project:

- `job_profile/international/` and its three-profile CV templates/config/workflow
- `linkedin/services/international_job_processor.py`
- `tests/test_international_workflow.py`

The original `.env` with private credentials was not copied into the deliverable ZIP. `.env.example` is retained; restore your private environment values locally and do not share them.

## 9. Validation results

| Check | Result |
|---|---|
| Four-role config and trading search terms | Passed |
| Grouping prompt market modes and role contract | Passed |
| Email guard behavior and persistence | Passed |
| Seeded historical email JSON | Passed |
| Python compilation (`linkedin` and `tests`) | Passed |
| FastAPI import and route registration | Passed |
| FastAPI `GET /health` | HTTP 200 |
| Local package content and context ZIP consistency | Passed |
| Live LinkedIn scrape / ChatGPT UI send / CV ZIP browser download | Not run in this environment |
| Live SMTP delivery | Not run; no email was sent during testing |

The test suite passed **12/12**. The execution environment does not have Selenium/Chrome with your authenticated LinkedIn and ChatGPT browser session, so the live browser steps must still be verified on your machine. The API health test does not establish live scraping or ChatGPT availability.

## 10. First-run checklist

1. Extract this project separately and keep the original project as a backup.
2. Restore your private `.env` values from your secure local copy; never copy them into a shared ZIP.
3. Check `job_market_mode` in `linkedin/services/scraper_config.json`.
4. Set the latest model available to your account in the ChatGPT Job Grouping Project UI.
5. Refresh the candidate context Sources in the four CV Projects; rename/re-source the former AWS Project for FinTech & AlgoTrading.
6. Review the seeded `email_send_history.json` and add any confirmed sends from 13–28 November 2026 that are missing from the archived logs.
7. Run one manual scrape → grouping → grouping ZIP download → CV generation → CV ZIP download test. Review the generated CVs before enabling the daily n8n workflow or email sending.

**Status: PARTIALLY COMPLETED — old ChatGPT-led workflow restored and offline checks passed; live authenticated browser and SMTP runs remain unverified.**
