# Smart Library Management System

## 1. Abstract

The Smart Library Management System is a Python application that combines common
library workflows with implementations of six data structures and algorithms. It
uses Streamlit for a direct-access library interface and SQLite for persistent
storage. Users can maintain book and student records, issue and return books,
calculate overdue fines, manage reservations, search the catalogue, and view
reports. The application also demonstrates a custom Hash Table, Binary Search Tree,
Merge Sort, Max Heap, Linear Search, and Binary Search against library data.

The project emphasizes the distinction between persistent records and in-memory
indexes, transaction safety, algorithmic complexity, and empirical benchmarking.
The benchmark figures are machine-dependent observations, not proofs of theoretical
complexity.

## 2. Introduction

Manual library processes make it difficult to track available copies, borrowing
history, late returns, and reservations consistently. This project provides a small direct-access system for those tasks while making
algorithm behavior observable. SQLite stores the durable records; custom data structures provide
educational indexes and demonstrations.

## 3. Problem Statement

A library needs reliable records of books, students, checkouts, returns, fines, and
reservations. It also needs ways to find records and summarize activity. The project
addresses these needs in a modular application and demonstrates how algorithm
choices affect operation costs.

## 4. Objectives

- Store and retrieve library records persistently in SQLite.
- Open the dashboard and library workflows without a login requirement.
- Validate book, student, checkout, return, fine, and reservation operations.
- Preserve transaction history and prevent inconsistent copy counts.
- Implement six core algorithms manually and use them in application workflows.
- Report algorithmic complexity and demonstrate actual operations.
- Test business rules with isolated temporary databases.

## 5. Scope

The application supports a single local library database and direct access to
book/student CRUD, issue/return, overdue calculations, reservations, dashboard
reporting, CSV exports, catalogue search, and an algorithm visualizer/benchmark
page. A separate authentication service and the existing administrators table are
retained for possible future integration but are not used in the current app flow.

The current scope does not include public patron accounts, multi-branch inventory,
online payments, notification delivery, or a distributed database. Reservations
remain pending until an administrator cancels or fulfils them. Fulfilment immediately
issues a copy when stock is available.

## 6. Technologies Used

| Technology | Use |
|---|---|
| Python 3.10+ | Application and custom algorithms |
| Streamlit | Multipage user interface with direct dashboard access |
| SQLite | Persistent local database |
| Plotly | Dashboard and benchmark visualizations |
| pytest | Automated tests |

The required Python packages are listed in `requirements.txt`. pandas is not a
direct project dependency; Streamlit manages its own dependencies.

## 7. System Architecture

```text
Streamlit pages
    ↓ input validation and display
Services
    ↓ business rules and algorithm index synchronization
Repositories
    ↓ parameterized SQL
SQLite database

Custom algorithms ← services and pages
```

- **Pages** collect input and display real records, results, errors, and reports.
- **Services** enforce business rules and coordinate repositories and indexes.
- **Repositories** hold SQL access and report queries.
- **Database connection helper** opens a connection, enables foreign keys, commits
  successful work, rolls back exceptions, and closes the connection.
- **Custom algorithms** are implemented under `algorithms/`. `LibraryIndexes`
  rebuilds book/student ID indexes and the title index from a consistent SQLite
  snapshot at startup and when its change-version metadata indicates stale data.

SQLite is the source of truth. A successful book/student/transaction operation
commits first; database triggers increment the index version for book/student
mutations. Each Streamlit session checks this small version on page
reruns and rebuilds indexes only after a detected change. This also detects writes
made by another session or process. Reads of the version do not rebuild unchanged
indexes.

## 8. Database Design

The schema is initialized idempotently using `CREATE TABLE IF NOT EXISTS` and
`CREATE INDEX IF NOT EXISTS`; normal startup does not drop or recreate existing
records.

| Table | Purpose and key constraints |
|---|---|
| `admins` | Unique username and PBKDF2 password hash |
| `books` | Title, author, category, year, optional unique ISBN, total/available copies, lifetime borrow count |
| `students` | Unique ID and email, name, department, semester, phone |
| `transactions` | Book/student foreign keys, issue/due/return dates, non-negative fine, issued/returned status |
| `reservations` | Book/student foreign keys, date, pending/fulfilled/cancelled status |

Database checks constrain publication years, copy counts, semester values,
transaction status/date consistency, and reservation status. Foreign keys are
enabled on every connection. Issue, return, reservation creation, and reservation
fulfilment use `BEGIN IMMEDIATE` where multiple writes or availability checks must be
serialized.

