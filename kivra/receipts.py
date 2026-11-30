#!/usr/bin/python3
# -*- coding: utf-8 -*-

import logging
from utils.helpers import format_date
from kivra.models import RECEIPTS_QUERY, RECEIPT_DETAILS_QUERY, KivraReceipt

class ReceiptFetcher:
    """Class for fetching receipts from Kivra."""
    
    def __init__(self, api_client, document_store):
        """
        Initialize the receipt fetcher.
        
        Args:
            api_client (KivraApiClient): Kivra API client
            document_store (DocumentStoreProvider): Document store provider
        """
        self.api_client = api_client
        self.document_store = document_store
    
    def fetch_receipts(self, max_count=None):
        """
        Fetch receipts from Kivra.
        
        Args:
            max_count (int, optional): Maximum number of receipts to fetch
            
        Returns:
            dict: Statistics about fetched receipts
        """
        print("\nFetching receipts...")
        
        # Fetch receipt list
        variables = {
            "limit": 20000,
            "offset": 0,
            "search": None
        }
        
        try:
            data = self.api_client.graphql_query("Receipts", RECEIPTS_QUERY, variables)
            
            receipts = data.get('data', {}).get('receiptsV2', {})
            receipt_list = receipts.get('list', [])
            total_receipts = receipts.get('total', 0)
            
            print(f"\nFound {total_receipts} receipts")
            
            # Report receipt list for storage
            self.document_store.report_listing('receipts', receipts)
            
            # Limit the number of receipts if max_count is set
            if max_count is not None:
                print(f"\nLimiting to {max_count} receipts (of {len(receipt_list)} available)")
                receipt_list = receipt_list[:max_count]
            
            receipts_stored = 0
            receipts_failed = 0
            
            # Process each receipt
            print("\nFetching detailed information and PDF for each receipt...")
            for receipt_data in receipt_list:
                outcome = self._process_receipt(receipt_data)
                if outcome == 'stored':
                    receipts_stored += 1
                elif outcome == 'failed':
                    receipts_failed += 1
                
            print("\nFinished processing all receipts!")
            
            # Return statistics
            return {
                'receipts_total': total_receipts,
                'receipts_fetched': len(receipt_list),
                'receipts_stored': receipts_stored,
                'receipts_failed': receipts_failed
            }
            
        except Exception as e:
            logging.error(f"Error fetching receipts: {str(e)}")
            raise
    
    def _process_receipt(self, receipt_data):
        """
        Process a single receipt.
        
        The PDF is stored before the JSON metadata, so the JSON acts as a
        "done" marker. A receipt whose PDF failed is retried on the next sync.
        
        Args:
            receipt_data (dict): Receipt data from the list
            
        Returns:
            str: 'stored', 'skipped' or 'failed'
        """
        receipt_key = receipt_data.get('key')
        if not receipt_key:
            logging.warning("Receipt missing key, skipping")
            return 'failed'
        
        # Create metadata based on date and store name
        date = format_date(receipt_data.get('purchaseDate', 'unknown_date'))
        store = receipt_data.get('store', {}).get('name', 'unknown_store')
        
        # Create receipt object
        receipt = KivraReceipt(receipt_key, date, store)
        
        # Skip only if both the PDF and the JSON metadata exist
        json_metadata = receipt.get_metadata()
        pdf_metadata = receipt.get_metadata(content_type='application/pdf')
        if self.document_store.exists(pdf_metadata) and self.document_store.exists(json_metadata):
            print(f"Skipping receipt {receipt_key} - already fetched")
            return 'skipped'
        
        print(f"\nProcessing receipt: {receipt_key}")
        
        try:
            # 1. Fetch detailed receipt information
            variables = {"key": receipt_key}
            detail_data = self.api_client.graphql_query("ReceiptDetails", RECEIPT_DETAILS_QUERY, variables)
            receipt_details = detail_data.get('data', {}).get('receiptV2', {})
            
            # 2. Fetch and store PDF
            if not self._fetch_and_store_pdf(receipt):
                logging.error(f"Failed to store PDF for receipt {receipt_key}")
                return 'failed'
            
            # 3. Store metadata last, marking the receipt as done
            self.document_store.report_metadata(receipt_details, json_metadata)
            print(f"Saved metadata for receipt {receipt_key}")
            return 'stored'
            
        except Exception as e:
            logging.error(f"Error processing receipt {receipt_key}: {str(e)}")
            return 'failed'
    
    def _fetch_and_store_pdf(self, receipt):
        """
        Fetch and store PDF for a receipt.
        
        Args:
            receipt (KivraReceipt): Receipt object
            
        Returns:
            bool: True if PDF was stored, False otherwise
        """
        try:
            # Construct PDF URL
            pdf_url = f"https://app.api.kivra.com/v1/user/{self.api_client.actor_key}/receipts/{receipt.key}"
            
            # Fetch PDF
            pdf_content = self.api_client.get_pdf(pdf_url)
            
            # Store PDF
            pdf_metadata = receipt.get_metadata(content_type='application/pdf')
            result = self.document_store.store(pdf_content, pdf_metadata)
            print(f"Saved PDF for receipt {receipt.key}")
            return result
            
        except Exception as e:
            logging.error(f"Error fetching PDF for receipt {receipt.key}: {str(e)}")
            raise
