from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routers import auth
from app.routers import admin

app = FastAPI(title="GDJM School API", version="1.0.0")

origins = [
    "http://localhost:3002",
    "http://localhost:5174",
    "http://localhost:3000",
    "https://gdjm-school-62qd.vercel.app",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(admin.router)

@app.get("/")
def root():
    return {"message": "GDJM School API is running"}

@app.get("/health")
def health():
    return {"status": "ok"}