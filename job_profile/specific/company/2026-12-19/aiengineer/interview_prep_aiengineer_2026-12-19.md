# AI Engineer – Interview Preparation Guide

## 1. Target Role & Match Overview

The three postings in this group share one core: **strong Python backend development plus integration of LLMs into real applications**. Across the postings the most repeated requirements are Python, Generative AI and LLMs, RAG, agentic workflows and tool calling, FastAPI/Flask/Django, REST APIs, SQL/NoSQL databases, a public cloud (AWS/Azure/GCP), and Docker/CI/CD/Git.

How your profile fits:

- **Strong fit:** Python backend and API work (Flask, FastAPI, REST, MySQL), AWS serverless (Lambda, SQS, S3, Step Functions, DynamoDB), data pipelines (Glue/PySpark, Pandas), SQL optimization, Docker, Git, CI/CD, Pytest.
- **Partial fit:** LLM APIs, prompt automation, RAG concepts and data preparation for ML. These are real skills on your profile, but you should describe them at the level you actually have, as integration and automation work rather than production RAG or model building.
- **Gaps:** classical ML and deep learning (TensorFlow, PyTorch, scikit-learn), agent frameworks (LangChain, LangGraph, LlamaIndex, Semantic Kernel, CrewAI, AutoGen), vector databases, managed LLM platforms (AWS Bedrock, Azure OpenAI, Vertex AI), MLOps/LLMOps, Django, PostgreSQL/MongoDB/Redis, Kafka/RabbitMQ, MCP/A2A.
- **Seniority mismatch:** one posting is a Lead/Senior AI Engineer role focused on AI solution architecture, and one opening is a Principal role asking for 15+ years. With 3+ years, you fit the 0–5 and 3–5 year openings best. Do not stretch your profile toward lead or principal positions.
- **Eligibility:** one posting lists specific US visa categories and pay arrangements. Check your own eligibility before applying; do not assume it.

Rough keyword match for the group: about 55–65%. It is highest for the Python Backend Engineer (3–5 years) opening and lowest for the Senior AI Engineer opening.

## 2. High-Priority Keyword Map & Gap Analysis

| Keyword | Status | How to talk about it honestly |
|---|---|---|
| Python, REST APIs, Flask, FastAPI | Strong | Lead with your Flask/MySQL APIs and your serverless Python workflows. |
| SQL, query optimization, database design | Strong | Stored procedures, views, functions, indexing and query improvements in MySQL. |
| AWS / cloud | Strong | Lambda, SQS, S3, Step Functions, Glue, DynamoDB, Redshift, CloudWatch. |
| Docker, Git, CI/CD | Supported | Name them as tools you use; do not invent a platform you built. |
| Third-party integrations | Strong | Oracle ORDS/REST API integration; CRM/CRS/SRC integrations. |
| LLMs, prompt engineering | Partial | You use LLM APIs and prompt automation in Python workflows. |
| RAG, embeddings | Partial (concepts) | Explain the pipeline confidently, but say your experience is conceptual or personal-project level. |
| AI agents, tool calling | Gap | Explain the pattern, and relate it to the workflow orchestration you have done with Step Functions. |
| LangChain / LlamaIndex / vector DBs | Gap | Name a concrete proof of concept you are building to learn them. |
| ML / deep learning / TensorFlow / PyTorch / scikit-learn | Gap | You have done data preparation for ML, not model training. Say so. |
| Async programming | Gap to verify | FastAPI supports async; only claim it if you have actually written async endpoints. |
| Microservices, Kafka/RabbitMQ | Gap | Relate to SQS-based event-driven processing, but do not call it Kafka experience. |
| MLOps / LLMOps, observability | Partial | You have CloudWatch monitoring, SES/Teams alerts and error handling for data pipelines; LLM-specific evaluation and tracing is a gap. |

**Honest gap answer template:** I haven't used that in production. The closest thing I've done is X, where I solved Y. I've been learning it by building Z, and here is what I've learned about the tradeoffs so far.

**Two-week proof of concept plan to close the biggest gaps:**

1. Build a small FastAPI document question-answering service: chunk a set of PDFs, create embeddings through an LLM API, store vectors in a vector store (start with an in-memory NumPy index, then try a vector database), retrieve the top chunks and generate a grounded answer with sources.
2. Add one tool-calling flow, for example a model that can call a lookup function, with input validation through Pydantic.
3. Containerize it with Docker, add Pytest tests and a CI workflow, and log latency, token usage and retrieval hits.
4. Rebuild the same flow with LangChain or LlamaIndex so you can compare the framework against your hand-written version.

Only describe this in interviews once you have actually built it, and present it as a personal project.

## 3. Candidate Introductions

