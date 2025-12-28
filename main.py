from contextlib import asynccontextmanager
from fastapi import Depends, FastAPI, HTTPException
from fastapi_limiter import FastAPILimiter
import redis.asyncio as redis
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi.middleware.cors import CORSMiddleware


from src.database.db import get_db
from src.routes import contacts, auth, users
from src.conf.config import config


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Initialize and close resources during the application lifespan.

    This function sets up Redis for rate limiting via FastAPILimiter and ensures
    proper cleanup when the application shuts down.

    :param app: FastAPI application instance
    :type app: FastAPI
    """
    r = redis.Redis(
        host=config.REDIS_DOMAIN,
        port=config.REDIS_PORT,
        db=0,
        password=config.REDIS_PASSWORD,
        encoding="utf-8",
        decode_responses=True,
    )
    await FastAPILimiter.init(r)
    yield
    await r.close()


app = FastAPI(lifespan=lifespan)

origins = ["*"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api")
app.include_router(users.router, prefix="/api")
app.include_router(contacts.router, prefix="/api")


@app.get("/")
def index():
    """
    Root endpoint for the application.

    :return: Simple message indicating that the application is running
    :rtype: dict
    """
    return {"message": "My FastAPI application is running!"}


@app.get("/api/healthchecker")
async def healthchecker(db: AsyncSession = Depends(get_db)):
    """
    Check database connectivity and overall application health.

    :param db: Asynchronous database session
    :type db: AsyncSession
    :return: Message indicating the application is running and database is reachable
    :rtype: dict
    :raises HTTPException: If the database query fails or returns no result
    """
    try:
        result = await db.execute(text("SELECT 1"))
        result = result.fetchone()
        if result is None:
            raise HTTPException(
                status_code=500, detail="Database is not configured correctly"
            )
        return {"message": "Welcome to FastAPI!"}
    except Exception as e:
        print(e)
        raise HTTPException(status_code=500, detail="Error connecting to the database")
