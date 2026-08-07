"""Dev entrypoint: run the API with uvicorn."""

import uvicorn


def main() -> None:
    """Run the AR demo API on the configured port (default 8000)."""
    uvicorn.run("src.app:create_app", factory=True, host="0.0.0.0", port=8000, reload=True)


if __name__ == "__main__":
    main()
