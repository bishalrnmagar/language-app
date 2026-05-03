from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routers import auth, grammar, kanji, progress, quiz, vocab

app = FastAPI(title="Nihongo", description="JLPT Grammar Study Tracker API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(vocab.router)
app.include_router(kanji.router)
app.include_router(grammar.router)
app.include_router(progress.router)
app.include_router(quiz.router)


@app.get("/health")
def health():
    return {"status": "ok"}
