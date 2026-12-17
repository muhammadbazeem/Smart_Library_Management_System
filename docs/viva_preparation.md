# Viva Preparation

## Project and Architecture

### 1. What problem does the project solve?
It provides one place for users to manage library books, students,
checkouts, returns, overdue fines, and reservations, while demonstrating custom
algorithms on real application data.

### 2. Why did you choose SQLite?
SQLite is a lightweight relational database included with Python. It persists data
in a local file, supports SQL constraints and transactions, and needs no separate
database server for this project's scope.

### 3. What is the purpose of the repository and service layers?
Repositories contain SQL access. Services contain validation and business rules.
Keeping them separate avoids spreading SQL through the Streamlit interface and
makes business behavior testable without UI interaction.

### 4. What is the source of truth for book and student data?
SQLite is the persistent source of truth. Triggers increment a change version when
book or student rows change. Each Streamlit session checks the version on
page reruns and rebuilds its in-memory Hash Table and BST indexes only if stale.

### 5. How are database operations protected from SQL injection?
Values are passed using SQLite parameter placeholders. The few generated column
names are selected from explicit allowlists before interpolation.

### 6. Why are foreign keys enabled for every connection?
SQLite does not enforce foreign keys by default for each connection. The connection
helper runs `PRAGMA foreign_keys = ON`, so transaction and reservation references
are checked consistently.

### 7. How are multi-row issue and return operations made atomic?
The repository begins an immediate SQLite transaction, updates the book copy count,
and writes or updates the transaction row. If any statement raises an error, the
connection helper rolls back the transaction.

### 8. How is an overdue fine calculated?
The service parses dates into Python `date` objects, computes
`max(0, return_date - due_date)` in days, and multiplies by the configurable daily
rate, which defaults to Rs. 10.

### 9. Why is overdue status calculated dynamically?
A loan can become overdue merely because the date changes. Storing an overdue
status would become stale, so reports query issued loans with due dates earlier than
the current date.

### 10. Why can a book or student with history not be deleted?
Transaction and reservation records reference those records through foreign keys.
The service rejects deletion so historical library records remain available.

### 11. How are administrator passwords stored?
The reusable authentication service stores a salted PBKDF2-HMAC-SHA256 digest with
an iteration count and uses `secrets.compare_digest` for verification. Authentication
is currently bypassed in the application flow; no login is required to use the app.

### 12. How can users access management pages?
The Dashboard is the default landing page, and the navigation links directly to the
library and analysis pages without a login step. The reusable authentication service
and database table are retained for possible future integration.

## Algorithms

### 13. What is a Hash Table?
A Hash Table maps keys to bucket positions using a hash function. This project
handles collisions using separate chaining: entries that map to one bucket share a
list.

### 14. What happens when two keys produce the same bucket?
Both key/value pairs are stored in that bucket's chain. Search examines the chain
until it finds the key or reaches the end.

### 15. What is the Hash Table's average and worst search time?
Average search is O(1) when keys distribute well. Worst-case search is O(n) if many
keys collide into the same chain. The table stores n entries, so storage is O(n).

### 16. What does the Hash Table load factor mean?
It is the number of stored entries divided by the number of buckets. The
implementation resizes when the configured load-factor limit is exceeded and
rehashes existing entries.

### 17. Why use a custom Hash Table in this application?
It demonstrates collision handling and expected constant-time ID lookup, and it
indexes book and student IDs without replacing SQLite persistence.

### 18. What is a Binary Search Tree?
A BST stores keys so smaller keys lie in the left subtree and larger keys in the
right subtree. This implementation is unbalanced and compares string keys
case-insensitively.

### 19. What is the average and worst search time for a BST?
For a reasonably balanced tree, average search is O(log n). A skewed tree can have
height n, making search O(n). The ordinary BST does not self-balance.

### 20. How does BST deletion work when a node has two children?
The node is replaced with its inorder successor, which is the smallest key in its
right subtree; then that successor node is removed.

