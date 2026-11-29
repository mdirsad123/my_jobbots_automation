# Four ChatGPT CV Projects — Current JobBots Role Mapping

The local submission/download scripts work with these four role slugs:

| Role slug | ChatGPT Project |
|---|---|
| `pythondeveloper` | Existing Python Developer Project |
| `dataengineer` | Existing Data Engineer Project (now includes AWS, Azure and GCP) |
| `aiengineer` | Existing AI Engineer Project |
| `fintech_algotrading` | Former AWS Data Engineer Project, repurposed for FinTech & AlgoTrading |

The existing AWS Data Engineer Project URL is re-used for `fintech_algotrading`; this avoids inventing a new Project URL or changing the Selenium workflow. **Before running the new FinTech role for the first time, rename that Project in ChatGPT and replace its old AWS-specific Project Sources/instructions with the updated `chatgpt_cv_context.zip` and the FinTech/AlgoTrading instructions.**

The grouping workflow produces `job_profile/specific/company/YYYY-MM-DD/<role>/`. The CV submission, CV ZIP downloader, email sender, and LinkedIn outreach role lists now use the same four role slugs.


## Grouping mode

The grouping Project uses `linkedin/services/chatgpt_job_grouping_master_prompt.md`. Set `job_market_mode` in `linkedin/services/scraper_config.json` to `INTERNATIONAL_ONLY` to exclude India-based and unconfirmed locations, or `ALL_MARKETS` to include India and overseas jobs. The mode is inserted into the submitted ChatGPT prompt automatically.

## Daily package folders

The grouped JD ZIP is extracted to `job_profile/specific/company/YYYY-MM-DD/`, with the four role folders directly below the date. The date format uses hyphens in the local folder name.

## Model selection note

The existing browser automation does not modify ChatGPT's model selector. It submits the request to the current Project and instructs ChatGPT to use the newest model selected/available there. Confirm the model in the ChatGPT Project UI before running; a prompt cannot change account model access or bypass plan limits.
