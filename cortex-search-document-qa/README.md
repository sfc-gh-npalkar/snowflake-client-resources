# Document Q&A with Cortex Search

Upload a document, make it searchable, and ask questions over it with citations. Everything runs inside Snowflake.

```
PDF / image  ->  stage  ->  AI_PARSE_DOCUMENT  ->  pages  ->  chunks  ->  Cortex Search  ->  Cortex Agent
```

## What it does

1. **Parse** each file with `AI_PARSE_DOCUMENT`: LAYOUT mode for digital PDFs (keeps headings and tables, one row per page), OCR mode for scans and images.
2. **Chunk** each page with `SPLIT_TEXT_RECURSIVE_CHARACTER` (1,500 characters, 200 overlap). Each chunk is prefixed with its file name and page.
3. **Index** the chunks with a Cortex Search service. The service creates the embeddings and keeps the index in sync. You do not manage vectors yourself.
4. **Ask** a Cortex Agent, which retrieves passages and answers with file and page citations. It appears in Snowflake CoWork.
5. **Add a document**: upload a file and run one cell. Only the new file gets parsed, and the index refreshes.

## Files

| File | Purpose |
| --- | --- |
| `cortex_search_document_qa.ipynb` | The walkthrough. Run it top to bottom in a Snowsight Workspace |
| `sample_documents/` | Fictional lending policy, fee schedule, account FAQ, and a scanned exception memo (PNG) |
| `upload_during_demo/` | A document to upload in step 8 |
| `scripts/make_sample_documents.py` | Regenerates the sample documents |
| `scripts/build_notebook.py` | Regenerates the notebook |

## Setup

1. In Snowsight, open **Projects > Workspaces** and import `cortex_search_document_qa.ipynb`.
2. Run step 1, upload `sample_documents/` to the `DOCUMENTS` stage (step 2), then run the remaining cells in order.
3. If your account has a Snowflake CoWork object, add the agent to it so it shows in the picker:
   ```sql
   ALTER SNOWFLAKE INTELLIGENCE <your_object> ADD AGENT SNOWFLAKE_INTELLIGENCE.AGENTS.BANK_DOCUMENT_ASSISTANT;
   ```

Requires the `SNOWFLAKE.CORTEX_USER` database role. The notebook uses `ACCOUNTADMIN` to create the database and agent.

## Notes from testing

- **OCR output differs by mode.** On an image, `AI_PARSE_DOCUMENT` OCR without `page_split` returns a single `content` field. With `page_split` it returned neither `pages` nor `content`. The parse step calls OCR without `page_split` and coalesces both shapes.
- **Put the page in the chunk text.** The first agent build cited section numbers instead of pages, because search only indexes the text column. Prefixing each chunk with `Source: <file>, page <n>` fixed the citations.
- **Semantic match across wording.** "What is the cash-out refi limit" returned the loan-to-value table and the scanned memo, even though neither uses the word "limit".
- **Cross-document answers.** Asked whether a scanned exception memo was within policy, the agent combined the OCR'd memo with the policy. It also said which question the documents could not answer (the 5% exception cap, because there were no origination counts).
- **Incremental adds.** Step 8 parsed and indexed one new PDF. The agent answered a question about it immediately after `ALTER CORTEX SEARCH SERVICE ... REFRESH`.

## Extending it

- **Automate ingestion:** add a stream on the stage and a task that runs the step 8 SQL when files land.
- **Combine with tables:** add a `cortex_analyst_text_to_sql` tool over a semantic view to the same agent, so one question can use both metrics and documents.
- **Filter:** add columns such as document type or business line to `ATTRIBUTES` and filter searches on them.

## Cleanup

```sql
DROP AGENT SNOWFLAKE_INTELLIGENCE.AGENTS.BANK_DOCUMENT_ASSISTANT;
DROP DATABASE DOC_SEARCH_DEMO;
DROP WAREHOUSE DOC_SEARCH_WH;
```
