"""GCS bucket reader for SCC exports."""
import json
import logging
from typing import List, Dict, Any, Optional
from google.cloud import storage

logger = logging.getLogger(__name__)


class GCSClient:
    """Client for reading SCC findings from GCS bucket exports."""
    
    def __init__(self, bucket_name: str, prefix: str = ""):
        """
        Initialize GCS client.
        
        Args:
            bucket_name: Name of the GCS bucket
            prefix: Prefix/folder path within the bucket (e.g., "scc-exports/")
        """
        self.client = storage.Client()
        self.bucket_name = bucket_name
        self.prefix = prefix
        self.bucket = self.client.bucket(bucket_name)
        
    def list_export_files(self, limit: Optional[int] = None) -> List[str]:
        """
        List export files in the bucket.
        
        Args:
            limit: Maximum number of files to return
            
        Returns:
            List of blob names
        """
        try:
            blobs = list(self.client.list_blobs(
                self.bucket_name,
                prefix=self.prefix,
                max_results=limit
            ))
            
            # Filter for JSON files
            json_files = [blob.name for blob in blobs if blob.name.endswith('.json') or blob.name.endswith('.jsonl')]
            
            logger.info(f"Found {len(json_files)} export files in gs://{self.bucket_name}/{self.prefix}")
            return json_files
            
        except Exception as e:
            logger.error(f"Error listing files from GCS: {e}")
            return []
            
    def read_export_file(self, blob_name: str) -> List[Dict[str, Any]]:
        """
        Read a single export file and parse findings.
        
        Args:
            blob_name: Name of the blob to read
            
        Returns:
            List of finding dictionaries
        """
        try:
            blob = self.bucket.blob(blob_name)
            content = blob.download_as_text()
            
            findings = []
            
            # Try to parse as JSON Lines (one JSON object per line)
            if blob_name.endswith('.jsonl'):
                for line in content.strip().split('\n'):
                    if line.strip():
                        try:
                            finding = json.loads(line)
                            findings.append(finding)
                        except json.JSONDecodeError as e:
                            logger.warning(f"Failed to parse line in {blob_name}: {e}")
                            
            # Try to parse as single JSON object or array
            else:
                try:
                    data = json.loads(content)
                    
                    # If it's a list, use it directly
                    if isinstance(data, list):
                        findings = data
                    # If it's a dict with findings, extract them
                    elif isinstance(data, dict):
                        if 'findings' in data:
                            findings = data['findings']
                        else:
                            # Single finding
                            findings = [data]
                            
                except json.JSONDecodeError as e:
                    logger.error(f"Failed to parse JSON from {blob_name}: {e}")
                    
            logger.info(f"Read {len(findings)} findings from {blob_name}")
            return findings
            
        except Exception as e:
            logger.error(f"Error reading {blob_name} from GCS: {e}")
            return []
            
    def read_all_exports(self, max_files: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        Read all export files in the bucket.
        
        Args:
            max_files: Maximum number of files to read
            
        Returns:
            Combined list of all findings
        """
        all_findings = []
        
        files = self.list_export_files(limit=max_files)
        
        for file_name in files:
            findings = self.read_export_file(file_name)
            all_findings.extend(findings)
            
        logger.info(f"Read total of {len(all_findings)} findings from {len(files)} files")
        return all_findings
        
    def read_latest_export(self) -> List[Dict[str, Any]]:
        """
        Read the most recent export file.
        
        Returns:
            List of findings from the latest file
        """
        files = self.list_export_files()
        
        if not files:
            logger.warning("No export files found")
            return []
            
        # Sort by name (assuming timestamp-based naming)
        files.sort(reverse=True)
        latest_file = files[0]
        
        logger.info(f"Reading latest export: {latest_file}")
        return self.read_export_file(latest_file)


def discover_scc_bucket(project_id: str) -> Optional[str]:
    """
    Try to discover SCC export bucket for a project.
    
    Args:
        project_id: GCP project ID
        
    Returns:
        Bucket name if found, None otherwise
    """
    try:
        client = storage.Client(project=project_id)
        
        # Common naming patterns for SCC export buckets
        common_patterns = [
            f"{project_id}-scc-export",
            f"scc-export-{project_id}",
            f"{project_id}-security-export",
            "scc-exports",
            "security-exports",
        ]
        
        # List all buckets and look for matches
        for bucket in client.list_buckets():
            bucket_name = bucket.name
            
            # Check if bucket name matches common patterns
            for pattern in common_patterns:
                if pattern in bucket_name.lower():
                    logger.info(f"Discovered potential SCC bucket: {bucket_name}")
                    return bucket_name
                    
        logger.warning(f"No SCC export bucket found for project {project_id}")
        return None
        
    except Exception as e:
        logger.error(f"Error discovering SCC bucket: {e}")
        return None
