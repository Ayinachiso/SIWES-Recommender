"""
This is the front door of the backend. When you run uvicorn, it loads this
file, builds the FastAPI application, opens up the connection to the
frontend, and plugs in every group of endpoints (auth, students, admins,
recommendations and so on). Start it with:

    uvicorn app.main:app --reload
"""

import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.database.db import engine, Base
# We import this so SQLAlchemy notices every model file before it tries
# to create the tables. If we skipped it, some tables would be missing.
from app.database import base  # noqa: F401
from app.routers.admin_company_router import router as admin_company_router
from app.routers.admin_historical_placement_router import router as admin_historical_placement_router
from app.routers.admin_ml_router import router as admin_ml_router
from app.routers.admin_reference_router import router as admin_reference_router
from app.routers.admin_taxonomy_router import router as admin_taxonomy_router
from app.routers.auth_router import router as auth_router
from app.routers.dashboard_router import router as dashboard_router
from app.routers.marketplace_router import router as marketplace_router
from app.routers.recommendation_router import router as recommendation_router
from app.routers.reference_router import router as reference_router
from app.routers.student_engagement_router import router as student_engagement_router
from app.routers.student_router import router as student_router
from app.routers.student_profile_extension_router import router as student_profile_extension_router
from app.routers.student_skill_router import router as student_skill_router

# Make sure every table the models describe actually exists in the database.
# If a table is already there nothing happens, if it's missing we create it.
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="SIWES Internship Recommendation System",
    version="1.0"
)

# Decide which web addresses are allowed to call our backend.
# In development we accept any localhost port (Vite jumps between
# 5173 and 5174 depending on what's free). In production we read
# FRONTEND_ORIGIN from the environment and whitelist that exact URL,
# which is the Vercel link we get after deploying the React app.
extra_origin = os.getenv("FRONTEND_ORIGIN", "").strip().rstrip("/")
allowed_origins = [extra_origin] if extra_origin else []

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_origin_regex=r"http://localhost(:\d+)?",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(dashboard_router)
app.include_router(student_router)
app.include_router(student_skill_router)
app.include_router(student_profile_extension_router)
app.include_router(student_engagement_router)
app.include_router(recommendation_router)
app.include_router(reference_router)
app.include_router(marketplace_router)
app.include_router(admin_company_router)
app.include_router(admin_historical_placement_router)
app.include_router(admin_ml_router)
app.include_router(admin_reference_router)
app.include_router(admin_taxonomy_router)

@app.get("/")
def root():
    return {"message": "SIWES Recommendation API Running"}
