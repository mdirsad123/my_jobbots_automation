# AI Engineer Interview Preparation Guide

## 1. Target Role and Match Overview

The six postings cover several different jobs under the AI Engineer label:

- **Applied AI and data engineering (2 postings with near-identical text):** Python, LLMs, RAG, agents, document extraction, SQL, AWS, React and data pipelines.
- **Full-stack AI engineering (1 posting):** Python with FastAPI, Flask or Django, plus React, LLMs, prompt engineering and RAG.
- **Java full-stack with GenAI (1 posting, senior or lead):** Java, Spring Boot, Kafka, Kubernetes and agentic AI.
- **Machine learning engineering (1 posting):** model training, inference and optimization.
- **LLM post-training and quantitative development (1 multi-role posting):** RLHF, DPO, CUDA and C++.

**Estimated match score: about 55% across the whole set.** This is a judgment, not a tool result. The fit is strongest for the full-stack AI role (about 75%) and the applied AI and data roles (about 65%). It is weak for the Java, model-training and post-training roles.

**Your positioning:** a Python backend and data engineer who builds reliable document and data workflows on AWS and is moving further into applied AI. Do not present yourself as an ML researcher or a senior GenAI architect.

## 2. High-Priority Keyword Map and Gap Analysis

### Strong matches

- **Python:** named in all six postings. You have used it in every role.
- **Backend and REST APIs:** Flask and MySQL services, with FastAPI in your stack.
- **React:** named in four postings. You have built React/Tailwind modules.
- **AWS, SQL and data pipelines:** Lambda, Glue, Step Functions, S3, SQS, DynamoDB, Redshift and MySQL.
- **Workflow and document automation:** invoices, bills, statements and credit memos.

### Partial matches

- **LLM integration:** you list LLM APIs as a skill, but no listed project names an LLM.
- **Prompt engineering:** listed as prompt automation.
- **RAG:** you know the concepts. Do not claim a production implementation.
- **Data quality:** you have validation and data-quality workflows, but not AI evaluation.
- **Client-facing delivery:** you have worked on client projects. Describe your actual level of client contact.

### Gaps and honest answers

- **AI agents, MCP, A2A and Google ADK:** I have not delivered an agent system in my listed projects. I have orchestrated multi-step workflows with Step Functions, so I understand state, retries and failure paths. I would start with a small tool-calling agent with strict limits.
- **AWS Bedrock:** I have not listed Bedrock experience. I know Lambda, IAM, S3 and CloudWatch, which surround a Bedrock application.
- **Snowflake, dbt and Airflow:** my equivalents are Redshift, Glue transformations and Step Functions. The concepts transfer, but I would need to learn each tool.
- **Java, Spring Boot, Kafka and Kubernetes:** these are not in my background. SQS gives me queue experience, but Kafka is a partitioned log with different semantics.
- **Model training, RLHF, DPO and CUDA:** I prepare data for ML use cases. I have not trained or post-trained models professionally.
- **Evaluation and guardrails:** I have built data validation, and I can explain how I would extend that discipline to model output.
- **AI coding agents:** only discuss tools you have really used, and describe how you reviewed their output.

### A two-week proof of concept

1. Collect 30 synthetic or public invoices and write the correct values by hand.
2. Build a FastAPI endpoint that calls an LLM and returns JSON validated with Pydantic.
3. Add retrieval over a small set of policy documents, with source references.
4. Measure field accuracy, retrieval hit rate, latency and cost per document.
5. Publish the code with a README that names its limitations.

Until it is finished, describe it as planned work. Afterwards, call it a personal project.

## 3. Candidate Introductions

### 60-second version

I am a Python developer and data engineer with over three years of experience. I started by building Flask APIs, React interfaces and MySQL-backed business applications. Since February 2025 I have worked on finance data and document workflows on AWS.

One project replaced a legacy document system with a serverless workflow using Lambda, SQS, S3 and DynamoDB. It reduced manual document-processing effort by 80%. Another was a Glue and PySpark pipeline processing around 30GB or more of data a day.

I also work with LLM APIs, prompt automation and RAG concepts. I am interested in this role because useful AI systems depend on good data, reliable APIs and careful failure handling, which is where my experience is strongest.

### 2-minute version

I am a Python developer and data engineer with over three years of experience across backend applications, data pipelines and cloud automation.

I began as a software developer in September 2023. I built Flask REST APIs, React and Tailwind interfaces, and workflows such as OTP authentication, task tracking, attendance and leave management. I also optimized MySQL with indexing, views and stored procedures. That gave me a full view of an application, from the database to the user interface.

In February 2025 I moved into freelance data engineering on finance workflows. I worked on an AWS pipeline for invoices, remittances and credit memos. It used Glue and PySpark for about 30GB or more of daily data, with Step Functions and Lambda for orchestration. We added monitoring, alerts and error handling, and downtime fell by 40%.

