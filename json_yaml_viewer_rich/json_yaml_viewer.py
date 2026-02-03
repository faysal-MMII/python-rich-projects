#!/usr/bin/env python3
import json
import yaml
import sys
from pathlib import Path
from rich.console import Console
from rich.syntax import Syntax
from rich.panel import Panel
from rich.tree import Tree
from rich.table import Table
from rich import print as rprint
from rich.prompt import Prompt

console = Console()

def load_json(filepath):
    """Load JSON file"""
    try:
        with open(filepath, 'r') as f:
            return json.load(f)
    except json.JSONDecodeError as e:
        console.print(f"[red]JSON Error:[/red] {e}")
        return None
    except FileNotFoundError:
        console.print(f"[red]File not found:[/red] {filepath}")
        return None

def load_yaml(filepath):
    """Load YAML file"""
    try:
        with open(filepath, 'r') as f:
            return yaml.safe_load(f)
    except yaml.YAMLError as e:
        console.print(f"[red]YAML Error:[/red] {e}")
        return None
    except FileNotFoundError:
        console.print(f"[red]File not found:[/red] {filepath}")
        return None

def display_syntax(data, file_type):
    """Display with syntax highlighting"""
    if file_type == "json":
        formatted = json.dumps(data, indent=2)
        syntax = Syntax(formatted, "json", theme="monokai", line_numbers=True)
    else:
        formatted = yaml.dump(data, default_flow_style=False, sort_keys=False)
        syntax = Syntax(formatted, "yaml", theme="monokai", line_numbers=True)
    
    panel = Panel(syntax, title=f"[bold cyan]{file_type.upper()} View[/bold cyan]", border_style="cyan")
    console.print(panel)

def build_tree(data, tree=None, name="root"):
    """Build tree structure"""
    if tree is None:
        tree = Tree(f"[bold magenta]{name}[/bold magenta]")
    
    if isinstance(data, dict):
        for key, value in data.items():
            if isinstance(value, (dict, list)):
                branch = tree.add(f"[cyan]{key}[/cyan]")
                build_tree(value, branch, key)
            else:
                tree.add(f"[cyan]{key}[/cyan]: [yellow]{value}[/yellow]")
    
    elif isinstance(data, list):
        for i, item in enumerate(data):
            if isinstance(item, (dict, list)):
                branch = tree.add(f"[green][{i}][/green]")
                build_tree(item, branch, f"[{i}]")
            else:
                tree.add(f"[green][{i}][/green]: [yellow]{item}[/yellow]")
    
    return tree

def display_tree(data):
    """Display tree structure"""
    tree = build_tree(data)
    panel = Panel(tree, title="[bold green]Tree Structure[/bold green]", border_style="green")
    console.print(panel)

def display_stats(data):
    """Display statistics"""
    table = Table(title="[bold yellow]Statistics[/bold yellow]", show_header=True, header_style="bold magenta")
    table.add_column("Property", style="cyan", no_wrap=True)
    table.add_column("Value", style="green")
    
    def count_items(obj):
        if isinstance(obj, dict):
            return len(obj)
        elif isinstance(obj, list):
            return len(obj)
        return 0
    
    def get_depth(obj, current_depth=0):
        if isinstance(obj, dict):
            if not obj:
                return current_depth
            return max(get_depth(v, current_depth + 1) for v in obj.values())
        elif isinstance(obj, list):
            if not obj:
                return current_depth
            return max(get_depth(item, current_depth + 1) for item in obj)
        return current_depth
    
    table.add_row("Type", str(type(data).__name__))
    table.add_row("Top-level items", str(count_items(data)))
    table.add_row("Max depth", str(get_depth(data)))
    
    console.print(table)

