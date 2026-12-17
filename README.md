# Smart Library Management System

A complete, local library-management application built with Python and Streamlit
for the **Analysis of Algorithms** course. It combines real library workflows
with custom implementations of data structures and algorithms.

## Overview

The system manages books, students, loans, returns, overdue fines, reservations,
catalogue searches, reports, and algorithm demonstrations. SQLite provides
persistent storage, while custom in-memory Hash Tables and Binary Search Trees
accelerate lookups and provide an educational comparison with database operations.

The application opens directly to the Dashboard. It does not require login or
registration for the current workflow.

## Key Features

- Dashboard with inventory, circulation, overdue, reservation, and activity metrics
- Complete book and student CRUD operations
- Issue and return workflows with copy-count validation
- Automatic overdue fine calculation: Rs. 10 per overdue day by default
- Maximum of five active loans per student by default
- Pending, fulfilled, and cancelled reservation workflows
- Catalogue search using custom Linear Search, Binary Search, Hash Table, and BST
- Merge Sort and Max Heap demonstrations
- Interactive algorithm visualizations and bounded benchmarks
- Report filters and CSV exports
- SQLite transactions for safe and consistent updates
- Direct access to all pages through Streamlit sidebar navigation

## Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.10+ | Core application and algorithms |
| Streamlit | Web interface and navigation |
| SQLite | Persistent local database |
| Plotly | Charts and visualizations |
| pytest | Automated testing |

## Implemented Algorithms

The project uses manual implementations rather than `dict`, `sorted()`,
`heapq`, or built-in search functions for the demonstrated algorithms.

| Component | Implementation | Application Use | Complexity |
|---|---|---|---|
| Hash Table | `algorithms/hash_table.py` | Book and student ID indexes | Average O(1), worst O(n) |
| Binary Search Tree | `algorithms/bst.py` | Title index and alphabetical traversal | Average O(log n), worst O(n) |
| Merge Sort | `algorithms/merge_sort.py` | Catalogue sorting and Binary Search preparation | O(n log n) |
| Max Heap | `algorithms/max_heap.py` | Most-borrowed book ranking | Insert/extract O(log n) |
| Linear Search | `algorithms/searching.py` | Unsorted catalogue lookup | O(n) |
| Binary Search | `algorithms/searching.py` | Sorted catalogue lookup | O(log n) |

See [algorithms documentation](docs/algorithms.md) for pseudocode, operation
counts, benchmarks, and detailed complexity analysis.

## Screens and Navigation

The interface is organized into three sections:

### Library

- Dashboard
- Books
- Students
- Issue Books
- Return Books
- Reservations

### Insights

- Search Books
- Reports & Analytics
- Algorithm Visualizer

### System

- Settings / About

## Installation

### Prerequisites

- Python 3.10 or newer
- Windows PowerShell or another compatible terminal

### 1. Clone the Repository

```powershell
git clone https://github.com/<YOUR_USERNAME>/Smart_Library_Management_System.git
cd Smart_Library_Management_System
```

Replace `<YOUR_USERNAME>` with the GitHub account that owns the repository.

### 2. Create a Virtual Environment

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

If script execution is disabled, activate with Command Prompt:

```bat
.venv\Scripts\activate.bat
```

### 3. Install Dependencies

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### 4. Run the Application

```powershell
python -m streamlit run app.py
```

Open `http://localhost:8501` if it does not open automatically.

To use another port:

```powershell
python -m streamlit run app.py --server.port 8502
```

## Database

The SQLite database is created automatically at:

```text
data/smart_library.db
```

Database initialization is idempotent and preserves existing library records.
The database file is intentionally excluded from Git by `.gitignore`, so a new
installation will create a fresh local database at first startup.

Policies can be changed in [config.py](config.py):

```python
DAILY_FINE_RATE = 10.0
DEFAULT_LOAN_DAYS = 14
MAX_ACTIVE_LOANS_PER_STUDENT = 5
```

## Project Structure

```text
Smart_Library_Management_System/
|-- app.py                    # Streamlit entry point and navigation
|-- config.py                 # Database path and library policies
|-- requirements.txt          # Python dependencies
|-- algorithms/               # Custom data structures and algorithms
|-- components/               # Shared navigation and UI styling
|-- data/                     # Automatically created SQLite database
|-- database/
|   |-- connection.py         # Connection and transaction helper
|   |-- initialization.py     # Idempotent schema initialization
|   |-- repositories.py       # Parameterized database operations
|   |-- schema.py             # Tables, constraints, indexes, and triggers
|-- docs/                     # Algorithm, report, and viva documentation
|-- pages/                    # Streamlit application pages
|-- services/                 # Validation and business-rule layers
|-- tests/                    # pytest test suite
`-- README.md
```

## Testing

Run the complete test suite from the project root:

```powershell
python -m pytest -q
```

Verified result:

```text
99 passed, 1 warning
```

The warning is an upstream AnyIO/pytest deprecation warning and does not cause test failures.

## Standalone Algorithm Demo

```powershell
python -m algorithms.demo
```

## Troubleshooting

### Module Not Found

Activate `.venv`, then reinstall dependencies:

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

### Streamlit Port Is Busy

```powershell
python -m streamlit run app.py --server.port 8502
```

### Database Is Locked

Close duplicate application processes and allow active database operations to
finish. Do not delete `data/smart_library.db` as a routine lock workaround.

## Documentation

- [Algorithm documentation](docs/algorithms.md)
- [Project report](docs/project_report.md)
- [Viva preparation](docs/viva_preparation.md)

## Pushing to GitHub

Create an empty repository on GitHub, then run:

```powershell
git init
git add .
git commit -m "Initial commit: Smart Library Management System"
git branch -M main
git remote add origin https://github.com/<YOUR_USERNAME>/Smart_Library_Management_System.git
git push -u origin main
```

If the repository already has a Git remote:

```powershell
git remote set-url origin https://github.com/<YOUR_USERNAME>/Smart_Library_Management_System.git
git push -u origin main
```

## Scope and Limitations

- The project uses a local SQLite database.
- It is designed for one library administrator or a small local deployment.
- The authentication service and `admins` table are retained for future integration,
  but login is not enabled in the current interface.
- Reservations are handled by library staff and do not alter availability until
  fulfilled.
- Fine payments are recorded as assessed fines; an online payment or collection
  workflow is not included.

## License

No license has been included in this repository. Add a license file if you plan
to distribute or permit reuse of the project publicly.
