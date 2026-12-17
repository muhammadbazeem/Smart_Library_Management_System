# Smart Library Management System

An Analysis of Algorithms course project for managing a small library and
demonstrating six custom data structures and algorithms through real library
workflows.

## Features

- Direct dashboard access with no sign-in or registration step.
- SQLite-backed book and student management, issue/return, overdue fines, and
  reservations.
- A live dashboard, searchable reports, student borrowing history, and CSV exports.
- Custom Hash Table, Binary Search Tree, Merge Sort, Max Heap, Linear Search, and
  Binary Search implementations used by library workflows and the visualizer.
- Deterministic, bounded algorithm benchmarks with measured runtime and operation
  counts kept distinct.

## Technologies

Python 3.10+, Streamlit, SQLite, Plotly, and pytest. SQLite is the persistent source
of truth. SQLite triggers maintain a lightweight index-change version; each active
session checks that version and rebuilds its custom in-memory indexes only when
book or student records have changed.

## Installation and run

Create and activate a virtual environment, then install the project requirements:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Start the application:

```powershell
python -m streamlit run app.py
```

Open the local URL printed by Streamlit (normally `http://localhost:8501`). Run the
complete test suite with:

```powershell
python -m pytest -q
```

## Application access and database

The SQLite database is automatically initialized at `data/smart_library.db` the
first time the application starts. Existing records are preserved during normal
initialization. The database is local application data and is excluded from version
control. The dashboard opens by default, and all sections are available without
sign-in. No administrator account is created automatically. The reusable
authentication service and `admins` table remain available for a future secured
version, but are not used by the current application flow.

## Project structure

```text
algorithms/    Six custom data structures and algorithms
components/    Shared navigation and light-theme styling
database/      SQLite schema, connection and repositories
docs/          Algorithm notes and submission documents
data/          Automatically created, git-ignored SQLite database
pages/         Streamlit management, dashboard and analysis pages
services/      Authentication, business rules, indexes and reports
tests/         Isolated pytest coverage using temporary databases
app.py         Application entry point and direct multipage navigation
config.py      Database path and library policy settings
requirements.txt
```

The standalone algorithm examples can also be run with:

```powershell
python -m algorithms.demo
```

## Troubleshooting

- **`ModuleNotFoundError`**: activate the virtual environment and run
  `python -m pip install -r requirements.txt`.
- **Port 8501 is already in use**: start with
  `python -m streamlit run app.py --server.port 8502`.
- **Database is locked**: close duplicate app instances and wait for any active
  database operation to finish. Do not remove the database file to resolve a lock.
- **Database initialization**: startup uses idempotent schema creation and does not
  delete existing library or administrator records.

## Phase 2: Custom Data Structures and Algorithms

Phase 2 implements the project's six custom algorithm components manually, without
using Python shortcuts such as `sorted()`, `list.sort()`, `heapq`, or a Python
dictionary as an underlying hash-table structure.

### Hash Table

The custom `HashTable` implementation uses a list of buckets and separate chaining.
It supports string and integer keys, insert/update operations, search, deletion,
duplicate-key value updates, collision counting, load-factor calculation, bucket
inspection, and automatic resizing and rehashing.

- Average insert/search/delete: O(1)
- Worst-case insert/search/delete: O(n)
- Space complexity: O(n)

In the application, custom hash tables index books and students by ID.

### Binary Search Tree

The `BinarySearchTree` implementation supports insertion, case-insensitive string
keys, search, deletion, minimum and maximum lookup, height and size calculations,
and inorder, preorder, and postorder traversal. Duplicate keys update their existing
values.

- Average search/insert/delete: O(log n) for a reasonably balanced tree
- Worst-case search/insert/delete: O(n) for a skewed tree
- Traversal: O(n)
- Space complexity: O(n)

The ordinary BST is not guaranteed to remain balanced. The application uses it for
book-title lookup and alphabetical display through inorder traversal. The title
index groups trimmed, case-folded duplicate titles in a list at one BST node; the
visualizer demonstrates insertion, search, all three traversals, and temporary
deletion using that same grouping policy.

### Merge Sort

The merge sort implementation is stable, recursive, and works with numbers, strings,
and book-like records through a key function. It supports ascending and descending
order and preserves the original input because it builds a sorted copy.

- Best, average, and worst case: O(n log n)
- Auxiliary space: O(n)

The application uses it to sort book records by title, author, or publication year.

### Max Heap

The custom max heap uses a Python list and manually implements parent, child,
sift-up, sift-down, build-heap, and extraction operations. It supports key functions
and deterministic title-based tie-breaking for equal borrow counts.

- Insert: O(log n)
- Extract maximum: O(log n)
- Peek maximum: O(1)
- Build heap: O(n)
- Space complexity: O(n)

