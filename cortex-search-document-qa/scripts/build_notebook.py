"""Build cortex_search_document_qa.ipynb (Snowflake Workspace notebook, nbformat 4.5).

Run from the guide folder:  python3 scripts/build_notebook.py
"""
import json
import uuid
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "cortex_search_document_qa.ipynb"
cells = []


def md(text):
    cells.append({"cell_type": "markdown", "id": uuid.uuid4().hex[:8], "metadata": {},
                  "source": text.strip("\n").splitlines(keepends=True)})


def sql(name, text):
    body = f"%%sql -r {name}\n" + text.strip("\n")
    cells.append({"cell_type": "code", "id": uuid.uuid4().hex[:8], "execution_count": None,
                  "metadata": {"language": "sql", "name": name, "resultVariableName": name},
                  "outputs": [], "source": body.splitlines(keepends=True)})


PARSE_SELECT = """
WITH files AS (
    SELECT RELATIVE_PATH,
           RELATIVE_PATH ILIKE ANY ('%.png', '%.jpg', '%.jpeg', '%.tif', '%.tiff') AS IS_IMAGE
    FROM DIRECTORY(@DOC_SEARCH_DEMO.BANK.DOCUMENTS)
    {where}
),
parsed AS (
    SELECT RELATIVE_PATH,
           IFF(IS_IMAGE, 'OCR', 'LAYOUT') AS PARSE_MODE,
           IFF(IS_IMAGE,
               AI_PARSE_DOCUMENT(TO_FILE('@DOC_SEARCH_DEMO.BANK.DOCUMENTS', RELATIVE_PATH),
                                 {{'mode': 'OCR'}}),
               AI_PARSE_DOCUMENT(TO_FILE('@DOC_SEARCH_DEMO.BANK.DOCUMENTS', RELATIVE_PATH),
                                 {{'mode': 'LAYOUT', 'page_split': TRUE}})
           ) AS RESULT
    FROM files
)
SELECT RELATIVE_PATH                                              AS FILE_NAME,
       PARSE_MODE,
       COALESCE(p.value:index::INT, 0) + 1                        AS PAGE_NUMBER,
       COALESCE(p.value:content::VARCHAR, RESULT:content::VARCHAR) AS PAGE_TEXT
FROM parsed,
     LATERAL FLATTEN(input => RESULT:pages, OUTER => TRUE) p
"""

CHUNK_SELECT = """
SELECT FILE_NAME,
       PAGE_NUMBER,
       c.index + 1 AS CHUNK_NUMBER,
       'Source: ' || FILE_NAME || ', page ' || PAGE_NUMBER || '\\n\\n' || c.value::VARCHAR AS CHUNK_TEXT
FROM DOC_SEARCH_DEMO.BANK.DOCUMENT_PAGES,
     LATERAL FLATTEN(input => SNOWFLAKE.CORTEX.SPLIT_TEXT_RECURSIVE_CHARACTER(
         PAGE_TEXT, 'markdown', 1500, 200)) c
"""

md("""
# Document Q&A with Cortex Search

Upload a document, make it searchable, and ask questions over it, all inside Snowflake.

```
PDF / image  ->  stage  ->  AI_PARSE_DOCUMENT  ->  pages  ->  chunks  ->  Cortex Search  ->  Cortex Agent
```

| Step | What happens | Object |
| --- | --- | --- |
| 1 | Database, warehouse, encrypted stage | `DOC_SEARCH_DEMO.BANK.DOCUMENTS` |
| 2 | Upload documents | files on the stage |
| 3 | Parse to text: LAYOUT for digital files, OCR for scans | `DOCUMENT_PAGES` |
| 4 | Split pages into retrieval-sized chunks | `DOCUMENT_CHUNKS` |
| 5 | Index the chunks (embeddings are created for you) | `BANK_DOCUMENT_SEARCH` |
| 6 | Query the index directly | `SEARCH_PREVIEW` |
| 7 | Agent that answers with citations | `BANK_DOCUMENT_ASSISTANT` |
| 8 | Upload a new document and ask about it | |

The sample documents in `sample_documents/` are fictional: a lending policy, a fee schedule,
an account-opening FAQ, and a scanned exception memo (PNG) that exercises the OCR path.

Requires the `SNOWFLAKE.CORTEX_USER` database role. Steps 1 and 7 create objects, so run them as a
role that can create databases and agents (the example uses `ACCOUNTADMIN`).
""")

