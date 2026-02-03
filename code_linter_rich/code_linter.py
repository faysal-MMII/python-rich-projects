#!/usr/bin/env python3
import sys
import ast
import os
from pathlib import Path
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.syntax import Syntax
from rich.prompt import Prompt
from rich import print as rprint
from rich.progress import track

console = Console()

class CodeLinter:
    def __init__(self, filepath):
        self.filepath = filepath
        self.issues = []
        self.stats = {
            "lines": 0,
            "blank_lines": 0,
            "comment_lines": 0,
            "functions": 0,
            "classes": 0,
            "imports": 0
        }
    
    def analyze(self):
        """Analyze Python file"""
        try:
            with open(self.filepath, 'r') as f:
                content = f.read()
                lines = content.split('\n')
            
            self.stats["lines"] = len(lines)
            
            # Count blank and comment lines
            for line in lines:
                stripped = line.strip()
                if not stripped:
                    self.stats["blank_lines"] += 1
                elif stripped.startswith('#'):
                    self.stats["comment_lines"] += 1
            
            # Parse AST
            try:
                tree = ast.parse(content)
                self._analyze_ast(tree)
            except SyntaxError as e:
                self.issues.append({
                    "line": e.lineno,
                    "severity": "ERROR",
                    "code": "E001",
                    "message": f"Syntax error: {e.msg}"
                })
            
            # Check line length
            self._check_line_length(lines)
            
            # Check naming conventions
            self._check_naming(tree if 'tree' in locals() else None, lines)
            
            # Check imports
            self._check_imports(lines)
            
            # Check docstrings
            self._check_docstrings(tree if 'tree' in locals() else None)
            
            return True
        
        except FileNotFoundError:
            console.print(f"[red]File not found:[/red] {self.filepath}")
            return False
        except Exception as e:
            console.print(f"[red]Error:[/red] {e}")
            return False
    
    def _analyze_ast(self, tree):
        """Analyze AST tree"""
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                self.stats["functions"] += 1
            elif isinstance(node, ast.ClassDef):
                self.stats["classes"] += 1
            elif isinstance(node, (ast.Import, ast.ImportFrom)):
                self.stats["imports"] += 1
    
    def _check_line_length(self, lines):
        """Check if lines are too long"""
        max_length = 79
        for i, line in enumerate(lines, 1):
            if len(line) > max_length:
                self.issues.append({
                    "line": i,
                    "severity": "WARNING",
                    "code": "W001",
                    "message": f"Line too long ({len(line)} > {max_length} characters)"
                })
    
    def _check_naming(self, tree, lines):
        """Check naming conventions"""
        if tree is None:
            return
        
        for node in ast.walk(tree):
            # Check function names (should be snake_case)
            if isinstance(node, ast.FunctionDef):
                name = node.name
                if not name.startswith('_') and name != name.lower():
                    self.issues.append({
                        "line": node.lineno,
                        "severity": "WARNING",
                        "code": "W002",
                        "message": f"Function name '{name}' should be lowercase with underscores"
                    })
            
            # Check class names (should be PascalCase)
            elif isinstance(node, ast.ClassDef):
                name = node.name
                if not name[0].isupper():
                    self.issues.append({
                        "line": node.lineno,
                        "severity": "WARNING",
                        "code": "W003",
                        "message": f"Class name '{name}' should use PascalCase"
                    })
            
            # Check constant names (should be UPPER_CASE)
            elif isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name):
                        name = target.id
                        # Check if it's a constant (all uppercase)
                        if name.isupper() and '_' not in name and len(name) > 1:
                            self.issues.append({
                                "line": node.lineno,
                                "severity": "INFO",
                                "code": "I001",
                                "message": f"Constant '{name}' should use UPPER_CASE_WITH_UNDERSCORES"
                            })
    
    def _check_imports(self, lines):
        """Check import statements"""
        import_section = True
        last_import_line = 0
        
        for i, line in enumerate(lines, 1):
            stripped = line.strip()
            
            if stripped.startswith(('import ', 'from ')):
                last_import_line = i
                
                # Check for wildcard imports
                if 'import *' in stripped:
                    self.issues.append({
                        "line": i,
                        "severity": "WARNING",
                        "code": "W004",
                        "message": "Wildcard import (*) should be avoided"
                    })
                
            elif stripped and not stripped.startswith('#') and import_section:
                # Imports should be at the top
                if last_import_line > 0 and i - last_import_line > 2:
                    import_section = False
    
    def _check_docstrings(self, tree):
        """Check for missing docstrings"""
        if tree is None:
            return
        
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
                docstring = ast.get_docstring(node)
                if not docstring and not node.name.startswith('_'):
                    self.issues.append({
                        "line": node.lineno,
                        "severity": "INFO",
                        "code": "I002",
                        "message": f"Missing docstring for {type(node).__name__.lower()} '{node.name}'"
                    })

def display_issues_table(issues):
    """Display issues in table format"""
    if not issues:
        console.print("[green]✓ No issues found![/green]")
        return
    
    # Sort by severity
    severity_order = {"ERROR": 0, "WARNING": 1, "INFO": 2}
    issues.sort(key=lambda x: (severity_order.get(x["severity"], 3), x["line"]))
    
    table = Table(title=f"[bold red]🔍 Code Issues ({len(issues)} found)[/bold red]", 
                  show_header=True, header_style="bold magenta")
    table.add_column("Line", style="cyan", width=6, justify="right")
    table.add_column("Severity", width=10)
    table.add_column("Code", style="yellow", width=6)
    table.add_column("Message", style="white")
    
    severity_colors = {
        "ERROR": "bold red",
        "WARNING": "yellow",
        "INFO": "cyan"
    }
    
    for issue in issues:
        severity = issue["severity"]
        color = severity_colors.get(severity, "white")
        colored_severity = f"[{color}]{severity}[/{color}]"
        
        table.add_row(
            str(issue["line"]),
            colored_severity,
            issue["code"],
            issue["message"]
        )
    
    console.print(table)