Since May 2025 I have worked on replacing a legacy document system with a serverless workflow. It integrates Oracle ORDS APIs, enriches records through DynamoDB, and applies conditional PDF and CSV templates. Manual document-processing effort fell by 80%.

Alongside this I have developed skills in LLM APIs, prompt automation and RAG concepts. I am not a research-focused ML engineer. My value is in connecting AI capabilities to real data and dependable backend systems. I want to do more of that work, with clear evaluation and production discipline.

## 4. Project Deep Dives

### Serverless finance document automation

**Q: What problem did the project solve?**

A legacy document workflow was migrated to a serverless AWS architecture. The new workflow processes invoices, bills, statements and credit memos, applies the right template, and stores the output in an audit-friendly way. Manual effort fell by 80%.

**Q: Why are Lambda and SQS a good fit?**

Document work arrives in events and each item can be processed independently. SQS absorbs bursts and separates intake from processing. Lambda scales with the queue. The trade-offs are execution limits, possible duplicate messages and pressure on downstream APIs.

**Q: What is reprint logic, and what can go wrong?**

A reprint must be recognized as a deliberate repeat rather than a processing error. The main risks are duplicate output, overwritten files and unclear audit history. Stable document identifiers and consistent naming help control those risks.

**Q: Where could AI help?**

The project was workflow automation, not an AI system. A sensible extension would be classifying or extracting fields from unstructured incoming documents. I would keep calculations and template rules deterministic.

### AWS finance data pipeline

**Q: Walk me through the architecture.**

S3 was the data-lake layer. Glue and PySpark handled transformation, while Step Functions and Lambda orchestrated the processing. The work included schema mapping, incremental loads, bookmarks and data-quality checks. CloudWatch, SES and Teams supported monitoring and alerts.

**Q: What are the limits of Glue bookmarks?**

Bookmarks track previously processed data so that a job can run incrementally. They do not replace business-key deduplication. Reprocessing, late data and changed source files need explicit handling.

**Q: How was the 40% downtime reduction measured?**

Prepare this before the interview. Know the baseline, the period compared and what counted as downtime. If you did not own the measurement, say who did. Apply the same preparation to the 80% figure.

### Business application platform

**Q: What did you build?**

I developed Flask APIs and React/Tailwind modules, integrated CRM, CRS and SRC systems, and built authentication, attendance, project, timesheet and leave workflows.

**Q: How do you approach a slow MySQL query?**

I check the execution plan first. Then I look at rows scanned, join keys, filters and sort operations. I add an index only when it supports a real query pattern, because every index also adds write cost. I measure again using realistic data.

## 5. Technical Fundamentals and Advanced Q&A

### LLMs, prompting and RAG

**Q: What is RAG, and when would you use it?**

RAG retrieves relevant content and gives it to the model as context for an answer. It suits private or changing knowledge and can support source references. It does not guarantee correctness, because retrieval can miss content and the model can misread it.

**Q: RAG or fine-tuning?**

I would use RAG when the model needs current or private facts. Fine-tuning is better suited to consistent behavior, style or a narrow task. I would first test a good prompt, then retrieval, and fine-tune only if evaluation shows a remaining gap.

**Q: How do you choose chunk size?**

I start with the document structure, such as headings, clauses or table boundaries. Small chunks can lose context, while large ones add noise and cost. I would compare options on a labelled question set.

**Q: How would you improve poor retrieval?**

I would inspect failed queries first. Likely fixes include better parsing, metadata filters, hybrid keyword and vector search, reranking or query rewriting. I would change one thing at a time and measure recall at k.

**Q: How do you reduce hallucinations?**

Provide relevant context, ask for source references, allow the model to say the answer is unavailable, and validate structured output. For high-impact decisions, add human review. No prompt removes the risk completely.

**Q: How would you evaluate a RAG system?**

I would test retrieval and generation separately. Retrieval needs recall at k and ranking quality. Generation needs correctness, faithfulness to the sources and proper refusal. I would also track latency and cost, and run the same set after every prompt or model change.

**Q: What is prompt injection?**

It is untrusted text that tries to change the model's behavior, such as an instruction hidden in a document. Prompt wording alone is not a sufficient defence. I would treat document text as data, restrict tools, enforce permissions in code and require approval for sensitive actions.

### Agents

**Q: How does an agent differ from a workflow?**

In a workflow, code defines the path. In an agent, the model chooses some of the next steps or tools. I prefer a fixed workflow when the steps are known because it is easier to test. An agent is useful when the route truly varies.

**Q: What limits would you put on an agent?**

I would set a maximum number of steps, a timeout, a spending limit and a short allowlist of tools. Tool arguments would be validated. Write actions would be idempotent and, where important, need human approval.

