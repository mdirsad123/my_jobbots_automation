# AI Engineer Interview Guide

This guide uses only project facts from the CV. Where an answer describes a design you have not built, it says so. Keep that distinction in the interview.

## 1. Target Role and Match Overview

The posting asks for an engineer who can turn finance documents into structured data, build RAG systems and agents, write Python APIs with React front ends, and support a data warehouse.

**Estimated match: about 60%.** This is a judgement based on keyword and responsibility coverage, not the output of an ATS tool. It stays below 80% because several core AI and data-platform tools are missing from the profile and should not be added without real experience.

- **Strongest areas:** Python, SQL, AWS, ETL, finance data, document workflow automation, REST APIs, React.
- **Partial areas:** LLM APIs, prompt engineering, RAG concepts, reporting, data warehousing through Redshift.
- **Gaps:** AWS Bedrock, agents, production RAG, document extraction with AI, Snowflake, dbt, Airflow, deployed ML models.

**Your positioning:** a Python and AWS engineer who already understands finance documents and reliable pipelines, and who is moving that skill into LLM applications.

**Practical point:** the posting requires full on-site attendance in one US city. Check relocation and work authorisation before you apply, and answer questions about them directly.

## 2. High-Priority Keyword Map and Gap Analysis

### Strong matches

- **Python:** used in every listed project.
- **AWS:** Glue, Lambda, Step Functions, S3, SQS, DynamoDB, Redshift, CloudWatch.
- **Data pipelines:** Glue/PySpark processing of approximately 30GB+ per day.
- **Workflow automation:** 80% less manual effort in the finance-document project.
- **React with Python APIs:** Flask APIs and React/Tailwind modules.
- **Data quality:** schema mapping, validation and data-quality workflows.

### Gaps and honest answers

- **AWS Bedrock:** I have not used Bedrock in a project. I know the AWS services around it, such as Lambda, IAM, S3 and CloudWatch, so my learning is mainly the model API, guardrails and cost control.
- **RAG:** I understand the concepts: chunking, embeddings, retrieval, grounding and evaluation. I have not run a production RAG system.
- **AI agents:** I have not shipped an agent. I have built multi-step workflows with Step Functions, which taught me about state, retries and failure handling. An agent adds model-driven decisions, and that is new for me.
- **Document extraction:** My document project generated and processed finance documents from system data. It did not use AI to read unstructured files. I know the document types and the validation needs.
- **Snowflake and dbt:** My warehouse exposure is Redshift. The SQL and modelling ideas transfer, but I would need to learn the platform features.
- **Airflow:** I have orchestrated with Step Functions. Dependencies, retries and idempotency carry over; DAG authoring and scheduling need practice.

### A small proof of concept to close the gaps

1. Create 20 to 30 synthetic invoices. Never use client files.
2. Extract fields with a Bedrock model and validate them with Pydantic.
3. Store results in a Snowflake trial and add two dbt models with tests.
4. Schedule the flow with Airflow in Docker.
5. Add a small question-answering page over the documents with citations.
6. Measure field accuracy and cost per document, then write down the failures.

Only describe this as a personal project, and only after you have built it.

## 3. Introduction Templates

### 60 seconds

I am a Python developer and data engineer with a little over three years of experience. I currently work on AWS finance-data workflows. In one project I helped replace a legacy document system with a serverless design using Lambda, SQS, S3 and DynamoDB, and it cut manual document-processing effort by 80%. In another, I built Glue and PySpark processing for roughly 30GB or more of data a day. Before that I built Flask APIs and React interfaces for business applications. My AI skills are on the applied side: LLM APIs, prompt automation and RAG concepts. I am not from an ML research background. I am interested in this role because it combines finance documents, pipelines and LLMs, and the first two are already my daily work.

### Two minutes

I started in 2023 as a software developer on business applications. I built Python REST APIs with Flask and MySQL, React and Tailwind screens, OTP authentication, and modules for tasks, attendance and timesheets. I also worked on MySQL performance using indexing, views and stored procedures. That gave me a full-stack base.

In February 2025 I moved into data engineering on AWS. My first major project was a finance-data pipeline for invoices, remittances and credit memos. I developed Glue and PySpark jobs, schema mapping, incremental loads and data-quality workflows, with Step Functions and Lambda for orchestration. We added CloudWatch monitoring, alerts and error handling, and downtime fell by 40%.

Since May 2025 I have worked on replacing a legacy document system with a serverless workflow. It handles invoices, bills, statements and credit memos, enriches data through Oracle ORDS APIs and DynamoDB, and applies conditional PDF and CSV templates. Manual effort fell by 80%.