In the library system, it identifies the most borrowed books.

### Complexity quick reference

| Algorithm | Best | Average | Worst | Auxiliary space |
|---|---:|---:|---:|---:|
| Hash Table search | O(1) | O(1) expected | O(n) | O(1) lookup; O(n) table |
| BST search | O(1) | O(log n)* | O(n) | O(1) iterative lookup; O(n) tree |
| Merge Sort | O(n log n) | O(n log n) | O(n log n) | O(n) |
| Max Heap insertion | O(1) | O(log n) | O(log n) | O(1) per insertion; O(n) heap |
| Linear Search | O(1) | O(n) | O(n) | O(1) |
| Binary Search | O(1) | O(log n) | O(log n) | O(1) |

*BST average time assumes reasonably balanced shape. The custom BST is unbalanced
and may degenerate to a chain, producing O(n) operations.*

### Linear Search

The linear search implementation scans an unsorted sequence from left to right,
supports key functions for object fields, and returns the matching index plus the
number of primitive key equality comparisons and inspected items. Each inspected
item costs one key comparison. A missing item has index `-1`.

- Best case: O(1)
- Average and worst case: O(n)
- Auxiliary space: O(1)

### Binary Search

The binary search implementation uses an iterative divide-and-conquer process.
It counts primitive key comparisons separately from midpoint probes: an equality
test is performed first, and a second ordering test is used when the equality test
fails. It expects input already sorted according to the same key and ordering rule
and intentionally does not sort internally.

- Best case: O(1)
- Average and worst case: O(log n)
- Auxiliary space: O(1)

### Phase 2 Verification

Phase 2 includes dedicated tests for hash collisions, BST deletion, skewed trees,
merge-sort stability, heap extraction, searching, missing values, duplicates, and
empty collections.

```text
python -m pytest -q
23 passed
```

See [docs/algorithms.md](docs/algorithms.md) for pseudocode, operation-specific
complexities, space analysis, and application usage.

## Phase 3: Library CRUD and Authentication Compatibility

Phase 3 adds the repository, service, and Streamlit management layers without
replacing the custom Phase 2 algorithms or the SQLite source of truth.

### Authentication Compatibility

- The application opens directly on the Dashboard; login, registration, password
  change, and logout screens are not part of the current application flow.
- The authentication service and `admins` schema are retained for possible future
  integration, but startup does not verify credentials or seed a default account.
- Existing administrator records are preserved during schema initialization.

### Repository and Service Layers

`database/repositories.py` contains parameterized SQL operations for books and students.
The repositories provide CRUD, search, counting, and safe-deletion checks for active
transactions and reservations.

`services/book_service.py` validates titles, authors, categories, publication years,
copy counts, and duplicate ISBN values. `services/student_service.py` validates names,
email addresses, departments, semesters, phone numbers, duplicate IDs, and duplicate
email addresses.

### Book and Student Management

The Streamlit interface provides:

- Add, view, search, edit, and confirm-delete operations for books.
- Add, view, search, edit, and confirm-delete operations for students.
- Clear success and validation error messages.
- Prevention of unsafe book/student deletion.
- Real SQLite records displayed instead of placeholder statistics.

### Custom Algorithm Integration

`services/library_indexes.py` synchronizes custom in-memory indexes with SQLite:

- A custom `HashTable` indexes books by `book_id`.
- A custom `HashTable` indexes students by `student_id`.
- A custom `BinarySearchTree` indexes normalized titles and groups duplicate-title
  records for exact-title search.
- Indexes are rebuilt from SQLite when the application session initializes.
- SQLite triggers increment an index-change version after book/student inserts,
  updates, and deletes. Each active session checks the version on page reruns and
  rebuilds indexes only after a detected change, including writes from
  another session or process.
- Database transactions remain the persistent source of truth.

The application entry point is [app.py](app.py).
Run it with:

```powershell
python -m streamlit run app.py
```

### Phase 3 Verification

```text
python -m pytest -q
38 passed
```

The Streamlit server was also started in headless mode and returned HTTP 200 on
`http://localhost:8501`.

## Phase 4: Issues, Returns, Fines, and Reservations

Phase 4 uses the existing SQLite `transactions` and `reservations` tables. No data
destructive schema migration is required. Initialization adds indexes for transaction
due dates and reservation book/student lookups using `CREATE INDEX IF NOT EXISTS`.

- Issuing a book atomically decreases available copies, increments the lifetime
  `borrow_count`, and creates an issued transaction. `borrow_count` counts each
  successful checkout and is not decremented on return. A student may have at most
  five active loans, configured by `MAX_ACTIVE_LOANS_PER_STUDENT` in `config.py`.
