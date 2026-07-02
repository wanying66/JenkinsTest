# app/main.py

from fastapi import FastAPI
from app.routers.review import router as review_router

app = FastAPI(title="OPM Agent")

app.include_router(review_router)