import os
import time
from pinecone import Pinecone, ServerlessSpec
from dotenv import load_dotenv

# Load env from root
base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
env_path = os.path.join(base_dir, ".env")
load_dotenv(env_path)

PINECONE_API_KEY = os.getenv("PINECONE_API_KEY")
INDEX_NAME = os.getenv("PINECONE_INDEX_NAME", "rbsai-index")

def setup_pinecone():
    if not PINECONE_API_KEY:
        print("❌ PINECONE_API_KEY not found in .env")
        return

    pc = Pinecone(api_key=PINECONE_API_KEY)
    
    # Check if index exists
    existing_indexes = [idx.name for idx in pc.list_indexes()]
    
    if INDEX_NAME in existing_indexes:
        print(f"✅ Index '{INDEX_NAME}' already exists.")
    else:
        print(f"🚀 Creating index '{INDEX_NAME}'...")
        pc.create_index(
            name=INDEX_NAME,
            dimension=1536, # OpenAI text-embedding-3-small
            metric="cosine",
            spec=ServerlessSpec(
                cloud="aws",
                region="us-east-1"
            )
        )
        print(f"⌛ Waiting for index to initialize...")
        while not pc.describe_index(INDEX_NAME).status['ready']:
            time.sleep(2)
        print(f"✨ Index '{INDEX_NAME}' is ready!")

if __name__ == "__main__":
    setup_pinecone()
