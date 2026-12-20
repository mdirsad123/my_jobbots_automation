# Interview Preparation Guide: Python Developer / Data Engineer (Contract)

## 1. Target Role & Match Overview

The postings in this group are short recruiter posts for a contract Python Developer / Data Engineer role, onsite in the United States, listed beside a sibling QA Automation (Python) opening. Because the written requirements are thin, expect the interview to test the defaults of the role: core Python, SQL, ETL design, cloud data services, testing discipline, and how you handle production problems. The QA sibling role is a hint that clean, tested Python code will matter.

**Where you match strongly**
- Python for data processing and backend APIs (Flask, FastAPI, Pandas, PySpark).
- AWS ETL: Glue/PySpark, Step Functions, Lambda, S3, SQS, DynamoDB, Redshift, CloudWatch.
- Incremental loads, schema mapping, data validation, monitoring and error handling.
- SQL and MySQL optimization (stored procedures, views, indexing, query tuning).
- Python testing tools: Pytest, Unittest, Testcontainers.

**Gaps and open points (be honest about these)**
- Onsite US contract: your profile does not state work authorization or relocation plans. Clarify this with the recruiter before any technical round; never guess or imply status you do not have.
- Common data-engineering tools not in your profile: Airflow, Kafka, Snowflake, dbt, Databricks, and hands-on Azure or GCP. If asked, map them to what you have used (Step Functions for orchestration, SQS for messaging, Redshift for warehousing, Glue for Spark).
- Dedicated QA automation frameworks beyond Pytest/Unittest and basic Selenium usage. Do not present yourself as a QA engineer.

## 2. High-Priority Keyword Map & Gap Analysis

- **Priority 1 (core):** Python, SQL, ETL, data pipelines, PySpark, AWS. Status: strong, backed by two finance-data projects.
- **Priority 2 (supporting):** REST APIs, Pandas, Redshift, Lambda, Step Functions, data validation, Pytest. Status: strong to good.
- **Priority 3 (practical):** Docker, Git, CI/CD, CloudWatch monitoring, incremental processing. Status: good; be ready to describe how you used them, not just name them.
- **Priority 4 (soft):** communication with clients, production support, working onsite with a team. Status: use STAR stories from client work.
- **Gaps:** Airflow, Kafka/streaming, Snowflake/dbt, Azure/GCP, formal QA frameworks, US work logistics.

**Honest gap answer template:** I have not used Airflow in production. The orchestration problems it solves, such as dependencies, retries and failure alerts, I handled with AWS Step Functions and Lambda. The concepts transfer directly, and I have been reading the Airflow DAG and operator model so I can ramp up quickly.

**Small proof-of-concept plan for gaps (1–2 weekends each):**
- Rebuild a small Glue-style job as an Airflow DAG in Docker with a retry and an SLA alert.
- Load a sample dataset into a free-tier Snowflake account and write two dbt models with tests.
- Write a Pytest suite with Testcontainers for a MySQL-backed API to show test automation depth.

## 3. Introduction Templates

**60-second version**

I am a Data Engineer and Python Developer with over three years of experience. For the past two years I have worked on AWS finance-data projects: I built Glue and PySpark ETL pipelines for invoices, remittances and credit memos, processing about 30GB of data daily, orchestrated with Step Functions and Lambda on an S3 data lake. Adding monitoring and error handling there reduced downtime by 40%. I also migrated a legacy document workflow to a serverless Lambda, SQS and S3 design, which cut manual effort by 80%. Before that I built Flask REST APIs on MySQL and tuned queries with stored procedures and indexing. I enjoy building reliable, well-tested Python pipelines.

**2-minute version**

