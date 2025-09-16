import os
from dotenv import load_dotenv
import logging
import json
from typing import List, Dict, Any, Optional
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from openai import OpenAI


load_dotenv()               
# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Salesforce Ticket Reasoning API",
    description="API for analyzing retrieved tickets and making duplicate decisions",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize NVIDIA GPT client
openai_client = OpenAI(
    api_key = os.getenv("OPENAI_API_KEY"),
    base_url = "https://integrate.api.nvidia.com/v1"
)

# Pydantic models
class TicketMatch(BaseModel):
    id: int
    score: float
    type: str
    comment: str
    resolution: str
    status: str
    assigned_team: str
    related_object: str
    vector: Optional[List[float]] = None
    vector_distance: Optional[float] = None


class ReasoningRequest(BaseModel):
    query: str
    matches: List[TicketMatch]


class ReasoningResponse(BaseModel):
    recommendation: str  # "DUPLICATE", "NEW_TICKET", "REFER_EXISTING", "NEED_MORE_INFO"
    confidence: float
    explanation: str
    suggested_action: str
    primary_match_id: Optional[int] = None
    clarifying_questions: Optional[List[str]] = None
    # User-facing fields (concise, non-technical) for sales/support agents
    user_message: Optional[str] = None
    do_not_create: bool = False
    referenced_ticket_ids: Optional[List[int]] = None

def build_reasoning_prompt(user_query: str, matches: List[TicketMatch]) -> str:
    """Build the prompt for NVIDIA Nemotron to analyze tickets."""

    prompt = """You are an expert Salesforce ticket analysis system. Your task is to analyze a user's problem description against retrieved similar tickets and make an intelligent recommendation."""

    prompt += f"""

CURRENT USER QUERY: "{user_query}"

RETRIEVED SIMILAR TICKETS:
"""

    for i, match in enumerate(matches, 1):
        vector_info = ""
        if match.vector:
            vector_info = f"""
- Vector Distance: {match.vector_distance:.3f}
- Vector Dimensions: {len(match.vector)}"""

        prompt += f"""
TICKET {i}:
- ID: {match.id}
- Similarity Score: {match.score:.3f} (higher = more similar){vector_info}
- Status: {match.status}
- Type: {match.type}
- Assigned Team: {match.assigned_team}
- Related Object: {match.related_object}
- Comment: {match.comment}
- Resolution: {match.resolution}
"""

    prompt += """

ANALYSIS INSTRUCTIONS:
1. VECTOR-BASED SIMILARITY ANALYSIS:
   - Similarity Score > 0.85: Very high similarity, likely duplicate
   - Similarity Score 0.6-0.85: Moderate similarity, needs careful analysis
   - Similarity Score < 0.6: Low similarity, probably new issue
   - Vector Distance: Lower distance = higher similarity in vector space

2. SEMANTIC COMPARISON:
   - Compare the meaning and intent of the user query vs. each ticket
   - Consider synonyms: "not working" = "broken" = "failing" = "malfunctioning"
   - Look for same root cause or symptoms

3. CONTEXT ANALYSIS:
   - Check ticket status: resolved vs. open vs. in progress
   - Consider assigned_team and related_object for relevance
   - Examine resolution details to see if issue was actually fixed

4. VECTOR CLUSTERING INSIGHT:
   - Tickets with very similar vectors (distance < 0.2) are likely the same issue
   - Analyze vector patterns to identify systemic vs. isolated problems

3. DECISION CRITERIA:
   - DUPLICATE: High similarity (>0.85) + resolved status + same symptoms + low vector distance
   - REFER_EXISTING: High similarity (>0.85) + open status + same issue + very low vector distance (<0.2)
   - NEW_TICKET: Low similarity (<0.6) across all matches + high vector distances
   - NEED_MORE_INFO: Moderate similarity (0.6-0.85) or ambiguous vector patterns

4. BUSINESS RULES:
   - Prioritize the most recent resolved ticket for duplicates
   - Consider ticket age (older resolved tickets may not be relevant)
   - Same related_object + same symptoms = higher duplicate probability

RESPONSE FORMAT: Return ONLY a valid JSON object with this exact structure:
{
  "recommendation": "DUPLICATE|NEW_TICKET|REFER_EXISTING|NEED_MORE_INFO",
  "confidence": 0.0-1.0,
  "explanation": "Detailed reasoning for the decision",
  "suggested_action": "What the user should do next",
  "primary_match_id": ticket_id_or_null,
  "clarifying_questions": ["question1", "question2"] // only if NEED_MORE_INFO
}

Analyze the tickets and provide your recommendation:
"""

    return prompt

