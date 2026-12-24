"""CSV reading and Markdown rendering shared by source and stage reports."""
import pandas as pd

from src.common.conventions import CSV_ENCODING


def read_csv(path, ids=()):
    return pd.read_csv(path, encoding=CSV_ENCODING, keep_default_na=False,
                       dtype={key: str for key in ids})


def markdown(frame):
    return "\n".join([
        "| " + " | ".join(frame.columns) + " |",
        "| " + " | ".join(["---"] * len(frame.columns)) + " |",
        *["| " + " | ".join(str(value).replace("|", " / ") for value in row) + " |" for row in frame.itertuples(index=False, name=None)],
    ])
