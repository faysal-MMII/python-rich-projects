#!/usr/bin/env python3
import sys
import re
from datetime import datetime
from pathlib import Path
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.syntax import Syntax
from rich.prompt import Prompt
from rich import print as rprint
from rich.text import Text

console = Console()

# Log level colors
LOG_COLORS = {
    "DEBUG": "cyan",
    "INFO": "green",
    "WARNING": "yellow",
    "ERROR": "red",
    "CRITICAL": "bold red"
}

def parse_log_line(line):
    """Parse a log line and extract components"""
    # Common log patterns
    patterns = [
        # Format: 2024-01-29 14:30:45 - INFO - Message
        r'(\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2})\s*-\s*(DEBUG|INFO|WARNING|ERROR|CRITICAL)\s*-\s*(.*)',
        # Format: [2024-01-29 14:30:45] INFO: Message
        r'\[(\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2})\]\s*(DEBUG|INFO|WARNING|ERROR|CRITICAL):\s*(.*)',
        # Format: INFO 2024-01-29 14:30:45 - Message
        r'(DEBUG|INFO|WARNING|ERROR|CRITICAL)\s+(\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2})\s*-\s*(.*)',
    ]
    
    for pattern in patterns:
        match = re.match(pattern, line, re.IGNORECASE)
        if match:
            groups = match.groups()
            if len(groups) == 3:
                # Check if first group is timestamp or level
                if groups[0].upper() in LOG_COLORS:
                    return {
                        "timestamp": groups[1],
                        "level": groups[0].upper(),
                        "message": groups[2].strip()
                    }
                else:
                    return {
                        "timestamp": groups[0],
                        "level": groups[1].upper(),
                        "message": groups[2].strip()
                    }
    
    # If no pattern matches, return raw line
    return {
        "timestamp": "",
        "level": "UNKNOWN",
        "message": line.strip()
    }

def load_log_file(filepath):
    """Load log file"""
    try:
        with open(filepath, 'r') as f:
            lines = f.readlines()
        return lines
    except FileNotFoundError:
        console.print(f"[red]File not found:[/red] {filepath}")
        return None
    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        return None

def display_logs_table(logs, level_filter=None, search_term=None):
    """Display logs in table format"""
    table = Table(title="[bold cyan]📜 Log Entries[/bold cyan]", 
                  show_header=True, header_style="bold magenta")
    table.add_column("Line", style="dim", width=6)
    table.add_column("Timestamp", style="cyan", width=20)
    table.add_column("Level", width=10)
    table.add_column("Message", style="white")
    
    count = 0
    for i, line in enumerate(logs, 1):
        parsed = parse_log_line(line)
        
        # Apply filters
        if level_filter and parsed["level"] != level_filter:
            continue
        
        if search_term and search_term.lower() not in parsed["message"].lower():
            continue
        
        # Color level
        level = parsed["level"]
        level_color = LOG_COLORS.get(level, "white")
        colored_level = f"[{level_color}]{level}[/{level_color}]"
        
        # Truncate long messages
        message = parsed["message"]
        if len(message) > 80:
            message = message[:77] + "..."
        
        table.add_row(str(i), parsed["timestamp"], colored_level, message)
        count += 1
        
        if count >= 50:
            table.add_row("...", "[dim]More entries below[/dim]", "", "")
            break
    
    if count == 0:
        console.print("[yellow]No matching log entries found[/yellow]")
    else:
        console.print(table)
        console.print(f"\n[dim]Showing {min(count, 50)} of {count} matching entries[/dim]")

def display_log_stats(logs):
    """Display log statistics"""
    stats = {
        "DEBUG": 0,
        "INFO": 0,
        "WARNING": 0,
        "ERROR": 0,
        "CRITICAL": 0,
        "UNKNOWN": 0
    }
    
    for line in logs:
        parsed = parse_log_line(line)
        level = parsed["level"]
        if level in stats:
            stats[level] += 1
        else:
            stats["UNKNOWN"] += 1
    
    table = Table(title="[bold yellow]📊 Log Statistics[/bold yellow]", 
                  show_header=True, header_style="bold magenta")
    table.add_column("Level", style="cyan", no_wrap=True)
    table.add_column("Count", style="green", justify="right")
    table.add_column("Percentage", style="yellow", justify="right")
    
    total = len(logs)
    
    for level in ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL", "UNKNOWN"]:
        count = stats[level]
        if count > 0:
            percentage = (count / total) * 100
            level_colored = f"[{LOG_COLORS.get(level, 'white')}]{level}[/{LOG_COLORS.get(level, 'white')}]"
            table.add_row(level_colored, str(count), f"{percentage:.1f}%")
    
    table.add_row("[bold]TOTAL[/bold]", f"[bold]{total}[/bold]", "[bold]100.0%[/bold]")
    
    console.print(table)

