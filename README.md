# Salesforce Duplicate Ticket Prevention POC

## Overview

This Proof-of-Concept (POC) AI system prevents Salesforce users from creating duplicate support tickets by intelligently analyzing user queries against a historic knowledge base. Instead of logging the same issue multiple times, the system uses advanced AI techniques to suggest if it's a duplicate, recommend existing solutions, or determine if a new ticket is needed.

### Key Features

- **Intelligent Duplicate Detection**: Uses vector embeddings and semantic similarity to find related historic issues
- **Advanced Reasoning**: Leverages NVIDIA's Nemotron model for sophisticated analysis of ticket relationships
- **Vector-Based Search**: Employs Pinecone vector database for fast, scalable similarity search
- **Structured Recommendations**: Provides clear guidance on whether to create new tickets or reference existing ones
- **RESTful APIs**: Clean FastAPI-based architecture for easy integration

## System Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   User Query    │    │   Retrieval     │    │   Reasoning     │
│   (Text Input)  │───▶│   API (Vector   │───▶│   API (NVIDIA   │
│                 │    │   Search)       │    │   Nemotron)     │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         ▼                       ▼                       ▼
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Query         │    │   Similar       │    │   Analysis      │
│   Processing    │    │   Tickets       │    │   Results       │
│   (Embeddings)  │    │   (Top-K)       │    │   (JSON)        │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

### Components

1. **Data Processing & Embeddings**

   - Converts ticket text (comments, resolutions, related objects) into 4096-dimensional vector embeddings
   - Uses NVIDIA NV-Embed-v1 model for high-quality semantic representations
   - Stores vectors in Pinecone for efficient similarity search

2. **Retrieval API (`apis/retrieval_api.py`)**

   - Accepts user queries and converts them to embeddings
   - Performs vector similarity search in Pinecone
   - Returns top-K most similar historic tickets with metadata
   - Includes vector distances and similarity scores for analysis

3. **Reasoning API (`apis/reasoning_api.py`)**

   - Analyzes retrieved tickets using NVIDIA Nemotron-Nano-9B-v2
   - Considers semantic similarity, ticket status, business context, and resolution details
   - Provides structured recommendations: DUPLICATE, NEW_TICKET, REFER_EXISTING, or NEED_MORE_INFO
   - Uses advanced prompt engineering for consistent, reliable outputs

4. **Testing Framework**
   - Comprehensive test suite (`test_reasoning.py`, `test_system.py`)
   - Health checks for both APIs
   - End-to-end workflow validation

## Data Sources

The system uses synthetic Salesforce ticket data with the following structure:

```json
{
  "id": 20000,
  "type": "incident",
  "comment": "Idea voting is not incrementing counts properly",
  "resolution": "Fixed voting logic in Apex for Idea counts",
  "status": "resolved",
  "assigned_team": "Dev Team",
  "related_object": "WorkOrder"
}
```

- **comment**: User issue description
- **resolution**: Root cause and fix details
- **status**: Current progress state
- **assigned_team**: Responsible team
- **related_object**: Salesforce entity type

Data is generated using `scripts/generate_context.py` to create realistic test scenarios.

## Tech Stack

- **Embeddings Model**: NVIDIA NV-Embed-v1 (4096 dimensions)
- **Reasoning Model**: NVIDIA Nemotron-Nano-9B-v2
- **Vector Database**: Pinecone (serverless, AWS us-east-1)
- **API Framework**: FastAPI with automatic OpenAPI documentation
- **LLM Integration**: OpenAI SDK configured for NVIDIA API
- **Data Validation**: Pydantic models for type safety
- **Logging**: Python logging for debugging and monitoring

## What We Learned

### 1. Retrieval-Augmented Generation (RAG) Architecture

- **Vector Search Fundamentals**: Learned how embeddings capture semantic meaning and enable efficient similarity search
- **Two-Stage Processing**: Separating retrieval (finding candidates) from reasoning (making decisions) provides better accuracy
- **Metadata Enrichment**: Combining vector similarity with structured data (status, team, resolution) improves recommendation quality

### 2. Pythonic AI Development

- **FastAPI Best Practices**: Building REST APIs with automatic documentation and validation
- **Async Processing**: Handling API calls efficiently with proper error handling
- **Modular Architecture**: Separating concerns between retrieval, reasoning, and data processing

### 3. Advanced Prompt Engineering