md("""
## 1. Foundation

The stage uses server-side encryption, which Cortex document functions require. The directory table
lets SQL list the files on the stage.
""")
sql("setup", """
USE ROLE ACCOUNTADMIN;

CREATE DATABASE IF NOT EXISTS DOC_SEARCH_DEMO;
CREATE SCHEMA IF NOT EXISTS DOC_SEARCH_DEMO.BANK;

CREATE WAREHOUSE IF NOT EXISTS DOC_SEARCH_WH
    WAREHOUSE_SIZE = 'XSMALL' AUTO_SUSPEND = 60 AUTO_RESUME = TRUE INITIALLY_SUSPENDED = TRUE;
USE WAREHOUSE DOC_SEARCH_WH;

CREATE STAGE IF NOT EXISTS DOC_SEARCH_DEMO.BANK.DOCUMENTS
    DIRECTORY = (ENABLE = TRUE)
    ENCRYPTION = (TYPE = 'SNOWFLAKE_SSE');
""")

md("""
## 2. Upload documents

Pick one:

- **Snowsight:** Catalog > Database Explorer > `DOC_SEARCH_DEMO` > `BANK` > Stages > `DOCUMENTS` > **+ Files**,
  then select the files in `sample_documents/`.
- **CLI:** `snow stage copy "sample_documents/*" @DOC_SEARCH_DEMO.BANK.DOCUMENTS`

Then refresh the directory table and confirm the files are there.
""")
sql("staged_files", """
ALTER STAGE DOC_SEARCH_DEMO.BANK.DOCUMENTS REFRESH;

SELECT RELATIVE_PATH, SIZE, LAST_MODIFIED
FROM DIRECTORY(@DOC_SEARCH_DEMO.BANK.DOCUMENTS)
ORDER BY RELATIVE_PATH;
""")

md("""
## 3. Parse documents into text

`AI_PARSE_DOCUMENT` turns each file into text, choosing the mode by file type:

- **LAYOUT** for digital PDFs, DOCX and PPTX. It keeps headings and tables (as markdown) and, with
  `page_split`, returns one entry per page.
- **OCR** for images and scans. It reads characters from pixels and returns one `content` field.
  Call it without `page_split`: on an image, OCR with `page_split` returned neither `pages` nor `content`.

The `COALESCE` and `OUTER => TRUE` below handle both output shapes, so every file becomes one row
per page. Billing is per page processed (one image file = one page).
""")
sql("document_pages", f"""
CREATE OR REPLACE TABLE DOC_SEARCH_DEMO.BANK.DOCUMENT_PAGES AS
{PARSE_SELECT.format(where='').strip()};

SELECT FILE_NAME, PARSE_MODE, PAGE_NUMBER, LEFT(PAGE_TEXT, 150) AS PREVIEW
FROM DOC_SEARCH_DEMO.BANK.DOCUMENT_PAGES
ORDER BY FILE_NAME, PAGE_NUMBER;
""")

md("""
## 4. Chunk the pages

Search works best on passages of a few hundred words rather than whole documents.
`SPLIT_TEXT_RECURSIVE_CHARACTER` splits on markdown boundaries (headings, paragraphs) into chunks of
up to 1,500 characters with a 200-character overlap, so an answer that spans a break is not lost.

Each chunk starts with `Source: <file>, page <n>`. Search only indexes the text column, so putting the
source in the text is what lets the agent cite the page.
""")
sql("document_chunks", f"""
CREATE OR REPLACE TABLE DOC_SEARCH_DEMO.BANK.DOCUMENT_CHUNKS AS
{CHUNK_SELECT.strip()};

SELECT FILE_NAME, PAGE_NUMBER, CHUNK_NUMBER, LENGTH(CHUNK_TEXT) AS CHARS
FROM DOC_SEARCH_DEMO.BANK.DOCUMENT_CHUNKS
ORDER BY FILE_NAME, PAGE_NUMBER, CHUNK_NUMBER;
""")

