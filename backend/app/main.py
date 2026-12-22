import os

# The sandbox/IDE may inject a proxy that breaks TLS to DeepSeek/Tavily.
# This project talks to the upstream APIs directly, so drop inherited proxy vars.
for _k in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "http_proxy", "https_proxy", "all_proxy"):
    os.environ.pop(_k, None)

from fastapi import FastAPI
from backend.app.core.config import settings
from backend.app.api import flight, hotels, destination , team, memory
from fastapi.middleware.cors import CORSMiddleware
app = FastAPI(title=settings.PROJECT_NAME)


app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(flight.router, prefix=f"{settings.API_V1_STR}/flights", tags=["Flights"])
app.include_router(hotels.router, prefix=f"{settings.API_V1_STR}/hotels", tags=["Hotels"])
app.include_router(destination.router, prefix=f"{settings.API_V1_STR}/destinations", tags=["Destinations"])
app.include_router(team.router, prefix=f"{settings.API_V1_STR}/team", tags=["Team"])
app.include_router(memory.router, prefix=f"{settings.API_V1_STR}/memory", tags=["Memory"])

@app.get("/")
def root():
    return {"message": "Travel Agent API is running 🚀 "}
