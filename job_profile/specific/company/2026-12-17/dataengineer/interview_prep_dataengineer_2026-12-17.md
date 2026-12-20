# Data Engineer Interview Guide

Focus: PySpark, Python, SQL, ETL/ELT, Databricks Lakehouse, orchestration and production support.

## 1. Target Role and Match Overview

This guide is based on one posting: a remote Azure Databricks data engineer contract of 9-10 months, centred on PySpark. PySpark is the only skill it formally marks as required.

**Estimated match: about 50%.** This is a judgement based on the keyword map below, not the output of an ATS tool. The processing skills match well. The platform, Azure Databricks, does not appear in your profile.

**Points to settle before the interview**

- **Experience:** the description asks for 3-5 years, but a separate field says 10 years. You have 3+ years in total. Ask which figure applies.
- **Data engineering tenure:** your data engineering role started in February 2025. The earlier role was software development with substantial MySQL and API work. Say this clearly if asked.
- **Eligibility:** the posting asks for visa status and limits C2C to H1B. Confirm that you are eligible before investing time, and answer factually.

## 2. High-Priority Keyword Map and Gap Analysis

**Strong matches**

- PySpark, Python and SQL
- ETL pipelines, ingestion and transformation
- Incremental processing and schema mapping
- Data-quality validation
- Workflow orchestration with Step Functions and Lambda
- Monitoring, alerting and production issue handling

**Partial matches**

- **Performance tuning:** your verified tuning work is on MySQL, not Spark.
- **CI/CD:** listed as a skill, but no project describes a pipeline you built.
- **Layered data architecture:** you used S3 as a data-lake layer, but the profile does not describe Bronze, Silver and Gold layers.
- **Access control:** IAM is a listed skill. Unity Catalog and Databricks RBAC are not.
- **AI agents:** you have LLM APIs, prompt automation and RAG concepts, but no Genie or agent delivery.

**Missing**

- Azure and Azure Databricks
- Delta Lake and Lakehouse workloads
- Unity Catalog
- Databricks Asset Bundles
- Genie, semantic models and Lakebase PostgreSQL
- Terraform / Infrastructure as Code

**Responsibilities not yet represented:** Delta table optimization, catalog governance and lineage, and release promotion across Dev, QA/UAT and Production.

**How to answer a gap question**

> I have not used Databricks in a client project. My PySpark work has been on AWS Glue, so DataFrame transformations, incremental loads and data-quality checks are familiar. What is new to me is the platform layer: Delta Lake, Unity Catalog and bundle deployment. I can explain how I understand those, and I will be clear about where my knowledge is conceptual.

**A proof of concept to build before interviewing**

1. Generate synthetic invoice files and load them into a Bronze Delta table.
2. Clean and deduplicate them into Silver with `MERGE`.
3. Build one Gold table, such as daily invoice totals.
4. Schedule the steps as a dependent job.
5. Deploy the job with an Asset Bundle to a development target.
6. Check which governance features your workspace offers, then practise grants and view lineage.

Describe this as a personal learning project, and only once you have built it.

## 3. Introduction Templates

### 60 seconds

> I am a data engineer and Python developer with 3+ years of experience. Since February 2025 I have worked on finance data workflows on AWS, mainly with Python, PySpark, Glue, Lambda and Step Functions. One pipeline processed approximately 30GB or more of data a day, covering invoices, remittances and credit memos. I worked on schema mapping, incremental loads, data quality and monitoring. Before that I was a software developer building Flask APIs and optimizing MySQL. I am now looking for a role where I can go deeper into PySpark and lakehouse engineering.

### 2 minutes

> I started in September 2023 as a software developer. I built Python REST APIs with Flask and MySQL, worked on React interfaces, and optimized the database with stored procedures, views, functions and indexing. That gave me a solid base in SQL and in supporting applications in production.
>
> In February 2025 I moved into data engineering. My first project was an AWS finance-data pipeline. I developed Glue and PySpark ETL for approximately 30GB or more of daily data, with schema mapping, incremental loads, bookmarks and data-quality workflows. Step Functions and Lambda handled orchestration, and S3 was the data-lake layer. I also added CloudWatch monitoring, alerts and error handling, and downtime was reduced by 40%.
>
> Since May 2025 I have worked on replacing a legacy document system with a serverless AWS workflow using Lambda, SQS, S3 and DynamoDB. It reduced manual document-processing effort by 80%.
>
> My cloud background is AWS, so Azure Databricks would be a platform change for me. The PySpark, SQL and pipeline design skills carry over, and I am preparing for the Databricks-specific parts.

