#!/usr/bin/python3
# -*- coding: utf-8 -*-

import requests
import logging
import random
import time
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

RETRY_STATUS_CODES = {429, 502, 503, 504}
MAX_RETRY_WAIT = 60

class KivraApiClient:
    """Client for interacting with Kivra's API."""
    
    def __init__(self, access_token, actor_key, max_retries=5):
        """
        Initialize the Kivra API client.
        
        Args:
            access_token (str): OAuth access token
            actor_key (str): Kivra user ID
            max_retries (int): Retries for rate-limited or temporarily failing requests
        """
        self.access_token = access_token
        self.actor_key = actor_key
        self.max_retries = max_retries
        self.graphql_url = "https://bff.kivra.com/graphql"
        self.session = requests.Session()
    
    @staticmethod
    def _retry_delay(response, attempt):
        """
        Work out how long to wait before retrying a request.
        
        Uses the Retry-After header (seconds or HTTP date) when present,
        otherwise exponential backoff. Capped at MAX_RETRY_WAIT seconds.
        """
        delay = None
        retry_after = response.headers.get('Retry-After')
        if retry_after:
            try:
                delay = float(retry_after)
            except ValueError:
                try:
                    retry_at = parsedate_to_datetime(retry_after)
                    delay = (retry_at - datetime.now(timezone.utc)).total_seconds()
                except (TypeError, ValueError):
                    delay = None
        if delay is None:
            delay = 2 ** attempt
        delay = max(0.0, delay) + random.uniform(0, 0.5)
        return min(delay, MAX_RETRY_WAIT)
    
    def _request(self, method, url, **kwargs):
        """
        Send a request, retrying on rate limiting (429) and transient 5xx errors.
        
        Returns:
            requests.Response: The final response (callers check the status)
        """
        attempt = 0
        while True:
            response = self.session.request(method, url, **kwargs)
            if response.status_code not in RETRY_STATUS_CODES or attempt >= self.max_retries:
                return response
            attempt += 1
            delay = self._retry_delay(response, attempt)
            reason = "Rate limited by Kivra" if response.status_code == 429 else f"Kivra returned {response.status_code}"
            logging.warning(f"{reason}, retrying in {delay:.1f}s (attempt {attempt}/{self.max_retries})")
            time.sleep(delay)
    
    def get_headers(self):
        """
        Get common headers for API requests.
        
        Returns:
            dict: Headers for API requests
        """
        return {
            'Content-Type': 'application/json',
            'Accept': 'application/json',
            'Origin': 'https://inbox.kivra.com',
            'Referer': 'https://inbox.kivra.com/',
            'Authorization': f'Bearer {self.access_token}',
            'X-Actor-Key': self.actor_key,
            'X-Actor-Type': 'user',
            'X-Session-Actor': f'user_{self.actor_key}',
            'X-Kivra-Environment': 'production',
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/132.0.0.0 Safari/537.36',
            'Accept-Language': 'sv',
            'Cache-Control': 'no-cache',
            'Pragma': 'no-cache'
        }
    
    def graphql_query(self, operation_name, query, variables):
        """
        Execute a GraphQL query.
        
        Args:
            operation_name (str): Name of the GraphQL operation
            query (str): GraphQL query string
            variables (dict): Variables for the query
            
        Returns:
            dict: Query response data
        """
        payload = {
            "operationName": operation_name,
            "query": query,
            "variables": variables
        }
        
        logging.debug(f"GraphQL query: {operation_name}")
        logging.debug(f"Variables: {variables}")
        
        response = self._request(
            'POST',
            self.graphql_url,
            json=payload,
            headers=self.get_headers()
        )
        
        if response.status_code != 200:
            logging.error(f"GraphQL error: {response.status_code}, {response.text}")
            raise Exception(f"GraphQL query failed: {response.status_code}")
            
        data = response.json()
        if 'errors' in data:
            logging.error(f"GraphQL errors: {data['errors']}")
            raise Exception(f"GraphQL query returned errors: {data['errors']}")
            
        return data
    
    def get_pdf(self, url):
        """
        Get a PDF document from Kivra.
        
        Args:
            url (str): URL to the PDF document
            
        Returns:
            bytes: PDF content
        """
        headers = {
            'Authorization': f'token {self.access_token}',
            'Accept': 'application/pdf'
        }
        
        response = self._request('GET', url, headers=headers)
        
        if response.status_code != 200:
            logging.error(f"Failed to get PDF. Status: {response.status_code}")
            logging.error(f"URL: {url}")
            logging.error(f"Response headers: {dict(response.headers)}")
            logging.error(f"Response body: {response.text}")
            raise Exception(f"Failed to get PDF: {response.status_code}")
        
        return response.content
    
    def get_content_details(self, content_key):
        """
        Get details for a content item (letter).
        
        Args:
            content_key (str): Content key
            
        Returns:
            dict: Content details
        """
        content_url = f"https://app.api.kivra.com/v1/content/{content_key}"
        headers = {
            'Authorization': f'token {self.access_token}',
            'Accept': 'application/json'
        }
        
        response = self._request('GET', content_url, headers=headers)
        
        if response.status_code != 200:
            logging.error(f"Failed to get content details. Status: {response.status_code}")
            logging.error(f"URL: {content_url}")
            logging.error(f"Response: {response.text}")
            raise Exception(f"Failed to get content details: {response.status_code}")
        
        return response.json()
    
    def get_content_file(self, content_key, file_key):
        """
        Get a file from a content item (letter).
        
        Args:
            content_key (str): Content key
            file_key (str): File key
            
        Returns:
            bytes: File content
        """
        file_url = f"https://app.api.kivra.com/v1/content/{content_key}/file/{file_key}/raw"
        headers = {
            'Authorization': f'token {self.access_token}'
        }
        
        response = self._request('GET', file_url, headers=headers)
        
        if response.status_code != 200:
            logging.error(f"Failed to get content file. Status: {response.status_code}")
            logging.error(f"URL: {file_url}")
            logging.error(f"Response: {response.text}")
            raise Exception(f"Failed to get content file: {response.status_code}")
        
        return response.content
