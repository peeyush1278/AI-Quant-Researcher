import os
from qdrant_client import QdrantClient
from qdrant_client.http import models
from loguru import logger
from typing import List, Dict, Any, Optional

class VectorService:
    """
    Manages the Qdrant vector database for long-term memory.
    """
    def __init__(self, host: str = "localhost", port: int = 6333):
        try:
            self.client = QdrantClient(host=host, port=port)
            logger.info(f"Connected to Qdrant at {host}:{port}")
        except Exception as e:
            logger.warning(f"Could not connect to Qdrant: {e}. Vector features will be limited.")
            self.client = None

    def create_collection(self, collection_name: str, vector_size: int = 384):
        """
        Creates a new collection if it doesn't exist.
        Default size 384 matches BGE-small.
        Resilient to offline Qdrant state.
        """
        if not self.client: return
        
        try:
            collections = self.client.get_collections().collections
            exists = any(c.name == collection_name for c in collections)
            
            if not exists:
                logger.info(f"Creating Qdrant collection: {collection_name}")
                self.client.create_collection(
                    collection_name=collection_name,
                    vectors_config=models.VectorParams(size=vector_size, distance=models.Distance.COSINE),
                )
        except Exception as e:
            logger.warning(f"Could not reach Qdrant: {e}. Vector storage will be disabled for this session.")
            self.client = None

    def upsert_memory(self, collection_name: str, vector: List[float], payload: Dict[str, Any], point_id: Any):
        """
        Stores a memory point.
        """
        if not self.client: return
        
        self.client.upsert(
            collection_name=collection_name,
            points=[
                models.PointStruct(
                    id=point_id,
                    vector=vector,
                    payload=payload
                )
            ]
        )

    def search_memory(self, collection_name: str, query_vector: List[float], limit: int = 5) -> List[Dict]:
        """
        Searches for similar memories. Handles API changes in qdrant-client.
        """
        if not self.client: return []
        
        try:
            # For modern qdrant-client (1.10+), we can use the 'query' parameter
            # which is more flexible.
            if hasattr(self.client, "query_points"):
                results = self.client.query_points(
                    collection_name=collection_name,
                    query=query_vector,
                    limit=limit
                ).points
            else:
                # Fallback to standard search for older versions
                results = self.client.search(
                    collection_name=collection_name,
                    query_vector=query_vector,
                    limit=limit
                )
            
            return [hit.payload for hit in results]
        except Exception as e:
            # If both failed, try one last time with positional arguments or catch all
            logger.error(f"Vector search failed: {e}")
            return []


if __name__ == "__main__":
    # Test connection
    service = VectorService()
