
"""Save raw and processed job data."""

import json
import pandas as pd
from pathlib import Path


class JobSaver:

    def __init__(self, data_dir="data"):

        self.data_dir = Path(data_dir)

        self.raw_dir = self.data_dir / "raw"
        self.processed_dir = self.data_dir / "processed"

        self.raw_dir.mkdir(parents=True, exist_ok=True)
        self.processed_dir.mkdir(parents=True, exist_ok=True)

    def save_raw_jobs(self, jobs, filename="jobs_raw.json"):

        file_path = self.raw_dir / filename

        with open(file_path, "w", encoding="utf-8") as file:
            json.dump(
                jobs,
                file,
                ensure_ascii=False,
                indent=4,
                default=str
            )

        print(f"Raw jobs saved to: {file_path}")

    def clean_csv_value(self, value):
        """Make values CSV-friendly without losing their content."""

        if isinstance(value, (list, dict)):
            value = json.dumps(
                value,
                ensure_ascii=False
            )

        if isinstance(value, str):
            # Replace line breaks with spaces.
            value = value.replace("\r\n", " ")
            value = value.replace("\r", " ")
            value = value.replace("\n", " ")

            # Remove repeated whitespace.
            value = " ".join(value.split())

        return value

    def save_processed_jobs(
        self,
        jobs,
        filename="jobs_processed.csv"
    ):

        file_path = self.processed_dir / filename

        df = pd.DataFrame(jobs)

        # Clean every cell.
        for column in df.columns:
            df[column] = df[column].apply(
                self.clean_csv_value
            )

        df.to_csv(
            file_path,
            index=False,
            encoding="utf-8-sig"
        )

        print(f"Processed jobs saved to: {file_path}")
        print(f"Total jobs: {len(df)}")
        print(f"Total columns: {len(df.columns)}")
