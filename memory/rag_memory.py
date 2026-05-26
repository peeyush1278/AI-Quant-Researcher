from loguru import logger
from typing import List, Dict, Any, Optional
try:
    from sentence_transformers import SentenceTransformer
except ImportError:
    SentenceTransformer = None

from vector_db.vector_service import VectorService
from orchestration.model_manager import ModelManager

class RAGMemory:
    """
    Retrieval-Augmented Generation (RAG) system for the autonomous fund.
    Uses SentenceTransformers (BGE-Small) for reliable semantic memory.
    """
    def __init__(self, vector_service: VectorService, model_manager: ModelManager):
        self.vs = vector_service
        self.mm = model_manager
        self._embed_model = None
        
        # Ensure collections exist
        # BGE-small has a vector size of 384
        self.vs.create_collection("research_notes", vector_size=384)
        self.vs.create_collection("strategy_history", vector_size=384)

    def _get_embed_model(self):
        """
        Lazy load the embedding model to save RAM until needed.
        """
        if self._embed_model is None:
            if SentenceTransformer is None:
                logger.error("sentence-transformers not installed. Using dummy embeddings.")
                return None
            logger.info("Loading Embedding Model (BGE-Small)...")
            self._embed_model = SentenceTransformer('BAAI/bge-small-en-v1.5')
        return self._embed_model

    def store_research(self, ticker: str, content: str):
        """
        Embeds and stores research content.
        """
        logger.info(f"Storing research memory for {ticker}...")
        try:
            model = self._get_embed_model()
            if model:
                embedding = model.encode(content).tolist()
            else:
                embedding = [0.0] * 384
            
            payload = {
                "ticker": ticker,
                "content": content,
                "type": "research"
            }
            # Simple hash/id for point
            point_id = hash(f"{ticker}_{content[:50]}") % (10**8)
            
            self.vs.upsert_memory("research_notes", embedding, payload, point_id)
        except Exception as e:
            logger.error(f"Failed to store research memory: {e}")

    def query_past_research(self, query: str, limit: int = 3) -> str:
        """
        Retrieves relevant past research for a given query.
        """
        logger.info(f"Querying past research: {query}")
        try:
            model = self._get_embed_model()
            if not model:
                return "No relevant past research found (Embeddings disabled)."
                
            query_vector = model.encode(query).tolist()
            memories = self.vs.search_memory("research_notes", query_vector, limit)
            
            if not memories:
                return "No relevant past research found."
                
            context = "\n---\n".join([f"[{m.get('ticker')}] {m.get('content')}" for m in memories])
            return context
        except Exception as e:
            logger.error(f"Failed to query research memory: {e}")
            return "Error retrieving memories."

if __name__ == "__main__":
    pass


if __name__ == "__main__":
    pass
