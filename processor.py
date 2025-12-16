"""Main processor for SCC findings."""
import logging
import os
import time
from typing import Dict, Any
from dotenv import load_dotenv
from rich.console import Console
from rich.logging import RichHandler
from rich.progress import Progress, SpinnerColumn, TextColumn

from database import Database
from pubsub_client import PubSubClient
from llm_client import LLMClient
from scc_client import SCCClient, detect_organization_or_project
from gcs_client import GCSClient, discover_scc_bucket

# Setup logging with rich
logging.basicConfig(
    level=logging.INFO,
    format="%(message)s",
    handlers=[RichHandler(rich_tracebacks=True)]
)
logger = logging.getLogger(__name__)
console = Console()


class SCCProcessor:
    """Main processor for Security Command Center findings."""
    
    def __init__(self):
        # Load environment variables
        load_dotenv()
        
        # Initialize components
        self.db = Database(os.getenv("DATABASE_PATH", "./scc_findings.db"))
        self.pubsub = PubSubClient(
            project_id=os.getenv("GCP_PROJECT_ID"),
            subscription_id=os.getenv("PUBSUB_SUBSCRIPTION_ID")
        )
        self.llm = LLMClient(
            base_url=os.getenv("LLM_BASE_URL"),
            model=os.getenv("LLM_MODEL"),
            api_key=os.getenv("LLM_API_KEY", "not-needed")
        )
        
        # Initialize SCC client (optional, created on demand)
        self.scc = None
        
        # Initialize GCS client (optional, created on demand)
        self.gcs = None
        
    def setup(self):
        """Setup database and Pub/Sub subscription."""
        console.print("[bold blue]Setting up SCC Processor...[/bold blue]")
        
        # Connect to database
        self.db.connect()
        console.print("[green]✓[/green] Database connected")
        
        # Ensure subscription exists
        topic_id = os.getenv("PUBSUB_TOPIC_ID")
        self.pubsub.create_subscription_if_not_exists(topic_id)
        console.print("[green]✓[/green] Pub/Sub subscription ready")
        
    def handle_message(self, message_data: Dict[str, Any]):
        """Handle a single message from Pub/Sub."""
        # Insert into database
        inserted = self.db.insert_finding(message_data)
        
        if inserted:
            finding_id = message_data.get("finding", {}).get("name", "Unknown")
            category = message_data.get("finding", {}).get("category", "Unknown")
            severity = message_data.get("finding", {}).get("severity", "Unknown")
            
            console.print(f"[green]New finding:[/green] {category} ({severity})")
            logger.info(f"Stored finding: {finding_id}")
        else:
            logger.info("Finding already exists in database")
            
    def pull_findings(self, max_messages: int = 10):
        """Pull findings from Pub/Sub."""
        console.print(f"[bold]Pulling up to {max_messages} messages...[/bold]")
        
        count = self.pubsub.pull_messages(
            max_messages=max_messages,
            callback=self.handle_message
        )
        
        console.print(f"[green]Pulled {count} messages[/green]")
        return count
        
    def process_unprocessed_findings(self, limit: int = 10):
        """Process unprocessed findings and generate reports."""
        findings = self.db.get_unprocessed_findings(limit=limit)
        
        if not findings:
            console.print("[yellow]No unprocessed findings[/yellow]")
            return
            
        console.print(f"[bold]Processing {len(findings)} findings...[/bold]")
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console
        ) as progress:
            task = progress.add_task("Generating reports...", total=len(findings))
            
            for finding in findings:
                finding_id = finding["finding_id"]
                category = finding["category"]
                
                progress.update(task, description=f"Processing {category}...")
                
                # Parse raw data
                import json
                raw_data = json.loads(finding["raw_data"])
                
                # Generate report
                report = self.llm.generate_remediation_report(raw_data)
                
                # Store report
                self.db.insert_report(finding_id, report)
                
                console.print(f"[green]✓[/green] Generated report for: {category}")
                progress.advance(task)
                
        console.print(f"[bold green]Processed {len(findings)} findings[/bold green]")
        
    def run_continuous(self, pull_interval: int = 60, process_interval: int = 30):
        """Run continuously, pulling and processing findings."""
        console.print("[bold green]Starting continuous processing...[/bold green]")
        console.print(f"Pull interval: {pull_interval}s, Process interval: {process_interval}s")
        console.print("Press Ctrl+C to stop\n")
        
        last_pull = 0
        last_process = 0
        
        try:
            while True:
                current_time = time.time()
                
                # Pull new findings
                if current_time - last_pull >= pull_interval:
                    self.pull_findings(max_messages=10)
                    last_pull = current_time
                    
                # Process findings
                if current_time - last_process >= process_interval:
                    self.process_unprocessed_findings(limit=5)
                    last_process = current_time
                    
                time.sleep(5)
                
        except KeyboardInterrupt:
            console.print("\n[yellow]Stopping processor...[/yellow]")
            
    def pull_from_scc(self, filter_expr: str = None, max_results: int = 100):
        """Pull findings directly from SCC API."""
        console.print("[bold]Pulling findings from SCC API...[/bold]")
        
        # Initialize SCC client if not already done
        if not self.scc:
            org_id, project_id = detect_organization_or_project()
            
            if not org_id and not project_id:
                console.print("[red]Error: Could not determine organization or project ID[/red]")
                console.print("Set GCP_ORGANIZATION_ID or GCP_PROJECT_ID in .env")
                return 0
                
            self.scc = SCCClient(organization_id=org_id, project_id=project_id)
            
        # Pull findings
        try:
            if filter_expr:
                findings = self.scc.list_findings(
                    filter_expression=filter_expr,
                    max_results=max_results
                )
            else:
                # Default to active findings
                findings = self.scc.list_active_findings(max_results=max_results)
                
            # Store in database
            new_count = 0
            for finding_data in findings:
                if self.db.insert_finding(finding_data):
                    new_count += 1
                    category = finding_data.get("finding", {}).get("category", "Unknown")
                    severity = finding_data.get("finding", {}).get("severity", "Unknown")
                    console.print(f"[green]New finding:[/green] {category} ({severity})")
                    
            console.print(f"[green]Pulled {len(findings)} findings ({new_count} new)[/green]")
            return new_count
            
        except Exception as e:
            console.print(f"[red]Error pulling from SCC: {e}[/red]")
            logger.error(f"SCC pull error: {e}")
            return 0
            
    def pull_from_gcs(self, bucket_name: str = None, prefix: str = "", max_files: int = None):
        """Pull findings from GCS bucket exports."""
        console.print("[bold]Pulling findings from GCS bucket...[/bold]")
        
        # Auto-discover bucket if not provided
        if not bucket_name:
            project_id = os.getenv("GCP_PROJECT_ID")
            if project_id:
                console.print(f"[yellow]Attempting to discover SCC bucket for {project_id}...[/yellow]")
                bucket_name = discover_scc_bucket(project_id)
                
        if not bucket_name:
            console.print("[red]Error: No bucket specified and auto-discovery failed[/red]")
            console.print("Set GCS_BUCKET_NAME in .env or use --bucket option")
            return 0
            
        # Initialize GCS client
        self.gcs = GCSClient(bucket_name=bucket_name, prefix=prefix)
        
        try:
            findings = self.gcs.read_all_exports(max_files=max_files)
            
            # Store in database
            new_count = 0
            for finding_data in findings:
                if self.db.insert_finding(finding_data):
                    new_count += 1
                    category = finding_data.get("finding", {}).get("category", "Unknown")
                    severity = finding_data.get("finding", {}).get("severity", "Unknown")
                    console.print(f"[green]New finding:[/green] {category} ({severity})")
                    
            console.print(f"[green]Pulled {len(findings)} findings from GCS ({new_count} new)[/green]")
            return new_count
            
        except Exception as e:
            console.print(f"[red]Error pulling from GCS: {e}[/red]")
            logger.error(f"GCS pull error: {e}")
            return 0
    
    def cleanup(self):
        """Cleanup resources."""
        self.db.close()
        console.print("[green]✓[/green] Cleaned up resources")
