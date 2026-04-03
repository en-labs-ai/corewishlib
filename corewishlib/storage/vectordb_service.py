"""
Generic vector database services.

This module keeps backwards compatibility with the existing Milvus-oriented
``VectorDBService`` / ``VectorDBConfig`` API, while also adding first-class
Weaviate support through a shared service interface.
"""

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Dict, List, Optional, Sequence, Union

from loguru import logger

if TYPE_CHECKING:
    import numpy as np

try:
    import numpy as _np
except ImportError:
    _np = None


VectorLike = Union["np.ndarray", List[float], List[List[float]]]


def _normalize_vectors(vectors: VectorLike) -> List[List[float]]:
    """Normalize input vectors to a list of lists of floats."""
    if _np is not None and isinstance(vectors, _np.ndarray):
        if vectors.ndim == 1:
            vectors = vectors.reshape(1, -1)
        return vectors.astype(float).tolist()

    if not vectors:
        return []

    if isinstance(vectors[0], list):
        return [[float(value) for value in row] for row in vectors]

    return [[float(value) for value in vectors]]


def _normalize_query_vector(query_vector: Union["np.ndarray", List[float]]) -> List[float]:
    """Normalize a single query vector to a flat list of floats."""
    if _np is not None and isinstance(query_vector, _np.ndarray):
        if query_vector.ndim == 2:
            if query_vector.shape[0] != 1:
                raise ValueError("query_vector must contain exactly one vector")
            query_vector = query_vector[0]
        return query_vector.astype(float).tolist()

    if query_vector and isinstance(query_vector[0], list):
        if len(query_vector) != 1:
            raise ValueError("query_vector must contain exactly one vector")
        query_vector = query_vector[0]

    return [float(value) for value in query_vector]


def _validate_extra_data(
    extra_fields: Sequence[Dict[str, Any]],
    extra_data: Optional[Dict[str, List[Any]]],
    expected_count: int,
) -> Dict[str, List[Any]]:
    """Validate extra field payloads and make sure all lengths match the vector count."""
    if not extra_fields:
        return {}

    if extra_data is None:
        raise ValueError("extra_data is required when extra_fields are configured")

    validated: Dict[str, List[Any]] = {}
    for field_config in extra_fields:
        field_name = field_config["name"]
        if field_name not in extra_data:
            raise ValueError(f"Missing data for field '{field_name}'")
        values = extra_data[field_name]
        if len(values) != expected_count:
            raise ValueError(
                f"Field '{field_name}' has {len(values)} values, expected {expected_count}"
            )
        validated[field_name] = values

    return validated


@dataclass
class MilvusVectorDBConfig:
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


@dataclass
class WeaviateVectorDBConfig:
    """Configuration for the Weaviate vector database."""

    http_host: str = "localhost"
    http_port: int = 8080
    http_secure: bool = False
    grpc_host: str = "localhost"
    grpc_port: int = 50051
    grpc_secure: bool = False
    api_key: str = ""
    headers: Dict[str, str] = field(default_factory=dict)
    collection_name: str = "Vectors"
    dimension: int = 512
    batch_size: int = 200
    id_field: str = "id"
    vector_field: str = "embedding"
    extra_fields: List[Dict[str, Any]] = field(default_factory=list)
    auto_create_collection: bool = True


VectorDBConfig = MilvusVectorDBConfig


