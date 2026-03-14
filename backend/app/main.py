from contextlib import asynccontextmanager

from apscheduler.schedulers.background import BackgroundScheduler
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.jobs.apscheduler_jobs import register_jobs
from app.routers import availability, tasks, projects, schedule, completions, notifications


@asynccontextmanager
async def lifespan(app: FastAPI):
    scheduler = BackgroundScheduler()
    register_jobs(scheduler)
    scheduler.start()
    yield
    scheduler.shutdown(wait=False)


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
app.include_router(schedule.router)
app.include_router(completions.router)
app.include_router(notifications.router)


@app.get("/health")
def health_check():
    return {"status": "ok", "version": "1.0.0"}