Start with the 60-second version, then add:
- How the finance pipeline works end to end: source files land in S3, Glue jobs apply schema mapping and incremental loads using job bookmarks, data-quality checks run, and Step Functions coordinates the steps with Lambda; results go to the curated layer and Redshift.
- How you handle failures: CloudWatch monitoring, SES email alerts and Teams notifications, plus error-handling branches.
- The serverless document project: events through SQS trigger Lambda, data is enriched from DynamoDB and Oracle ORDS APIs, and PDF/CSV outputs are generated with naming and reprint rules.
- Backend depth: authentication, OTP login, workflow modules and MySQL optimization from your earlier role.
- Close: I am looking for a role where I can keep building Python data pipelines and improve their reliability and test coverage.

## 4. Project Deep Dives

### Finance data pipeline (Glue/PySpark, ~30GB+ daily)

**Q: Walk me through the architecture.**
A: Raw finance files arrive in S3. A Step Functions state machine starts Glue PySpark jobs that apply schema mapping, transformations and data-quality checks. Glue job bookmarks give incremental processing so only new data is read. Lambda handles small control steps. S3 acts as the data-lake layer, and curated output feeds Redshift. CloudWatch, SES and Teams notifications cover alerts.

**Q: How did you reduce downtime by 40%?**
A: By making failures visible and recoverable: CloudWatch monitoring on job states, SES and Teams alerts so issues were seen quickly, and error handling so a failed step could be diagnosed and rerun instead of breaking the whole run. Speak only to what you actually changed and measured.

**Q: What do Glue job bookmarks do, and what are their limits?**
A: Bookmarks store state about what a job already processed, so reruns pick up only new S3 objects or new rows. Limits: they depend on the source type, they need the job and transformation contexts set correctly, and if you reprocess history you must reset or pause them deliberately.

**Q: How do you handle schema changes?**
A: Keep an explicit mapping from source columns to target schema, validate incoming columns and types before transforming, and fail loudly with an alert when a required column is missing rather than loading bad data silently.

### Serverless document automation (Lambda/SQS/S3, 80% less manual effort)

**Q: Why SQS between steps?**
A: It decouples producers from Lambda consumers, absorbs bursts, and allows retries. In general you tune the visibility timeout above the Lambda timeout and use a dead-letter queue for messages that keep failing.

**Q: How did you make outputs audit-friendly?**
A: Consistent naming conventions, structured S3 storage of generated PDF/CSV files, and reprint logic so a document can be regenerated without manual work.

**Q: How do you avoid duplicate documents if a message is delivered twice?**
A: SQS standard queues are at-least-once, so the processing must be idempotent: derive a deterministic output key from the document identifier and check for an existing record before writing. Present this as how you would design it unless you can describe exactly what you implemented.

### Business application platform (Flask/MySQL)

**Q: Give an example of MySQL optimization.**
A: I moved repeated logic into stored procedures and views, added indexes on columns used in joins and filters, and rewrote slow queries after checking their execution plans with EXPLAIN.

**Q: How was authentication built?**
A: OTP-based login and password-reset flows in the Flask API, with the React front end calling the endpoints. Be ready to discuss token expiry, rate limiting OTP requests, and hashing passwords.

## 5. Technical Fundamentals & Advanced Q&A

**Python**
- *Generators vs lists:* generators yield items lazily, so large files can be processed in constant memory.
- *The GIL:* only one thread runs Python bytecode at a time; use multiprocessing or Spark for CPU-heavy work and threads or asyncio for I/O-bound calls such as APIs.
- *Decorators:* wrap a function to add behaviour such as retries, timing or logging without changing its body.
- *Context managers:* guarantee cleanup of files, DB connections and locks with a with block.

**PySpark**
- *Narrow vs wide transformations:* filter and select stay within partitions; groupBy and join cause a shuffle, which is the main cost.
- *Broadcast join:* send a small dimension table to every executor to avoid shuffling the large table.
- *Data skew:* one key holds most rows, so one task runs far longer; fix with salting, broadcast joins, or splitting hot keys.
- *Partitioning output:* write Parquet partitioned by date so downstream queries in Athena or Spark can prune files.
- *Pandas vs PySpark:* Pandas for data that fits in one machine's memory; PySpark when volume needs distributed processing.

