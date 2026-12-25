"""Optional MLflow tracking. Records numbers and versions only, never contract text."""

import os


def log_run(params: dict, metrics: dict) -> None:
    if os.getenv("LEGALEASE_TRACKING", "1") == "0":
        return
    os.environ.setdefault("MLFLOW_DISABLE_TELEMETRY", "true")
    try:
        import mlflow

        mlflow.set_tracking_uri(os.getenv("MLFLOW_TRACKING_URI", "sqlite:///mlflow.db"))
        mlflow.set_experiment("legalease")
        with mlflow.start_run():
            mlflow.log_params(params)
            mlflow.log_metrics(metrics)
    except Exception:
        pass  # tracking must never break an analysis
