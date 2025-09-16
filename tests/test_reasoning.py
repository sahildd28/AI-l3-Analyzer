import requests
import json
from typing import List, Dict

def test_reasoning_api(test_query):
    """Test the reasoning API with sample data from retrieval API"""

    # First, get data from retrieval API
    retrieval_url = "http://localhost:8002"
    reasoning_url = "http://localhost:8003"

    print("🧠 Testing Reasoning API")
    print("=" * 50)

    # Test query
    # test_query = "Event invitation is not showing up in the attendee's calendar"

    # Step 1: Get similar tickets from retrieval API
    print(f"1️⃣ Getting similar tickets for: '{test_query}'")
    retrieval_payload = {
        "query": test_query,
        "top_k": 8  # Get more vectors for better analysis
    }

    try:
        retrieval_response = requests.post(
            f"{retrieval_url}/retrieve",
            json=retrieval_payload,
            headers={"Content-Type": "application/json"},
            timeout=30
        )

        if retrieval_response.status_code != 200:
            print(f"❌ Retrieval API failed: {retrieval_response.status_code}")
            print(f"Response: {retrieval_response.text}")
            return

        retrieval_data = retrieval_response.json()
        print(f"✅ Found {retrieval_data['total_matches']} similar tickets")
        for i, match in enumerate(retrieval_data['matches'], 1):
            print(f"  Match {i}:")
            print(f"    ID: {match.get('id', 'N/A')}")
            print(f"    Score: {match.get('score', 'N/A')}")
            print(f"    Type: {match.get('type', 'N/A')}")
            print(f"    Status: {match.get('status', 'N/A')}")
            print(f"    Comment: {match.get('comment', 'N/A')[:50]}...")
            print(f"    Resolution: {match.get('resolution', 'N/A')[:50]}...")
            print()

        if not retrieval_data['matches']:
            print("⚠️ No matches found from retrieval API")
            return

    except Exception as e:
        print(f"❌ Failed to get data from retrieval API: {e}")
        return

    # Step 2: Send to reasoning API
    print("\n2️⃣ Analyzing with NVIDIA Nemotron-Nano-9B-v2")
    print("   📊 Including vector embeddings and similarity metrics...")
    reasoning_payload = {
        "query": test_query,
        "matches": retrieval_data['matches']
    }

    try:
        reasoning_response = requests.post(
            f"{reasoning_url}/analyze",
            json=reasoning_payload,
            headers={"Content-Type": "application/json"},
            timeout=60  # Longer timeout for GPT
        )

        print(f"Status Code: {reasoning_response.status_code}")

        if reasoning_response.status_code == 200:
            result = reasoning_response.json()

            print("✅ Analysis Complete!")
            print("🔍 Vector-enhanced analysis performed")
            print(f"🎯 Recommendation: {result['recommendation']}")
            print(f"📊 Confidence: {result['confidence']:.2f}")
            print(f"💬 Explanation: {result['explanation']}")
            print(f"🎬 Suggested Action: {result['suggested_action']}")

            if result.get('primary_match_id'):
                print(f"🎫 Primary Match ID: {result['primary_match_id']}")

            if result.get('clarifying_questions'):
                print("❓ Clarifying Questions:")
                for q in result['clarifying_questions']:
                    print(f"   - {q}")

        else:
            print(f"❌ Reasoning API Error: {reasoning_response.status_code}")
            print(f"Response: {reasoning_response.text}")

    except requests.exceptions.ConnectionError:
        print("❌ Connection Error: Is the reasoning server running?")
        print("   Start with: python apis/reasoning_api.py")

    except requests.exceptions.Timeout:
        print("❌ Timeout: GPT analysis took too long")

    except Exception as e:
        print(f"❌ Unexpected error: {e}")

def test_health_endpoints():
    """Test health endpoints of both APIs"""
    print("\n🏥 Testing Health Endpoints")
    print("-" * 30)

    # Test retrieval API health
    try:
        response = requests.get("http://localhost:8002/health", timeout=5)
        print(f"✅ Retrieval API Health: {response.status_code}")
    except Exception:
        print("❌ Retrieval API Health: Not responding")

    # Test reasoning API health
    try:
        response = requests.get("http://localhost:8003/health", timeout=5)
        print(f"✅ Reasoning API Health: {response.status_code}")
    except Exception:
        print("❌ Reasoning API Health: Not responding")

if __name__ == "__main__":
    test_health_endpoints()
    test_reasoning_api()