**AWS**
- *Lambda limits:* 15-minute maximum runtime and configurable memory; long or heavy jobs belong in Glue or ECS.
- *Step Functions:* use Retry with backoff for transient errors and Catch to route failures to an alert step.
- *Redshift:* distribution keys control how rows spread across nodes for joins; sort keys speed range filters; COPY from S3 is the efficient bulk load.
- *Athena:* serverless SQL on S3; cost depends on data scanned, so use Parquet and partitions.
- *IAM:* least privilege per job role; no long-lived keys in code.

**SQL**
- *WHERE vs HAVING:* WHERE filters rows before grouping, HAVING filters groups after.
- *Window functions:* ROW_NUMBER, RANK, LAG and running SUM without collapsing rows.
- *Index trade-off:* faster reads, slower writes and more storage.

**Testing (relevant to the QA sibling role)**
- Unit-test transformation functions with small DataFrames, use fixtures for setup, and use Testcontainers to run integration tests against a real MySQL instance in Docker.

## 6. Production Troubleshooting Scenarios

**Scenario: a nightly Glue job fails after a source system adds a column.**
I would read the CloudWatch logs to confirm the failing step, compare the incoming schema with the mapping, and decide whether the new column is needed. If not, the mapping ignores it; if it is, I update the mapping and target table. Then I rerun only the affected partition and add a schema check that alerts before the transform step.

**Scenario: duplicates appear in the target after a rerun.**
Check whether bookmarks were reset or the load appends without a key. Fix by making the load idempotent: overwrite the affected partition or merge on a business key, and add a uniqueness check to data-quality rules.

**Scenario: Lambda functions start timing out.**
Look at duration and memory metrics, check whether a downstream API slowed down, and confirm batch size. Options: increase memory (which also adds CPU), reduce batch size, add timeouts and retries on API calls, or move heavy work to Glue.

**Scenario: an API endpoint backed by MySQL becomes slow.**
Run EXPLAIN on the query, look for full table scans, add or adjust indexes, avoid functions on indexed columns in WHERE clauses, and paginate large result sets.

**Scenario: an external REST API returns intermittent errors.**
Retry with exponential backoff for 5xx and throttling responses, do not retry on 4xx validation errors, log the request identifier, and alert if failures exceed a threshold.

## 7. System Design

**Design a daily batch pipeline for finance transactions.**
- *Ingest:* files land in an S3 raw zone partitioned by date.
- *Process:* a Glue PySpark job validates schema, deduplicates on a business key, applies transformations, and writes Parquet to a curated zone.
- *Orchestrate:* Step Functions runs validate, transform, load and notify steps with Retry and Catch.
- *Serve:* load curated data into Redshift with COPY; Athena for ad-hoc queries.
- *Observe:* CloudWatch metrics and alarms, row-count reconciliation between stages, email or chat alerts.
- *Reliability:* idempotent partition overwrites, reprocessing by date, IAM least privilege, encryption at rest.
- *Cost:* right-size Glue workers, use Parquet and partition pruning, lifecycle rules for old raw data.

**Design an event-driven document generator.** S3 or an upstream event puts a message on SQS; Lambda consumes it, enriches data from DynamoDB and an external API, renders the PDF/CSV, writes it to S3 with a deterministic key, and records status in DynamoDB. A dead-letter queue catches poison messages and an alarm watches its depth.

If asked how you would do this with Airflow or Kafka, say honestly that you have used the AWS equivalents and explain the mapping.

## 8. Coding Frameworks

**Approach:** restate the problem, confirm input and edge cases, write a simple correct solution, then discuss complexity and improvements.

**Python: keep the latest record per key**
~~~python
def latest_by_key(records):
    latest = {}
    for rec in records:
        key = rec['invoice_id']
        if key not in latest or rec['updated_at'] > latest[key]['updated_at']:
            latest[key] = rec
    return list(latest.values())
