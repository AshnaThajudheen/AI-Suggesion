import structlog
from elasticsearch import AsyncElasticsearch, helpers
from typing import Any, Dict, List

logger = structlog.get_logger()

# Standard index definition for the words index
WORDS_INDEX_SETTINGS = {
    "settings": {
        "analysis": {
            "filter": {
                "edge_ngram_filter": {
                    "type": "edge_ngram",
                    "min_gram": 1,
                    "max_gram": 20
                },
                "phonetic_filter": {
                    "type": "phonetic",
                    "encoder": "doublemetaphone",
                    "replace": False
                }
            },
            "analyzer": {
                "autocomplete_analyzer": {
                    "type": "custom",
                    "tokenizer": "standard",
                    "filter": ["lowercase", "edge_ngram_filter"]
                },
                "autocomplete_search_analyzer": {
                    "type": "custom",
                    "tokenizer": "standard",
                    "filter": ["lowercase"]
                },
                "phonetic_analyzer": {
                    "type": "custom",
                    "tokenizer": "standard",
                    "filter": ["lowercase", "phonetic_filter"]
                }
            }
        }
    },
    "mappings": {
        "properties": {
            "word": {
                "type": "text",
                "analyzer": "autocomplete_analyzer",
                "search_analyzer": "autocomplete_search_analyzer",
                "fields": {
                    "phonetic": {
                        "type": "text",
                        "analyzer": "phonetic_analyzer"
                    },
                    "keyword": {
                        "type": "keyword"
                      }
                }
            },
            "usage_count": {
                "type": "integer"
            }
        }
    }
}

class ElasticsearchService:
    def __init__(self, hosts: str):
        self.client = AsyncElasticsearch(hosts=hosts)

    async def close(self):
        await self.client.close()

    async def init_index(self, index_name: str, settings_and_mappings: Dict[str, Any]) -> None:
        """Create the index if it doesn't exist."""
        exists = await self.client.indices.exists(index=index_name)
        if not exists:
            logger.info("creating_index", index=index_name)
            await self.client.indices.create(index=index_name, body=settings_and_mappings)
        else:
            logger.info("index_already_exists", index=index_name)

    async def index_document(self, index_name: str, doc_id: str, document: Dict[str, Any]) -> None:
        """Indexes a single document."""
        await self.client.index(index=index_name, id=doc_id, body=document, refresh=True)

    async def bulk_index_documents(self, index_name: str, documents: List[Dict[str, Any]]) -> None:
        """Bulk indexes documents."""
        actions = [
            {
                "_index": index_name,
                "_id": doc.get("id") or doc.get("word"),
                "_source": doc
            }
            for doc in documents
        ]
        await helpers.async_bulk(self.client, actions, refresh=True)
        logger.info("bulk_index_completed", count=len(documents), index=index_name)

    async def search_suggestions(self, index_name: str, q: str, limit: int) -> List[str]:
        """Search suggestions combining prefix match, fuzzy match, phonetic matching and popularity boost."""
        query = {
            "query": {
                "function_score": {
                    "query": {
                        "bool": {
                            "should": [
                                # 1. Prefix autocomplete match
                                {
                                    "match": {
                                        "word": {
                                            "query": q,
                                            "operator": "and"
                                        }
                                    }
                                },
                                # 2. Fuzzy matching for typos
                                {
                                    "match": {
                                        "word": {
                                            "query": q,
                                            "fuzziness": "AUTO",
                                            "boost": 0.5
                                        }
                                    }
                                },
                                # 3. Phonetic matching
                                {
                                    "match": {
                                        "word.phonetic": {
                                            "query": q,
                                            "boost": 0.3
                                        }
                                    }
                                }
                            ]
                        }
                    },
                    "field_value_factor": {
                        "field": "usage_count",
                        "modifier": "log1p",
                        "factor": 1.0,
                        "missing": 0
                    },
                    "boost_mode": "multiply"
                }
            },
            "size": limit
        }
        
        try:
            response = await self.client.search(index=index_name, body=query)
            hits = response["hits"]["hits"]
            return [hit["_source"]["word"] for hit in hits]
        except Exception as e:
            logger.error("elasticsearch_search_failed", query=q, exception=str(e))
            return []

    async def search_sentences(self, index_name: str, q: str, limit: int) -> list:
        """Search similar sentences in Elasticsearch returning matches with scores and payloads."""
        query = {
            "query": {
                "match": {
                    "text": {
                        "query": q,
                        "fuzziness": "AUTO"
                    }
                }
            },
            "size": limit
        }
        try:
            response = await self.client.search(index=index_name, body=query)
            hits = response["hits"]["hits"]
            return [
                {
                    "text": hit["_source"]["text"],
                    "score": hit["_score"],
                    "usage_count": hit["_source"].get("usage_count", 0),
                    "created_at": hit["_source"].get("created_at")
                }
                for hit in hits
            ]
        except Exception as e:
            logger.error("elasticsearch_search_sentences_failed", query=q, exception=str(e))
            return []

# Standard index definition for the sentences index
SENTENCES_INDEX_SETTINGS = {
    "settings": {
        "analysis": {
            "analyzer": {
                "sentence_analyzer": {
                    "type": "custom",
                    "tokenizer": "standard",
                    "filter": ["lowercase"]
                }
            }
        }
    },
    "mappings": {
        "properties": {
            "text": {
                "type": "text",
                "analyzer": "sentence_analyzer"
            },
            "usage_count": {
                "type": "integer"
            },
            "created_at": {
                "type": "date"
            }
        }
    }
}
