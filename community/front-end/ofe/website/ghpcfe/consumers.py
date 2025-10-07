import json
import aiohttp
from channels.generic.websocket import AsyncWebsocketConsumer
from .ofe_client import OFEAPIClient
from .nlp_processor import NLPProcessor
from .models import ChatSession

# Create a single NLPProcessor instance to be shared
nlp_processor = NLPProcessor()

class ChatConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.user = self.scope["user"]
        if not self.user.is_authenticated:
            await self.close()
        else:
            self.session, _ = await ChatSession.objects.aget_or_create(user=self.user, title="Default")
            await self.accept()

    async def disconnect(self, close_code):
        pass

    async def receive(self, text_data):
        text_data_json = json.loads(text_data)
        message = text_data_json["message"]

        intent = await nlp_processor.analyze(message, self.user.id)

        if "create_cluster" in self.session.context:
            # Continue dialogue
            context = self.session.context["create_cluster"]
            if "name" not in context:
                context["name"] = message
                response = "Got it. How many nodes do you want?"
            elif "nodes" not in context:
                context["nodes"] = message
                response = f"OK, creating a cluster named '{context['name']}' with {context['nodes']} nodes. Is that correct? (yes/no)"
            elif "confirmation" not in context:
                if message.lower() == "yes":
                    # Create the cluster
                    token = self.user.auth_token.key
                    base_url = f"http://{self.scope['headers'][0][1].decode()}"
                    client = OFEAPIClient(token, base_url)
                    try:
                        cluster_config = {"name": context["name"], "nodes": context["nodes"], "cluster_type": "slurm"}
                        new_cluster = await client.create_cluster(cluster_config)
                        response = f"Cluster '{new_cluster['name']}' is being created."
                        del self.session.context["create_cluster"]
                    except Exception as e:
                        response = f"Error creating cluster: {e}"
                    finally:
                        await client.close()
                else:
                    response = "OK, I've cancelled the cluster creation."
                    del self.session.context["create_cluster"]

            self.session.save()

        elif intent.action == "list_clusters":
            token = self.user.auth_token.key
            base_url = f"http://{self.scope['headers'][0][1].decode()}"
            client = OFEAPIClient(token, base_url)
            try:
                clusters = await client.list_clusters()
                if clusters:
                    response = "Here are your clusters:\n"
                    for cluster in clusters:
                        response += f"- {cluster['name']} (Status: {cluster['get_status_display']})\n"
                else:
                    response = "You don't have any clusters yet."
            except aiohttp.ClientResponseError as e:
                response = f"Sorry, there was an error communicating with the OFE API: {e.status} {e.message}"
            except Exception as e:
                response = f"An unexpected error occurred: {e}"
            finally:
                await client.close()

        elif intent.action == "create_cluster":
            self.session.context["create_cluster"] = {}
            context = self.session.context["create_cluster"]

            if "name" in intent.entities:
                context["name"] = intent.entities["name"]
                if "nodes" in intent.entities:
                    context["nodes"] = intent.entities["nodes"]
                    response = f"OK, creating a cluster named '{context['name']}' with {context['nodes']} nodes. Is that correct? (yes/no)"
                else:
                    response = "Got it. How many nodes do you want?"
            else:
                response = "I can help with that. What would you like to name the cluster?"
            self.session.save()

        elif intent.action == "show_job_status":
            if "job_id" in intent.entities:
                job_id = intent.entities["job_id"]
                token = self.user.auth_token.key
                base_url = f"http://{self.scope['headers'][0][1].decode()}"
                client = OFEAPIClient(token, base_url)
                try:
                    job = await client.get_job_status(job_id)
                    response = f"Job {job['id']} ('{job['name']}') status is: {job['get_status_display']}"
                except aiohttp.ClientResponseError as e:
                    if e.status == 404:
                        response = f"Sorry, I couldn't find a job with ID {job_id}."
                    else:
                        response = f"Sorry, there was an error communicating with the OFE API: {e.status} {e.message}"
                except Exception as e:
                    response = f"An unexpected error occurred: {e}"
                finally:
                    await client.close()
            else:
                response = "Please provide a job ID."
        elif intent.action == "help":
            response = """
Here are the commands I understand:
- `list clusters`: Shows a list of your available clusters.
- `create cluster`: Starts a dialogue to create a new cluster.
- `job status <job_id>`: Shows the status of a specific job.
- `help`: Shows this message.
"""
        else:
            response = "I'm sorry, I don't understand that command."

        await self.send(text_data=json.dumps({"message": response}))
