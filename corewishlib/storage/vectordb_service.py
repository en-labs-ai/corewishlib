"""
Generic Vector Database Service (Milvus implementation).
Async-friendly wrapper for storing, searching, and managing vector embeddings.

Usage:
    from corewishlib.storage.vectordb_service import VectorDBService, VectorDBConfig
    svc = VectorDBService(VectorDBConfig(host="milvus-server", collection_name="products", dimension=768))
"""

import time
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional, Union

import numpy as np
from loguru import logger
from pymilvus import Collection, CollectionSchema, DataType, FieldSchema, connections, utility


@dataclass
class VectorDBConfig:
    """Configuration for the Milvus vector database."""

    host: str = "localhost"
    port: int = 19530
    user: str = ""
    password: str = ""
    alias: str = "default"
    collection_name: str = "vectors"
    dimension: int = 512
    metric_type: str = "COSINE"
    index_type: str = "IVF_FLAT"
    index_params: Dict[str, Any] = field(default_factory=lambda: {"nlist": 128})
    search_params: Dict[str, Any] = field(default_factory=lambda: {"nprobe": 10})
    id_field: str = "id"
    vector_field: str = "embedding"
    extra_fields: List[Dict[str, Any]] = field(default_factory=list)


class VectorDBService:
    """Generic async-friendly Milvus vector database service."""

    def __init__(self, config: VectorDBConfig):
        self.config = config
        self.collection: Optional[Collection] = None
        self._connect()
        self._create_collection()

    def _connect(self):
        connections.connect(
            alias=self.config.alias, host=self.config.host, port=self.config.port,
            user=self.config.user, password=self.config.password,
        )
        logger.info(f"Connected to Milvus at {self.config.host}:{self.config.port}")

    def _create_collection(self):
        if utility.has_collection(self.config.collection_name):
            self.collection = Collection(self.config.collection_name)
        else:
            fields = [
                FieldSchema(name=self.config.id_field, dtype=DataType.INT64, is_primary=True, auto_id=True),
                FieldSchema(name=self.config.vector_field, dtype=DataType.FLOAT_VECTOR, dim=self.config.dimension),
            ]
            for f in self.config.extra_fields:
                kwargs = {}
                if "max_length" in f:
                    kwargs["max_length"] = f["max_length"]
                fields.append(FieldSchema(name=f["name"], dtype=f["dtype"], **kwargs))

            schema = CollectionSchema(fields, description=f"{self.config.collection_name} vector collection")
            self.collection = Collection(self.config.collection_name, schema)
            self.collection.create_index(self.config.vector_field, {
                "metric_type": self.config.metric_type,
                "index_type": self.config.index_type,
                "params": self.config.index_params,
            })
        self.collection.load()

    async def insert(self, vectors: Union[np.ndarray, List[List[float]]], extra_data: Optional[Dict[str, List]] = None) -> bool:
        try:
            if isinstance(vectors, np.ndarray):
                if vectors.ndim == 1:
                    vectors = vectors.reshape(1, -1)
                vector_list = vectors.tolist()
            else:
                vector_list = vectors

            data = [vector_list]
            for f in self.config.extra_fields:
                if extra_data and f["name"] in extra_data:
                    data.append(extra_data[f["name"]])
                else:
                    raise ValueError(f"Missing data for field '{f['name']}'")

            self.collection.insert(data)
            self.collection.flush()
            return True
        except Exception as e:
            logger.error(f"Failed to insert vectors: {e}")
            return False

    async def search(
        self, query_vector: Union[np.ndarray, List[float]],
        limit: int = 5, output_fields: Optional[List[str]] = None,
        filter_expr: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        try:
            if isinstance(query_vector, np.ndarray):
                if query_vector.ndim == 1:
                    query_vector = query_vector.reshape(1, -1)
                search_data = query_vector.tolist()
            elif isinstance(query_vector, list) and query_vector and not isinstance(query_vector[0], list):
                search_data = [query_vector]
            else:
                search_data = query_vector

            if output_fields is None:
                output_fields = [f["name"] for f in self.config.extra_fields]

            kwargs = {
                "data": search_data,
                "anns_field": self.config.vector_field,
                "param": {"metric_type": self.config.metric_type, "params": self.config.search_params},
                "limit": limit,
                "output_fields": output_fields,
            }
            if filter_expr:
                kwargs["expr"] = filter_expr

            results = self.collection.search(**kwargs)
            matches = []
            for hit in results[0]:
                entry = {self.config.id_field: hit.id, "score": float(hit.score)}
                for field_name in output_fields:
                    entry[field_name] = hit.entity.get(field_name)
                matches.append(entry)
            return matches
        except Exception as e:
            logger.error(f"Search failed: {e}")
            return []

    async def delete_by_expr(self, filter_expr: str) -> bool:
        try:
            self.collection.delete(filter_expr)
            self.collection.flush()
            return True
        except Exception as e:
            logger.error(f"Delete failed: {e}")
            return False

    async def query(self, filter_expr: str, output_fields: Optional[List[str]] = None, limit: Optional[int] = None) -> List[Dict[str, Any]]:
        try:
            if output_fields is None:
                output_fields = [self.config.id_field] + [f["name"] for f in self.config.extra_fields]
            kwargs = {"expr": filter_expr, "output_fields": output_fields}
            if limit is not None:
                kwargs["limit"] = limit
            return self.collection.query(**kwargs)
        except Exception as e:
            logger.error(f"Query failed: {e}")
            return []

    async def health_check(self) -> Dict[str, Any]:
        try:
            if not connections.has_connection(self.config.alias):
                return {"status": "unhealthy", "message": "No connection"}
            self.collection.num_entities
            return {"status": "healthy", "collection": self.config.collection_name}
        except Exception as e:
            return {"status": "unhealthy", "message": str(e)}

    async def close(self):
        try:
            connections.disconnect(self.config.alias)
        except Exception as e:
            logger.error(f"Error closing Milvus: {e}")
