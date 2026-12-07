
from ingestion.sources.arbeitnow import ArbeitnowSource
from ingestion.sources.arbeitsagentur import ArbeitsagenturSource


class JobPipeline:

    def __init__(self):
        self.sources = [
            ArbeitnowSource(),
            ArbeitsagenturSource(
                page_size=100,
                max_pages=1,
                max_jobs=20
)
        ]

    def collect_from_source(self, source):
        print(
            f"\n========== {source.__class__.__name__} =========="
        )

        raw_jobs = source.fetch_jobs()
        normalized_jobs = source.normalize_jobs(raw_jobs)

        print("Retrieved:", len(raw_jobs))
        print("Validated:", len(normalized_jobs))

        return normalized_jobs

    def run(self):
        all_jobs = []

        for source in self.sources:
            jobs = self.collect_from_source(source)
            all_jobs.extend(jobs)

        print("\n========== PIPELINE SUMMARY ==========")
        print("Total validated jobs:", len(all_jobs))

        return all_jobs