Alongside that, I have skills in LLM APIs, prompt automation and RAG concepts. My direct experience with Bedrock, Snowflake, dbt and Airflow is a gap, and I would rather say so now. What I bring is the engineering around the model: clean inputs, validation, monitoring and reliable delivery. I want to apply that to AI systems.

## 4. Project Deep Dives

### Project A: Serverless finance-document automation

**Facts to know:** a legacy document workflow moved to AWS. Lambda, SQS and S3 handle invoices, bills, statements and credit memos. Oracle ORDS APIs and DynamoDB support enrichment. Output uses conditional PDF/CSV templates, naming conventions and reprint logic. Manual effort fell by 80%.

**Q: Why is a queue useful in this design?**

A queue separates the arrival of work from its processing. A burst of documents waits safely instead of overloading the functions or the Oracle API. Failed messages can be retried, and repeated failures can move to a dead-letter queue for review. The cost is eventual completion and possible duplicate delivery, so consumers must be idempotent.

**Q: Why does reprint logic matter?**

Finance teams may need the same document again. The important question is whether a reprint should reproduce the original or reflect current data. For audit purposes the two must be distinguishable, which is why naming and storage rules matter.

**Q: How was the 80% measured?**

Prepare this from your own records: what manual steps existed, what remained, and who agreed the figure. If it was an estimate, say it was an estimate.

**Q: Did this project use AI?**

No. It was rules-based automation, which suited structured source data. An LLM would be useful where inputs are unstructured or vary in layout. I would not add one where a template gives an exact result.

### Project B: Finance data pipeline

**Facts to know:** Glue/PySpark processing for approximately 30GB+ per day, schema mapping, incremental loads, bookmarks, data-quality workflows, S3 as the data-lake layer, Step Functions and Lambda orchestration, CloudWatch, SES alerts and Teams notifications. Downtime fell by 40%.

**Q: What do Glue bookmarks do, and where can they go wrong?**

They record what a job has already processed, so the next run reads only new data. Problems appear when late or corrected data arrives, or when someone resets a bookmark and data is loaded twice. A safe design pairs bookmarks with a business key and an idempotent write.

**Q: How would you tune a slow PySpark job?**

I start with evidence from the Spark UI: the slow stage, shuffle size, skew and spill. Then I filter early, select only needed columns, broadcast small tables, fix skewed keys and correct small-file problems. I add workers last, because extra capacity does not fix skew.

### Project C: Business application platform

**Facts to know:** Flask/REST APIs, React/Tailwind modules, MySQL optimisation, OTP authentication, CRM/CRS/SRC integration, and workflow modules.

**Q: How does this relate to an AI role?**

Internal AI tools still need authentication, APIs, usable screens and a database. A user reviewing extracted invoice fields needs a clear interface to correct them. I have built that kind of application layer, although not for an AI product.

## 5. Technical Fundamentals and Advanced Q&A

**Q: What is RAG, and when would you use it?**

RAG retrieves relevant passages and gives them to the model as context for its answer. It suits private or changing knowledge and allows citations. It is a poor fit for exact totals across thousands of records, where SQL is the right tool.

**Q: RAG, fine-tuning or a better prompt?**

I would try a better prompt first because it is cheapest. I would use RAG when the model lacks knowledge, and consider fine-tuning when it needs consistent behaviour or format and good examples exist. Fine-tuning is not a dependable way to add facts that change.

**Q: How do you choose chunk size?**

There is no universal number. I would follow document structure first, such as clauses, sections or tables, then test several sizes against real questions. Small chunks can lose context; large ones add noise and cost. Metadata such as document type, date and page supports filtering and citations.

**Q: How do you evaluate a RAG system?**

I separate retrieval from generation. For retrieval, I check whether the right passage appears in the top results. For generation, I check correctness, support from the sources, and whether the system declines when evidence is missing. A fixed test set should run after every prompt, model or chunking change.

**Q: How do you reduce hallucinations in field extraction?**

I allow null for missing values, request a strict schema, ask for the source page or text, and validate with code. Totals, dates and identifiers get deterministic checks. Uncertain records go to a person. A model's own confidence statement is not enough evidence.

**Q: What is an AI agent, and when should you avoid one?**

An agent lets a model choose steps or tools while working towards a goal. If the steps are known, a fixed workflow is cheaper, easier to test and easier to audit. I would use an agent only where the path really varies, with limited tools, a step limit and approval before risky actions.

**Q: What is prompt injection?**

It is text in a document or message that tries to change the model's instructions. I would treat document content as untrusted data, limit tool permissions, validate outputs and enforce access control outside the model. Prompt wording alone is not a security boundary.

**Q: What does AWS Bedrock provide?**