Only say the final clause if you are actually preparing.

## 4. Project Deep Dives

### Project A: AWS finance data pipeline

**Verified facts:** Glue/PySpark ETL, approximately 30GB+ daily, schema mapping, incremental loads, bookmarks, data-quality workflows, Step Functions and Lambda orchestration, S3 data lake, CloudWatch, SES alerts, Teams notifications, downtime reduced by 40%.

**Q: Walk me through the pipeline.**

> The pipeline processed invoice, remittance and credit-memo data. S3 was the data-lake layer. Glue jobs written in PySpark handled schema mapping and transformation, and Step Functions with Lambda coordinated the stages. Loads were incremental, using bookmarks. CloudWatch, SES and Teams covered monitoring and notifications.

**Q: What does a Glue bookmark do, and what are its limits?**

> A bookmark stores state about data a job has already processed, so the next run can pick up new data. It does not deduplicate business records. If a source resends an invoice in a new file, the bookmark treats the file as new. That is why an incremental design also needs a business key and an idempotent write.

**Q: How was the 40% reduction in downtime measured?**

Prepare this carefully, because it is an obvious follow-up. Recall the baseline, the period compared and who reported the figure. If you do not have the detail, say so instead of inventing a method.

**Q: How would you build this on Databricks?**

> I would land raw files in a Bronze Delta table, validate and deduplicate into Silver, and publish business tables in Gold. Auto Loader could replace file tracking by bookmark, and Databricks jobs could replace Step Functions for dependencies and retries. Unity Catalog would handle permissions and lineage. This is how I would design it, not something I have already delivered.

### Project B: Serverless finance document automation

**Verified facts:** migration from a legacy document workflow, Lambda/SQS/S3, Oracle ORDS APIs, DynamoDB enrichment, conditional PDF/CSV templates, naming conventions, reprint logic, manual effort reduced by 80%.

**Q: Why is a queue useful in this kind of design?**

> A queue separates the arrival of work from its processing. It absorbs bursts, allows retries and can move repeated failures to a dead-letter queue. Standard SQS can deliver a message more than once, so the consumer should be idempotent.

**Q: What makes reprint logic difficult?**

> A reprint must be distinguishable from an accidental duplicate. A sound approach uses a stable document key, records each request and applies clear naming rules so that the output remains traceable.

Add the specific rule your system used, if you can share it.

### Project C: Business application platform

**Verified facts:** Flask APIs, React modules, CRM/CRS/SRC integration, MySQL procedures, views, functions and database-level improvements.

**Q: How do you approach a slow MySQL query?**

> I start with the execution plan and check for full scans, poor join order and large sorts. Then I look at whether filters can use an index, whether the query reads unnecessary columns, and whether a composite index matches the filter and sort order. I measure again after each change, because every index also adds write cost.

## 5. Technical Fundamentals and Advanced Q&A

### PySpark

**Q: What is the difference between a transformation and an action?**

> Transformations such as `select`, `filter` and `join` are lazy and build a plan. Actions such as `count` or a write trigger execution. Laziness lets Spark optimize the whole plan before running it.

**Q: What causes a shuffle?**

> Operations that must bring related rows together across partitions, such as `groupBy`, `distinct`, many joins and `repartition`. A shuffle costs disk, network and serialization, so I filter early, select only needed columns and broadcast small tables where it is safe.

**Q: How do you detect and fix data skew?**

> In the Spark UI, skew shows up as a few tasks that run much longer or read much more data than the median. I would check the key distribution first. Options include handling null or dominant keys separately, broadcasting the smaller table, relying on Adaptive Query Execution for skewed joins, or salting the key.