md("""
## 5. Create the Cortex Search service

This is the step where the vector embeddings come in, and you do not create them yourself.
The service embeds `CHUNK_TEXT`, builds a hybrid index (vector plus keyword, with reranking),
and keeps it in sync with the source query:

- `ON CHUNK_TEXT`: the column that gets searched.
- `ATTRIBUTES FILE_NAME`: columns you can filter on, for example to search one document.
- `TARGET_LAG`: how fresh the index stays. New rows in `DOCUMENT_CHUNKS` are picked up within this lag,
  or right away with `ALTER CORTEX SEARCH SERVICE ... REFRESH`.
""")
sql("search_service", """
CREATE OR REPLACE CORTEX SEARCH SERVICE DOC_SEARCH_DEMO.BANK.BANK_DOCUMENT_SEARCH
    ON CHUNK_TEXT
    ATTRIBUTES FILE_NAME
    WAREHOUSE = DOC_SEARCH_WH
    TARGET_LAG = '1 hour'
    AS SELECT CHUNK_TEXT, FILE_NAME, PAGE_NUMBER
       FROM DOC_SEARCH_DEMO.BANK.DOCUMENT_CHUNKS;
""")

md("""
## 6. Query the index directly

`SEARCH_PREVIEW` returns the best-matching chunks. The question uses different words than the documents
("cash-out refi limit" vs. "loan-to-value"), which is where semantic search beats keyword search.
Note that the scanned memo is returned alongside the policy: OCR made the image searchable.
""")
sql("search_results", """
SELECT r.value:FILE_NAME::VARCHAR   AS FILE_NAME,
       r.value:PAGE_NUMBER::INT     AS PAGE_NUMBER,
       LEFT(r.value:CHUNK_TEXT::VARCHAR, 250) AS SNIPPET
FROM TABLE(FLATTEN(PARSE_JSON(SNOWFLAKE.CORTEX.SEARCH_PREVIEW(
    'DOC_SEARCH_DEMO.BANK.BANK_DOCUMENT_SEARCH',
    '{"query": "what is the cash-out refi limit", "columns": ["CHUNK_TEXT", "FILE_NAME", "PAGE_NUMBER"], "limit": 3}'
)):results)) r;
""")

md("""
Filter on an attribute to search one document only:
""")
sql("filtered_search", """
SELECT r.value:PAGE_NUMBER::INT AS PAGE_NUMBER,
       LEFT(r.value:CHUNK_TEXT::VARCHAR, 250) AS SNIPPET
FROM TABLE(FLATTEN(PARSE_JSON(SNOWFLAKE.CORTEX.SEARCH_PREVIEW(
    'DOC_SEARCH_DEMO.BANK.BANK_DOCUMENT_SEARCH',
    '{"query": "wire transfer fees", "columns": ["CHUNK_TEXT", "PAGE_NUMBER"],
      "filter": {"@eq": {"FILE_NAME": "deposit_fee_schedule.pdf"}}, "limit": 3}'
)):results)) r;
""")

md("""
## 7. Cortex Agent over the search service

Search returns passages. The agent retrieves them, then writes an answer with citations.
It is created in `SNOWFLAKE_INTELLIGENCE.AGENTS` with a `color` in the profile, which makes it
available in Snowflake CoWork. The same agent can take a `cortex_analyst_text_to_sql` tool over a
semantic view, so one agent can answer from both documents and tables.
""")
sql("create_agent", """
CREATE DATABASE IF NOT EXISTS SNOWFLAKE_INTELLIGENCE;
CREATE SCHEMA IF NOT EXISTS SNOWFLAKE_INTELLIGENCE.AGENTS;

CREATE OR REPLACE AGENT SNOWFLAKE_INTELLIGENCE.AGENTS.BANK_DOCUMENT_ASSISTANT
  COMMENT = 'Answers questions over uploaded bank policy documents using Cortex Search'
  PROFILE = '{"display_name": "Bank Document Assistant", "color": "blue"}'
  FROM SPECIFICATION
  $$
  models:
    orchestration: auto
  instructions:
    response: >
      Answer only from the retrieved documents. Cite the file name and page for every fact,
      for example "(residential_lending_policy.pdf, page 1)". If the documents do not answer
      the question, say so.
    orchestration: >
      Use the bank_documents tool for every question about policies, fees, account opening,
      lending limits, or exception memos.
  tools:
    - tool_spec:
        type: cortex_search
        name: bank_documents
        description: Parsed bank policy documents, fee schedules, FAQs, and scanned memos.
  tool_resources:
    bank_documents:
      search_service: DOC_SEARCH_DEMO.BANK.BANK_DOCUMENT_SEARCH
      max_results: 5
      title_column: FILE_NAME
      id_column: FILE_NAME
  $$;
""")

