"""Direct Security Command Center API client."""
import json
import logging
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from google.cloud import securitycenter
from google.protobuf.json_format import MessageToDict

logger = logging.getLogger(__name__)


class SCCClient:
    """Client for directly querying Security Command Center findings."""
    
    def __init__(self, organization_id: Optional[str] = None, project_id: Optional[str] = None):
        """
        Initialize SCC client.
        
        Args:
            organization_id: GCP organization ID (format: organizations/123456789)
            project_id: GCP project ID (format: projects/project-name or projects/123456789)
        """
        self.client = securitycenter.SecurityCenterClient()
        self.organization_id = organization_id
        self.project_id = project_id
        
        # Determine the parent resource
        if organization_id:
            self.parent = organization_id
        elif project_id:
            self.parent = project_id
        else:
            raise ValueError("Either organization_id or project_id must be provided")
            
    def list_findings(
        self,
        filter_expression: Optional[str] = None,
        page_size: int = 100,
        max_results: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        List findings from SCC.
        
        Args:
            filter_expression: Filter expression (e.g., 'state="ACTIVE"')
            page_size: Number of results per page
            max_results: Maximum total results to return
            
        Returns:
            List of finding dictionaries
        """
        logger.info(f"Listing findings from {self.parent}")
        
        request = {
            "parent": f"{self.parent}/sources/-",
            "page_size": page_size,
        }
        
        if filter_expression:
            request["filter"] = filter_expression
            logger.info(f"Using filter: {filter_expression}")
            
        findings = []
        count = 0
        
        try:
            for result in self.client.list_findings(request=request):
                # Convert to dict-like structure similar to Pub/Sub messages
                finding_dict = {
                    "finding": {
                        "name": result.finding.name,
                        "parent": result.finding.parent,
                        "state": result.finding.state.name,
                        "category": result.finding.category,
                        "severity": result.finding.severity.name,
                        "description": result.finding.description,
                        "eventTime": result.finding.event_time.isoformat() if result.finding.event_time else None,
                        "createTime": result.finding.create_time.isoformat() if result.finding.create_time else None,
                        "sourceProperties": self._convert_source_properties(result.finding.source_properties),
                    },
                    "resource": {
                        "name": result.resource.name if result.resource else "",
                        "displayName": result.resource.display_name if result.resource else "",
                        "type": result.resource.type if result.resource else "",
                        "projectDisplayName": result.resource.project_display_name if result.resource else "",
                    }
                }
                
                findings.append(finding_dict)
                count += 1
                
                if max_results and count >= max_results:
                    break
                    
            logger.info(f"Retrieved {len(findings)} findings")
            return findings
            
        except Exception as e:
            logger.error(f"Error listing findings: {e}")
            raise
            
    def _convert_source_properties(self, source_props) -> Dict[str, Any]:
        """Convert source properties to a JSON-serializable dict."""
        if not source_props:
            return {}
            
        result = {}
        for key, value in source_props.items():
            # Handle different value types
            if hasattr(value, 'string_value'):
                result[key] = value.string_value
            elif hasattr(value, 'number_value'):
                result[key] = value.number_value
            elif hasattr(value, 'bool_value'):
                result[key] = value.bool_value
            else:
                # Try to convert to string
                try:
                    result[key] = str(value)
                except:
                    result[key] = None
                    
        return result
            
    def list_active_findings(self, max_results: Optional[int] = None) -> List[Dict[str, Any]]:
        """List only active findings."""
        return self.list_findings(
            filter_expression='state="ACTIVE"',
            max_results=max_results
        )
        
    def list_recent_findings(self, days: int = 7, max_results: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        List findings from the last N days.
        
        Args:
            days: Number of days to look back
            max_results: Maximum results to return
        """
        # Calculate timestamp
        cutoff = datetime.now() - timedelta(days=days)
        timestamp_str = cutoff.strftime("%Y-%m-%dT%H:%M:%S.000Z")
        
        filter_expr = f'event_time >= "{timestamp_str}"'
        
        return self.list_findings(
            filter_expression=filter_expr,
            max_results=max_results
        )
        
    def list_high_severity_findings(self, max_results: Optional[int] = None) -> List[Dict[str, Any]]:
        """List high and critical severity findings."""
        return self.list_findings(
            filter_expression='severity="HIGH" OR severity="CRITICAL"',
            max_results=max_results
        )
        
    def get_finding_by_name(self, finding_name: str) -> Optional[Dict[str, Any]]:
        """
        Get a specific finding by its full name.
        
        Args:
            finding_name: Full finding name (e.g., organizations/.../sources/.../findings/...)
        """
        try:
            result = self.client.get_finding(name=finding_name)
            
            finding_dict = {
                "finding": {
                    "name": result.name,
                    "parent": result.parent,
                    "state": result.state.name,
                    "category": result.category,
                    "severity": result.severity.name,
                    "description": result.description,
                    "eventTime": result.event_time.isoformat() if result.event_time else None,
                    "createTime": result.create_time.isoformat() if result.create_time else None,
                    "sourceProperties": dict(result.source_properties) if result.source_properties else {},
                }
            }
            
            return finding_dict
            
        except Exception as e:
            logger.error(f"Error getting finding {finding_name}: {e}")
            return None


def detect_organization_or_project() -> tuple[Optional[str], Optional[str]]:
    """
    Try to detect the organization ID or project from the environment.
    
    Returns:
        Tuple of (organization_id, project_id)
    """
    import os
    from google.auth import default
    
    org_id = os.getenv("GCP_ORGANIZATION_ID")
    project_id = os.getenv("GCP_PROJECT_ID")
    
    if org_id:
        if not org_id.startswith("organizations/"):
            org_id = f"organizations/{org_id}"
        return org_id, None
        
    # Try to get project from environment or default credentials
    if not project_id:
        try:
            _, project = default()
            project_id = project
        except Exception:
            pass
            
    if project_id:
        if not project_id.startswith("projects/"):
            project_id = f"projects/{project_id}"
        return None, project_id
        
    return None, None