**Q: `repartition` or `coalesce`?**

> `repartition` does a full shuffle and can increase or decrease partitions evenly. `coalesce` normally reduces partitions without a full shuffle, but the result can be uneven.

**Q: Why avoid Python UDFs when possible?**

> Data has to move between the JVM and Python, and Spark cannot optimize inside the function. I prefer built-in functions, then a pandas UDF if custom logic is needed.

**Q: When does caching help?**

> When the same expensive DataFrame is reused several times and fits reasonably in available storage. Caching something used once only adds overhead.

### Delta Lake and Databricks

Your profile contains no Databricks work, so present these answers as knowledge.

**Q: What does Delta Lake add to Parquet?**

> A transaction log. It provides ACID transactions, schema enforcement, controlled schema evolution, time travel and operations such as `MERGE`, `UPDATE` and `DELETE`.

**Q: Explain Bronze, Silver and Gold.**

> Bronze keeps raw data close to the source with ingestion metadata. Silver holds validated, deduplicated and conformed data. Gold holds business-level tables for reporting. The benefit is that I can rebuild later layers from Bronze when logic changes.

**Q: What do `OPTIMIZE` and `VACUUM` do?**

> `OPTIMIZE` compacts small files so reads are more efficient. `VACUUM` deletes unreferenced files older than the retention period. Vacuuming limits how far back time travel works, so retention must match recovery needs.

**Q: Partitioning, Z-ordering or liquid clustering?**

> Partitioning suits large tables with low-cardinality columns that are often filtered. Z-ordering places related values together within files. Liquid clustering is a more flexible option for Delta tables because clustering keys can change without rewriting all existing data. Over-partitioning causes small files.

**Q: How is Unity Catalog organized?**

> Objects follow a three-level name: catalog, schema, then table, view or volume. Privileges are granted to users, groups or service principals. To read a table, a group needs access to the parent catalog and schema as well as `SELECT` on the table.

~~~sql
GRANT USE CATALOG ON CATALOG finance TO `analysts`;
GRANT USE SCHEMA ON SCHEMA finance.gold TO `analysts`;
GRANT SELECT ON TABLE finance.gold.daily_totals TO `analysts`;
~~~

**Q: What is a Databricks Asset Bundle?**

> It is a way to define jobs, pipelines and their configuration as files in source control, and deploy them to named targets. The same definition can be validated and promoted from development to production with different settings.

~~~yaml
bundle:
  name: finance_pipeline
targets:
  dev:
    mode: development
    default: true
  prod:
    mode: production
~~~

**Q: What is Genie, and what does it need to work well?**

> Genie lets users ask questions about data in natural language. Its quality depends on clean Gold tables, clear column descriptions, agreed metric definitions and tested example questions. I have used LLM APIs and prompt automation, but I have not delivered a Genie solution.

### Data engineering, security and cost

**Q: How do you make a pipeline idempotent?**

> I define a business key, deduplicate each batch, and use a merge or a controlled partition overwrite instead of a blind append. Running the same input twice should give the same final table.

**Q: How do you secure finance data?**

> Least-privilege access granted to groups, service identities for jobs, secrets kept in a secret store, encryption, and no sensitive values in logs. Non-production environments should use masked or synthetic data.

**Q: How do you control compute cost?**

> Process only changed data, use job compute rather than leaving interactive clusters running, enable auto-termination, set sensible autoscaling limits and fix inefficient shuffles before adding machines.

## 6. Production Troubleshooting Scenarios

These are hypothetical scenarios. Do not present them as incidents you handled.

**Scenario 1: A job that normally finishes on time is suddenly three times slower.**

1. Compare input volume and file count with a normal run.
2. Check for recent code, configuration or runtime changes.
3. Find the slow stage in the Spark UI.
4. Look at task duration spread, shuffle size and spill.
5. Fix the specific cause, then add an alert on duration and volume.

**Scenario 2: Duplicate invoices appear in a report.**

> I would first find the earliest layer where the duplicates exist. Then I would check whether the source resent data, a retry appended twice, or a join multiplied rows. I would correct the data from a trusted layer, make the write idempotent and add a uniqueness check on the business key.

