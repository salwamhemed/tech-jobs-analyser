class JobFetcher:

    def __init__(self, api_client):
        self.api_client = api_client

    def fetch_jobs(self, endpoint="", params=None):
        response_data = self.api_client.get(
            endpoint=endpoint,
            params=params
        )

        jobs = response_data.get("data", [])

        return jobs