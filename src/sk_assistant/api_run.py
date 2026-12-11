"""Run uvicorn for the HTTP API."""

import uvicorn

from sk_assistant.config import get_settings


def main() -> None:
    settings = get_settings()
    uvicorn.run(
        "sk_assistant.api:app",
        host=settings.app_host,
        port=settings.app_port,
        reload=False,
    )


if __name__ == "__main__":
    main()