**Scenario 3: The source adds or renames a column.**

> An added nullable column can often be accepted through controlled evolution. A rename or type change should stop or quarantine the affected data, because silently filling nulls is worse than a visible failure. I would alert the owner, update the mapping and replay the affected batch.

**Scenario 4: An executor runs out of memory.**

> I would check for skew, an oversized broadcast, very large partitions or a Python UDF with high memory use. If the driver failed instead, I would look for `collect` or `toPandas` on large data. Increasing memory comes after I understand the cause.

**Scenario 5: The job succeeded but the numbers are wrong.**

> Job status does not prove data quality. I would reconcile row counts and amounts by layer, tell consumers that the data is under review, and correct it. Then I would add a reconciliation check that blocks publication when totals differ beyond an agreed tolerance.

## 7. System Design

**Prompt: Design a finance data platform on Azure Databricks for daily invoice files and API data.**

Begin with clarifying questions: volume, freshness, late data, retention, sensitive fields, consumers and recovery targets.

**Proposed design**

1. **Ingest:** land files in cloud storage and load them incrementally. Store API responses in raw form too.
2. **Bronze:** append raw records with source file, load time and batch ID.
3. **Silver:** apply types, validate, deduplicate and merge on the business key. Send invalid rows to a quarantine table with a reason.
4. **Gold:** publish reporting tables with agreed definitions.
5. **Orchestrate:** use dependent job tasks with retries, timeouts and alerts.
6. **Govern:** use Unity Catalog, group-based grants and lineage.
7. **Deploy:** keep code in Git, run tests in CI, and promote a bundle through Dev, QA/UAT and Production.
8. **Observe:** track freshness, volume, rejected rows, duration and cost.

**Trade-offs to discuss**

- **Batch or streaming:** daily files do not need an always-on stream.
- **Strict or flexible schema:** be flexible in Bronze and strict from Silver onward.
- **Full reload or incremental:** full reload is simpler, while incremental is cheaper but needs careful handling of late data.
- **Recovery:** replay from Bronze, and use Delta time travel for recent table errors.

Close with: 'My production experience of these patterns is on AWS. On Databricks I would validate the platform details with the team early.'

## 8. Coding Frameworks

For every coding question: confirm the grain, keys, nulls, duplicates and tie-breaking rule before writing.

### SQL: latest record per invoice

~~~sql
WITH ranked AS (
  SELECT
    invoice_id, amount, status, updated_at,
    ROW_NUMBER() OVER (
      PARTITION BY invoice_id
      ORDER BY updated_at DESC
    ) AS rn
  FROM invoices
)
SELECT invoice_id, amount, status, updated_at
FROM ranked
WHERE rn = 1;
~~~

Mention that ties on `updated_at` need a second ordering column for a deterministic result.

### SQL: invoices that do not match their remittances

~~~sql
SELECT i.invoice_id, i.amount, COALESCE(r.paid, 0) AS paid
FROM invoices i
LEFT JOIN (
  SELECT invoice_id, SUM(amount) AS paid
  FROM remittances
  GROUP BY invoice_id
) r ON r.invoice_id = i.invoice_id
WHERE i.amount <> COALESCE(r.paid, 0);
~~~

Aggregating before the join prevents row multiplication. This assumes one row per invoice in `invoices`.

### PySpark: deduplicate and merge into Delta

~~~python
from delta.tables import DeltaTable
from pyspark.sql import functions as F
from pyspark.sql.window import Window

w = Window.partitionBy('invoice_id').orderBy(F.col('updated_at').desc())

latest = (
    updates
    .filter(F.col('invoice_id').isNotNull())
    .withColumn('rn', F.row_number().over(w))
    .filter(F.col('rn') == 1)
    .drop('rn')
)

target = DeltaTable.forName(spark, 'finance.silver.invoices')

(
    target.alias('t')
    .merge(latest.alias('s'), 't.invoice_id = s.invoice_id')
    .whenMatchedUpdateAll(condition='s.updated_at > t.updated_at')
    .whenNotMatchedInsertAll()
    .execute()
)
~~~

