import uvicorn


def main():
    uvicorn.run(
        "application.server:app",
        host="0.0.0.0",
        port=5000,
        reload=True,
        use_colors=True,
        reload_excludes=[
            "openapi.json",
            "openapi.json.sha256",
            "scripts/*",
            "flyio_machines_client/*",
            "mailjet_send_client/*",
            "ml/*",
        ],
    )


if __name__ == "__main__":
    main()
