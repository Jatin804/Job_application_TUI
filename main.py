import csv
import os
from datetime import datetime
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.prompt import Prompt, Confirm

# Initialize the Rich Console for advanced TUI rendering
console = Console()

FILE_NAME = "job_applications.csv"
HEADERS = ["ID", "Company", "Role", "Date Applied", "Status", "Notes"]

def init_file():
    """Ensures the data file exists with proper headers."""
    if not os.path.exists(FILE_NAME):
        try:
            with open(FILE_NAME, mode='w', newline='', encoding='utf-8') as file:
                writer = csv.writer(file)
                writer.writerow(HEADERS)
        except IOError as e:
            console.print(f"[bold red]Critical Error:[/bold red] Cannot create database file. {e}")
            exit(1)

def read_records():
    """Safely reads records from the CSV into memory."""
    records = []
    if os.path.exists(FILE_NAME):
        try:
            with open(FILE_NAME, mode='r', newline='', encoding='utf-8') as file:
                reader = csv.reader(file)
                next(reader, None)  # Skip the header row
                records = list(reader)
        except IOError:
            console.print("[bold red]Error:[/bold red] Could not read the database file.")
    return records

def write_records(records):
    """Commits the current memory state to the CSV file safely."""
    try:
        with open(FILE_NAME, mode='w', newline='', encoding='utf-8') as file:
            writer = csv.writer(file)
            writer.writerow(HEADERS)
            writer.writerows(records)
    except IOError:
        console.print("[bold red]Error:[/bold red] Could not save changes to the database.")

def display_records(records, title="Your Job Applications"):
    """Renders a dynamic, auto-sizing table of applications."""
    if not records:
        console.print(Panel("[italic dim]No applications found. Time to start applying![/italic dim]", style="yellow"))
        return

    # Create a Rich Table
    table = Table(title=f"[bold cyan]{title}[/bold cyan]", show_header=True, header_style="bold magenta")
    
    # Add columns dynamically
    for header in HEADERS:
        table.add_column(header, style="white", overflow="fold")

    # Populate rows
    for row in records:
        # Color-code the status dynamically
        status = row[4].lower()
        status_color = "yellow"
        if "reject" in status:
            status_color = "red"
        elif "offer" in status or "hire" in status:
            status_color = "bold green"
        elif "interview" in status:
            status_color = "bold blue"

        table.add_row(
            row[0], 
            row[1], 
            row[2], 
            row[3], 
            f"[{status_color}]{row[4]}[/{status_color}]", 
            row[5]
        )

    console.print(table)

def create_record(records):
    """Interactive prompt to add a new application."""
    console.print(Panel("[bold green]Add New Job Application[/bold green]"))
    
    company = Prompt.ask("Company (e.g., Barclays, Amazon)").strip()
    role = Prompt.ask("Role", default="Junior Cloud Engineer").strip()
    status = Prompt.ask("Status", choices=["Applied", "Interviewing", "Rejected", "Offer"], default="Applied")
    notes = Prompt.ask("Notes", default="Linked Infrastructure Automation Agent project").strip()
    
    date_applied = datetime.now().strftime("%Y-%m-%d")
    
    # Robust ID generation
    if records:
        try:
            new_id = str(max([int(r[0]) for r in records]) + 1)
        except ValueError:
            new_id = str(len(records) + 1)
    else:
        new_id = "1"
        
    new_record = [new_id, company, role, date_applied, status, notes]
    records.append(new_record)
    
    console.print(f"\n[bold green][+][/bold green] Successfully logged application for [bold]{role}[/bold] at [bold]{company}[/bold].")
    Prompt.ask("\n[dim]Press Enter to return to menu...[/dim]")
    return records

