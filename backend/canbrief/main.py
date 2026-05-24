from fastapi import FastAPI

from canbrief import __version__
from canbrief.api.v1.cards import router as cards_router

app = FastAPI(
    title="CanBrief API",
    version=__version__,
    description="1-Minute Canadian micro-news feed",
)

app.include_router(cards_router)


@app.get("/health", tags=["meta"])
async def health() -> dict[str, str]:
    return {"status": "ok", "version": __version__}
