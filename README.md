# EcoSort AI V2 — Cloud Demo
This package uses the original trained V2 model converted to float32 LiteRT; the conversion is checked against the original model locally. The original Keras holdout metrics are shown for reference, not a new independent LiteRT evaluation.

Deploy a private GitHub repository on Render using the Docker runtime, Free instance, and root Dockerfile. Configure the environment variable ECOSORT_DEMO_PASSWORD (a unique 16+ character password); do not commit it. Set health check path to /healthz. Start command: leave default Docker CMD. Visit the generated HTTPS URL directly. Username: ecosort; password: your Render environment variable.

This is a low-traffic, single-owner demo. Anyone given the password can access, export and clear the shared scan history. The cloud SQLite database starts empty and can be lost when a free instance sleeps/restarts/redeploys; export CSV as needed. Your existing Windows history is not copied. Photos are processed but not retained by the application. Cloud limit: 8 MB and 8 megapixels. Some uploads will require resizing. The model is not a universal unsupported-object detector.

Free instance limits and availability can change. If memory, builds, dependencies or model loading fail, inspect deploy logs; don't upgrade or enter payment details without deciding first. Do not expose a public repository containing weights or files unless you have permission to publish them. Keep dataset attribution separately.
