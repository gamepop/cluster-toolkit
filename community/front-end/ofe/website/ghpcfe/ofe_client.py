import aiohttp
from django.conf import settings

class OFEAPIClient:
    def __init__(self, token, base_url):
        self.base_url = base_url
        self.session = aiohttp.ClientSession(
            headers={"Authorization": f"Token {token}"}
        )

    async def close(self):
        await self.session.close()

    async def list_clusters(self):
        async with self.session.get(f"{self.base_url}/api/clusters/") as response:
            response.raise_for_status()
            return await response.json()

    async def create_cluster(self, config):
        async with self.session.post(f"{self.base_url}/api/clusters/", json=config) as response:
            response.raise_for_status()
            return await response.json()

    async def get_job_status(self, job_id):
        async with self.session.get(f"{self.base_url}/api/jobs/{job_id}/") as response:
            response.raise_for_status()
            return await response.json()

    async def submit_job(self, job_config):
        # Submit job via OFE API
        # Handle file uploads
        # Return job ID and status
        pass