It is a managed AWS service that gives API access to foundation models, with related features such as knowledge bases, agents and guardrails. IAM controls access. I have not used it in a project, so I would check model availability, quotas and pricing for the chosen region before designing around it.

**Q: How do Step Functions and Airflow differ?**

Step Functions is a managed state machine that fits event-driven AWS workflows. Airflow defines scheduled DAGs in Python and is strong for batch dependencies and backfills across systems. My experience is with Step Functions.

**Q: What does dbt do?**

It manages SQL transformations inside the warehouse as version-controlled models, with dependencies, tests and documentation. It does not normally handle ingestion. I know its purpose but have not used it at work.

**Q: How do you control LLM cost and latency?**

Measure tokens and time per step first. Then shorten context, cache repeated work, use a smaller model for simple tasks, batch offline jobs and stop retries after a limit. Each change must be checked against the evaluation set.

## 6. Production Troubleshooting Scenarios

These are practice scenarios, not past incidents.

**Scenario 1: Extraction accuracy drops after a supplier changes its invoice layout.**

Confirm the scope by supplier and field. Send affected documents to manual review so bad data stops moving. Compare old and new samples, then correct parsing, the prompt or the schema. Run the full test set before release, add the new layout to it, and reprocess affected records.

**Scenario 2: The queue grows and documents are delayed.**

Check message age, error rate, function duration, throttling and the dependent APIs. If a downstream API is slow, more concurrency can make it worse. Limit concurrency, use retries with backoff, and isolate failing messages. Then tell users the expected delay.

**Scenario 3: RAG gives a confident but wrong answer.**

Inspect the retrieved passages. If the right passage is missing, the problem is ingestion, chunking, filters or ranking. If it is present, the problem is the prompt, context order or model. Save the case as a regression test.

**Scenario 4: The pipeline succeeds but totals are wrong.**

A green job does not prove correct data. Reconcile counts and amounts between source, transformed and loaded layers. Check duplicates, null handling, data types and late records. Pause publication, repair the data, then add a reconciliation check that blocks the load.

## 7. System Design

**Question: Design a system that extracts data from loan files, appraisals, financial statements and invoices.**

Say first: this is how I would design it; I have not built this exact system.

**Clarify:** volume, file types, required fields, accuracy target, response time, retention, data sensitivity and who approves exceptions.

**Flow:**

1. Files arrive in an encrypted S3 bucket, and an event adds a message to SQS.
2. Step Functions starts a workflow with a unique document ID.
3. Text and tables are parsed, with OCR for scanned files.
4. A classifier identifies the document type.
5. A model extracts fields into a schema for that type.
6. Code checks formats, totals, dates and required fields.
7. Valid records go to the warehouse; uncertain ones go to a React review screen.
8. Corrections are stored and added to the evaluation set after approval.

**Question answering:** index approved text with metadata and apply user permissions before retrieval. Send portfolio totals to controlled SQL queries rather than vector search.

**Security:** least-privilege IAM, encryption, masked logs, access records and an agreed retention period.

**Observability:** track queue age, failure rate, field accuracy, review rate, tokens, latency and cost per document. Record the prompt and model version for every result.

**Failure handling:** idempotent steps, limited retries, a dead-letter queue and replay by document ID.

**Trade-off to raise:** human review costs time, but a wrong loan value may cost more. Start with more review, then reduce it field by field as measured accuracy supports it.

## 8. Python, SQL and Data Engineering Coding

Use one routine for every exercise: restate the problem, confirm edge cases, write a simple solution, test it aloud, then discuss complexity.

### Validate LLM output with Pydantic

~~~python
from datetime import date
from decimal import Decimal
from pydantic import BaseModel, ValidationError, model_validator

class LineItem(BaseModel):
    description: str
    amount: Decimal

class Invoice(BaseModel):
    invoice_number: str
    invoice_date: date
    total: Decimal
    line_items: list[LineItem]

    @model_validator(mode='after')
    def check_total(self):
        item_sum = sum((i.amount for i in self.line_items), Decimal('0'))
        if self.line_items and abs(item_sum - self.total) > Decimal('0.01'):
            raise ValueError('line items do not match total')
        return self

def extract_invoice(prompt, call_llm, max_attempts=2):
    feedback = ''
    for _ in range(max_attempts):
        raw = call_llm(prompt + feedback)
        try:
            return Invoice.model_validate_json(raw)
        except ValidationError as exc:
            feedback = ' Fix these validation errors: ' + str(exc)
    return None  # send to human review
~~~

Explain that tax and discounts must be represented as line items here, or the check needs extra fields. Decimal avoids floating-point errors in money.

### Find the closest embeddings

