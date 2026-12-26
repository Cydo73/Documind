from fastapi import FastAPI

app = FastAPI(title="DocuMind")


@app.get("/")
def root():
    return {"message": "Welcome to DocuMind"}


@app.get("/health")
def health():
    return {"status": "ok"}