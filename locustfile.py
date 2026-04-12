from locust import HttpUser, between, events, task

P95_THRESHOLD_MS = 200


class DormChefUser(HttpUser):
    wait_time = between(1, 3)

    @task(3)
    def health(self) -> None:
        self.client.get("/api/health", name="GET /api/health")

    @task(2)
    def list_recipes(self) -> None:
        self.client.get("/api/recipes?limit=20", name="GET /api/recipes")

    @task(2)
    def search_by_ingredients(self) -> None:
        self.client.post(
            "/api/search/by-ingredients",
            json={
                "have": ["pasta", "garlic", "olive oil"],
                "exclude": [],
                "max_missing": 2,
                "limit": 10,
            },
            name="POST /api/search/by-ingredients",
        )

    @task(1)
    def search_from_kitchen(self) -> None:
        self.client.post(
            "/api/search/from-kitchen",
            json={"max_missing": 2, "limit": 10},
            name="POST /api/search/from-kitchen",
        )


@events.quitting.add_listener
def check_p95(environment, **_kwargs) -> None:
    p95 = environment.stats.total.get_response_time_percentile(0.95)
    if p95 > P95_THRESHOLD_MS:
        environment.process_exit_code = 1
