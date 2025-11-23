import os


class Config:
    # Memgraph configuration
    MEMGRAPH_HOST = "localhost"
    MEMGRAPH_PORT = 7687

    # API configuration
    API_HOST = "0.0.0.0"
    API_PORT = 5000
    DEBUG = True

    # External access
    BASE_URL = "http://localhost"

    # Model settings
    MODEL_DEVICE = "cpu"  # "mps" для Apple Silicon M1/M2

    # Paths
    PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