- **Structured Outputs**: Using JSON schemas to ensure consistent LLM responses
- **Context Window Management**: Balancing detail with token limits in reasoning prompts
- **Decision Frameworks**: Creating clear criteria for duplicate detection vs. new ticket creation

### 4. Vector Database Optimization

- **Batch Processing**: Efficiently handling large datasets with batch embedding generation
- **Similarity Metrics**: Understanding cosine similarity and its relationship to semantic relevance
- **Index Management**: Best practices for upserting and querying vector data

### 5. Production-Ready Considerations

- **Error Handling**: Robust exception handling for API failures and edge cases
- **Health Monitoring**: Implementing health endpoints for service reliability
- **Scalability Patterns**: Designing for concurrent users and large knowledge bases

## Setup Instructions

### Prerequisites

- Python 3.8+
- NVIDIA API key (for embeddings and LLM access)
- Pinecone account and API key
- Git

### Installation

1. Clone the repository
2. Install dependencies: `pip install -r requirements.txt`
3. Set up environment variables for API keys
4. Generate synthetic data using the provided scripts
5. Run the embedding generation process
6. Start the APIs and test the system

### Running the System

1. Start Retrieval API: `python apis/retrieval_api.py` (port 8002)
2. Start Reasoning API: `python apis/reasoning_api.py` (port 8003)
3. Run tests: `python test_reasoning.py`

## Future Scope

### Conversational AI Enhancement

- **Multi-turn Conversations**: Enable follow-up questions and clarifications
- **Context Preservation**: Maintain conversation history across multiple interactions
- **Natural Language Understanding**: Handle complex, multi-part queries and user clarifications

### Agentic Tools for Salesforce Actions

- **Automated Ticket Creation**: When system determines a new ticket is needed, automatically create it in Salesforce
- **Status Updates**: Update existing ticket status based on user feedback
- **Assignment Routing**: Automatically assign tickets to appropriate teams based on analysis
- **Resolution Tracking**: Link new tickets to similar resolved cases for faster resolution
- **Notification System**: Alert relevant teams when duplicates are detected

### Advanced Features

- **Real-time Learning**: Continuously update the knowledge base with new resolutions
- **Feedback Loop**: User confirmations improve future recommendations
- **Multi-modal Input**: Support for screenshots, logs, and other evidence types
- **Cross-system Integration**: Connect with ServiceNow, Jira, and other ticketing systems
- **Analytics Dashboard**: Track duplicate prevention metrics and system performance

### Enterprise Integration

- **SSO Integration**: Seamless authentication with Salesforce orgs
- **Audit Logging**: Complete traceability of AI decisions and actions
- **Compliance**: GDPR/CCPA compliance for handling sensitive ticket data
- **Scalability**: Support for enterprise-scale knowledge bases (millions of tickets)

## Testing

The system includes comprehensive tests for:

- API health checks
- End-to-end duplicate detection workflow
- Vector search accuracy
- Reasoning model outputs
- Error handling scenarios

Run the test suite to validate system functionality before deployment.

## Contributing

This POC demonstrates the power of combining vector search, LLM reasoning, and structured data analysis for intelligent ticket management. The modular architecture makes it easy to extend and customize for specific use cases.

## License

MIT License.</content>

## Run locally with ngrok (detailed)

This section explains how to run the whole POC locally and expose a single orchestrator endpoint via `ngrok` so Salesforce (Apex or LWC) can call it from your org. Instructions assume Windows PowerShell.

Prereqs

- `python` 3.8+ installed and on PATH
- `pip` and a virtualenv (recommended)
- `ngrok` installed (or downloaded) — see https://ngrok.com/download
- Your Salesforce org ready to accept a Remote Site Setting for the ngrok URL (Apex)

1. Create and activate a virtualenv (optional but recommended)

```powershell
python -m venv .venv; .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

2. Start the component APIs locally

- Retrieval API (default port `8002`):

```powershell
# in one terminal
python -m uvicorn apis.retrieval_api:app --host 0.0.0.0 --port 8002
```

- Reasoning API (default port `8003`):

```powershell
# in another terminal
python -m uvicorn apis.reasoning_api:app --host 0.0.0.0 --port 8003
```

- Test Orchestrator (single entrypoint, default port `8004`):

```powershell
# in a third terminal
python -m uvicorn apis.test_api:app --host 0.0.0.0 --port 8004
```

Notes:

- If you get "WinError 10013" when starting uvicorn, another process is already bound to the port. Check with:

```powershell
netstat -ano | findstr :8004
tasklist /FI "PID eq <PID_FROM_NETSTAT>"
Stop-Process -Id <PID_FROM_NETSTAT> -Force
```

3. Start ngrok and forward to the orchestrator (port 8004)

Run ngrok in a separate terminal. If you installed ngrok manually, run the downloaded binary. Example (ngrok v3 recommended):

```powershell
# Basic forwarding (may preserve Host header)
ngrok http 8004