class MilvusVectorDBService:
    """Async-friendly Milvus vector database service."""

    def __init__(self, config: MilvusVectorDBConfig):
        self.config = config
        self.collection = None
        self._milvus = self._import_milvus()
        self._connect()
        self._create_collection()

    def _import_milvus(self):
        try:
            from pymilvus import (
                Collection,
                CollectionSchema,
                DataType,
                FieldSchema,
                connections,
                utility,
            )
            return {
                "Collection": Collection,
                "CollectionSchema": CollectionSchema,
                "DataType": DataType,
                "FieldSchema": FieldSchema,
                "connections": connections,
                "utility": utility,
            }
        except ImportError as exc:
            raise ImportError(
                "pymilvus is not installed. Install with: pip install corewishlib[vectordb]"
            ) from exc

    def _connect(self):
        self._milvus["connections"].connect(
            alias=self.config.alias,
            host=self.config.host,
            port=self.config.port,
            user=self.config.user,
            password=self.config.password,
        )
        logger.info(f"Connected to Milvus at {self.config.host}:{self.config.port}")

    def _create_collection(self):
        utility = self._milvus["utility"]
        Collection = self._milvus["Collection"]
        FieldSchema = self._milvus["FieldSchema"]
        CollectionSchema = self._milvus["CollectionSchema"]
        DataType = self._milvus["DataType"]

        if utility.has_collection(self.config.collection_name):
            self.collection = Collection(self.config.collection_name)
        else:
            fields = [
                FieldSchema(
                    name=self.config.id_field,
                    dtype=DataType.INT64,
                    is_primary=True,
                    auto_id=True,
                ),
                FieldSchema(
                    name=self.config.vector_field,
                    dtype=DataType.FLOAT_VECTOR,
                    dim=self.config.dimension,
                ),
            ]
            for field_config in self.config.extra_fields:
                kwargs = {}
                if "max_length" in field_config:
                    kwargs["max_length"] = field_config["max_length"]
                fields.append(
                    FieldSchema(
                        name=field_config["name"],
                        dtype=field_config["dtype"],
                        **kwargs,
                    )
                )

            schema = CollectionSchema(
                fields,
                description=f"{self.config.collection_name} vector collection",
            )
            self.collection = Collection(self.config.collection_name, schema)
            self.collection.create_index(
                self.config.vector_field,
                {
                    "metric_type": self.config.metric_type,
                    "index_type": self.config.index_type,
                    "params": self.config.index_params,
                },
            )

        self.collection.load()

    async def insert(
        self,
        vectors: VectorLike,
        extra_data: Optional[Dict[str, List[Any]]] = None,
        ids: Optional[List[str]] = None,
    ) -> bool:
        try:
            if ids is not None:
                logger.warning("MilvusVectorDBService ignores explicit ids because the primary key is auto-generated")

            vector_list = _normalize_vectors(vectors)
            validated_extra_data = _validate_extra_data(
                self.config.extra_fields,
                extra_data,
                len(vector_list),
            )

            data = [vector_list]
            for field_config in self.config.extra_fields:
                data.append(validated_extra_data[field_config["name"]])

            self.collection.insert(data)
            self.collection.flush()
            return True
        except Exception as exc:
            logger.error(f"Failed to insert vectors into Milvus: {exc}")
            return False

    async def search(
        self,
        query_vector: Union["np.ndarray", List[float]],
        limit: int = 5,
        output_fields: Optional[List[str]] = None,
        filter_expr: Optional[Any] = None,
        filters: Optional[Any] = None,
    ) -> List[Dict[str, Any]]:
        try:
            search_vector = _normalize_query_vector(query_vector)
            if output_fields is None:
                output_fields = [field["name"] for field in self.config.extra_fields]

            kwargs = {
                "data": [search_vector],
                "anns_field": self.config.vector_field,
                "param": {
                    "metric_type": self.config.metric_type,
                    "params": self.config.search_params,
                },
                "limit": limit,
                "output_fields": output_fields,
            }
            expr = filters if filters is not None else filter_expr
            if expr is not None:
                kwargs["expr"] = expr

            results = self.collection.search(**kwargs)
            matches = []
            for hit in results[0]:
                entry = {
                    self.config.id_field: hit.id,
                    "score": float(hit.score),
                }
                for field_name in output_fields:
                    entry[field_name] = hit.entity.get(field_name)
                matches.append(entry)
            return matches
        except Exception as exc:
            logger.error(f"Milvus search failed: {exc}")
            return []

    async def delete_by_expr(
        self,
        filter_expr: Any,
        filters: Optional[Any] = None,
    ) -> bool:
        try:
            expr = filters if filters is not None else filter_expr
            self.collection.delete(expr)
            self.collection.flush()
            return True
        except Exception as exc:
            logger.error(f"Milvus delete failed: {exc}")
            return False

    async def query(
        self,
        filter_expr: Any,
        output_fields: Optional[List[str]] = None,
        limit: Optional[int] = None,
        filters: Optional[Any] = None,
    ) -> List[Dict[str, Any]]:
        try:
            if output_fields is None:
                output_fields = [self.config.id_field] + [
                    field["name"] for field in self.config.extra_fields
                ]
            kwargs = {
                "expr": filters if filters is not None else filter_expr,
                "output_fields": output_fields,
            }
            if limit is not None:
                kwargs["limit"] = limit
            return self.collection.query(**kwargs)
        except Exception as exc:
            logger.error(f"Milvus query failed: {exc}")
            return []

    async def health_check(self) -> Dict[str, Any]:
        try:
            if not self._milvus["connections"].has_connection(self.config.alias):
                return {"status": "unhealthy", "message": "No connection"}
            _ = self.collection.num_entities
            return {"status": "healthy", "collection": self.config.collection_name}
        except Exception as exc:
            return {"status": "unhealthy", "message": str(exc)}

    async def close(self):
        try:
            self._milvus["connections"].disconnect(self.config.alias)
        except Exception as exc:
            logger.error(f"Error closing Milvus: {exc}")


