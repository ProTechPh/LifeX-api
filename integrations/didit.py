import requests
from django.conf import settings


class DiditClient:
    def __init__(self):
        self.base_url = settings.DIDIT_BASE_URL.rstrip('/')
        self.api_key = settings.DIDIT_API_KEY

    def _headers(self):
        return {
            'x-api-key': self.api_key,
            'Content-Type': 'application/json',
        }

    def create_session(self, workflow_id, vendor_data, callback_url, metadata=None):
        url = f"{self.base_url}/v3/session/"
        payload = {
            'workflow_id': workflow_id,
            'vendor_data': vendor_data,
            'callback': callback_url,
            'callback_method': 'both',
        }
        if metadata:
            payload['metadata'] = metadata
        resp = requests.post(url, json=payload, headers=self._headers(), timeout=30)
        resp.raise_for_status()
        return resp.json()

    def retrieve_decision(self, session_id):
        url = f"{self.base_url}/v3/session/{session_id}/decision/"
        resp = requests.get(url, headers=self._headers(), timeout=30)
        resp.raise_for_status()
        return resp.json()