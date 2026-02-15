"""
ChromaDB vector store — property listings + lead memory retrieval.
Safe handling of missing fields and None values.
"""
import chromadb
from chromadb.config import Settings as ChromaSettings
from pathlib import Path
from typing import List, Dict, Optional, Any
from loguru import logger
from services.ollama_service import ollama

CHROMA_PATH = "data/chroma"

class VectorStore:
    def __init__(self):
        Path(CHROMA_PATH).mkdir(parents=True, exist_ok=True)
        self.client = chromadb.PersistentClient(
            path=CHROMA_PATH,
            settings=ChromaSettings(anonymized_telemetry=False)
        )
        self._properties_col = None
        self._memory_col = None

    @property
    def properties(self):
        if not self._properties_col:
            self._properties_col = self.client.get_or_create_collection(
                "properties",
                metadata={"hnsw:space": "cosine"}
            )
        return self._properties_col

    @property
    def memory(self):
        if not self._memory_col:
            self._memory_col = self.client.get_or_create_collection(
                "lead_memory",
                metadata={"hnsw:space": "cosine"}
            )
        return self._memory_col

    async def embed(self, text: str) -> List[float]:
        """Get embedding from Ollama, fallback to zeros on error."""
        try:
            return await ollama.embed(text)
        except Exception as e:
            logger.warning(f"Embedding failed, using zeros: {e}")
            return [0.0] * 768

    # ─── Properties ───────────────────────────────────────────────────────────

    async def upsert_property(self, prop: Dict[str, Any]) -> None:
        """
        Add or update a property listing.
        Handles missing fields gracefully with defaults.
        """
        # Safely extract all fields with fallbacks
        prop_id = prop.get("id")
        if not prop_id:
            raise ValueError("Property must have an 'id' field")

        address = prop.get("address", "")
        prop_type = prop.get("type", "residential")
        price = prop.get("price")
        if price is None:
            price = 0
        bedrooms = prop.get("bedrooms")
        if bedrooms is None:
            bedrooms = 0
        bathrooms = prop.get("bathrooms")
        if bathrooms is None:
            bathrooms = 0.0
        sqft = prop.get("sqft")
        if sqft is None:
            sqft = 0
        neighborhood = prop.get("neighborhood", "")
        features = prop.get("features", [])
        if not isinstance(features, list):
            features = []
        description = prop.get("description", "")
        status = prop.get("status", "Active")
        days_on_market = prop.get("days_on_market") or 0
        hoa_monthly = prop.get("hoa_monthly") or 0
        property_tax_annual = prop.get("property_tax_annual") or 0
        year_built = prop.get("year_built") or 0
        listing_agent = prop.get("listing_agent", "")

        # Build a rich text document for embedding
        text = (
            f"{address} | {prop_type} | "
            f"${price:,} | {bedrooms}BR {bathrooms}BA | "
            f"{sqft} sqft | {neighborhood} | "
            f"Features: {', '.join(features)} | "
            f"{description}"
        )
        embedding = await self.embed(text)

        self.properties.upsert(
            ids=[prop_id],
            embeddings=[embedding],
            documents=[text],
            metadatas=[{
                "id": prop_id,
                "address": address,
                "price": price,
                "bedrooms": bedrooms,
                "bathrooms": float(bathrooms),
                "sqft": sqft,
                "type": prop_type,
                "neighborhood": neighborhood,
                "status": status,
                "days_on_market": days_on_market,
                "hoa_monthly": hoa_monthly,
                "property_tax_annual": property_tax_annual,
                "year_built": year_built,
                "listing_agent": listing_agent,
            }]
        )
        logger.debug(f"Upserted property {prop_id}")

    async def search_properties(
        self,
        query: str,
        n_results: int = 3,
        filters: Optional[Dict] = None
    ) -> List[Dict]:
        """Search properties by natural language query."""
        embedding = await self.embed(query)
        where = {}
        if filters:
            conditions = []
            if filters.get("max_price"):
                conditions.append({"price": {"$lte": filters["max_price"]}})
            if filters.get("min_bedrooms"):
                conditions.append({"bedrooms": {"$gte": filters["min_bedrooms"]}})
            if len(conditions) == 1:
                where = conditions[0]
            elif len(conditions) > 1:
                where = {"$and": conditions}

        # ChromaDB may raise if collection is empty – catch and return empty list
        try:
            count = self.properties.count()
            if count == 0:
                return []
            kwargs = dict(
                query_embeddings=[embedding],
                n_results=min(n_results, count)
            )
            if where:
                kwargs["where"] = where

            results = self.properties.query(**kwargs)
            out = []
            for i, doc in enumerate(results["documents"][0]):
                meta = results["metadatas"][0][i]
                dist = results["distances"][0][i] if results.get("distances") else 0
                out.append({
                    "document": doc,
                    "metadata": meta,
                    "similarity": 1 - dist
                })
            return out
        except Exception as e:
            logger.warning(f"Property search error: {e}")
            return []

    def get_property_count(self) -> int:
        try:
            return self.properties.count()
        except Exception:
            return 0

    # ─── Lead Memory ──────────────────────────────────────────────────────────

    async def store_memory(
        self,
        lead_id: str,
        turn_id: str,
        text: str,
        metadata: Optional[Dict] = None
    ) -> None:
        """Store conversation turn in lead memory."""
        embedding = await self.embed(text)
        meta = {"lead_id": lead_id, "turn_id": turn_id}
        if metadata:
            meta.update(metadata)
        self.memory.upsert(
            ids=[f"{lead_id}_{turn_id}"],
            embeddings=[embedding],
            documents=[text],
            metadatas=[meta]
        )

    async def recall_memory(self, lead_id: str, query: str, n: int = 5) -> List[str]:
        """Retrieve relevant past conversation snippets for a lead."""
        if self.memory.count() == 0:
            return []
        embedding = await self.embed(query)
        try:
            results = self.memory.query(
                query_embeddings=[embedding],
                n_results=min(n, self.memory.count()),
                where={"lead_id": lead_id}
            )
            return results["documents"][0] if results["documents"] else []
        except Exception as e:
            logger.warning(f"Memory recall error: {e}")
            return []


# Singleton instance
vector_store = VectorStore()