Book inventory edits also use `BEGIN IMMEDIATE`: the repository reads the current
book and counts active loans while holding the write reservation, validates that
total copies are not below loans and availability does not exceed unissued copies,
then applies the edit in the same transaction. An exception rolls back the update.

Transaction rows are historical records. The service layer refuses to delete books
or students referenced by transaction history or reservations, rather than silently
discarding that history.

## 9. Algorithm Implementation

The six implementations are in `algorithms/hash_table.py`, `algorithms/bst.py`,
`algorithms/merge_sort.py`, `algorithms/max_heap.py`, and
`algorithms/searching.py`. They use custom bucket arrays, tree nodes, merge logic,
heap sift operations, and search loops rather than delegating those operations to
Python's `dict`, `sorted`, `heapq`, or built-in search helpers.

### 9.1 Complexity Comparison

| Algorithm | Average Time | Worst Time |
|---|---|---|
| Hash Table Search | O(1) | O(n) |
| BST Search | O(log n)* | O(n) |
| Merge Sort | O(n log n) | O(n log n) |
| Max Heap Insertion | O(log n) | O(log n) |
| Linear Search | O(n) | O(n) |
| Binary Search | O(log n) | O(log n) |

*BST average-case complexity assumes reasonably balanced structure. An ordinary
unbalanced BST can have O(n) search time.*

### 9.2 Best-Case and Space Complexity

| Algorithm / operation | Best time | Auxiliary space |
|---|---|---|
| Hash Table search | O(1) | O(1) average lookup; O(n) table storage |
| BST search | O(1) | O(1) iterative lookup; O(n) tree storage |
| Merge Sort | O(n log n) | O(n) |
| Max Heap insertion | O(1) | O(1) per insertion; O(n) heap storage |
| Max Heap extraction | O(1) | O(1) per extraction; O(n) heap storage |
| Max Heap build | O(n) | O(n) heap storage |
| Linear Search | O(1) | O(1) |
| Binary Search | O(1) | O(1) |

### 9.3 Pseudocode

**Hash Table search (separate chaining):**

```text
search(key):
    bucket = hash(key) modulo bucket_count
    for (stored_key, value) in bucket:
        if stored_key equals key: return value
    return missing
```

**Binary Search Tree insertion and deletion:**

```text
insert(node, key, value):
    if node is empty: create node
    else compare key with node.key and continue into left or right subtree
    if key already exists: replace its stored value

delete(key):
    find the node and its parent
    if node has at most one child: link its parent to that child
    otherwise replace it with its inorder successor and remove the successor
```

**Merge Sort:**

```text
merge_sort(items):
    if fewer than two items: return a copy
    split into left and right halves
    recursively sort both halves
    merge them in order, taking from the left first for equal keys
    return the merged sequence
```

**Max Heap insertion and extraction:**

```text
insert(value):
    append value
    sift upward while it outranks its parent

extract_max():
    save the root; move the final item to the root
    sift the new root downward
    return the saved maximum
```

**Linear Search:**

```text
for each item from first to last:
    if key(item) equals target: return its index
return missing
```

**Binary Search:**

```text
low = 0; high = length(items) - 1
key_comparisons = 0
while low <= high:
    middle = floor((low + high) / 2)
    key_comparisons += 1
    if key(items[middle]) equals target: return middle
    key_comparisons += 1
    if key(items[middle]) < target: low = middle + 1
    otherwise: high = middle - 1
return missing
```

Linear Search reports one equality comparison for every examined item. Binary
Search reports primitive key comparisons separately from midpoint probes: an
equality test is always performed, with an ordering test added for a nonmatching
midpoint. The visualizer shows per-probe and cumulative counts.

### 9.4 Use in the Application

- Hash Tables index books and students by ID.
- The BST indexes normalized titles; equal titles map to a list of matching book
  records. Inorder traversal supplies alphabetical title order.
- Merge Sort sorts catalogue records and prepares the input for Binary Search.
- The Max Heap ranks books by lifetime checkout count.
- Linear Search searches the unsorted book-ID insertion-order list.
- Binary Search searches a copied catalogue sorted by the selected normalized key.
- The algorithm visualizer uses the same algorithm modules as the application.
- Hash Table and BST visualizer examples use the custom structures; the Hash Table
  example guarantees a collision and resize, while the BST groups duplicate
  normalized titles into one node containing all matching records.

### 9.5 Benchmark Method

