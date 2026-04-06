from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from agents.router import router as agents_router

app = FastAPI(title="Agent Flow Studio API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(agents_router, prefix="/agents", tags=["agents"])


@app.get("/health")
def health():
    return {"status": "ok"}
