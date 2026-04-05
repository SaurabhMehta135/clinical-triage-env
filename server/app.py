"""OpenEnv entry point — re-exports the FastAPI app and provides main()."""

import uvicorn

from .main import app  # noqa: F401

__all__ = ["app", "main"]


def main() -> None:
    """Run the Clinical Triage Environment server."""
    uvicorn.run(
        "server.main:app",
        host="0.0.0.0",
        port=7860,
    )


if __name__ == "__main__":
    main()
