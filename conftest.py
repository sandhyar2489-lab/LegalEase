import os

# Lets pytest import utils from the project root, and keeps tests out of MLflow.
os.environ["LEGALEASE_TRACKING"] = "0"