def search_data(data, query, path=""):
    """Search for key or value in data"""
    results = []
    
    if isinstance(data, dict):
        for key, value in data.items():
            current_path = f"{path}.{key}" if path else key
            
            if query.lower() in str(key).lower():
                results.append((current_path, f"Key: {key}", value))
            
            if isinstance(value, str) and query.lower() in value.lower():
                results.append((current_path, f"Value in {key}", value))
            
            if isinstance(value, (dict, list)):
                results.extend(search_data(value, query, current_path))
    
    elif isinstance(data, list):
        for i, item in enumerate(data):
            current_path = f"{path}[{i}]"
            
            if isinstance(item, str) and query.lower() in item.lower():
                results.append((current_path, f"Item [{i}]", item))
            
            if isinstance(item, (dict, list)):
                results.extend(search_data(item, query, current_path))
    
    return results

def display_search_results(results):
    """Display search results"""
    if not results:
        console.print("[yellow]No results found[/yellow]")
        return
    
    table = Table(title=f"[bold green]Search Results ({len(results)} found)[/bold green]", 
                  show_header=True, header_style="bold magenta")
    table.add_column("Path", style="cyan", no_wrap=True)
    table.add_column("Match", style="yellow")
    table.add_column("Value", style="green")
    
    for path, match, value in results[:20]:
        value_str = str(value)
        if len(value_str) > 50:
            value_str = value_str[:47] + "..."
        table.add_row(path, match, value_str)
    
    if len(results) > 20:
        table.add_row("...", f"[dim]{len(results) - 20} more results[/dim]", "")
    
    console.print(table)

def interactive_menu(data, filepath, file_type):
    """Interactive menu"""
    while True:
        console.print("\n[bold cyan]═══ JSON/YAML Viewer Menu ═══[/bold cyan]")
        console.print("[1] Syntax View (Highlighted)")
        console.print("[2] Tree Structure")
        console.print("[3] Statistics")
        console.print("[4] Search")
        console.print("[5] Raw JSON")
        console.print("[6] Load Different File")
        console.print("[7] Exit")
        
        choice = Prompt.ask("\nSelect option", choices=["1", "2", "3", "4", "5", "6", "7"], default="1")
        
        console.print()
        
        if choice == "1":
            display_syntax(data, file_type)
        
        elif choice == "2":
            display_tree(data)
        
        elif choice == "3":
            display_stats(data)
        
        elif choice == "4":
            query = Prompt.ask("Enter search term")
            results = search_data(data, query)
            display_search_results(results)
        
        elif choice == "5":
            rprint(data)
        
        elif choice == "6":
            return "reload"
        
        elif choice == "7":
            console.print("[green]Goodbye![/green]")
            break

def main():
    console.print("[bold magenta]📋 JSON/YAML Viewer[/bold magenta]\n")
    
    if len(sys.argv) > 1:
        filepath = sys.argv[1]
    else:
        filepath = Prompt.ask("Enter file path")
    
    while True:
        path = Path(filepath)
        
        if not path.exists():
            console.print(f"[red]File not found:[/red] {filepath}")
            filepath = Prompt.ask("Enter file path")
            continue
        
        # Determine file type
        if path.suffix.lower() in ['.json']:
            file_type = "json"
            data = load_json(filepath)
        elif path.suffix.lower() in ['.yaml', '.yml']:
            file_type = "yaml"
            data = load_yaml(filepath)
        else:
            console.print("[yellow]Unknown file type. Trying JSON...[/yellow]")
            data = load_json(filepath)
            if data is None:
                console.print("[yellow]Trying YAML...[/yellow]")
                data = load_yaml(filepath)
                file_type = "yaml"
            else:
                file_type = "json"
        
        if data is None:
            console.print("[red]Failed to load file[/red]")
            filepath = Prompt.ask("Enter file path")
            continue
        
        console.print(f"[green]✓ Loaded:[/green] {filepath} ({file_type.upper()})\n")
        
        result = interactive_menu(data, filepath, file_type)
        
        if result == "reload":
            filepath = Prompt.ask("Enter file path")
        else:
            break

if __name__ == "__main__":
    main()