Explain three points: the source must have one row per key, the condition stops older data overwriting newer data, and a rerun is safe.

### PySpark: split valid and rejected rows

~~~python
is_valid = F.coalesce(
    F.col('invoice_id').isNotNull() & (F.col('amount') >= 0),
    F.lit(False)
)

checked = df.withColumn('is_valid', is_valid)
valid = checked.filter(F.col('is_valid')).drop('is_valid')
rejected = checked.filter(~F.col('is_valid'))
~~~

The `coalesce` matters: without it, a null amount gives a null result and the row disappears from both outputs.

### Python: API call with retry

~~~python
import random
import time
import requests

RETRYABLE = {429, 500, 502, 503, 504}

def get_json(url, attempts=5, timeout=10):
    for attempt in range(attempts):
        last = attempt == attempts - 1
        try:
            response = requests.get(url, timeout=timeout)
        except (requests.ConnectionError, requests.Timeout):
            if last:
                raise
        else:
            if response.status_code not in RETRYABLE or last:
                response.raise_for_status()
                return response.json()
        time.sleep(min(2 ** attempt, 30) + random.random())
~~~

Point out the timeout, exponential backoff, jitter and the decision not to retry errors such as 400 or 403.

## 9. STAR Behavioral Questions

The outlines below use verified facts only. Add real details from memory before the interview, and do not invent any.

**Q: Tell me about a process you improved.**

- **Situation:** finance documents ran through a legacy workflow.
- **Task:** move it to an automated serverless architecture.
- **Action:** I built Lambda, SQS and S3 workflows, and implemented conditional templates, naming conventions and reprint logic.
- **Result:** manual document-processing effort was reduced by 80%.

**Q: Tell me about improving reliability.**

- **Situation:** a finance pipeline processed invoice, remittance and credit-memo data.
- **Task:** make failures visible and easier to handle.
- **Action:** I added CloudWatch monitoring, SES alerts, Teams notifications and error handling.
- **Result:** downtime was reduced by 40%.

**Q: Tell me about a database problem.**

- **Situation:** business applications depended on MySQL for workflows and reporting.
- **Task:** improve database performance.
- **Action:** I used indexing, query improvements, views, functions and stored procedures.
- **Result:** describe the improvement you observed. Your profile has no figure for this, so do not quote one.

**Q: How do you learn a new technology?**

> I start with what carries over, then build something small that covers the unfamiliar parts. For Databricks, PySpark carries over from Glue, so I would focus on Delta tables, governance and deployment.

**Q: Describe a disagreement or a mistake.**

Your profile has no example, so choose a true one. Keep it short, state your own part, and finish with what you changed afterwards.

**Q: Why should we consider you without Azure Databricks experience?**

> You would get someone who has already built PySpark pipelines on finance data and added the monitoring around them. You would also be accepting a learning period on the platform. I would rather state that now so we can judge whether it suits your timeline.

## 10. Final Revision Checklist

**Know your facts**

- Explain the 30GB+, 40% and 80% figures, and keep each with its own project.
- Give your dates and tenure consistently.
- Draw both AWS projects from memory.

**Revise the technology**

- Shuffles, skew, broadcast joins, partitions and Adaptive Query Execution
- Window functions, pre-join aggregation and null handling
- Delta transaction log, `MERGE`, `OPTIMIZE`, `VACUUM` and time travel
- Unity Catalog hierarchy and grants
- Asset Bundle targets and environment promotion
- Idempotency, late data, quarantine and replay

**Protect your credibility**

- Say 'I built' only for work you did, and 'I would' for designs.
- Do not describe Glue work as Databricks work.
- Describe RAG as concepts you know, not a system you delivered.
- Describe your domain as finance documents and finance data, not trading.

**Questions to ask the interviewer**

1. Is the required experience 3-5 years or 10 years?
2. Is the Lakehouse already in place, or is this a new build or migration?
3. How are Unity Catalog and environment promotion managed today?
4. What are the main performance or data-quality problems?
5. How much of the role is Genie or AI agent work compared with core pipelines?
6. What should be delivered in the first 60 days of the contract?
