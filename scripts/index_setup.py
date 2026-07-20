import asyncio
import sys
import os

# Ensure the root project directory is in the PYTHONPATH
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.dependencies import get_elasticsearch_service
from app.services.elasticsearch_service import WORDS_INDEX_SETTINGS

async def main():
    print("Setting up Elasticsearch indices...")
    es = get_elasticsearch_service()
    try:
        await es.init_index("words", WORDS_INDEX_SETTINGS)
        print("Elasticsearch 'words' index setup completed.")
    finally:
        await es.close()

if __name__ == "__main__":
    asyncio.run(main())
