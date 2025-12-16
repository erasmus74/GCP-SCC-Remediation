#!/usr/bin/env python3
"""Main CLI for SCC Processor."""
import argparse
import json
import sys
from rich.console import Console
from rich.table import Table
from rich.markdown import Markdown

from processor import SCCProcessor

console = Console()


def cmd_pull(args):
    """Pull findings from Pub/Sub."""
    processor = SCCProcessor()
    processor.setup()
    processor.pull_findings(max_messages=args.max_messages)
    processor.cleanup()


def cmd_pull_scc(args):
    """Pull findings directly from SCC API."""
    processor = SCCProcessor()
    processor.setup()
    processor.pull_from_scc(
        filter_expr=args.filter,
        max_results=args.max_results
    )
    processor.cleanup()


def cmd_pull_gcs(args):
    """Pull findings from GCS bucket."""
    processor = SCCProcessor()
    processor.setup()
    processor.pull_from_gcs(
        bucket_name=args.bucket,
        prefix=args.prefix,
        max_files=args.max_files
    )
    processor.cleanup()


def cmd_process(args):
    """Process unprocessed findings."""
    processor = SCCProcessor()
    processor.setup()
    processor.process_unprocessed_findings(limit=args.limit)
    processor.cleanup()


def cmd_run(args):
    """Run continuous processing."""
    processor = SCCProcessor()
    processor.setup()
    processor.run_continuous(
        pull_interval=args.pull_interval,
        process_interval=args.process_interval
    )
    processor.cleanup()


def cmd_list(args):
    """List findings."""
    from database import Database
    import os
    from dotenv import load_dotenv
    
    load_dotenv()
    db = Database(os.getenv("DATABASE_PATH", "./scc_findings.db"))
    db.connect()
    
    findings = db.get_all_findings(limit=args.limit)
    
    if not findings:
        console.print("[yellow]No findings found[/yellow]")
        db.close()
        return
        
    table = Table(title="Security Findings")
    table.add_column("ID", style="cyan", no_wrap=True)
    table.add_column("Category", style="magenta")
    table.add_column("Severity", style="red")
    table.add_column("State", style="yellow")
    table.add_column("Processed", style="green")
    table.add_column("Received", style="blue")
    
    for finding in findings:
        finding_id_short = finding["finding_id"].split("/")[-1][:20]
        processed = "✓" if finding["processed"] else "✗"
        
        table.add_row(
            finding_id_short,
            finding["category"],
            finding["severity"],
            finding["state"],
            processed,
            finding["received_at"]
        )
        
    console.print(table)
    db.close()


def cmd_view(args):
    """View a specific finding and its report."""
    from database import Database
    import os
    from dotenv import load_dotenv
    
    load_dotenv()
    db = Database(os.getenv("DATABASE_PATH", "./scc_findings.db"))
    db.connect()
    
    finding = db.get_finding_with_report(args.finding_id)
    
    if not finding:
        console.print(f"[red]Finding not found: {args.finding_id}[/red]")
        db.close()
        return
        
    # Display finding details
    console.print(f"\n[bold]Finding ID:[/bold] {finding['finding_id']}")
    console.print(f"[bold]Category:[/bold] {finding['category']}")
    console.print(f"[bold]Severity:[/bold] {finding['severity']}")
    console.print(f"[bold]State:[/bold] {finding['state']}")
    console.print(f"[bold]Resource:[/bold] {finding['resource_name']}")
    console.print(f"[bold]Project:[/bold] {finding['project_id']}")
    console.print(f"[bold]Received:[/bold] {finding['received_at']}")
    
    # Display report if available
    if finding['report']:
        console.print("\n[bold cyan]Remediation Report:[/bold cyan]\n")
        md = Markdown(finding['report'])
        console.print(md)
    else:
        console.print("\n[yellow]No report generated yet[/yellow]")
        
    db.close()


def main():
    parser = argparse.ArgumentParser(
        description="GCP Security Command Center Finding Processor"
    )
    subparsers = parser.add_subparsers(dest="command", help="Command to run")
    
    # Pull command (Pub/Sub)
    pull_parser = subparsers.add_parser("pull", help="Pull findings from Pub/Sub")
    pull_parser.add_argument(
        "--max-messages", type=int, default=10,
        help="Maximum number of messages to pull"
    )
    pull_parser.set_defaults(func=cmd_pull)
    
    # Pull from SCC API command
    pull_scc_parser = subparsers.add_parser(
        "pull-scc", help="Pull findings directly from SCC API"
    )
    pull_scc_parser.add_argument(
        "--max-results", type=int, default=100,
        help="Maximum number of findings to retrieve"
    )
    pull_scc_parser.add_argument(
        "--filter", type=str, default=None,
        help='Filter expression (e.g., state="ACTIVE" AND severity="HIGH")'
    )
    pull_scc_parser.set_defaults(func=cmd_pull_scc)
    
    # Pull from GCS bucket command
    pull_gcs_parser = subparsers.add_parser(
        "pull-gcs", help="Pull findings from GCS bucket exports"
    )
    pull_gcs_parser.add_argument(
        "--bucket", type=str, default=None,
        help="GCS bucket name (auto-discovered if not specified)"
    )
    pull_gcs_parser.add_argument(
        "--prefix", type=str, default="",
        help="Prefix/folder path in bucket"
    )
    pull_gcs_parser.add_argument(
        "--max-files", type=int, default=None,
        help="Maximum number of files to read"
    )
    pull_gcs_parser.set_defaults(func=cmd_pull_gcs)
    
    # Process command
    process_parser = subparsers.add_parser(
        "process", help="Process unprocessed findings"
    )
    process_parser.add_argument(
        "--limit", type=int, default=10,
        help="Maximum number of findings to process"
    )
    process_parser.set_defaults(func=cmd_process)
    
    # Run command
    run_parser = subparsers.add_parser(
        "run", help="Run continuous processing"
    )
    run_parser.add_argument(
        "--pull-interval", type=int, default=60,
        help="Interval between pulls (seconds)"
    )
    run_parser.add_argument(
        "--process-interval", type=int, default=30,
        help="Interval between processing (seconds)"
    )
    run_parser.set_defaults(func=cmd_run)
    
    # List command
    list_parser = subparsers.add_parser("list", help="List findings")
    list_parser.add_argument(
        "--limit", type=int, default=100,
        help="Maximum number of findings to list"
    )
    list_parser.set_defaults(func=cmd_list)
    
    # View command
    view_parser = subparsers.add_parser(
        "view", help="View a specific finding and its report"
    )
    view_parser.add_argument("finding_id", help="Finding ID to view")
    view_parser.set_defaults(func=cmd_view)
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        sys.exit(1)
        
    args.func(args)


if __name__ == "__main__":
    main()