### 21. What are inorder, preorder, and postorder traversals?
Inorder visits left, node, right; preorder visits node, left, right; postorder
visits left, right, node. For a BST, inorder traversal returns keys in sorted order.

### 22. How does the application handle duplicate book titles in the title index?
The BST key remains the normalized title, and its value is a list of all matching
book records. This preserves the standard BST's unique-key behavior while allowing
the search page to show every matching record.

### 23. What is Merge Sort?
Merge Sort recursively splits a sequence, sorts each half, and merges the halves
back in order. It runs in O(n log n) time and uses O(n) auxiliary space.

### 24. Why is Merge Sort stable?
During merging, equal-key items are taken from the left half first. Since the left
half appeared earlier in the original sequence, equal-key items retain their
original relative order.

### 25. Where is Merge Sort used?
It sorts book records for catalogue presentation and sorts a copy of the selected
search field before Binary Search.

### 26. What is a Max Heap?
A Max Heap is a complete binary tree stored in an array where each parent has
priority at least as high as its children. The root is the maximum.

### 27. What is the complexity of heap insertion and extraction?
Both are O(log n) worst case because an item may move along the heap height. A
maximum peek is O(1), and bottom-up heap construction is O(n).

### 28. How does heap insertion work?
The item is appended to the array, then sifted upward while it has greater priority
than its parent.

### 29. How does extraction of the maximum work?
The root is saved, the final array item is moved to the root, and that item is
sifted downward to restore the heap property.

### 30. How is the Max Heap used in the project?
The report service builds a heap keyed by book lifetime checkout count and extracts
the most-borrowed books for dashboard and report rankings.

### 31. How does Linear Search work?
It checks each record in sequence and stops at the first match. It works on
unsorted input, has O(1) best-case time, O(n) average/worst time, and O(1) auxiliary
space.

### 32. How does Binary Search reduce work?
It compares the middle element and discards half of the remaining sorted interval
each iteration. It has O(log n) average/worst time and O(1) auxiliary space.

### 33. Why must Binary Search receive sorted input?
Its decision to discard the left or right half depends on sorted ordering. On
unsorted input, the discarded half may contain the target and the result can be
incorrect.

### 34. How does the application make Binary Search safe for catalogue searches?
It sorts a copy of the book list with the custom Merge Sort implementation using
the same normalized field key that Binary Search uses.

### 35. How are search comparison counts defined?
Linear Search counts one key equality test for each item examined. Binary Search
counts the equality test at every midpoint and also counts an ordering comparison
whenever that midpoint is not equal to the target. It reports midpoint probes
separately so loop iterations are not confused with primitive key comparisons.

## Testing and Security

### 36. How do you keep tests from modifying the user's database?
Tests use pytest's `tmp_path` fixture to create a separate SQLite database for each
test or fixture.

### 37. How do the tests verify transaction rollback?
They install temporary SQLite triggers that abort a transaction insert or update.
The test then verifies that copy counts and transaction/reservation statuses remain
unchanged.

### 38. What is CSV formula injection and how is it mitigated?
Spreadsheet software may interpret text beginning with `=`, `+`, `-`, or `@` as a
formula. CSV export prefixes such values (including BOM/whitespace-prefixed
variants) with an apostrophe.

### 39. Do benchmark results prove that one algorithm is always faster?
No. The benchmark uses the same deterministic dataset and target for the search
comparison, performs repeated `time.perf_counter()` trials, and reports averages.
Binary Search's lookup time excludes sorting; Merge Sort preparation is timed
separately. Hardware, interpreter overhead, and inputs affect measured runtimes.
Complexity analysis is theoretical; measurements are illustrative.

### 40. Why use a temporary heap or tree in the visualizer?
The visualizer lets a student demonstrate algorithm operations without changing
library records. Temporary examples are held in Streamlit session state and are
not written to SQLite.

### 41. What are important limitations and possible future improvements?
The BST can skew, the application is a local single-admin system, and reservations
do not send notifications or automatically allocate copies. Future improvements
could include role-based users, migrations, backup support, fine-payment tracking,
and multi-branch inventory. Fines are assessed and recorded, but the application
does not record payments.
