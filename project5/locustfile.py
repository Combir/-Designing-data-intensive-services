from locust import HttpUser, task, between

class OrderUser(HttpUser):
    wait_time = between(1, 3)

    @task
    def create_order(self):
        payload = {
            "user_id": 1,
            "email": "test@example.com",
            "items": [
                {
                    "price": 500.0,
                    "qty": 2
                }
            ]
        }
        self.client.post("/orders", json=payload)