def display_errors_only(logs):
    """Display only errors and critical"""
    table = Table(title="[bold red]🚨 Errors & Critical Issues[/bold red]", 
                  show_header=True, header_style="bold magenta")
    table.add_column("Line", style="dim", width=6)
    table.add_column("Timestamp", style="cyan", width=20)
    table.add_column("Level", width=10)
    table.add_column("Message", style="white")
    
    count = 0
    for i, line in enumerate(logs, 1):
        parsed = parse_log_line(line)
        
        if parsed["level"] not in ["ERROR", "CRITICAL"]:
            continue
        
        level = parsed["level"]
        level_color = LOG_COLORS.get(level, "white")
        colored_level = f"[{level_color}]{level}[/{level_color}]"
        
        table.add_row(str(i), parsed["timestamp"], colored_level, parsed["message"])
        count += 1
    
    if count == 0:
        console.print("[green]✓ No errors found![/green]")
    else:
        console.print(table)
        console.print(f"\n[red]Found {count} error(s)[/red]")

def display_timeline(logs):
    """Display log timeline"""
    timeline = {}
    
    for line in logs:
        parsed = parse_log_line(line)
        timestamp = parsed["timestamp"]
        
        if timestamp:
            # Extract just the date
            date = timestamp.split()[0]
            if date not in timeline:
                timeline[date] = {"DEBUG": 0, "INFO": 0, "WARNING": 0, "ERROR": 0, "CRITICAL": 0}
            
            level = parsed["level"]
            if level in timeline[date]:
                timeline[date][level] += 1
    
    if not timeline:
        console.print("[yellow]No timestamps found in logs[/yellow]")
        return
    
    table = Table(title="[bold green]📅 Log Timeline[/bold green]", 
                  show_header=True, header_style="bold magenta")
    table.add_column("Date", style="cyan")
    table.add_column("Debug", style="cyan", justify="right")
    table.add_column("Info", style="green", justify="right")
    table.add_column("Warning", style="yellow", justify="right")
    table.add_column("Error", style="red", justify="right")
    table.add_column("Critical", style="bold red", justify="right")
    
    for date in sorted(timeline.keys()):
        counts = timeline[date]
        table.add_row(
            date,
            str(counts["DEBUG"]),
            str(counts["INFO"]),
            str(counts["WARNING"]),
            str(counts["ERROR"]),
            str(counts["CRITICAL"])
        )
    
    console.print(table)

def search_logs(logs, search_term):
    """Search logs for term"""
    results = []
    
    for i, line in enumerate(logs, 1):
        if search_term.lower() in line.lower():
            results.append((i, line))
    
    if not results:
        console.print(f"[yellow]No results found for '{search_term}'[/yellow]")
        return
    
    table = Table(title=f"[bold green]🔍 Search Results ({len(results)} found)[/bold green]", 
                  show_header=True, header_style="bold magenta")
    table.add_column("Line", style="dim", width=6)
    table.add_column("Log Entry", style="white")
    
    for line_num, line in results[:30]:
        # Highlight search term
        highlighted = line.strip()
        table.add_row(str(line_num), highlighted)
    
    if len(results) > 30:
        table.add_row("...", f"[dim]{len(results) - 30} more results[/dim]")
    
    console.print(table)

def interactive_menu(logs, filepath):
    """Interactive menu"""
    while True:
        console.print("\n[bold cyan]═══ Log Viewer Menu ═══[/bold cyan]")
        console.print("[1] View All Logs (Table)")
        console.print("[2] Statistics")
        console.print("[3] Errors & Critical Only")
        console.print("[4] Timeline")
        console.print("[5] Filter by Level")
        console.print("[6] Search Logs")
        console.print("[7] Reload File")
        console.print("[8] Load Different File")
        console.print("[9] Exit")
        
        choice = Prompt.ask("\nSelect option", choices=["1", "2", "3", "4", "5", "6", "7", "8", "9"], default="1")
        
        console.print()
        
        if choice == "1":
            display_logs_table(logs)
        
        elif choice == "2":
            display_log_stats(logs)
        
        elif choice == "3":
            display_errors_only(logs)
        
        elif choice == "4":
            display_timeline(logs)
        
        elif choice == "5":
            level = Prompt.ask("Enter level", choices=["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"])
            display_logs_table(logs, level_filter=level)
        
        elif choice == "6":
            term = Prompt.ask("Enter search term")
            search_logs(logs, term)
        
        elif choice == "7":
            return "reload", filepath
        
        elif choice == "8":
            return "load", None
        
        elif choice == "9":
            console.print("[green]Goodbye![/green]")
            return "exit", None

def main():
    console.print("[bold magenta]📜 Log Viewer[/bold magenta]\n")
    
    if len(sys.argv) > 1:
        filepath = sys.argv[1]
    else:
        filepath = Prompt.ask("Enter log file path")
    
    while True:
        logs = load_log_file(filepath)
        
        if logs is None:
            filepath = Prompt.ask("Enter log file path")
            continue
        
        console.print(f"[green]✓ Loaded:[/green] {filepath} ({len(logs)} lines)\n")
        
        action, new_path = interactive_menu(logs, filepath)
        
        if action == "reload":
            continue
        elif action == "load":
            filepath = Prompt.ask("Enter log file path")
        elif action == "exit":
            break

if __name__ == "__main__":
    main()