### 60-second version

I'm a Python developer and data engineer with a little over three years of experience. Right now I work freelance on finance-data engineering on AWS: Glue and PySpark ETL pipelines for invoice, remittance and credit-memo data, orchestrated with Step Functions and Lambda, plus a serverless document-automation workflow built on Lambda, SQS and S3 that reduced manual document processing by 80%. Before that, I spent about a year and a half building Flask and MySQL REST APIs and React modules for business applications, including authentication, CRM integrations and database optimization. On the AI side, I've used LLM APIs and prompt automation in Python workflows and I understand RAG well conceptually. I'm looking for an AI engineering role where strong backend and data skills matter, and where I can go deeper into RAG and agentic systems.

### 2-minute version

Add these to the 60-second version:

- **Pipeline depth:** On the finance data pipeline I worked with roughly 30GB+ of daily data, implemented schema mapping, incremental loads with Glue bookmarks and data-quality checks, and added CloudWatch monitoring with SES and Teams alerts, which reduced downtime by 40%.
- **Integration depth:** I integrated Oracle ORDS REST APIs and used DynamoDB for enrichment, with conditional PDF/CSV templates and reprint logic.
- **Backend depth:** I optimized MySQL with stored procedures, views, functions and indexing, and built OTP login, password reset and workflow modules.
- **Why AI engineering:** Most of the hard work in LLM applications is the engineering around the model: clean data, reliable APIs, retries, monitoring, cost control and security. That is the work I already do every day, and I'm building my hands-on RAG and agent skills on top of it.

## 4. Project Deep Dives

### Finance data pipeline (Glue/PySpark, Step Functions)

**Q: Walk me through the architecture.**
I: Raw finance files land in S3, which acts as the data-lake layer. Step Functions orchestrates the run: Lambda functions handle lightweight steps and validation, Glue/PySpark jobs do the heavy transformation, including schema mapping, incremental loads with bookmarks, enrichment and data-quality checks. Outputs go to the curated layer and to Redshift and DynamoDB for downstream use. CloudWatch monitors the jobs, and failures trigger SES emails and Teams notifications.

**Q: How did you reduce downtime by 40%?**
I: By adding monitoring, alerting and structured error handling, so failures were caught and acted on faster instead of being discovered late. Be ready to explain which failure types you handled and how the alerts were routed.

**Q: Why Glue bookmarks?**
I: They let a job process only new data since the last successful run, which avoids reprocessing the full history every day and keeps costs and runtime predictable at around 30GB+ per day.

**AI link:** The same skills, ingestion, cleaning, chunking and validation, are the first half of any RAG system. Retrieval quality depends on data quality.

### Serverless finance document automation (Lambda/SQS/S3)

**Q: Why SQS between components?**
I: SQS decouples producers from the Lambda processors, absorbs bursts, and gives us retries. A message that fails is retried and can be isolated instead of blocking the whole flow.

**Q: What did the 80% reduction come from?**
I: Replacing manual document generation with an automated workflow: data from Oracle ORDS APIs enriched with DynamoDB, conditional PDF/CSV templates, consistent naming conventions, reprint logic and audit-friendly storage in S3.

**AI link:** Document pipelines like this are a natural place for LLM features such as extraction or summarization, which is a good way to frame your interest without claiming you built it.

### Business application platform (Flask, MySQL, React)

**Q: How did you design authentication with OTP?**
I: Generate a short-lived one-time code, store only what's needed with an expiry, verify it once, and rate-limit attempts. Password reset followed the same pattern with expiring tokens.

**Q: Give an example of MySQL optimization.**
I: I moved repeated business logic into stored procedures and views, added indexes on the columns used in filters and joins, and rewrote slow queries after reading their EXPLAIN plans.

### AI/automation skills

**Q: What have you done with LLMs?**
I: I've used LLM APIs and prompt automation inside Python workflows, and I've done data preparation for ML use cases. I haven't run a production RAG system or trained models, but I understand the RAG pipeline end to end and I'm building a proof of concept to get hands-on with vector search and tool calling.

This answer is honest and still strong. Do not let follow-up questions push you into claiming more.

## 5. Technical Fundamentals & Advanced Q&A

**Q: What is RAG and why use it?**
I: Retrieval-Augmented Generation retrieves relevant chunks from your own data and puts them in the prompt, so the model answers from current, private sources instead of only its training data. It reduces hallucination, gives you citations, and avoids fine-tuning for knowledge that changes often.

**Q: What decisions matter most in a RAG pipeline?**
I: Chunk size and overlap, the embedding model, metadata for filtering, the number of chunks retrieved, whether to add keyword or hybrid search and a reranker, prompt design that tells the model to answer only from context, and an evaluation set to measure retrieval and answer quality.