# If you find Host header mismatches in logs, use host-header rewrite:
ngrok http 8004 --host-header="localhost:8004"
```

When ngrok starts it will print public HTTPS URL(s) like `https://abcd1234.ngrok-free.app`. Use that URL in Salesforce Remote Site Settings or in LWC fetch calls.

4. Configure Salesforce

- For Apex callouts:

  - Setup → Remote Site Settings → New Remote Site
  - Remote Site URL: `https://<your-ngrok-host>` (example: `https://abcd1234.ngrok-free.app`)
  - Save. Now Apex can call the ngrok URL.

- For LWC / browser fetch calls (dev only):
  - Setup → CSP Trusted Sites → New Trusted Site (add the ngrok hostname)
  - In production, don't use ngrok — deploy to a proper HTTPS endpoint and use Named Credentials / CSP & CORS properly.

5. Test end-to-end from PowerShell (mirror Apex)

```powershell
# Call the orchestrator root (Apex often hits root)
Invoke-RestMethod -Method Post -Uri https://<your-ngrok-host>/ -Body (@{query='sample issue'; top_k=3} | ConvertTo-Json) -ContentType 'application/json'

# Or call the test endpoint explicitly
Invoke-RestMethod -Method Post -Uri https://<your-ngrok-host>/test -Body (@{query='sample issue'; top_k=3} | ConvertTo-Json) -ContentType 'application/json'
```

6. Debugging tips

- If Salesforce/Apex shows `403` or `404`:

  - Confirm ngrok is running and forwarding to `localhost:8004`.
  - Use `Invoke-RestMethod` from your machine to call the ngrok URL — if that works but Salesforce fails, it's a Salesforce Remote Site issue.
  - Inspect the orchestrator's uvicorn logs — the request-logging middleware prints incoming method, path, and Host header.

- If you see `422 Unprocessable Entity` in Apex:
  - This usually means the JSON shape didn't match the server's Pydantic model. Use `/debug/echo` (added to the orchestrator) to see what Apex sent:

```powershell
Invoke-RestMethod -Method Post -Uri https://<your-ngrok-host>/debug/echo -Body (@{query='hello'; top_k=3} | ConvertTo-Json) -ContentType 'application/json'
```

- If the server logs show a different path than you expected (e.g., `/` vs `/test`):
  - Either change Apex to POST to `/test` or keep the server catch-all while you transition.

7. Security & cleanup notes

- The `debug` and `catch-all` endpoints are temporary and intended only for development. Remove them before deploying.
- In production:
  - Deploy the services behind a proper HTTPS endpoint (not ngrok)
  - Use Salesforce Named Credentials for Apex callouts instead of Remote Site Settings
  - Protect the orchestrator with an `X-Api-Key` header or OAuth flow and validate it server-side

8. Common commands summary (PowerShell)

```powershell
# Start each service
python -m uvicorn apis.retrieval_api:app --host 0.0.0.0 --port 8002
python -m uvicorn apis.reasoning_api:app --host 0.0.0.0 --port 8003
python -m uvicorn apis.test_api:app --host 0.0.0.0 --port 8004

# Start ngrok
ngrok http 8004 --host-header=localhost

# Test local
Invoke-RestMethod -Method Post -Uri http://localhost:8004/ -Body (@{query='hello'; top_k=3} | ConvertTo-Json) -ContentType 'application/json'

# Test via ngrok
Invoke-RestMethod -Method Post -Uri https://<your-ngrok-host>/debug/echo -Body (@{query='hello'; top_k=3} | ConvertTo-Json) -ContentType 'application/json'
```

If you want, I can also:

- Add an optional `X-Api-Key` requirement to `apis/test_api.py` so the endpoint rejects unauthenticated calls (quick security step for ngrok exposure).
- Remove the debug endpoints and catch-all once you confirm Salesforce integration works.

Paste the output of the `Invoke-RestMethod` to `https://<your-ngrok-host>/debug/echo` and the uvicorn logs if you want me to continue troubleshooting any remaining 403/404/422 issues.
<parameter name="filePath">c:\Coding\AI\L3_Analyzer_POC\README.md