def display_stats_table(stats):
    """Display code statistics"""
    table = Table(title="[bold cyan]📊 Code Statistics[/bold cyan]", 
                  show_header=True, header_style="bold magenta")
    table.add_column("Metric", style="cyan", no_wrap=True)
    table.add_column("Value", style="green", justify="right")
    
    code_lines = stats["lines"] - stats["blank_lines"] - stats["comment_lines"]
    
    table.add_row("Total Lines", str(stats["lines"]))
    table.add_row("Code Lines", str(code_lines))
    table.add_row("Blank Lines", str(stats["blank_lines"]))
    table.add_row("Comment Lines", str(stats["comment_lines"]))
    table.add_row("Functions", str(stats["functions"]))
    table.add_row("Classes", str(stats["classes"]))
    table.add_row("Imports", str(stats["imports"]))
    
    console.print(table)

def display_summary(issues, stats):
    """Display summary panel"""
    errors = len([i for i in issues if i["severity"] == "ERROR"])
    warnings = len([i for i in issues if i["severity"] == "WARNING"])
    infos = len([i for i in issues if i["severity"] == "INFO"])
    
    summary = f"""
[bold]Issue Summary:[/bold]
- [bold red]Errors:[/bold red] {errors}
- [yellow]Warnings:[/yellow] {warnings}
- [cyan]Info:[/cyan] {infos}
- [green]Total:[/green] {len(issues)}

[bold]Code Quality:[/bold]
"""
    
    if errors == 0 and warnings == 0:
        summary += "• [bold green]Excellent! No critical issues.[/bold green]"
    elif errors == 0 and warnings <= 5:
        summary += "• [green]Good! Minor improvements possible.[/green]"
    elif errors == 0:
        summary += "• [yellow]Fair. Consider addressing warnings.[/yellow]"
    else:
        summary += "• [red]Needs attention. Fix errors first.[/red]"
    
    panel = Panel(summary, title="[bold magenta]Summary[/bold magenta]", border_style="magenta")
    console.print(panel)

def display_file_preview(filepath, issues):
    """Display file with syntax highlighting and issue markers"""
    try:
        with open(filepath, 'r') as f:
            content = f.read()
        
        # Get lines with issues
        issue_lines = {issue["line"] for issue in issues if issue["severity"] == "ERROR"}
        
        syntax = Syntax(content, "python", theme="monokai", line_numbers=True, 
                       highlight_lines=issue_lines)
        
        panel = Panel(syntax, title=f"[bold cyan]File Preview: {filepath}[/bold cyan]", 
                     border_style="cyan")
        console.print(panel)
    
    except Exception as e:
        console.print(f"[red]Error displaying file:[/red] {e}")

def analyze_directory(directory):
    """Analyze all Python files in directory"""
    python_files = list(Path(directory).rglob("*.py"))
    
    if not python_files:
        console.print("[yellow]No Python files found in directory[/yellow]")
        return
    
    console.print(f"[cyan]Found {len(python_files)} Python file(s)[/cyan]\n")
    
    all_issues = []
    
    for filepath in track(python_files, description="Analyzing files..."):
        linter = CodeLinter(str(filepath))
        if linter.analyze():
            for issue in linter.issues:
                issue["file"] = str(filepath)
                all_issues.append(issue)
    
    # Display results
    if all_issues:
        table = Table(title=f"[bold red]🔍 Directory Analysis ({len(all_issues)} issues)[/bold red]", 
                      show_header=True, header_style="bold magenta")
        table.add_column("File", style="cyan")
        table.add_column("Line", width=6, justify="right")
        table.add_column("Severity", width=10)
        table.add_column("Message", style="white")
        
        severity_colors = {"ERROR": "bold red", "WARNING": "yellow", "INFO": "cyan"}
        
        for issue in all_issues[:50]:
            severity = issue["severity"]
            color = severity_colors.get(severity, "white")
            colored_severity = f"[{color}]{severity}[/{color}]"
            
            filename = Path(issue["file"]).name
            
            table.add_row(
                filename,
                str(issue["line"]),
                colored_severity,
                issue["message"][:60]
            )
        
        if len(all_issues) > 50:
            table.add_row("...", "", "", f"[dim]{len(all_issues) - 50} more issues[/dim]")
        
        console.print(table)
    else:
        console.print("[green]✓ No issues found in any files![/green]")

def main():
    console.print("[bold magenta]🔍 Python Code Linter[/bold magenta]\n")
    
    if len(sys.argv) > 1:
        path = sys.argv[1]
    else:
        path = Prompt.ask("Enter Python file or directory path")
    
    # Check if directory or file
    if os.path.isdir(path):
        analyze_directory(path)
    elif os.path.isfile(path):
        linter = CodeLinter(path)
        
        if not linter.analyze():
            return
        
        console.print(f"[green]✓ Analyzed:[/green] {path}\n")
        
        # Display results
        display_stats_table(linter.stats)
        console.print()
        display_issues_table(linter.issues)
        console.print()
        display_summary(linter.issues, linter.stats)
        
        # Ask if user wants to see file preview
        if linter.issues:
            show_preview = Prompt.ask("\nShow file preview with issues highlighted?", 
                                     choices=["y", "n"], default="n")
            if show_preview == "y":
                console.print()
                display_file_preview(path, linter.issues)
    else:
        console.print(f"[red]Path not found:[/red] {path}")

if __name__ == "__main__":
    main()