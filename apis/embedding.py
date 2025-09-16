import json
import numpy as np
from pinecone import Pinecone, ServerlessSpec  
from openai import OpenAI  


client = OpenAI(
    api_key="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",
    base_url="https://integrate.api.nvidia.com/v1"
)

# Pinecone Configuration

pc = Pinecone(api_key="pcsk_1Nav4_PE6r9YFPu9hV2BiEyqv653dFq4jCncFQGmvfR1uCe124ugSMo1AueYcw4nPw9AH")  
index_name = "salesforce-tickets"

def load_data(file_path):
    """Load synthetic tickets from JSON file."""
    with open(file_path, "r") as f:
        return json.load(f)

def create_embeddings(data, batch_size=500):
    """Generate embeddings for all records in batches and store metadata."""
    embeddings = []
    metadata = []
    for i in range(0, len(data), batch_size):
        batch = data[i:i + batch_size]
        texts = [f"{record['comment']} {record['resolution']} {record['related_object']}" for record in batch]
        try:
            response = client.embeddings.create(
                input=texts,
                model="nvidia/nv-embed-v1",
                encoding_format="float",
                extra_body={"input_type": "query", "truncate": "NONE"}
            )
            for j, record in enumerate(batch):
                vec = np.array(response.data[j].embedding)
                embeddings.append(vec)
                metadata.append({
                    "id": record["id"],
                    "type": record["type"],
                    "comment": record["comment"],
                    "resolution": record["resolution"],
                    "status": record["status"],
                    "assigned_team": record["assigned_team"],
                    "related_object": record["related_object"]
                })
            print(f"Processed batch {i//batch_size + 1} ({len(batch)} records)")
        except Exception as e:
            print(f"Error in batch {i//batch_size + 1}: {e}")
            continue
    return np.array(embeddings), metadata

def create_pinecone_index():
    """Create Pinecone index if it doesn't exist."""
    if index_name not in pc.list_indexes().names():
        pc.create_index(
            name=index_name,
            dimension=4096,  #NV-Embed-v1 dimension is 4096
            metric="cosine",
            spec=ServerlessSpec(cloud="aws", region="us-east-1")
        )
        print(f" Created Pinecone index: {index_name}") 
    else:
        print(f"Index {index_name} already exists.")

def upsert_to_pinecone(embeddings, metadata, batch_size=100):
    """Upsert embeddings and metadata to Pinecone in batches."""
    index = pc.Index(index_name)
    total_upserted = 0
    for i in range(0, len(embeddings), batch_size):
        batch_embeddings = embeddings[i:i + batch_size]
        batch_metadata = metadata[i:i + batch_size]
        vectors = []
        for vec, meta in zip(batch_embeddings, batch_metadata):
            vectors.append({
                "id": str(meta["id"]),  # Use record ID as vector ID
                "values": vec.tolist(),
                "metadata": meta
            })
        index.upsert(vectors=vectors)
        total_upserted += len(vectors)
        print(f"Upserted batch {i//batch_size + 1} ({len(vectors)} vectors)")
    print(f" Total upserted {total_upserted} vectors to Pinecone index: {index_name}")

def main():
    # Path to synthetic data
    data_file = "../scripts/synthetic_tickets.json"
    
    # Load data
    print("Loading data from", data_file)
    data = load_data(data_file)
    print(f"Loaded {len(data)} records")

    # Generate embeddings
    print("Generating embeddings...")
    embeddings, metadata = create_embeddings(data)
    print(f"Generated embeddings for {len(embeddings)} records")
    
    # Setup Pinecone index
    print("Setting up Pinecone index...")
    create_pinecone_index()
    
    # Upsert to Pinecone
    upsert_to_pinecone(embeddings, metadata)
    print(" Embedding process complete!")

if __name__ == "__main__":
    main()