def analyze_with_gpt(prompt: str) -> Dict[str, Any]:
    """Send prompt to NVIDIA Nemotron model and get analysis."""
    try:
        # Add thinking instruction to prompt
        thinking_prompt = f"{prompt}"

        response = openai_client.chat.completions.create(
            model="moonshotai/kimi-k2-instruct",
            messages=[{"role": "user", "content": thinking_prompt}],
            temperature=0.6,
            top_p=0.95,
            max_tokens=2048,
            frequency_penalty=0,
            presence_penalty=0,
            stream=True,
            extra_body={
                "min_thinking_tokens": 1024,
                "max_thinking_tokens": 2048
            }
        )

        # Collect streaming response
        full_content = ""
        for chunk in response:
            reasoning = getattr(chunk.choices[0].delta, "reasoning_content", None)
            if reasoning:
                full_content += reasoning
            if chunk.choices[0].delta.content is not None:
                full_content += chunk.choices[0].delta.content

        # Clean up the response
        content = full_content.strip()

        # Try to parse as JSON
        try:
            result = json.loads(content)
            return result
        except json.JSONDecodeError:
            # If not valid JSON, try to extract JSON from the response
            import re
            json_match = re.search(r'\{.*\}', content, re.DOTALL)
            if json_match:
                result = json.loads(json_match.group())
                return result
            else:
                raise ValueError(f"Could not parse GPT response as JSON: {content}")

    except Exception as e:
        logger.error(f"Error calling NVIDIA Nemotron: {e}")
        raise HTTPException(status_code=500, detail=f"Nemotron analysis failed: {str(e)}")

def validate_gpt_response(response: Dict[str, Any]) -> Dict[str, Any]:
    """Validate and clean the GPT response."""
    required_fields = ["recommendation", "confidence", "explanation", "suggested_action"]

    # Check required fields
    for field in required_fields:
        if field not in response:
            response[field] = f"Missing {field}"

    # Validate recommendation
    valid_recommendations = ["DUPLICATE", "NEW_TICKET", "REFER_EXISTING", "NEED_MORE_INFO"]
    if response.get("recommendation") not in valid_recommendations:
        response["recommendation"] = "NEED_MORE_INFO"

    # Validate confidence
    confidence = response.get("confidence", 0.5)
    if not isinstance(confidence, (int, float)) or not (0 <= confidence <= 1):
        confidence = 0.5
    response["confidence"] = float(confidence)

    # Ensure clarifying_questions is a list if present
    if "clarifying_questions" in response and not isinstance(response["clarifying_questions"], list):
        response["clarifying_questions"] = []

    return response