**Q: What are embeddings?**
I: Dense vectors that represent meaning, so semantically similar texts are close together. Retrieval uses a similarity measure such as cosine similarity, usually with approximate nearest-neighbour indexes in a vector database.

**Q: What is tool calling and how does an agent work?**
I: The model is given tool schemas. Instead of answering directly, it can return a structured request to call a tool with arguments. Your code validates and runs the tool, sends the result back, and the loop continues until the model produces a final answer. An agent is this loop plus planning, memory and stopping rules. The key engineering concerns are argument validation, permissions, step limits, timeouts and logging.

**Q: How do you reduce hallucinations?**
I: Ground answers in retrieved context, instruct the model to say when the context lacks the answer, require citations, use structured outputs validated with Pydantic, keep temperature low for factual tasks, and evaluate against a test set.

**Q: How do you control LLM cost and latency?**
I: Cache repeated requests, keep prompts tight, retrieve fewer but better chunks, use smaller models for simple steps, stream responses, batch offline jobs, and track token usage per request.

**Q: Basic ML question: what is overfitting?**
I: When a model learns noise in the training data and performs poorly on new data. You detect it with a held-out validation set and reduce it with more data, regularization, simpler models or early stopping. I know the fundamentals, but my hands-on work is in data preparation and engineering, not model training.

**Q: Flask vs FastAPI?**
I: Flask is minimal and flexible and I've built production APIs with it. FastAPI adds type-hint-based validation through Pydantic, automatic OpenAPI docs and native async support, which suits I/O-heavy LLM calls.

**Q: How would you secure an LLM application?**
I: Treat retrieved documents and user input as untrusted (prompt injection), restrict what tools can do, use least-privilege IAM roles, keep secrets out of prompts and logs, filter sensitive data, and add rate limiting and audit logs.

## 6. Production Troubleshooting Scenarios

These are hypothetical scenarios. Answer with a clear method, and only use real stories from your own work where they actually happened.

**Scenario: LLM API calls start timing out or returning rate-limit errors.**
I'd check the provider status and our request volume in the logs, then add retries with exponential backoff and jitter, a request timeout, a concurrency limit and a fallback message. For non-urgent work I'd move calls onto a queue such as SQS so bursts are absorbed.

```python
import random
import time

def call_with_retry(fn, max_attempts=4):
    for attempt in range(max_attempts):
        try:
            return fn()
        except TimeoutError:
            if attempt == max_attempts - 1:
                raise
            time.sleep((2 ** attempt) + random.random())
```

**Scenario: The RAG system gives confident but wrong answers.**
First I'd separate retrieval from generation: log the retrieved chunks for failing questions. If the right chunk isn't retrieved, fix chunking, metadata or add hybrid search and reranking. If it is retrieved but ignored, fix the prompt and require citations. Then add the failing questions to an evaluation set.

**Scenario: A nightly Glue job fails halfway.**
Check the CloudWatch logs and Step Functions execution history, find the failing stage, check for schema drift or bad records, quarantine invalid rows, make the job idempotent so reruns don't duplicate data, and rerun from the failed step.

**Scenario: A Lambda consuming SQS keeps retrying the same message.**
It's likely a poison message. Configure a dead-letter queue with a max receive count, make the handler idempotent, set the visibility timeout above the function timeout, and alert on DLQ depth.

**Scenario: An API endpoint becomes slow.**
Measure first: find whether the time goes to the database, external calls or the app. Use EXPLAIN on slow queries, add indexes, remove N+1 queries, cache stable lookups and paginate large responses.

## 7. System Design

### Design a document question-answering service on AWS

1. **Ingestion:** documents land in S3; an event pushes a message to SQS; a Lambda or container worker extracts text, cleans it, chunks it with overlap and attaches metadata (source, date, access group).
2. **Indexing:** generate embeddings through an LLM API and store vectors with metadata in a vector database; keep raw chunks in S3 or a database.
3. **Query API:** a FastAPI service behind API Gateway authenticates the user, embeds the question, retrieves top-k chunks filtered by the user's access, optionally reranks, builds a grounded prompt and calls the LLM.
4. **Response:** return the answer with source references; stream for better perceived latency.
5. **Operations:** CloudWatch metrics for latency, errors, token usage and cost; logs of retrieved chunk IDs; an offline evaluation set; retries and DLQs for ingestion.
6. **Security:** IAM least privilege, encryption at rest, per-user document filtering, prompt-injection safeguards.

Tradeoffs to mention: chunk size vs. context, top-k vs. cost, managed vector database vs. self-hosted, synchronous vs. queued ingestion.

### Design an agent that answers questions about invoices using tools