The bounded benchmark uses deterministic data and the same successful target for
Linear and Binary Search. Linear Search scans the original unsorted sequence;
Binary Search scans its sorted copy. Binary Search's measured runtime excludes
sorting, and Merge Sort preparation is timed separately. Timings use repeated
`time.perf_counter()` trials and display their average. Search probes and primitive
key comparisons are deterministic operation counts displayed separately from
elapsed time; they are not timings or fabricated benchmark values.

See `docs/algorithms.md` for additional explanations, operation-specific analyses,
and verification pointers.

## 10. Testing Methodology

Tests use pytest fixtures and temporary SQLite databases, so data-manipulating tests
do not use the user's `data/smart_library.db`. The suite covers algorithm behavior,
database constraints, services, reusable authentication logic, report transformations,
CSV neutralization, benchmark bounds, and rollback after simulated database failures.
Streamlit AppTest is used to verify direct dashboard startup and exercise selected
UI interactions. A headless HTTP health response checks server startup but does not
by itself verify browser workflows. Fine amounts shown in reports are assessed amounts,
not proof that payment was collected; the application does not implement payments.

## 11. Actual Testing Results

Final results are recorded after the final post-change full-suite run:

```text
python -m pytest -q
99 passed, 1 warning in 20.50s
```

There were 0 failed tests. The one pytest warning came from the installed AnyIO pytest
plugin importing pytest's deprecated `CallSpec2` alias (`PytestRemovedIn10Warning`).

Streamlit AppTest rendered `app.py` using a temporary SQLite database and verified
that it opens on the Dashboard without login inputs or login/logout controls. The
live server returned HTTP 200 for the app and health endpoint. Browser navigation
reached all ten sections without login redirects or Streamlit page exceptions, and
existing database table counts were unchanged after startup. The manual checklist
below covers operations not fully exercised by the automated suite.

The clean submission archive excludes the local SQLite database, Python and pytest
caches, virtual environments, log files, and temporary files. The application
initializes the database automatically at first launch.

## 12. Screenshots

No screenshots are claimed as captured. Replace the placeholders below with
screenshots from a local run if the submission requires visual evidence.

- `[Screenshot placeholder: direct-access dashboard with representative records]`
- `[Screenshot placeholder: book and student management]`
- `[Screenshot placeholder: issue/return and fine view]`
- `[Screenshot placeholder: reports and algorithm visualizer]`

## 13. Manual Browser-Testing Checklist

These are recommended submission-day checks for interactions that automated tests
cannot fully confirm. They are checklist items, not claims that a browser session
has completed them.

- [ ] Start the app and confirm the Dashboard opens without login or registration.
- [ ] Navigate through Dashboard, Books, Students, Issue Books, Return Books,
  Reservations, Search Books, Reports & Analytics, Algorithm Visualizer, and
  Settings / About.
- [ ] Add, search, edit, filter, and delete an unused book; verify the dashboard and
  ID/title searches reflect the changes.
- [ ] Add, search, edit, and delete a student with no preserved history.
- [ ] Issue a copy, confirm availability decreases once, return it, and verify fine
  and availability values. Attempt a duplicate return.
- [ ] Create a reservation when no copy is available; verify it does not change
  availability, then fulfil or cancel it when appropriate.
- [ ] Run each search method and compare visible results; confirm Binary Search
  reports sorted input.
- [ ] Change report filters, download a CSV, and open it in a spreadsheet to inspect
  headings, quoting, and formula-like text handling.
- [ ] Demonstrate each visualizer section and run a bounded benchmark.

## 14. Limitations

- The BST is deliberately unbalanced; sorted insertion can produce O(n) height and
  O(n) search time.
- Performance results vary by computer, Python version, and selected inputs; the
  application caps benchmark sizes to keep the interface responsive.
- This evaluation configuration has no authentication and is intended for local
  testing, not public deployment.
- Reservation fulfilment is administrator-driven and has no notification or
  automatic queue-allocation mechanism.
- Fines are calculated and recorded, but payment collection is outside the scope.
- The database uses idempotent schema initialization rather than a versioned
  migration framework.

## 15. Future Enhancements

Possible future work includes role-based accounts, a formal migration system,
automated reservation notifications, fine-payment tracking, scheduled database
backups, multi-branch inventory, and a hosted database for concurrent institutions.

## 16. Conclusion

The project delivers a modular library workflow backed by SQLite and demonstrates
how custom data structures can support practical lookup, sorting, ranking, and
search operations. Automated tests cover the core business rules and algorithm
edge cases. The visualizer and written complexity analysis support explanation of
the implementations during an academic demonstration.