class WeaviateVectorDBService:
    """Async-friendly Weaviate vector database service using the v4 client."""

    _DATA_TYPE_MAP = {
        "text": "TEXT",
        "string": "TEXT",
        "varchar": "TEXT",
        "int": "INT",
        "integer": "INT",
        "number": "NUMBER",
        "float": "NUMBER",
        "double": "NUMBER",
        "bool": "BOOL",
        "boolean": "BOOL",
        "date": "DATE",
        "uuid": "UUID",
        "text_array": "TEXT_ARRAY",
        "string_array": "TEXT_ARRAY",
        "int_array": "INT_ARRAY",
        "number_array": "NUMBER_ARRAY",
        "bool_array": "BOOL_ARRAY",
        "uuid_array": "UUID_ARRAY",
    }

    def __init__(self, config: WeaviateVectorDBConfig):
        self.config = config
        self.client = None
        self.collection = None
        self._weaviate = self._import_weaviate()
        self._connect()
        if self.config.auto_create_collection:
            self._create_collection_if_missing()
        self.collection = self.client.collections.use(self.config.collection_name)

    def _import_weaviate(self):
        try:
            import weaviate
            import weaviate.classes.config as wvc_config
            from weaviate.classes.init import Auth
            from weaviate.classes.query import MetadataQuery

            return {
                "weaviate": weaviate,
                "config": wvc_config,
                "Auth": Auth,
                "MetadataQuery": MetadataQuery,
            }
        except ImportError as exc:
            raise ImportError(
                "weaviate-client is not installed. Install with: pip install corewishlib[weaviate]"
            ) from exc

    def _connect(self):
        weaviate = self._weaviate["weaviate"]
        Auth = self._weaviate["Auth"]

        auth_credentials = Auth.api_key(self.config.api_key) if self.config.api_key else None
        self.client = weaviate.connect_to_custom(
            http_host=self.config.http_host,
            http_port=self.config.http_port,
            http_secure=self.config.http_secure,
            grpc_host=self.config.grpc_host,
            grpc_port=self.config.grpc_port,
            grpc_secure=self.config.grpc_secure,
            auth_credentials=auth_credentials,
            headers=self.config.headers,
        )
        logger.info(
            "Connected to Weaviate at "
            f"{self.config.http_host}:{self.config.http_port} "
            f"(gRPC {self.config.grpc_host}:{self.config.grpc_port})"
        )

    def _resolve_weaviate_data_type(self, dtype: Any):
        if not isinstance(dtype, str):
            return dtype

        data_type_name = self._DATA_TYPE_MAP.get(dtype.strip().lower())
        if data_type_name is None:
            raise ValueError(f"Unsupported Weaviate data type: {dtype}")
        return getattr(self._weaviate["config"].DataType, data_type_name)

    def _create_collection_if_missing(self):
        if self.client.collections.exists(self.config.collection_name):
            return

        wvc_config = self._weaviate["config"]
        properties = []
        for field_config in self.config.extra_fields:
            properties.append(
                wvc_config.Property(
                    name=field_config["name"],
                    data_type=self._resolve_weaviate_data_type(
                        field_config.get("dtype", "text")
                    ),
                )
            )

        self.client.collections.create(
            name=self.config.collection_name,
            properties=properties,
            vector_config=wvc_config.Configure.Vectors.self_provided(),
        )

    async def insert(
        self,
        vectors: VectorLike,
        extra_data: Optional[Dict[str, List[Any]]] = None,
        ids: Optional[List[str]] = None,
    ) -> bool:
        try:
            vector_list = _normalize_vectors(vectors)
            validated_extra_data = _validate_extra_data(
                self.config.extra_fields,
                extra_data,
                len(vector_list),
            )

            if ids is not None and len(ids) != len(vector_list):
                raise ValueError("ids length must match the number of vectors")

            batch_size = max(1, self.config.batch_size)
            with self.collection.batch.fixed_size(batch_size=batch_size) as batch:
                for idx, vector in enumerate(vector_list):
                    properties = {
                        field_config["name"]: validated_extra_data[field_config["name"]][idx]
                        for field_config in self.config.extra_fields
                    }
                    kwargs = {
                        "properties": properties,
                        "vector": vector,
                    }
                    if ids is not None:
                        kwargs["uuid"] = ids[idx]
                    batch.add_object(**kwargs)

            failed_objects = getattr(self.collection.batch, "failed_objects", None)
            if failed_objects:
                logger.error(f"Weaviate batch insert failed for {len(failed_objects)} object(s)")
                return False

            return True
        except Exception as exc:
            logger.error(f"Failed to insert vectors into Weaviate: {exc}")
            return False

    async def search(
        self,
        query_vector: Union["np.ndarray", List[float]],
        limit: int = 5,
        output_fields: Optional[List[str]] = None,
        filter_expr: Optional[Any] = None,
        filters: Optional[Any] = None,
    ) -> List[Dict[str, Any]]:
        try:
            if output_fields is None:
                output_fields = [field["name"] for field in self.config.extra_fields]

            response = self.collection.query.near_vector(
                near_vector=_normalize_query_vector(query_vector),
                limit=limit,
                filters=filters if filters is not None else filter_expr,
                return_properties=output_fields,
                return_metadata=self._weaviate["MetadataQuery"](distance=True),
            )

            matches = []
            for obj in response.objects:
                distance = getattr(getattr(obj, "metadata", None), "distance", None)
                entry = {
                    self.config.id_field: str(obj.uuid),
                    "score": float(distance) if distance is not None else None,
                    "distance": float(distance) if distance is not None else None,
                }
                for field_name in output_fields:
                    entry[field_name] = obj.properties.get(field_name)
                matches.append(entry)
            return matches
        except Exception as exc:
            logger.error(f"Weaviate search failed: {exc}")
            return []

    async def delete_by_expr(
        self,
        filter_expr: Any,
        filters: Optional[Any] = None,
    ) -> bool:
        try:
            self.collection.data.delete_many(
                where=filters if filters is not None else filter_expr
            )
            return True
        except Exception as exc:
            logger.error(f"Weaviate delete failed: {exc}")
            return False

    async def query(
        self,
        filter_expr: Any,
        output_fields: Optional[List[str]] = None,
        limit: Optional[int] = None,
        filters: Optional[Any] = None,
    ) -> List[Dict[str, Any]]:
        try:
            response = self.collection.query.fetch_objects(
                filters=filters if filters is not None else filter_expr,
                limit=limit,
                return_properties=output_fields,
            )

            rows = []
            for obj in response.objects:
                row = dict(obj.properties)
                row[self.config.id_field] = str(obj.uuid)
                rows.append(row)
            return rows
        except Exception as exc:
            logger.error(f"Weaviate query failed: {exc}")
            return []

    async def health_check(self) -> Dict[str, Any]:
        try:
            if not self.client.is_ready():
                return {"status": "unhealthy", "message": "Client is not ready"}
            return {"status": "healthy", "collection": self.config.collection_name}
        except Exception as exc:
            return {"status": "unhealthy", "message": str(exc)}

    async def close(self):
        try:
            if self.client is not None:
                self.client.close()
        except Exception as exc:
            logger.error(f"Error closing Weaviate client: {exc}")


