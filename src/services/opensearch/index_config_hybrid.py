"""
File for OpenSearch index configuration for hybrid search. This module defines the index configuration settings for OpenSearch, specifically tailored for hybrid search functionality.
"""

_INDEX_SETTINGS: dict = {
    "index": {
        "number_of_shards": 1,
        "number_of_replicas": 0,
        "knn": True,  # Enable k-NN plugin for vector search
        "analysis": {
            "analyzer": {
                "english_analyzer": {
                    "type": "english",
                }
            }
        },
    }
}

PAPER_INDEX_MAPPING: dict = {
    "settings": _INDEX_SETTINGS,
    "mappings": {
        "properties": {
            # --- Text fields (BM25 scored, analyzed) ---
            "title": {
                "type": "text",
                "analyzer": "english_analyzer",
                "fields": {
                    "keyword": {
                        "type": "keyword",
                    }  # also stored as-is for exact match/sort
                },
            },
            "abstract": {
                "type": "text",
                "analyzer": "english_analyzer",
            },
            "tldr": {
                "type": "text",
                "analyzer": "english_analyzer",
            },
            # --- Keyword fields (exact match / filter / aggregation) ---
            "paper_id": {
                "type": "keyword",
            },
            "fields_of_study": {
                "type": "keyword",
            },
            "venue": {
                "type": "keyword",
            },
            # --- Numeric fields (range queries / sort) ---
            "year": {
                "type": "integer",
            },
            "citation_count": {
                "type": "integer",
            },
            "reference_count": {
                "type": "integer",
            },
            # --- Date field ---
            "publication_date": {
                "type": "date",
                "format": "yyyy-MM-dd||yyyy||epoch_millis",
            },
            # --- Dense vector (Week 4 — declared now, populated later) ---
            "embedding": {
                "type": "knn_vector",
                "dimension": 1024,
                "method": {
                    "name": "hnsw",
                    "space_type": "cosinesimil",
                    "engine": "lucene",
                },
            },
        }
    },
}


CHUNK_INDEX_MAPPING: dict = {
    "settings": _INDEX_SETTINGS,
    "mappings": {
        "properties": {
            "chunk_text": {
                "type": "text",
                "analyzer": "english_analyzer",
            },
            "paper_id": {
                "type": "keyword",
            },
            "section_name": {
                "type": "keyword",
            },
            "title": {
                "type": "text",
                "analyzer": "english_analyzer",
            },
            "year": {
                "type": "integer",
            },
            "citation_count": {
                "type": "integer",
            },
            "fields_of_study": {
                "type": "keyword",
            },
            "chunk_index": {
                "type": "integer",
            },
            "embedding": {
                "type": "knn_vector",
                "dimension": 1024,
                "method": {
                    "name": "hnsw",
                    "space_type": "cosinesimil",
                    "engine": "lucene",
                },
            },
        }
    },
}

RRF_PIPELINE_ID: str = "hybrid-search-pipeline"

RRF_PIPELINE: dict = {
    "description": "Hybrid search pipeline with RRF normalization",
    "phase_results_processors": [
        {
            "normalization-processor": {
                "normalization": {"technique": "rrf"},
                "combination": {"technique": "rrf"},
            }
        }
    ],
}
