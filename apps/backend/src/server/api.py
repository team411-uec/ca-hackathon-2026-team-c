from fastapi import FastAPI

app = FastAPI(title="Team C API")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