### Python and APIs

**Q: When is async useful in FastAPI?**

It helps when requests wait on I/O, such as a model or database call made through an async client. It does not speed up CPU-heavy work. A blocking call inside an async endpoint can hold up the event loop.

**Q: How would you call an unreliable external API?**

Set timeouts, retry only temporary errors, and use exponential backoff with jitter. Limit total attempts, log a correlation ID and make writes idempotent.

**Q: How do you test code that uses an LLM?**

I would mock the model for unit tests and check parsing, validation and error paths. A separate evaluation set would test real model quality, since exact text comparison is too brittle.

### Data engineering and ML basics

**Q: How do you handle skew in PySpark?**

Confirm it in the Spark UI by looking for a few slow tasks. Options include broadcasting a small table, adaptive query execution, pre-aggregation or salting a heavily used key.

**Q: What is data leakage?**

It happens when training uses information that would not be available at prediction time. I would split time-based data by time and fit preprocessing only on the training set.

**Q: Precision or recall for flagging problem invoices?**

It depends on the cost of each error. High recall catches more problems, while high precision reduces unnecessary reviews. I would agree the threshold with the finance team.

## 6. Production Troubleshooting Scenarios

Present these as how you would respond, not as incidents you have handled.

**Scenario 1: The queue backlog is growing.**

I would check message age, Lambda errors, duration, throttles and downstream latency. If an API is slow, adding concurrency may make it worse. I would control concurrency, isolate failing messages in a dead-letter queue and replay them after the fix.

**Scenario 2: Extraction accuracy drops after a model change.**

I would compare both versions on the same evaluation set and roll back if the decline is confirmed. Then I would group errors by field and document type. Model and prompt versions should be logged with each result.

**Scenario 3: A RAG assistant gives an outdated answer.**

I would check the retrieved sources before changing the prompt. The cause may be a stale index, missing deletion or weak metadata. The fix is to track document versions, remove replaced chunks and monitor index freshness.

**Scenario 4: LLM cost doubles overnight.**

I would break down cost by endpoint, model, request count and tokens. Common causes are retry loops, larger context or a traffic change. Controls include budgets, token limits, caching and a smaller model for simple tasks.

**Scenario 5: A pipeline succeeds but totals are wrong.**

I would stop publication if possible, then compare row counts and control totals at each stage. I would look for duplicate keys, schema changes and join expansion. A reconciliation check should then block the same error.

## 7. System Design

### Prompt: design an invoice extraction platform

**Start with questions:** What is the daily volume? Are files digital or scanned? Which fields matter? What accuracy and turnaround are needed? Who reviews uncertain cases? Where may the data be processed?

**Proposed flow:**

1. Upload the file to encrypted S3 storage and create a document record.
2. Place a processing message in SQS.
3. Extract text, using OCR for scans.
4. Ask the model for a fixed JSON structure.
5. Validate types, totals, dates and supplier identifiers in code.
6. Send failures and uncertain items to a React review screen.
7. Store approved data and keep the original file, model version, prompt version and corrections.
8. Use the corrections to improve the evaluation set.

**Discuss these trade-offs:**

- **Reliability:** idempotency keys, bounded retries and a dead-letter queue.
- **Security:** least-privilege IAM, encryption, masked logs and approved data retention.
- **Cost:** direct parsing for predictable formats and a model only where it adds value.
- **Observability:** queue age, error rate, field accuracy, review rate, latency and cost per document.
- **Quality:** do not treat a model's stated confidence as a calibrated probability.

A strong closing line is: I would launch with human review, measure errors by field, and automate more only where the results support it.

### Follow-up: add question answering over documents

Add parsing, chunking, embeddings and an index with document metadata. Apply user permissions during retrieval, not after generation. Return source references and refuse when the evidence is weak.

## 8. Python, SQL and Data Engineering Coding Frameworks

Use this order in a coding round: clarify inputs, state edge cases, give a simple approach, write it, test it aloud, then discuss complexity.

### Vector retrieval with NumPy

~~~python
import numpy as np

def top_k(query_vec, doc_matrix, k=3):
    q = query_vec / np.linalg.norm(query_vec)
    d = doc_matrix / np.linalg.norm(doc_matrix, axis=1, keepdims=True)
    scores = d @ q
    order = np.argsort(-scores)[:k]
    return [(int(i), float(scores[i])) for i in order]
~~~

Mention that zero vectors need handling. This exact search suits a small set, while a large one may need an approximate index.

### Validating extracted data with Pydantic

~~~python
from decimal import Decimal
from pydantic import BaseModel, Field, model_validator

class Invoice(BaseModel):
    invoice_no: str = Field(min_length=1)
    currency: str = Field(min_length=3, max_length=3)
    net: Decimal
    tax: Decimal
    total: Decimal

    @model_validator(mode='after')
    def check_total(self):
        if abs(self.net + self.tax - self.total) > Decimal('0.01'):
            raise ValueError('total does not match net plus tax')
        return self