def build_user_facing_message(validated: Dict[str, Any], matches: List[TicketMatch]) -> Dict[str, Any]:
    """Create a concise, non-technical message for sales/support agents.

    Rules:
    - Keep the message short and action-oriented.
    - If a duplicate or refer_existing recommendation, instruct NOT to create a new incident.
    - Append referenced ticket ids at the end for traceability.
    """
    rec = validated.get("recommendation")
    suggested = validated.get("suggested_action", "Follow the suggested troubleshooting steps.")
    clarifying = validated.get("clarifying_questions") or []

    def collect_refs_and_map(matches: List[TicketMatch], limit: int = 5):
        ids: List[int] = []
        id_map: Dict[int, TicketMatch] = {}
        for mm in matches:
            try:
                if isinstance(mm.id, int) and mm.id not in ids:
                    ids.append(mm.id)
                    id_map[mm.id] = mm
            except Exception:
                continue
            if len(ids) >= limit:
                break
        return ids, id_map

    refs, id_to_match = collect_refs_and_map(matches)

    referenced_ticket_ids = refs if refs else None

    # Determine primary match info
    primary_id = validated.get("primary_match_id")
    primary_match = None
    if primary_id and primary_id in id_to_match:
        primary_match = id_to_match[primary_id]
    elif refs:
        primary_match = id_to_match.get(refs[0])

    primary_status = getattr(primary_match, "status", "unknown") if primary_match else "unknown"
    root_cause = getattr(primary_match, "resolution", "unknown") if primary_match else "unknown"

    # Build a concise ticket list with stages
    ticket_items: List[str] = []
    for tid in refs:
        m = id_to_match.get(tid)
        if m:
            ticket_items.append(f"#{tid} ({m.status})")
        else:
            ticket_items.append(f"#{tid}")
    ticket_list_str = ", ".join(ticket_items) if ticket_items else "none"

    # Compose the user-facing message according to your requested template
    # Example format:
    # "This appears to be a duplicated issue which has already been logged and currently <stage> and it has happened due to <root cause>. Try following to resolve this issue: <action>. If the issue persists provide more information: <clarifying_questions>. Following is the ticket in the <stage>: <list>"
    action = suggested
    clarifying_text = ". ".join(clarifying) if clarifying else "Please provide additional details about org, affected records, and recent changes."

    message_parts: List[str] = []
    message_parts.append(
        f"This appears to be a duplicated issue which has already been logged and is currently in {primary_status}."
    )
    message_parts.append(f"It has happened due to: {root_cause}.")
    message_parts.append(f"Try the following to resolve this issue: {action}.")
    if clarifying:
        message_parts.append(f"If the issue persists, please provide: {clarifying_text}.")
    else:
        message_parts.append(f"If the issue persists, please provide additional details: {clarifying_text}.")

    message_parts.append(f"Following are the tickets in this stage: {ticket_list_str}.")

    message = " ".join(message_parts)

    return {
        "user_message": message,
        "do_not_create": rec in ("DUPLICATE", "REFER_EXISTING"),
        "referenced_ticket_ids": referenced_ticket_ids,
    }

@app.post("/analyze", response_model=ReasoningResponse)
async def analyze_tickets(request: ReasoningRequest):
    """
    Analyze retrieved tickets and provide duplicate detection recommendation.

    - **query**: The user's original problem description
    - **matches**: List of similar tickets from retrieval API
    """
    try:
        logger.info(f"Processing reasoning request for query: '{request.query}'")
        logger.info(f"Number of matches to analyze: {len(request.matches)}")

        # Build the reasoning prompt
        prompt = build_reasoning_prompt(request.query, request.matches)
        logger.info("Prompt built successfully")

        # Get analysis from GPT
        gpt_response = analyze_with_gpt(prompt)
        logger.info("GPT analysis completed")

        # Validate and clean the response
        validated_response = validate_gpt_response(gpt_response)

        # Create the final response
        response = ReasoningResponse(**validated_response)

        # Build user-facing message and attach additional fields
        try:
            user_facing = build_user_facing_message(validated_response, request.matches)
            response.user_message = user_facing.get("user_message")
            response.do_not_create = user_facing.get("do_not_create", False)
            response.referenced_ticket_ids = user_facing.get("referenced_ticket_ids")
        except Exception:
            logger.exception("Failed to build user-facing message")
        print('response:', response)
        return response
    except Exception as e:
        logger.error(f"Unexpected error in reasoning: {e}")
        raise HTTPException(status_code=500, detail=f"Reasoning failed: {str(e)}")

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "service": "reasoning-api"}

@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "message": "Salesforce Ticket Reasoning API",
        "version": "1.0.0",
        "endpoints": {
            "POST /analyze": "Analyze tickets and provide recommendations",
            "GET /health": "Health check"
        }
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8003)
