import os
from dotenv import load_dotenv
import logging
from typing import List, Dict, Any, Optional
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from openai import OpenAI
from pinecone import Pinecone

load_dotenv()    
# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Salesforce Ticket Retrieval API",
    description="API for retrieving similar tickets using vector search",
    version="1.0.0"
)

# Add CORS middleware for frontend integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize clients
openai_client = OpenAI(
    api_key=os.getenv("OPENAI_API_KEY"),
    base_url="https://integrate.api.nvidia.com/v1"
)

pc = Pinecone(api_key=os.getenv("PINECONE_API_KEY"))
index_name = "salesforce-tickets"
index = pc.Index(index_name)

# Pydantic models
class RetrievalRequest(BaseModel):
    query: str
    top_k: int = 10  # Increased default for better analysis

class TicketMatch(BaseModel):
    id: int
    score: float
    type: str
    comment: str
    resolution: str
    status: str
    assigned_team: str
    related_object: str
    vector: Optional[List[float]] = None  # Add vector embeddings
    vector_distance: Optional[float] = None  # Cosine distance

class RetrievalResponse(BaseModel):
    query: str
    matches: List[TicketMatch]
    total_matches: int

def generate_query_embedding(query: str) -> List[float]:
    """Generate embedding for the user query using NVIDIA NV-Embed-v1."""
    try:
        response = openai_client.embeddings.create(
            input=[query],
            model="nvidia/nv-embed-v1",
            encoding_format="float",
            extra_body={"input_type": "query", "truncate": "NONE"}
        )
        return response.data[0].embedding
    except Exception as e:
        logger.error(f"Error generating embedding for query '{query}': {e}")
        raise HTTPException(status_code=500, detail=f"Embedding generation failed: {str(e)}")

def search_similar_tickets(query_embedding: List[float], top_k: int) -> List[Dict[str, Any]]:
    """Search for similar tickets in Pinecone index."""
    try:
        results = index.query(
            vector=query_embedding,
            top_k=top_k,
            include_metadata=True,
            include_values=True  # Include vector embeddings
        )

        matches = []
        for match in results.matches:
            metadata = match.metadata
            matches.append({
                "id": int(metadata["id"]),
                "score": float(match.score),
                "type": metadata["type"],
                "comment": metadata["comment"],
                "resolution": metadata["resolution"],
                "status": metadata["status"],
                "assigned_team": metadata["assigned_team"],
                "related_object": metadata["related_object"],
                "vector": match.values,  # Include vector embeddings
                "vector_distance": 1.0 - match.score  # Convert similarity to distance
            })

        return matches
    except Exception as e:
        logger.error(f"Error searching Pinecone: {e}")
        raise HTTPException(status_code=500, detail=f"Vector search failed: {str(e)}")

@app.post("/retrieve", response_model=RetrievalResponse)
async def retrieve_similar_tickets(request: RetrievalRequest):
    """
    Retrieve similar tickets based on user query.

    - **query**: The user's problem description
    - **top_k**: Number of similar tickets to retrieve (default: 5)
    """
    try:
        logger.info(f"Processing retrieval request for query: '{request.query}'")

        # Generate embedding for the query
        query_embedding = generate_query_embedding(request.query)
        logger.info(f"Generated embedding with {len(query_embedding)} dimensions")

        # Search for similar tickets
        matches = search_similar_tickets(query_embedding, request.top_k)
        logger.info(f"Found {len(matches)} similar tickets")

        # Prepare response
        response = RetrievalResponse(
            query=request.query,
            matches=matches,
            total_matches=len(matches)
        )

        return response

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Unexpected error in retrieval: {e}")
        raise HTTPException(status_code=500, detail=f"Retrieval failed: {str(e)}")

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "service": "retrieval-api"}

@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "message": "Salesforce Ticket Retrieval API",
        "version": "1.0.0",
        "endpoints": {
            "POST /retrieve": "Retrieve similar tickets",
            "GET /health": "Health check"
        }
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8002)
