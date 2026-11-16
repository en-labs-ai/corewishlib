"""
Storage: MinIO object storage and vector databases (Milvus / Weaviate).

Names are imported on first use, so each backend only needs its own extra:
``corewishlib[vectordb]`` users do not need ``minio`` installed, and
``corewishlib[minio]`` users do not need a vector database client.
"""

import importlib

# public name -> submodule that defines it
_EXPORTS = {
    "MinioConfig": "minio_config",
    "MinioService": "minio_service",
    "MinioSyncService": "minio_sync",
    "MinioSyncSettings": "minio_sync",
    "MilvusVectorDBConfig": "vectordb_service",
    "MilvusVectorDBService": "vectordb_service",
    "VectorDBConfig": "vectordb_service",
    "VectorDBService": "vectordb_service",
    "WeaviateVectorDBConfig": "vectordb_service",
    "WeaviateVectorDBService": "vectordb_service",
}

__all__ = sorted(_EXPORTS)


def __getattr__(name):
    if name in _EXPORTS:
        module = importlib.import_module(f"{__name__}.{_EXPORTS[name]}")
        return getattr(module, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def __dir__():
    return __all__