- Returning an issued copy atomically changes the transaction status, records its
  return date and fine, and increases availability once. Already returned records
  cannot be returned again.
- The default fine is Rs. 10 for each overdue day, configured by
  `DAILY_FINE_RATE` in `config.py`. Overdue is calculated dynamically as due date
  earlier than the current date; it is not stored as a status.
- Fines are assessed and recorded on return; payment collection and payment tracking
  are not implemented.
- Reservations do not change book availability. Pending duplicate reservations for
  the same student and book are rejected. Fulfilment is permitted only while the
  reservation is pending and a copy is available; fulfilment atomically marks it
  fulfilled, decrements availability, increments borrow count, and creates the
  corresponding issued transaction. This is the documented fulfilment policy.
- Cancellation is allowed only for pending reservations.

The multi-row operations use `BEGIN IMMEDIATE` so concurrent issue/return/fulfilment
attempts serialize before checking and changing copy availability.

## Phase 5: Dashboard, Reports, Search, and Algorithm Analysis

Phase 5 extends the application with live operational views and educational
demonstrations. SQLite remains the source of truth; dashboard and report queries are
read from the database rather than generated placeholder data.

### Dashboard and Navigation

- The dashboard presents current inventory, circulation, student, overdue, and
  reservation metrics alongside category, monthly activity, popularity, and
  available-versus-issued charts.
- Recent transactions and books, current overdue loans, and pending reservations
  are shown from database records.
- Native Streamlit navigation separates Library operations, Insights, and System
  settings. Book and student management, issue, return, reservation, search, report,
  and algorithm pages are accessible without authentication.

### Search and Reports

- Catalogue search offers linear search, binary search over custom Merge Sort output,
  the custom book-ID HashTable, and the custom title BST. Search steps, comparison
  counts, and applicable complexity notes are shown.
- Reports include date/category/student/status-filtered transactions, overdue
  estimates, inventory and category summaries, student borrowing activity,
  reservation statistics, and CSV downloads.
- CSV exports quote fields and prefix spreadsheet formula-like text to reduce
  formula-injection risk.
- Book and student management pages provide catalogue filters, sorting, pagination,
  and student borrowing history.

### Algorithm Visualizer and Benchmarks

- The visualizer demonstrates the custom HashTable, BST, Merge Sort, Max Heap, Linear
  Search, and Binary Search using library records or clearly labeled temporary titles
  that are not persisted.
- BST traversals display alphabetically ordered titles. Hash buckets and collision
  information, merge-sort steps, search traces, and heap operations are displayed.
- Benchmarks use deterministic datasets, repeated `perf_counter()` measurements, and
  a maximum dataset size of 2,000. They compare search, hash lookup thresholds,
  balanced-looking and skewed BST lookup, merge sort, and heap construction/extraction.
  Measurements are illustrative and are not proofs of theoretical complexity.

### Phase 5 Verification

Historical Phase 5 result before the final correction work:

```text
python -m pytest -q
64 passed, 1 warning
```

The warning is a third-party pytest deprecation notice from the installed AnyIO
plugin. See the latest test results below for verification of direct dashboard access.

## Final Corrections and Verification

Binary Search now counts each key equality/order comparison and reports midpoint
probes separately; Linear Search counts one equality comparison per item examined.
Book inventory checks and edits run under one `BEGIN IMMEDIATE` transaction.
SQLite triggers maintain an index-change version so other sessions' mutations
refresh the custom Hash Table and BST only when their indexes become stale.
The fines summary is labeled **Fines assessed (PKR)** because payments are not
implemented.

The Hash Table visualizer guarantees a collision and resize using the custom
implementation; the BST visualizer groups duplicate normalized titles and
demonstrates insertion, search, traversals, and deletion. Benchmark documentation
distinguishes operation counts from elapsed time and states that Binary Search
lookup timing excludes sort preparation. The new regression tests cover comparison
counts, inventory rollback/concurrency constraints, index synchronization, and
visualizer behavior.

Final post-change verification:

```text
python -m pytest -q
99 passed, 1 warning in 20.50s
```

The warning is the AnyIO `PytestRemovedIn10Warning` about pytest's `CallSpec2`
alias. Streamlit AppTest rendered `app.py` with a temporary database and confirmed
that the Dashboard opens with no login inputs or login/logout buttons. The automated
suite also covers existing service workflows and database initialization preserving
library and administrator records. A live Streamlit server returned HTTP 200 for
the app and health endpoint; browser navigation reached all ten sections without
login redirects or Streamlit page exceptions. The existing database table counts
were unchanged after startup.

The clean submission archive is
`Smart_Library_Management_System_Submission.zip`. It excludes the SQLite database,
Python caches, pytest cache, virtual environments, logs, and temporary files.
The app creates the local database automatically on first launch.