~~~

**SQL: deduplicate with a window function**
~~~sql
SELECT *
FROM (
  SELECT t.*,
         ROW_NUMBER() OVER (PARTITION BY invoice_id ORDER BY updated_at DESC) AS rn
  FROM invoices t
) x
WHERE rn = 1;
~~~

**PySpark: incremental filter and partitioned write**
~~~python
from pyspark.sql import functions as F

def transform(df, last_run_ts):
    return (df.filter(F.col('updated_at') > F.lit(last_run_ts))
              .withColumn('load_date', F.to_date('updated_at'))
              .dropDuplicates(['invoice_id', 'updated_at']))

# transform(raw_df, ts).write.mode('overwrite').partitionBy('load_date').parquet(target_path)
~~~

**Pytest: test a transformation**
~~~python
import pytest

@pytest.fixture
def records():
    return [
        {'invoice_id': 1, 'updated_at': '2026-01-01'},
        {'invoice_id': 1, 'updated_at': '2026-01-02'},
    ]

def test_latest_by_key_keeps_newest(records):
    result = latest_by_key(records)
    assert len(result) == 1
    assert result[0]['updated_at'] == '2026-01-02'
~~~

**Retry with backoff for API calls**
~~~python
import time

def with_retry(func, attempts=3, base_delay=1):
    for i in range(attempts):
        try:
            return func()
        except ConnectionError:
            if i == attempts - 1:
                raise
            time.sleep(base_delay * 2 ** i)
~~~

## 9. STAR Behavioral Questions

Use only real details from your projects; the structure below shows where they go.

**Tell me about improving a system's reliability.**
- S: A finance-data pipeline processing about 30GB+ daily had downtime that was hard to diagnose.
- T: Make failures visible and recoverable.
- A: I added CloudWatch monitoring, SES alerts, Teams notifications and error handling around the Glue and Step Functions steps.
- R: Downtime fell by 40%.

**Tell me about automating a manual process.**
- S: A legacy document workflow needed manual handling of invoices, bills, statements and credit memos.
- T: Migrate it to an automated serverless design.
- A: I built Lambda, SQS and S3 workflows, integrated Oracle ORDS APIs and DynamoDB enrichment, and added templates, naming conventions and reprint logic.
- R: Manual document-processing effort dropped by 80%.

**Tell me about a performance problem you solved.** Use the MySQL optimization work: stored procedures, views, indexing and query rewrites. Describe the slow query, how you found it, and what changed; do not invent a speed-up figure you did not measure.

**Tell me about a time you learned a tool quickly.** Pick a real example from moving from Flask/MySQL work into AWS Glue and PySpark, and explain how you got productive.

**How do you handle unclear requirements from a client?** Explain how you confirm field mappings and expected outputs with sample data before building, and how you document assumptions.

## 10. Final Revision Checklist

- Confirm with the recruiter: onsite location, contract length and type, work authorization and relocation questions. Answer them truthfully.
- Rehearse the 60-second and 2-minute introductions aloud.
- Be able to draw the finance pipeline and the document workflow on a whiteboard in under three minutes each.
- Know your three numbers and which project each belongs to: ~30GB+ daily and 40% less downtime (finance pipeline), 80% less manual effort (document automation).
- Revise: Glue bookmarks, Spark shuffle, skew and broadcast joins, Step Functions Retry and Catch, SQS visibility timeout and DLQ, Lambda limits, Redshift keys, Athena partitioning.
- Practise SQL window functions, GROUP BY with HAVING, and joins on paper.
- Practise writing a Pytest test with a fixture, since the role sits next to a QA automation opening.
- Prepare honest answers for Airflow, Kafka, Snowflake, dbt and Azure/GCP gaps, each with the AWS tool you used instead.
- Prepare two questions for the interviewer: what the current data stack and orchestration tool are, and how testing and code review work on the team.
