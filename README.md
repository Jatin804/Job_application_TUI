# Job_application_TUI

This tracker is a lightweight, offline tool designed to manage your job hunt directly from your terminal. All data is saved to a standard Excel-compatible CSV file. 

No accounts, no internet required, and zero complex installations.

---

## 1. How to Launch (By Operating System)

The tracker includes automated setup scripts. On the very first run, these scripts will silently download the required interface library (`rich`) and configure a hidden local environment.

### 🍎 macOS
**File to use:** `start.command`
1. Double-click the `start.command` file.
2. **Troubleshooting (Opens in VS Code/TextEdit instead of Terminal):** * Right-click `start.command` -> **Get Info**.
   * Go to **Open with:** and change it to **Terminal** (found in Applications > Utilities).
   * Click **Change All...**.
3. **Troubleshooting (Permission Denied):** Open your terminal, drag and drop the folder in, type `cd `, press enter, and run: `chmod +x start.command`.

### 🪟 Windows
**File to use:** `start.bat`
1. Double-click the `start.bat` file.
2. A command prompt window will open, set up the tracker, and launch the application automatically.
3. *Note: You must have Python installed on your Windows machine from the Microsoft Store or Python.org.*

### 🐧 Linux
**File to use:** `start.sh`
1. Open your terminal and navigate to the folder.
2. Grant execution rights (one-time only): `chmod +x start.sh`
3. Run the script: `./start.sh`

---

## 2. Using the Tracker

Once open, use your keyboard to select an option (1-6) and press **Enter**.

* **[1] Create:** Log a new application. Prompts you for Company, Role, Status, and Notes. 
* **[2] Read:** Displays all your applications in a color-coded, auto-formatting table.
* **[3] Update:** Change the status of a past application (e.g., from *Applied* to *Interviewing*). You will need the **ID** of the application. Pressing Enter without typing anything keeps your previous notes intact.
* **[4] Delete:** Permanently removes a record by its ID. Requires a Y/N confirmation.
* **[5] Search:** Type any word (like a company name or a technology like "Terraform"). It instantly filters and shows only matching applications.
* **[6] Quit:** Safely saves your database and exits the application.

---

## 3. Where is my Data?

Your records are strictly local. They are saved in the same folder as the script, inside **`job_applications.csv`**. 

You can safely open this file in **Microsoft Excel, Apple Numbers, or Google Sheets** to view your data as a traditional spreadsheet, build charts, or do mass edits.