import asyncio
import sys
import os
from sqlalchemy.future import select

# Ensure the root project directory is in the PYTHONPATH
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.db.mysql import AsyncSessionLocal, engine
from app.db.models import APIKey, SuggestionData

async def seed():
    print("Starting MySQL database seeding...")
    async with AsyncSessionLocal() as session:
        # Check if API keys exist
        result = await session.execute(select(APIKey))
        if not result.scalars().first():
            print("Seeding default developer API key...")
            # API Key: test_api_key_123
            # Hash: 3738a9db044b02c2849ff7eb06aa66659462b920e2368335229f25b144343fcf
            test_key = APIKey(
                app_name="Test Client Application",
                api_key="3738a9db044b02c2849ff7eb06aa66659462b920e2368335229f25b144343fcf",
                is_active=True,
                rate_limit=100
            )
            session.add(test_key)

        # Check if suggestion data exists
        result = await session.execute(select(SuggestionData))
        if not result.scalars().first():
            print("Seeding default word and sentence suggestion data...")
            default_suggestions = [
                # Words
                SuggestionData(text="complaint", type="WORD", usage_count=50),
                SuggestionData(text="company", type="WORD", usage_count=30),
                SuggestionData(text="complete", type="WORD", usage_count=20),
                SuggestionData(text="customer", type="WORD", usage_count=45),
                SuggestionData(text="billing", type="WORD", usage_count=40),
                SuggestionData(text="support", type="WORD", usage_count=35),
                SuggestionData(text="refund", type="WORD", usage_count=25),
                SuggestionData(text="technical", type="WORD", usage_count=15),
                SuggestionData(text="manager", type="WORD", usage_count=12),
                SuggestionData(text="employee", type="WORD", usage_count=10),
                SuggestionData(text="attendance", type="WORD", usage_count=8),
                SuggestionData(text="leave", type="WORD", usage_count=5),
                
                # Sentences
                SuggestionData(text="I want to raise a complaint", type="SENTENCE", usage_count=100),
                SuggestionData(text="I want to raise a request", type="SENTENCE", usage_count=80),
                SuggestionData(text="How do I request a refund?", type="SENTENCE", usage_count=60),
                SuggestionData(text="My billing information is incorrect", type="SENTENCE", usage_count=40),
                SuggestionData(text="Can I speak with technical support?", type="SENTENCE", usage_count=50)
            ]
            session.add_all(default_suggestions)

        await session.commit()
    print("Database seeding completed successfully.")

if __name__ == "__main__":
    asyncio.run(seed())