Tools: search invoices, get invoice status, get payment history, each a validated internal API with read-only permissions. The agent loop has a maximum step count, a timeout, logging for every tool call and a human-review path for anything that would change data. This maps well to your experience with Step Functions workflows: explicit states, retries and error handling.

## 8. Coding Frameworks

### Python: minimal retrieval

```python
import numpy as np

def top_k(query_vec, doc_vecs, k=3):
    q = query_vec / np.linalg.norm(query_vec)
    d = doc_vecs / np.linalg.norm(doc_vecs, axis=1, keepdims=True)
    scores = d @ q
    return np.argsort(scores)[::-1][:k]

def build_prompt(question, chunks):
    context = '\n'.join(chunks)
    return ('Answer only from the context. If the answer is not there, say so.'
            f' Context: {context} Question: {question}')
```

### FastAPI: validated tool execution

```python
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI()

def get_invoice_status(invoice_id: str) -> dict:
    return {'invoice_id': invoice_id, 'status': 'PAID'}

TOOLS = {'get_invoice_status': get_invoice_status}

class ToolCall(BaseModel):
    name: str
    arguments: dict

@app.post('/tools/execute')
async def execute(call: ToolCall):
    tool = TOOLS.get(call.name)
    if tool is None:
        raise HTTPException(status_code=400, detail='Unknown tool')
    return {'result': tool(**call.arguments)}
```

### SQL: top 3 customers per month

```sql
WITH monthly AS (
  SELECT customer_id,
         DATE_FORMAT(invoice_date, '%Y-%m') AS invoice_month,
         SUM(amount) AS total_amount
  FROM invoices
  GROUP BY customer_id, invoice_month
), ranked AS (
  SELECT *, RANK() OVER (PARTITION BY invoice_month ORDER BY total_amount DESC) AS rnk
  FROM monthly
)
SELECT * FROM ranked WHERE rnk <= 3;
```

### PySpark: incremental load with deduplication

```python
from pyspark.sql import Window, functions as F

w = Window.partitionBy('invoice_id').orderBy(F.col('updated_at').desc())
latest = (df.filter(F.col('updated_at') > last_watermark)
            .withColumn('rn', F.row_number().over(w))
            .filter('rn = 1')
            .drop('rn'))
```

Coding approach: restate the problem, confirm inputs and edge cases, write the simple version, test it out loud, then discuss complexity and improvements.

## 9. STAR Behavioral Questions

Use your own real details for each story. Don't add numbers you can't back up.

**Tell me about a migration you led or contributed to.**
S: A legacy Printsoft document workflow handled finance documents. T: Move it to serverless AWS. A: I built Lambda/SQS/S3 workflows, integrated Oracle ORDS APIs and DynamoDB enrichment, and implemented conditional templates, naming and reprint logic. R: Manual document-processing effort dropped by 80%.

**Tell me about improving reliability.**
S: A finance data pipeline processing about 30GB+ daily. T: Reduce failures and time to detect them. A: Added CloudWatch monitoring, SES alerts, Teams notifications and error handling. R: Downtime fell by 40%.

**Tell me about a performance problem.**
S: Slow MySQL-backed business workflows. T: Improve query performance. A: Used stored procedures, views, functions, indexing and query rewrites. R: Describe the improvement you actually observed.

**Tell me about learning something new quickly.**
Use your RAG and tool-calling proof of concept once you've built it: what you learned, what broke and what you'd do differently.

**Why should we hire you without production RAG experience?**
I: The model call is a small part of an AI system. Data pipelines, APIs, retries, monitoring and security are most of the work, and I've done those in production. I'm closing the RAG and agent gap with hands-on projects, and I'm open about where I am.

## 10. Final Revision Checklist

- [ ] Rehearse the 60-second and 2-minute introductions out loud.
- [ ] Know every number and its project: 30GB+ daily and 40% downtime reduction belong to the finance data pipeline; 80% manual-effort reduction belongs to the document automation project.
- [ ] Be able to draw both AWS architectures from memory.
- [ ] Explain RAG, embeddings, chunking, reranking, tool calling and agents in plain words.
- [ ] Prepare honest answers for ML/deep learning, LangChain/LlamaIndex, vector databases, Bedrock/Azure OpenAI and MLOps.
- [ ] Practice the four code samples without notes.
- [ ] Review FastAPI basics: Pydantic models, dependency injection, async endpoints.
- [ ] Review SQL window functions, indexing and EXPLAIN.
- [ ] Prepare questions for the interviewer: how they evaluate LLM output quality, which models and vector stores they use, and how AI features are monitored in production.
- [ ] Check location, notice period and work-eligibility requirements for each posting before the call.