def update_record(records):
    """Updates specific fields of an existing application by ID."""
    display_records(records)
    if not records:
        Prompt.ask("\n[dim]Press Enter to return to menu...[/dim]")
        return records

    target_id = Prompt.ask("\n[bold cyan]Enter the ID to UPDATE[/bold cyan] (or 'q' to cancel)").strip()
    if target_id.lower() == 'q':
        return records
        
    for i, row in enumerate(records):
        if row[0] == target_id:
            console.print(f"\n[bold yellow]Updating Record:[/bold yellow] {row[1]} - {row[2]}")
            console.print("[italic dim]Press enter to keep the current value.[/italic dim]\n")
            
            new_status = Prompt.ask("New Status", default=row[4]).strip()
            new_notes = Prompt.ask("New Notes", default=row[5]).strip()
            
            records[i][4] = new_status
            records[i][5] = new_notes
            
            console.print("\n[bold green][*] Record updated successfully![/bold green]")
            Prompt.ask("\n[dim]Press Enter to return to menu...[/dim]")
            return records
            
    console.print("\n[bold red][-] Error: ID not found.[/bold red]")
    Prompt.ask("\n[dim]Press Enter to return to menu...[/dim]")
    return records

def delete_record(records):
    """Safely removes an application after user confirmation."""
    display_records(records)
    if not records:
        Prompt.ask("\n[dim]Press Enter to return to menu...[/dim]")
        return records

    target_id = Prompt.ask("\n[bold red]Enter the ID to DELETE[/bold red] (or 'q' to cancel)").strip()
    if target_id.lower() == 'q':
        return records
        
    for i, row in enumerate(records):
        if row[0] == target_id:
            if Confirm.ask(f"Are you sure you want to delete the application for [bold]{row[1]}[/bold]?"):
                del records[i]
                console.print("\n[bold green][-] Record permanently deleted.[/bold green]")
            else:
                console.print("\n[yellow]Deletion cancelled.[/yellow]")
            
            Prompt.ask("\n[dim]Press Enter to return to menu...[/dim]")
            return records
            
    console.print("\n[bold red][-] Error: ID not found.[/bold red]")
    Prompt.ask("\n[dim]Press Enter to return to menu...[/dim]")
    return records

def search_records(records):
    """A flexible text search across all database columns."""
    if not records:
        console.print("[yellow]No records to search.[/yellow]")
        Prompt.ask("\n[dim]Press Enter to return to menu...[/dim]")
        return

    query = Prompt.ask("[bold cyan]Enter search keyword (Company, Role, Status, Notes)[/bold cyan]").strip().lower()
    
    # Fuzzy match: checks if the query exists in ANY column of the row
    results = [row for row in records if any(query in str(item).lower() for item in row)]
    
    console.clear()
    if results:
        display_records(results, title=f"Search Results for '{query}'")
    else:
        console.print(f"\n[bold red]No records found matching '{query}'.[/bold red]")
    
    Prompt.ask("\n[dim]Press Enter to return to menu...[/dim]")

def main_menu():
    init_file()
    records = read_records()
    
    while True:
        console.clear()
        menu_text = (
            "[1] [bold green]Create[/bold green] - Add a new application\n"
            "[2] [bold blue]Read[/bold blue]   - View all applications\n"
            "[3] [bold yellow]Update[/bold yellow] - Modify an application status/notes\n"
            "[4] [bold red]Delete[/bold red] - Remove an application\n"
            "[5] [bold magenta]Search[/bold magenta] - Find specific applications globally\n"
            "[6] [bold white]Quit[/bold white]   - Exit and save tracker"
        )
        
        console.print(Panel(menu_text, title="[bold cyan]💼 Job Application Tracker[/bold cyan]", expand=False, padding=(1, 4)))
        
        choice = Prompt.ask("\n[bold cyan]Select an action[/bold cyan]", choices=["1", "2", "3", "4", "5", "6"])
        
        if choice == "1":
            console.clear()
            records = create_record(records)
            write_records(records)
        elif choice == "2":
            console.clear()
            display_records(records)
            Prompt.ask("\n[dim]Press Enter to return to menu...[/dim]")
        elif choice == "3":
            console.clear()
            records = update_record(records)
            write_records(records)
        elif choice == "4":
            console.clear()
            records = delete_record(records)
            write_records(records)
        elif choice == "5":
            console.clear()
            search_records(records)
        elif choice == "6":
            console.clear()
            console.print("[bold green]Changes saved to job_applications.csv. Exiting...[/bold green]")
            break

if __name__ == "__main__":
    main_menu()