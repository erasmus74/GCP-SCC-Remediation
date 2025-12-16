"""LLM client for generating remediation reports."""
import json
import logging
from typing import Dict, Any
from openai import OpenAI

logger = logging.getLogger(__name__)


class LLMClient:
    """Client for interacting with the LLM to generate remediation reports."""
    
    def __init__(self, base_url: str, model: str, api_key: str = "not-needed"):
        """
        Initialize LLM client.
        
        Args:
            base_url: LLM API endpoint (OpenAI-compatible)
            model: Model name
            api_key: API key (optional for local LLMs)
        """
        self.client = OpenAI(
            base_url=base_url,
            api_key=api_key
        )
        self.model = model
        
    def generate_remediation_report(self, finding_data: Dict[str, Any]) -> str:
        """
        Generate a remediation report for a security finding.
        
        Args:
            finding_data: The raw finding data from SCC
            
        Returns:
            A formatted remediation report
        """
        # Extract relevant information from finding
        finding = finding_data.get("finding", {})
        resource = finding_data.get("resource", {})
        
        finding_id = finding.get("name", "Unknown")
        category = finding.get("category", "Unknown")
        severity = finding.get("severity", "Unknown")
        state = finding.get("state", "Unknown")
        description = finding.get("description", "No description provided")
        source_properties = finding.get("sourceProperties", {})
        resource_name = resource.get("name", "Unknown")
        resource_type = resource.get("type", "Unknown")
        
        # Create a structured prompt for the LLM
        prompt = f"""You are a cloud security expert analyzing a Google Cloud Platform Security Command Center finding. Generate a comprehensive remediation report for the following security issue.

# Security Finding Details

**Finding ID**: {finding_id}
**Category**: {category}
**Severity**: {severity}
**State**: {state}
**Resource**: {resource_name}
**Resource Type**: {resource_type}

## Description
{description}

## Additional Properties
{json.dumps(source_properties, indent=2)}

# Instructions

Please provide a comprehensive remediation report that includes:

1. **Executive Summary**: A brief overview of the security issue and its potential impact
2. **Risk Assessment**: Explain the security risks and potential consequences if not addressed
3. **Root Cause Analysis**: Identify the underlying cause of this security finding
4. **Remediation Steps**: Provide detailed, step-by-step instructions to resolve this issue
5. **Prevention Measures**: Recommend preventive measures to avoid similar issues in the future
6. **Verification**: Explain how to verify that the remediation was successful
7. **References**: Include relevant GCP documentation links if applicable

Format the report in clear markdown with appropriate sections and subsections."""

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a cloud security expert specializing in Google Cloud Platform security. You provide detailed, actionable remediation guidance for security findings."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.7,
                max_tokens=2000
            )
            
            report = response.choices[0].message.content
            logger.info(f"Generated report for finding: {finding_id}")
            return report
            
        except Exception as e:
            logger.error(f"Error generating report: {e}")
            # Return a basic error report
            return f"""# Error Generating Report

An error occurred while generating the remediation report for finding {finding_id}.

**Error**: {str(e)}

**Finding Summary**:
- Category: {category}
- Severity: {severity}
- Resource: {resource_name}
- Description: {description}
"""
