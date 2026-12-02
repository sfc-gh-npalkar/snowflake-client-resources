# Snowflake Client Resources

A collection of guides, demos, and reference materials for Snowflake capabilities.

## Contents

| Resource | Description |
|----------|-------------|
| [credit-risk-ml](credit-risk-ml/) | End-to-end machine learning on Snowflake — feature store, model training, model registry, SQL inference, automated scoring, monitoring, and a Streamlit decisioning app |
| [feature-store-spines](feature-store-spines/) | Defining features once and reusing them across models — entity and feature views on a refresh schedule, event, snapshot, and application spines with point-in-time training sets, the production cost of a naive join, Shapley explanations from the Model Registry, and batch scoring on the same features |
| [realtime-anomaly-detection](realtime-anomaly-detection/) | Near real-time anomaly detection on a high-volume event stream — Dynamic Tables, `SNOWFLAKE.ML.ANOMALY_DETECTION`, task/alert push notifications, and a Cortex Agent for natural-language investigation |
| [multi-invoice-document-splitting](multi-invoice-document-splitting/) | Splitting a scanned PDF containing many invoices into one row per invoice — `AI_PARSE_DOCUMENT`, `AI_CLASSIFY` and `AI_EXTRACT`, page-level classification to exclude supporting documents, and credit memos signed negative |
| [call-transcript-lead-scoring](call-transcript-lead-scoring/) | Turning unstructured call transcripts into scored, governed leads — `AI_EXTRACT`, `AI_CLASSIFY`, `AI_SUMMARIZE_AGG`, `AI_COUNT_TOKENS` for cost sizing, a semantic view with verified queries, a Snowpark propensity model served as a UDF, and a Cortex Agent that routes between population queries and per-record scoring |
| [domain-risk-detection-demo](domain-risk-detection-demo/) | Detecting abusive domain registrations — Feature Store, Model Registry, Dynamic Tables, Cortex AI functions, and a Streamlit investigation app |
| [dcm-github-deployment](dcm-github-deployment/) | Deploying Snowflake objects from a Git repo with DCM Projects — test in DEV from the CLI, plan PROD on pull request, deploy PROD on merge via GitHub Actions, with no passwords or keys stored in GitHub, plus a Cursor skill that walks you through setup |
| [voice-note-crm-capture](voice-note-crm-capture/) | Turning associates' voice notes into reviewed CRM updates on Snowflake Postgres — `AI_TRANSCRIBE`, `AI_COMPLETE` with a JSON schema, stream-triggered serverless tasks, a review queue with conflict detection, and a Snowpark write-back to Postgres over an external access integration |
| [snowflake-postgres-sync](snowflake-postgres-sync/) | Serving Snowflake data to an app from Snowflake Postgres, and mirroring app data back — a schema-level mirror that picks up new tables automatically, and a stream-driven sync that pushes only changed rows to Postgres |
| [cortex-search-document-qa](cortex-search-document-qa/) | Uploading documents and asking questions over them — `AI_PARSE_DOCUMENT` in LAYOUT and OCR modes, page-aware chunking, a Cortex Search service, a Cortex Agent that cites file and page, and incremental adds of new documents, as a step-by-step notebook |

---

## About

These resources are intended as practical starting points and reference implementations. Each folder is self-contained with its own README explaining the capability and how to use the included code.

For questions or additional resources, reach out to your Snowflake account team.
