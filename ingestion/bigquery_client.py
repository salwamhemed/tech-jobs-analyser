
import json
import uuid

from google.cloud import bigquery


class BigQueryClient:

    PROJECT_ID = "tech-jobs-analyser"
    DATASET_ID = "job_market"
    TABLE_ID = "jobs"

    def __init__(self):

        self.client = bigquery.Client(
            project=self.PROJECT_ID
        )

        self.table_ref = (
            f"{self.PROJECT_ID}."
            f"{self.DATASET_ID}."
            f"{self.TABLE_ID}"
        )

    def get_schema(self):

        return [
            bigquery.SchemaField("job_id", "STRING"),
            bigquery.SchemaField("source", "STRING"),
            bigquery.SchemaField("source_job_id", "STRING"),
            bigquery.SchemaField("title", "STRING"),
            bigquery.SchemaField("company", "STRING"),
            bigquery.SchemaField("location", "STRING"),
            bigquery.SchemaField("description", "STRING"),
            bigquery.SchemaField("detected_language", "STRING"),
            bigquery.SchemaField("date_posted", "STRING"),
            bigquery.SchemaField("url", "STRING"),
            bigquery.SchemaField("remote", "BOOLEAN"),
            bigquery.SchemaField("tags", "STRING"),
            bigquery.SchemaField("job_types", "STRING"),
            bigquery.SchemaField("occupation", "STRING"),
            bigquery.SchemaField("countries", "STRING"),
            bigquery.SchemaField("locations", "STRING"),
            bigquery.SchemaField("description_raw", "STRING"),
            bigquery.SchemaField("description_clean", "STRING"),
            bigquery.SchemaField("publication_date", "STRING"),
            bigquery.SchemaField("last_modified", "STRING"),
            bigquery.SchemaField("home_office_possible", "BOOLEAN"),
            bigquery.SchemaField("home_office_type", "STRING"),
            bigquery.SchemaField("contract_duration", "STRING"),
            bigquery.SchemaField("salary_information", "STRING"),
            bigquery.SchemaField("work_schedules", "STRING"),
            bigquery.SchemaField("occupations", "STRING"),
            bigquery.SchemaField("employment_category", "STRING"),
        ]

    def test_connection(self):

        datasets = list(
            self.client.list_datasets()
        )

        print("BigQuery connection successful!")
        print("Project:", self.PROJECT_ID)
        print(
            "Datasets:",
            [dataset.dataset_id for dataset in datasets]
        )

    def create_jobs_table(self):

        table = bigquery.Table(
            self.table_ref,
            schema=self.get_schema()
        )

        table = self.client.create_table(
            table,
            exists_ok=True
        )

        print("BigQuery table ready!")
        print("Table:", table.full_table_id)
        print("Columns:", len(table.schema))

    def prepare_rows(self, jobs):

        schema = self.get_schema()
        unique_jobs = {}

        for job in jobs:

            job_id = job.get("job_id")

            if not job_id:
                raise ValueError(
                    "A job is missing its job_id."
                )

            row = {}

            for field in schema:

                value = job.get(field.name)
                if value is None or value == "":
                    row[field.name] = None

                elif field.field_type == "STRING":

                    if isinstance(value, (list, dict)):
                        value = json.dumps(
                            value,
                            ensure_ascii=False
                        )
                    else:
                        value = str(value)

                    row[field.name] = value

                elif field.field_type == "BOOLEAN":

                    if isinstance(value, str):
                        value = value.strip().lower() == "true"

                    row[field.name] = value

            # Keep the latest occurrence of each job ID.
            unique_jobs[str(job_id)] = row

        return list(unique_jobs.values())


    def upload_jobs(self, jobs):

        if not jobs:
            print("No jobs to upload.")
            return

        self.create_jobs_table()

        rows = self.prepare_rows(jobs)

        # Get job IDs already stored in BigQuery.
        existing_query = f"""
            SELECT DISTINCT job_id
            FROM `{self.table_ref}`
        """

        existing_job_ids = {
            row.job_id
            for row in self.client.query(existing_query).result()
        }

        # Keep only jobs that are not already stored.
        new_rows = [
            row for row in rows
            if row["job_id"] not in existing_job_ids
        ]

        if not new_rows:
            print("No new jobs to upload.")
            return

        # Upload new jobs using a BigQuery load job.
        job_config = bigquery.LoadJobConfig(
            schema=self.get_schema(),
            write_disposition="WRITE_APPEND"
        )

        load_job = self.client.load_table_from_json(
            new_rows,
            self.table_ref,
            job_config=job_config
        )

        load_job.result()

        print("BigQuery upload completed!")
        print("New jobs uploaded:", len(new_rows))
        print("Already existing jobs skipped:", len(rows) - len(new_rows))