~~~python
import numpy as np

def top_k(query, documents, k=5):
    q = query / np.linalg.norm(query)
    d = documents / np.linalg.norm(documents, axis=1, keepdims=True)
    scores = d @ q
    order = np.argsort(scores)[::-1][:k]
    return [(int(i), float(scores[i])) for i in order]
~~~

This is exact search and assumes no zero vectors. For large collections, use an approximate index and accept a small loss of recall.

### Keep the latest invoice version in SQL

~~~sql
WITH ranked AS (
    SELECT invoice_id, supplier_id, amount, updated_at,
           ROW_NUMBER() OVER (
               PARTITION BY invoice_id
               ORDER BY updated_at DESC
           ) AS rn
    FROM invoices
)
SELECT invoice_id, supplier_id, amount, updated_at
FROM ranked
WHERE rn = 1;
~~~

Mention ties: add a second ordering column, such as a load ID, to make the result repeatable.

### The same task in PySpark

~~~python
from pyspark.sql import Window, functions as F

w = Window.partitionBy('invoice_id').orderBy(F.col('updated_at').desc())

latest = (
    df.withColumn('rn', F.row_number().over(w))
      .filter(F.col('rn') == 1)
      .drop('rn')
)
~~~

The window causes a shuffle. Filter rows and columns before it.

### Handle an SQS batch safely

~~~python
import json

def handle_batch(event, is_done, process, mark_done):
    failures = []
    for record in event['Records']:
        try:
            body = json.loads(record['body'])
            doc_id = body['document_id']
            if is_done(doc_id):
                continue
            process(body)
            mark_done(doc_id)
        except Exception:
            failures.append({'itemIdentifier': record['messageId']})
    return {'batchItemFailures': failures}
~~~

Partial batch responses must be enabled on the event source. Log each exception in real code. A crash between process and mark_done can repeat the work, so process must also be safe to repeat, for example by writing to a fixed S3 key.

## 9. STAR Behavioural Questions

The CV supports the outlines below. Add true details from your own memory, and leave out anything you cannot support.

**Tell me about a process you automated.**

- **Situation:** A legacy finance-document workflow needed a lot of manual work.
- **Task:** I worked on moving it to a serverless AWS design.
- **Action:** I built Lambda, SQS and S3 workflows and implemented conditional templates, naming rules and reprint logic.
- **Result:** Manual document-processing effort fell by 80%.

**Tell me about improving reliability.**

- **Situation:** A finance pipeline processed invoice, remittance and credit-memo data.
- **Task:** Failures had to be visible and handled quickly.
- **Action:** I added CloudWatch monitoring, SES alerts, Teams notifications and error handling.
- **Result:** Downtime was reduced by 40%.

**Tell me about working across several systems.**

- **Situation:** Customer and operational data sat in CRM, CRS and SRC systems.
- **Task:** The business application needed a centralised view.
- **Action:** I integrated the systems with the application.
- **Result:** It supported centralised customer and operational data. I do not have a verified percentage for this, so I describe the outcome without one.

**How do you handle a tool you do not know?**

I start with the problem the tool solves and compare it with something I know. Then I build a small working example, including a failure case, and ask an experienced colleague to review it. For this role I would begin with Bedrock, then Snowflake and dbt.

**Why should we hire you over someone with more AI experience?**

If you mainly need model research, another person may fit better. If you need LLM features connected to finance documents, AWS pipelines and internal tools, much of the work is data quality, integration and reliability. That is where my experience is, and I am open about what I still need to learn.

### Questions to ask the interviewer

- Which document type causes the most manual work today?
- How do you measure extraction accuracy, and who reviews errors?
- Which parts of the platform are live, and which are planned?
- What should this person deliver in the first 90 days?

## 10. Final Revision Checklist

- [ ] Deliver the 60-second introduction without notes.
- [ ] Draw both AWS project architectures from memory.
- [ ] Explain how the 80%, 40% and 30GB+ figures were obtained, and keep each with its own project.
- [ ] Explain RAG, chunking, embeddings, evaluation and prompt injection in plain words.
- [ ] State clearly that the document project was automation, not AI extraction.
- [ ] Give one honest sentence for each gap: Bedrock, agents, RAG in production, Snowflake, dbt and Airflow.
- [ ] Prepare one true example of using an LLM API or prompt automation, with its limits. If it was only practice, say so.
- [ ] Write the window-function query and the Pydantic model without help.
- [ ] Practise the document-extraction design in 15 minutes, including security and cost.
- [ ] Review React state, API calls, loading states and error states.
- [ ] Confirm your position on location, start date and work authorisation.
- [ ] Do not share client data, internal names or confidential screenshots.
