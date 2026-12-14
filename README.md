# RepoPilot core

    pip install -r requirements.txt
    export OPENAI_API_KEY=... REPOPILOT_MODEL=<model name>
    python -m pytest -q
    python cli.py /path/to/clean-clone "pytest -q" <image-with-your-deps>

Use a disposable clone. Without --push nothing leaves your machine. The sandbox has no network,
so the image must already contain the project's dependencies.
