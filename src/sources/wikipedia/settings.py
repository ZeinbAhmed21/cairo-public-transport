from src.common.conventions import PROJECT_ROOT

from src.common.conventions import CONFIG


BASE_DIR = PROJECT_ROOT

def get_path(name):
    return BASE_DIR / CONFIG["paths"][name]


if __name__ == "__main__":
    print("Configuration loaded successfully!")
    print(f"Project: {CONFIG['project']['name']}")
    print(f"Mode: {CONFIG['pipeline']['mode']}")
    print(f"Raw file: {get_path('raw_html')}")
    print(f"Cairo bounding box: {CONFIG['validation']['cairo_bbox']}")
