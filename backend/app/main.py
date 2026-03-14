from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.routers import availability, tasks, projects


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Scheduler and jobs will be started here in Phase 10
    yield


app = FastAPI(
    title="TimeMaster API",
    version="1.0.0",
    debug=settings.DEBUG,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(availability.router)
app.include_router(tasks.router)
app.include_router(projects.router)


@app.get("/health")
def health_check():
    return {"status": "ok", "version": "1.0.0"}
