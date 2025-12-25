"""Base crawler for regulatory monitoring."""

from datetime import datetime
from typing import List, Dict

class BaseCrawler:
    """Base class for regulatory crawlers."""
    
    def __init__(self, source_name: str):
        self.source_name = source_name
        self.last_check = None
        
    def check_for_updates(self) -> List[Dict]:
        """
        Check for new regulations.
        Must be implemented by subclasses.
        """
        raise NotImplementedError
