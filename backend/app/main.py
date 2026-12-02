from fastapi import FastAPI


def create_app() -> FastAPI:
    return FastAPI(title="FinMirror", version="0.1.0")
