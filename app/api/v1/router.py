from fastapi import APIRouter
from app.api.v1.word import router as word_router
from app.api.v1.sentence import router as sentence_router
from app.api.v1.admin import router as admin_router

api_router = APIRouter()

# Group word and sentence under /suggestions prefix
suggestions_router = APIRouter(prefix="/suggestions", tags=["Suggestions"])
suggestions_router.include_router(word_router)
suggestions_router.include_router(sentence_router)

api_router.include_router(suggestions_router)
api_router.include_router(admin_router, prefix="/admin", tags=["Admin"])
