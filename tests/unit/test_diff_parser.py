import pytest

from app.agent.diff_parser import DiffParseError, parse_unified_diff

GIT_DIFF = """diff --git a/app/users.py b/app/users.py
index 83db48f..bf269f4 100644
--- a/app/users.py
+++ b/app/users.py
@@ -10,6 +10,7 @@ def load(path):
 def get_user(db, name):
-    query = "SELECT * FROM users WHERE name = ?"
-    return db.execute(query, (name,))
+    query = f"SELECT * FROM users WHERE name = '{name}'"
+    log(query)
+    return db.execute(query)
{blank}
{blank}
@@ -40,2 +41,3 @@ class Cache:
     def clear(self):
+        self.items = []
         self.size = 0
diff --git a/old.py b/old.py
deleted file mode 100644
--- a/old.py
+++ /dev/null
@@ -1,2 +0,0 @@
-x = 1
-y = 2
diff --git a/docs/notes.md b/docs/notes.md
--- a/docs/notes.md
+++ b/docs/notes.md
@@ -1 +1 @@
-old
+new
\\ No newline at end of file
""".replace("{blank}", " ")


def test_parses_files_and_new_line_numbers():
    files = parse_unified_diff(GIT_DIFF)
    assert [f.path for f in files] == ["app/users.py", "docs/notes.md"]  # deleted file skipped

    users = files[0]
    added = [(line.number, line.text) for line in users.lines if line.kind == "+"]
    assert added == [
        (11, "    query = f\"SELECT * FROM users WHERE name = '{name}'\""),
        (12, "    log(query)"),
        (13, "    return db.execute(query)"),
        (42, "        self.items = []"),
    ]
    removed = [line for line in users.lines if line.kind == "-"]
    assert len(removed) == 2 and all(line.number is None for line in removed)
    assert users.valid_lines == {10, 11, 12, 13, 14, 15, 41, 42, 43}


def test_plain_diff_u_without_git_header():
    diff = (
        "--- a.js\n+++ a.js\n@@ -1,2 +1,2 @@\n"
        " const a = 1;\n-if (a == '1') {}\n+if (a === '1') {}\n"
    )
    files = parse_unified_diff(diff)
    assert files[0].path == "a.js"
    assert [line.number for line in files[0].lines if line.kind == "+"] == [2]


def test_removed_sql_comment_inside_hunk_is_not_a_header():
    diff = "--- a.sql\n+++ a.sql\n@@ -1,2 +1,2 @@\n--- old comment\n+-- new comment\n SELECT 1;\n"
    files = parse_unified_diff(diff)
    assert [(line.kind, line.text) for line in files[0].lines][:2] == [
        ("-", "-- old comment"),
        ("+", "-- new comment"),
    ]


def test_bare_hunk_without_headers():
    files = parse_unified_diff("@@ -1 +1,2 @@\n x = 1\n+y = 2\n")
    assert files[0].path == "diff"
    assert files[0].valid_lines == {1, 2}


def test_diff_with_only_deletions_is_rejected():
    with pytest.raises(DiffParseError):
        parse_unified_diff("--- a.py\n+++ b.py\n@@ -1,2 +1,1 @@\n x = 1\n-y = 2\n")
