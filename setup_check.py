#!/usr/bin/env python3
"""Quick setup verification script."""
import os
import sys
from dotenv import load_dotenv
from rich.console import Console
from rich.table import Table

console = Console()

def check_env():
    """Check environment variables."""
    load_dotenv()
    
    required_vars = [
        "GCP_PROJECT_ID",
        "PUBSUB_SUBSCRIPTION_ID",
        "PUBSUB_TOPIC_ID",
        "LLM_BASE_URL",
        "LLM_MODEL"
    ]
    
    table = Table(title="Environment Configuration")
    table.add_column("Variable", style="cyan")
    table.add_column("Value", style="green")
    table.add_column("Status", style="yellow")
    
    all_ok = True
    for var in required_vars:
        value = os.getenv(var)
        if value:
            display_value = value if len(value) < 50 else value[:47] + "..."
            table.add_row(var, display_value, "✓")
        else:
            table.add_row(var, "NOT SET", "✗")
            all_ok = False
            
    console.print(table)
    return all_ok

def check_gcp_auth():
    """Check GCP authentication."""
    console.print("\n[bold]Checking GCP Authentication...[/bold]")
    
    try:
        from google.auth import default
        credentials, project = default()
        console.print(f"[green]✓[/green] Authenticated with project: {project}")
        return True
    except Exception as e:
        console.print(f"[red]✗[/red] GCP authentication failed: {e}")
        console.print("\n[yellow]Run: gcloud auth application-default login[/yellow]")
        return False

def check_llm():
    """Check LLM connectivity."""
    console.print("\n[bold]Checking LLM Connectivity...[/bold]")
    
    load_dotenv()
    llm_url = os.getenv("LLM_BASE_URL")
    
    if not llm_url:
        console.print("[red]✗[/red] LLM_BASE_URL not set")
        return False
        
    try:
        import httpx
        response = httpx.get(f"{llm_url}/models", timeout=5.0)
        if response.status_code == 200:
            console.print(f"[green]✓[/green] LLM accessible at {llm_url}")
            return True
        else:
            console.print(f"[yellow]⚠[/yellow] LLM returned status {response.status_code}")
            return False
    except Exception as e:
        console.print(f"[red]✗[/red] Could not connect to LLM: {e}")
        console.print(f"[yellow]Make sure LLM is running at {llm_url}[/yellow]")
        return False

def main():
    console.print("[bold blue]SCC Processor Setup Check[/bold blue]\n")
    
    env_ok = check_env()
    gcp_ok = check_gcp_auth()
    llm_ok = check_llm()
    
    console.print("\n[bold]Summary:[/bold]")
    
    if env_ok and gcp_ok and llm_ok:
        console.print("[bold green]✓ All checks passed! You're ready to go.[/bold green]")
        console.print("\n[cyan]Next steps:[/cyan]")
        console.print("1. Pull findings: [bold]python main.py pull[/bold]")
        console.print("2. Process findings: [bold]python main.py process[/bold]")
        console.print("3. View findings: [bold]python main.py list[/bold]")
        console.print("4. Run continuous: [bold]python main.py run[/bold]")
        return 0
    else:
        console.print("[bold red]✗ Some checks failed. Please fix the issues above.[/bold red]")
        return 1

if __name__ == "__main__":
    sys.exit(main())