class VectorDBService:
    """
    Generic vector database service facade.

    Backwards compatibility:
    - ``VectorDBConfig`` still maps to the Milvus configuration.
    - ``VectorDBService(VectorDBConfig(...))`` still creates a Milvus-backed service.

    New usage:
    - ``VectorDBService(WeaviateVectorDBConfig(...))`` creates a Weaviate-backed service.
    """

    def __init__(self, config: Union[MilvusVectorDBConfig, WeaviateVectorDBConfig]):
        self.config = config
        if isinstance(config, WeaviateVectorDBConfig):
            self._backend = WeaviateVectorDBService(config)
        else:
            self._backend = MilvusVectorDBService(config)

    async def insert(
        self,
        vectors: VectorLike,
        extra_data: Optional[Dict[str, List[Any]]] = None,
        ids: Optional[List[str]] = None,
    ) -> bool:
        return await self._backend.insert(vectors=vectors, extra_data=extra_data, ids=ids)

    async def search(
        self,
        query_vector: Union["np.ndarray", List[float]],
        limit: int = 5,
        output_fields: Optional[List[str]] = None,
        filter_expr: Optional[Any] = None,
        filters: Optional[Any] = None,
    ) -> List[Dict[str, Any]]:
        return await self._backend.search(
            query_vector=query_vector,
            limit=limit,
            output_fields=output_fields,
            filter_expr=filter_expr,
            filters=filters,
        )

    async def delete_by_expr(
        self,
        filter_expr: Any,
        filters: Optional[Any] = None,
    ) -> bool:
        return await self._backend.delete_by_expr(filter_expr=filter_expr, filters=filters)

    async def query(
        self,
        filter_expr: Any,
        output_fields: Optional[List[str]] = None,
        limit: Optional[int] = None,
        filters: Optional[Any] = None,
    ) -> List[Dict[str, Any]]:
        return await self._backend.query(
            filter_expr=filter_expr,
            output_fields=output_fields,
            limit=limit,
            filters=filters,
        )

    async def health_check(self) -> Dict[str, Any]:
        return await self._backend.health_check()

    async def close(self):
        await self._backend.close()

    def __getattr__(self, item: str) -> Any:
        return getattr(self._backend, item)