~~~

Explain that a valid structure does not prove that the values were read correctly.

### Partial failure in an SQS Lambda

~~~python
import json

def handler(event, context):
    failures = []
    for record in event['Records']:
        try:
            process_document(json.loads(record['body']))
        except Exception as exc:
            print({'message_id': record['messageId'], 'error': str(exc)})
            failures.append({'itemIdentifier': record['messageId']})
    return {'batchItemFailures': failures}
~~~

Here process_document stands for the business function. The event source mapping must have ReportBatchItemFailures enabled. Processing must still be idempotent.

### Latest record per invoice in SQL

~~~sql
WITH ranked AS (
    SELECT i.*,
           ROW_NUMBER() OVER (
               PARTITION BY invoice_no
               ORDER BY updated_at DESC, load_id DESC
           ) AS rn
    FROM invoices i
)
SELECT *
FROM ranked
WHERE rn = 1;
~~~

The second sort column makes the result predictable when timestamps match.

### The same logic in PySpark

~~~python
from pyspark.sql import Window
from pyspark.sql import functions as F

w = Window.partitionBy('invoice_no').orderBy(
    F.col('updated_at').desc(), F.col('load_id').desc()
)
latest = (
    df.withColumn('rn', F.row_number().over(w))
      .filter(F.col('rn') == 1)
      .drop('rn')
)
~~~

### More practice tasks

- Split text into overlapping chunks and test an empty input.
- Write a retry function with exponential backoff and jitter.
- Build a FastAPI endpoint with validation and a timeout.
- Use Pandas to reconcile two invoice files and list mismatches.
- Build a React screen that shows loading, error and review states.

## 9. STAR Behavioral Questions

The answers below use only facts from your profile. Add real details you remember, and do not create dramatic incidents.

**Q: Tell me about improving a manual process.**

- **Situation:** A finance-document process depended on a legacy system.
- **Task:** I worked on migrating it to a serverless AWS architecture.
- **Action:** I built Lambda, SQS and S3 workflows, integrated Oracle ORDS APIs, and implemented conditional templates and reprint logic.
- **Result:** Manual document-processing effort fell by 80%.

**Q: Tell me about improving reliability.**

- **Situation:** A finance pipeline processed about 30GB or more of data daily.
- **Task:** Failures needed to be visible and handled.
- **Action:** I added CloudWatch monitoring, SES alerts, Teams notifications and error handling.
- **Result:** Downtime fell by 40%.

**Q: Tell me about working across the full stack.**

- **Situation:** Business teams needed connected workflow applications.
- **Task:** I developed both APIs and user-facing modules.
- **Action:** I used Flask, MySQL and React, and integrated CRM, CRS and SRC systems.
- **Result:** The work supported centralized customer and operational data. I do not have a verified percentage for this project, so I would not quote one.

**Q: How do you handle a skill you do not have?**

I say so early, connect it to something I do know, and build a small working example. With Airflow, for instance, I can relate scheduling, dependencies and retries to my Step Functions work while being clear that I still need to learn the tool.

**Q: Describe a disagreement or a mistake.**

Choose a real example before the interview. Explain your own part, the evidence you used, what changed and what you now do differently. Avoid blaming others.

**Q: Why move towards AI engineering?**

My work already involves documents, data quality, APIs and automation. Those are important parts of applied AI. I want to add LLM capabilities where they solve a clear problem and can be measured.

## 10. Final Revision Checklist

### Know your evidence

- Explain all three projects without notes, including what you personally did.
- Keep each figure with its own project: 80% for document automation, and 30GB+ and 40% for the finance pipeline.
- Be ready to explain how each figure was measured.
- Describe RAG as a concept you know unless you have completed a project.

### Review the fundamentals

- RAG flow, chunking, embeddings, reranking and evaluation.
- Prompt injection, structured output and human review.
- Agents compared with fixed workflows.
- Idempotency, retries, dead-letter queues and monitoring.
- SQL window functions, joins, indexes and execution plans.
- PySpark partitions, shuffles, skew and incremental processing.
- FastAPI validation, async behavior and testing.

### Prepare for the specific job

- Reread the actual posting and identify its three most important requirements.
- Check seniority, work location and eligibility requirements before applying.
- Prepare one honest answer for each missing core skill.
- Practise both introductions aloud.
- Protect client confidentiality when describing architecture.

### Questions to ask the interviewer

1. Which AI use cases are in production, and which are still experiments?
2. How do you measure quality before releasing a prompt or model change?
3. How is the work divided between AI, data and application engineers?
4. Where does human review fit into the workflow?
5. What would a successful first three months look like?
