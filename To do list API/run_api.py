from pathlib import Path

import uvicorn


if __name__ == "__main__":
    project_directory = Path(__file__).resolve().parent
    uvicorn.run(
        "todo_api.main:tdlapp",
        host="127.0.0.1",
        port=8000,
        app_dir=str(project_directory),
        reload=True,
        reload_dirs=[str(project_directory / "todo_api")],
    )
