from slack_sdk import WebClient
from notion_client import Client as NotionClient
import requests
from config.settings import settings

class Integrations:
    def __init__(self):
        self.slack = WebClient(token=settings.SLACK_BOT_TOKEN)
        self.notion = NotionClient(auth=settings.NOTION_API_KEY)
        self.zapier_url = settings.ZAPIER_WEBHOOK_URL
        self.crm_key = settings.CRM_API_KEY

    def send_slack_message(self, channel: str, message: str):
        self.slack.chat_postMessage(channel=channel, text=message)

    def create_notion_page(self, parent_id: str, title: str, content: dict):
        self.notion.pages.create(parent={"page_id": parent_id}, properties={"title": [{"text": {"content": title}}]}, children=content)

    def trigger_zapier(self, data: dict):
        requests.post(self.zapier_url, json=data)

    def update_crm(self, contact_data: dict):
        headers = {"Authorization": f"Bearer {self.crm_key}"}
        requests.post("https://your-crm-api-endpoint.com/contacts", json=contact_data, headers=headers)