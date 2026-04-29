# 📋 Job Tracker

A production-ready desktop application to track your job applications.  
Built with Python 3.12+ and Tkinter (no external dependencies).

---

## Installation & Prerequisites

### 1. Install Python 3.12+
The application requires **Python 3.12 or newer**.

* **Windows**: Download the installer from [python.org](https://www.python.org/downloads/). **Important:** During installation, ensure you check the box that says **"Add Python to PATH"**.
* **macOS**: We recommend using Homebrew. Open your terminal and run:  
    `brew install python@3.12`
* **Linux (Ubuntu/Debian)**: Open your terminal and run:  
    `sudo apt update && sudo apt install python3.12 python3.12-venv`

### 2. Install Tkinter Support (For UI)
Tkinter is the graphical framework the app uses.
* **Windows**: Included by default with the official Python installer.
* **macOS**: Homebrew removes Tkinter by default. You must install it separately:  
    `brew install python-tk@3.12`
* **Linux**: Install the Tkinter package via apt:  
    `sudo apt install python3.12-tk`

---

## Running the Application

We provide convenient starter scripts that automatically handle virtual environments and dependencies.

* **Windows**: Double-click `start.bat`
* **macOS**: Double-click `start.command`
* **Linux / macOS Terminal**: Run `./start.sh`

---

## 📖 User Manual

### Data Storage & Backups
* **Where is my data?** All data is saved automatically to `~/.job_tracker/applications.csv`.
* **Auto-backups**: Every time you add, edit, or delete an application, a timestamped backup is generated in `~/.job_tracker/backups/`. The app retains the 10 most recent backups safely.

### Managing Applications
* **Add**: Click the `＋ Add` button to log a new job application. Fill in the required fields (Company, Role, Status).
* **Edit**: Double-click any row in the table, or select it and click `✏️ Edit`.
* **Delete**: Select a row and click `🗑 Delete`. You will be asked to confirm.

### Search & Filter
* **Search Bar**: Type in the search box to instantly filter records by Company Name, Job Title, or Location.
* **Status Filter**: Use the dropdown to narrow down views to specific stages (e.g., "Interviewing", "Offer", "Rejected").
* **Sorting**: Sort your applications by "Date Applied" or "Company Name" using the dropdowns.

### Exporting Data
* **Export**: Click `⬇ Export` to save your current filtered view as a separate CSV file. This is useful for sharing or importing into Excel.

---

## 🛠 Troubleshooting & Error Solutions

### 1. Error: `ModuleNotFoundError: No module named '_tkinter'`
* **Cause**: Your Python installation does not include the UI toolkit. This is common on macOS (Homebrew) and Linux.
* **Solution**: 
    * **macOS**: Run `brew install python-tk@3.12` in your terminal.
    * **Linux**: Run `sudo apt install python3.12-tk` in your terminal.
    * *Note: After installing, delete the `.venv` folder in your project directory and run the start script again.*

### 2. Error: `Python 3.12+ was not found`
* **Cause**: The launcher scripts cannot find Python 3.12 on your system.
* **Solution**: Install Python 3.12 following the instructions in the Installation section. On Windows, make sure you checked the **"Add Python to PATH"** box during installation.

### 3. Error (macOS): "The file could not be executed because you do not have appropriate access privileges"
* **Cause**: When files are downloaded, macOS removes their "executable" permissions for security.
* **Solution**: 
    1. Open the **Terminal** app.
    2. Type `chmod +x ` (make sure there is a space at the end).
    3. Drag and drop the `start.command` file from Finder into the terminal window.
    4. Press **Enter**. You can now double-click the file normally.

### 4. Error (macOS/Linux): `
: command not found` or `syntax error near unexpected token`
* **Cause**: The script files were saved with Windows (CRLF) line endings instead of Unix (LF) line endings.
* **Solution**: Open `start.sh` and `start.command` in a code editor (like VS Code). Look at the bottom-right corner of the window, change the line ending from **CRLF** to **LF**, and save the file.