md("""
Ask the agent a question that needs two documents: the scanned memo and the lending policy.
In CoWork, pick **Bank Document Assistant** and ask the same question there. If your account has a
CoWork object (`SHOW SNOWFLAKE INTELLIGENCES` returns a row), the picker only lists agents added to it:

```sql
ALTER SNOWFLAKE INTELLIGENCE <your_object> ADD AGENT SNOWFLAKE_INTELLIGENCE.AGENTS.BANK_DOCUMENT_ASSISTANT;
```
""")
sql("agent_answer", """
SELECT c.value:text::VARCHAR AS ANSWER
FROM (
    SELECT TRY_PARSE_JSON(SNOWFLAKE.CORTEX.DATA_AGENT_RUN(
        'SNOWFLAKE_INTELLIGENCE.AGENTS.BANK_DOCUMENT_ASSISTANT',
        '{"messages": [{"role": "user", "content": [{"type": "text",
          "text": "Was the Riverside cash-out refinance exception within policy, and what was the policy limit?"}]}]}'
    )) AS r
), LATERAL FLATTEN(r:content) c
WHERE c.value:type = 'text';
""")

md("""
## 8. Upload a new document and ask about it

1. Upload any PDF, DOCX, PPTX or image to the stage (same as step 2). To try it, use
   `upload_during_demo/safe_deposit_box_terms.pdf`.
2. Run the cell below. It parses **only files not yet in `DOCUMENT_PAGES`**, adds their chunks, and
   refreshes the search service, so existing documents are not re-parsed or re-billed.
3. Ask the agent about the new document (change the question in the last cell, or use CoWork).

In production, a stream on the stage and a task would run this step automatically as files land.
""")
sql("ingest_new", f"""
ALTER STAGE DOC_SEARCH_DEMO.BANK.DOCUMENTS REFRESH;

INSERT INTO DOC_SEARCH_DEMO.BANK.DOCUMENT_PAGES (FILE_NAME, PARSE_MODE, PAGE_NUMBER, PAGE_TEXT)
{PARSE_SELECT.format(where='WHERE RELATIVE_PATH NOT IN (SELECT FILE_NAME FROM DOC_SEARCH_DEMO.BANK.DOCUMENT_PAGES)').strip()};

INSERT INTO DOC_SEARCH_DEMO.BANK.DOCUMENT_CHUNKS (FILE_NAME, PAGE_NUMBER, CHUNK_NUMBER, CHUNK_TEXT)
{CHUNK_SELECT.strip()}
WHERE FILE_NAME NOT IN (SELECT FILE_NAME FROM DOC_SEARCH_DEMO.BANK.DOCUMENT_CHUNKS);

ALTER CORTEX SEARCH SERVICE DOC_SEARCH_DEMO.BANK.BANK_DOCUMENT_SEARCH REFRESH;

SELECT FILE_NAME, COUNT(*) AS CHUNKS
FROM DOC_SEARCH_DEMO.BANK.DOCUMENT_CHUNKS
GROUP BY FILE_NAME
ORDER BY FILE_NAME;
""")

sql("new_doc_answer", """
SELECT c.value:text::VARCHAR AS ANSWER
FROM (
    SELECT TRY_PARSE_JSON(SNOWFLAKE.CORTEX.DATA_AGENT_RUN(
        'SNOWFLAKE_INTELLIGENCE.AGENTS.BANK_DOCUMENT_ASSISTANT',
        '{"messages": [{"role": "user", "content": [{"type": "text",
          "text": "How much does it cost to replace a lost safe deposit box key?"}]}]}'
    )) AS r
), LATERAL FLATTEN(r:content) c
WHERE c.value:type = 'text';
""")

md("""
## Cleanup

```sql
DROP AGENT SNOWFLAKE_INTELLIGENCE.AGENTS.BANK_DOCUMENT_ASSISTANT;
DROP DATABASE DOC_SEARCH_DEMO;
DROP WAREHOUSE DOC_SEARCH_WH;
```
""")

nb = {
    "cells": cells,
    "metadata": {
        "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "language_info": {"name": "python"},
    },
    "nbformat": 4,
    "nbformat_minor": 5,
}
OUT.write_text(json.dumps(nb, indent=1) + "\n")
print("wrote", OUT.name, len(cells), "cells")
