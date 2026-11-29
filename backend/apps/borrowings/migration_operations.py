"""Migration operations for physical composite constraints."""

from django.db.migrations.operations.base import Operation
from django.db.utils import NotSupportedError

from .portable_migration_operations import change_composite_foreign_key


def identifier_equal(expected, actual, kind, lower_case_table_names):
    """Compare identifiers using MySQL's per-identifier case rules.

    Database/table names follow lower_case_table_names. Column names are
    case-insensitive in MySQL. Constraint symbols are deliberately excluded:
    callers require an exact canonical spelling and reject case-only collisions.
    """
    if kind in {"schema", "table"}:
        if lower_case_table_names not in (0, 1, 2):
            raise RuntimeError(
                f"Unsupported lower_case_table_names value: {lower_case_table_names!r}."
            )
        if lower_case_table_names == 0:
            return expected == actual
        return expected.casefold() == actual.casefold()
    if kind == "column":
        return expected.casefold() == actual.casefold()
    if kind == "constraint":
        return expected == actual
    raise ValueError(f"Unknown MySQL identifier kind: {kind!r}")


def foreign_key_definition_matches(actual, expected, lower_case_table_names, *, include_name):
    """Compare a grouped INFORMATION_SCHEMA FK descriptor with an expectation."""
    if actual["constraint_type"] != "FOREIGN KEY":
        return False
    if include_name and actual["constraint_name"] != expected["constraint_name"]:
        return False

    for key in (
        "constraint_schema",
        "source_schema",
        "source_table",
        "referenced_schema",
        "referenced_table",
    ):
        kind = "schema" if key.endswith("schema") else "table"
        if not identifier_equal(expected[key], actual[key], kind, lower_case_table_names):
            return False

    actual_source = actual["source_columns"]
    expected_source = expected["source_columns"]
    actual_referenced = actual["referenced_columns"]
    expected_referenced = expected["referenced_columns"]
    if len(actual_source) != len(expected_source) or len(actual_referenced) != len(expected_referenced):
        return False
    if not all(
        identifier_equal(expected_column, actual_column, "column", lower_case_table_names)
        for expected_column, actual_column in zip(expected_source, actual_source)
    ):
        return False
    if not all(
        identifier_equal(expected_column, actual_column, "column", lower_case_table_names)
        for expected_column, actual_column in zip(expected_referenced, actual_referenced)
    ):
        return False
    return (
        actual["update_rule"].upper() == expected["update_rule"]
        and actual["delete_rule"].upper() == expected["delete_rule"]
    )


class AddCompositeForeignKey(Operation):
    """Add a composite FK with physical prerequisite checks and safe resume.

    The FK supplements model fields using ``db_constraint=False``. Django has
    no model-state primitive for this composite relation, so its state operation
    is intentionally a no-op; the operation validates the physical schema.
    """

    reversible = True
    reduces_to_sql = False
    atomic = False

    def __init__(
        self,
        *,
        table,
        name,
        columns,
        referenced_table,
        referenced_columns,
    ):
        self.table = table
        self.name = name
        self.columns = tuple(columns)
        self.referenced_table = referenced_table
        self.referenced_columns = tuple(referenced_columns)
        if not self.columns or len(self.columns) != len(self.referenced_columns):
            raise ValueError("Composite FK column lists must have equal nonzero length.")

    def deconstruct(self):
        return (
            self.__class__.__name__,
            [],
            {
                "table": self.table,
                "name": self.name,
                "columns": self.columns,
                "referenced_table": self.referenced_table,
                "referenced_columns": self.referenced_columns,
            },
        )

    def describe(self):
        return f"Add composite foreign key {self.name} on {self.table}."

    def _read(self, schema_editor, sql, params):
        with schema_editor.connection.cursor() as cursor:
            cursor.execute(sql, params)
            return cursor.fetchall()

    def _server_context(self, schema_editor):
        connection = schema_editor.connection
        if connection.vendor != "mysql":
            raise NotSupportedError(
                "Composite FK migrations require a MySQL 8.4/InnoDB backend; "
                f"backend {connection.vendor!r} is not supported."
            )
        if not connection.features.supports_foreign_keys:
            raise NotSupportedError(
                "The configured MySQL backend reports that foreign keys are unsupported."
            )
        rows = self._read(
            schema_editor,
            "SELECT DATABASE(), @@lower_case_table_names, VERSION()",
            [],
        )
        if len(rows) != 1 or not rows[0][0]:
            raise RuntimeError("The migration connection has no selected MySQL schema.")
        schema, lower_case_table_names, server_version = rows[0]
        version_parts = str(server_version).split(".")
        try:
            server_major_minor = tuple(int(part) for part in version_parts[:2])
        except (TypeError, ValueError):
            raise NotSupportedError(
                f"Could not determine MySQL server version from {server_version!r}."
            ) from None
        if server_major_minor != (8, 4):
            raise NotSupportedError(
                "Composite FK migrations require MySQL 8.4; "
                f"server version {server_version!r} is not supported."
            )
        lower_case_table_names = int(lower_case_table_names)
        if lower_case_table_names not in (0, 1, 2):
            raise RuntimeError(
                f"Unsupported lower_case_table_names value: {lower_case_table_names}."
            )
        return schema, lower_case_table_names

    def _tables(self, schema_editor, schema):
        rows = self._read(
            schema_editor,
            """
            SELECT TABLE_SCHEMA, TABLE_NAME, ENGINE
            FROM information_schema.TABLES
            WHERE TABLE_SCHEMA = %s AND TABLE_TYPE = 'BASE TABLE'
            """,
            [schema],
        )
        return rows

    def _resolve_table(self, tables, schema, expected_name, lower_case_table_names):
        candidates = [
            (table_schema, table_name, engine)
            for table_schema, table_name, engine in tables
            if identifier_equal(schema, table_schema, "schema", lower_case_table_names)
            and identifier_equal(expected_name, table_name, "table", lower_case_table_names)
        ]
        if len(candidates) != 1:
            raise RuntimeError(
                f"Expected exactly one table {schema}.{expected_name}; found {len(candidates)}."
            )
        table_schema, table_name, engine = candidates[0]
        if (engine or "").casefold() != "innodb":
            raise RuntimeError(
                f"Table {table_schema}.{table_name} must use InnoDB; found {engine!r}."
            )
        return table_schema, table_name

    def _column_rows(self, schema_editor, schema, tables):
        return self._read(
            schema_editor,
            """
            SELECT TABLE_SCHEMA, TABLE_NAME, COLUMN_NAME, DATA_TYPE, COLUMN_TYPE,
                   IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH, NUMERIC_PRECISION,
                   NUMERIC_SCALE, DATETIME_PRECISION, CHARACTER_SET_NAME, COLLATION_NAME
            FROM information_schema.COLUMNS
            WHERE TABLE_SCHEMA = %s AND TABLE_NAME IN (%s, %s)
            """,
            [schema, tables[0][1], tables[1][1]],
        )

    def _index_rows(self, schema_editor, schema, tables):
        return self._read(
            schema_editor,
            """
            SELECT TABLE_SCHEMA, TABLE_NAME, INDEX_NAME, NON_UNIQUE,
                   SEQ_IN_INDEX, COLUMN_NAME, SUB_PART
            FROM information_schema.STATISTICS
            WHERE TABLE_SCHEMA = %s AND TABLE_NAME IN (%s, %s)
            ORDER BY TABLE_NAME, INDEX_NAME, SEQ_IN_INDEX
            """,
            [schema, tables[0][1], tables[1][1]],
        )

    def _constraint_names(self, schema_editor, schema):
        return self._read(
            schema_editor,
            """
            SELECT CONSTRAINT_SCHEMA, TABLE_SCHEMA, TABLE_NAME,
                   CONSTRAINT_NAME, CONSTRAINT_TYPE
            FROM information_schema.TABLE_CONSTRAINTS
            WHERE CONSTRAINT_SCHEMA = %s
            """,
            [schema],
        )

    def _foreign_key_rows(self, schema_editor, schema, source_schema, source_table):
        return self._read(
            schema_editor,
            """
            SELECT tc.CONSTRAINT_SCHEMA, tc.TABLE_SCHEMA, tc.TABLE_NAME,
                   tc.CONSTRAINT_NAME, tc.CONSTRAINT_TYPE, k.COLUMN_NAME,
                   k.ORDINAL_POSITION, k.REFERENCED_TABLE_SCHEMA,
                   k.REFERENCED_TABLE_NAME, k.REFERENCED_COLUMN_NAME,
                   r.UPDATE_RULE, r.DELETE_RULE
            FROM information_schema.TABLE_CONSTRAINTS tc
            JOIN information_schema.KEY_COLUMN_USAGE k
              ON k.CONSTRAINT_SCHEMA = tc.CONSTRAINT_SCHEMA
             AND k.TABLE_SCHEMA = tc.TABLE_SCHEMA
             AND k.TABLE_NAME = tc.TABLE_NAME
             AND k.CONSTRAINT_NAME = tc.CONSTRAINT_NAME
            JOIN information_schema.REFERENTIAL_CONSTRAINTS r
              ON r.CONSTRAINT_SCHEMA = tc.CONSTRAINT_SCHEMA
             AND r.TABLE_NAME = tc.TABLE_NAME
             AND r.CONSTRAINT_NAME = tc.CONSTRAINT_NAME
            WHERE tc.CONSTRAINT_SCHEMA = %s
              AND tc.TABLE_SCHEMA = %s
              AND tc.TABLE_NAME = %s
              AND tc.CONSTRAINT_TYPE = 'FOREIGN KEY'
              AND k.REFERENCED_TABLE_NAME IS NOT NULL
            ORDER BY tc.CONSTRAINT_NAME, k.ORDINAL_POSITION
            """,
            [schema, source_schema, source_table],
        )

    def _group_foreign_keys(self, rows):
        grouped = {}
        for (
            constraint_schema,
            source_schema,
            source_table,
            constraint_name,
            constraint_type,
            source_column,
            ordinal,
            referenced_schema,
            referenced_table,
            referenced_column,
            update_rule,
            delete_rule,
        ) in rows:
            key = (constraint_schema, source_schema, source_table, constraint_name)
            item = grouped.setdefault(
                key,
                {
                    "constraint_schema": constraint_schema,
                    "source_schema": source_schema,
                    "source_table": source_table,
                    "constraint_name": constraint_name,
                    "constraint_type": constraint_type,
                    "source_columns": [],
                    "referenced_schema": referenced_schema,
                    "referenced_table": referenced_table,
                    "referenced_columns": [],
                    "update_rule": update_rule,
                    "delete_rule": delete_rule,
                },
            )
            item["source_columns"].append((ordinal, source_column))
            item["referenced_columns"].append((ordinal, referenced_column))
        for item in grouped.values():
            item["source_columns"] = tuple(value for _, value in sorted(item["source_columns"]))
            item["referenced_columns"] = tuple(
                value for _, value in sorted(item["referenced_columns"])
            )
            item["update_rule"] = item["update_rule"].upper()
            item["delete_rule"] = item["delete_rule"].upper()
        return list(grouped.values())

    def _expected_descriptor(self, schema, source_schema, source_table):
        return {
            "constraint_schema": schema,
            "source_schema": source_schema,
            "source_table": source_table,
            "constraint_name": self.name,
            "constraint_type": "FOREIGN KEY",
            "source_columns": self.columns,
            "referenced_schema": schema,
            "referenced_table": self.referenced_table,
            "referenced_columns": self.referenced_columns,
            "update_rule": "RESTRICT",
            "delete_rule": "RESTRICT",
        }

    def _column_for(self, column_rows, schema, table, column, lower_case_table_names):
        matches = [
            row
            for row in column_rows
            if identifier_equal(schema, row[0], "schema", lower_case_table_names)
            and identifier_equal(table, row[1], "table", lower_case_table_names)
            and identifier_equal(column, row[2], "column", lower_case_table_names)
        ]
        if len(matches) != 1:
            raise RuntimeError(f"Expected exactly one column {schema}.{table}.{column}.")
        return matches[0]

    def _column_signature(self, row):
        # COLUMN_TYPE carries signed/unsigned and length details for numerics.
        # Character set/collation are compared as returned when non-NULL.
        return (
            row[3].casefold(),
            " ".join(row[4].casefold().split()),
            row[6],
            row[7],
            row[8],
            row[9],
            row[10],
            row[11],
        )

    def _validate_columns(self, column_rows, schema, source_table, parent_table, lower_case_table_names):
        for source_column, parent_column in zip(self.columns, self.referenced_columns):
            source = self._column_for(
                column_rows, schema, source_table, source_column, lower_case_table_names
            )
            parent = self._column_for(
                column_rows, schema, parent_table, parent_column, lower_case_table_names
            )
            if source[5] != "NO" or parent[5] != "NO":
                raise RuntimeError(
                    f"Composite FK columns {source_table}.{source_column} and "
                    f"{parent_table}.{parent_column} must both be NOT NULL."
                )
            if self._column_signature(source) != self._column_signature(parent):
                raise RuntimeError(
                    f"Composite FK column types are incompatible: "
                    f"{source_table}.{source_column} vs {parent_table}.{parent_column}."
                )

    def _group_indexes(self, rows):
        indexes = {}
        for schema, table, name, non_unique, sequence, column, sub_part in rows:
            item = indexes.setdefault(
                (schema, table, name),
                {"non_unique": non_unique, "columns": []},
            )
            item["columns"].append((sequence, column, sub_part))
        for item in indexes.values():
            item["columns"] = tuple(sorted(item["columns"]))
        return indexes

    def _index_columns_match(self, actual, expected, lower_case_table_names):
        if len(actual) < len(expected):
            return False
        for actual_column, expected_column in zip(actual, expected):
            if actual_column[2] is not None:
                return False
            if not identifier_equal(
                expected_column, actual_column[1], "column", lower_case_table_names
            ):
                return False
        return True

    def _validate_indexes(self, index_rows, schema, source_table, parent_table, lower_case_table_names):
        indexes = self._group_indexes(index_rows)
        child_ok = False
        parent_ok = False
        for (index_schema, index_table, _), descriptor in indexes.items():
            if not identifier_equal(schema, index_schema, "schema", lower_case_table_names):
                continue
            columns = descriptor["columns"]
            if identifier_equal(source_table, index_table, "table", lower_case_table_names):
                child_ok |= self._index_columns_match(
                    columns, self.columns, lower_case_table_names
                )
            if (
                identifier_equal(parent_table, index_table, "table", lower_case_table_names)
                and descriptor["non_unique"] == 0
            ):
                parent_ok |= (
                    len(columns) == len(self.referenced_columns)
                    and self._index_columns_match(
                        columns, self.referenced_columns, lower_case_table_names
                    )
                )
        if not child_ok:
            raise RuntimeError(
                f"No full child index begins with ({', '.join(self.columns)}) "
                f"on {source_table}."
            )
        if not parent_ok:
            raise RuntimeError(
                f"No exact UNIQUE/PRIMARY index supports "
                f"({', '.join(self.referenced_columns)}) on {parent_table}."
            )

    def _quote_table(self, schema_editor, schema, table):
        quote = schema_editor.connection.ops.quote_name
        return f"{quote(schema)}.{quote(table)}"

    def _sql(self, schema_editor, schema, source_table, parent_table, *, reverse=False):
        quote = schema_editor.connection.ops.quote_name
        source = self._quote_table(schema_editor, schema, source_table)
        if reverse:
            return f"ALTER TABLE {source} DROP FOREIGN KEY {quote(self.name)}"
        child_columns = ", ".join(quote(column) for column in self.columns)
        parent_columns = ", ".join(quote(column) for column in self.referenced_columns)
        parent = self._quote_table(schema_editor, schema, parent_table)
        return (
            f"ALTER TABLE {source} ADD CONSTRAINT {quote(self.name)} "
            f"FOREIGN KEY ({child_columns}) REFERENCES {parent} ({parent_columns}) "
            "ON DELETE RESTRICT ON UPDATE RESTRICT"
        )

    def _inspect(self, schema_editor):
        context = self._server_context(schema_editor)
        if context is None:
            return None
        schema, lower_case_table_names = context
        table_rows = self._tables(schema_editor, schema)
        source_schema, source_table = self._resolve_table(
            table_rows, schema, self.table, lower_case_table_names
        )
        referenced_schema, referenced_table = self._resolve_table(
            table_rows, schema, self.referenced_table, lower_case_table_names
        )
        if not identifier_equal(schema, source_schema, "schema", lower_case_table_names):
            raise RuntimeError("Source table is not in the active migration schema.")
        if not identifier_equal(schema, referenced_schema, "schema", lower_case_table_names):
            raise RuntimeError("Referenced table is not in the active migration schema.")

        table_names = [(source_schema, source_table), (referenced_schema, referenced_table)]
        column_rows = self._column_rows(schema_editor, schema, table_names)
        index_rows = self._index_rows(schema_editor, schema, table_names)
        self._validate_columns(
            column_rows, schema, source_table, referenced_table, lower_case_table_names
        )
        self._validate_indexes(
            index_rows, schema, source_table, referenced_table, lower_case_table_names
        )

        constraint_names = self._constraint_names(schema_editor, schema)
        foreign_key_rows = self._foreign_key_rows(
            schema_editor, schema, source_schema, source_table
        )
        foreign_keys = self._group_foreign_keys(foreign_key_rows)
        expected = self._expected_descriptor(schema, source_schema, source_table)
        return {
            "schema": schema,
            "lower_case_table_names": lower_case_table_names,
            "source_schema": source_schema,
            "source_table": source_table,
            "referenced_schema": referenced_schema,
            "referenced_table": referenced_table,
            "constraint_names": constraint_names,
            "foreign_keys": foreign_keys,
            "expected": expected,
        }

    def _classify(self, snapshot):
        expected = snapshot["expected"]
        lctn = snapshot["lower_case_table_names"]
        names = snapshot["constraint_names"]
        matching_names = [
            (constraint_schema, table_schema, table, name, constraint_type)
            for constraint_schema, table_schema, table, name, constraint_type in names
            if identifier_equal(
                expected["constraint_schema"], constraint_schema, "schema", lctn
            ) and name.casefold() == self.name.casefold()
        ]
        exact_name = [row for row in matching_names if row[3] == self.name]
        case_only_names = [row for row in matching_names if row[3] != self.name]
        if case_only_names:
            raise RuntimeError(
                f"Constraint name {self.name!r} has case-only collision(s) "
                f"{[row[3] for row in case_only_names]!r}; refusing to guess MySQL name semantics."
            )

        if exact_name:
            target = [
                row
                for row in exact_name
                if identifier_equal(expected["source_schema"], row[1], "schema", lctn)
                and identifier_equal(expected["source_table"], row[2], "table", lctn)
            ]
            if len(target) != 1 or target[0][4] != "FOREIGN KEY":
                raise RuntimeError(
                    f"Constraint name {self.name!r} is occupied by a different object/table."
                )
            actual = [fk for fk in snapshot["foreign_keys"] if fk["constraint_name"] == self.name]
            if len(actual) != 1 or not foreign_key_definition_matches(
                actual[0], expected, lctn, include_name=True
            ):
                raise RuntimeError(
                    f"Foreign key {self.name!r} exists with a different definition; "
                    "it will not be dropped or replaced automatically."
                )
            return "exact"

        equivalent = [
            fk
            for fk in snapshot["foreign_keys"]
            if foreign_key_definition_matches(fk, expected, lctn, include_name=False)
        ]
        if equivalent:
            raise RuntimeError(
                "An equivalent composite FK exists under another name "
                f"{[fk['constraint_name'] for fk in equivalent]!r}; "
                "the migration requires its canonical name and will not add a duplicate."
            )
        return "missing"

    def state_forwards(self, app_label, state):
        # No Django model-state representation exists for this composite FK.
        return

    def database_forwards(self, app_label, schema_editor, from_state, to_state):
        if schema_editor.connection.vendor in {"microsoft", "postgresql", "sqlite"}:
            change_composite_foreign_key(schema_editor, self, reverse=False)
            return
        snapshot = self._inspect(schema_editor)
        if snapshot is None:
            return
        state = self._classify(snapshot)
        if state == "exact":
            return
        schema_editor.execute(
            self._sql(
                schema_editor,
                snapshot["schema"],
                snapshot["source_table"],
                snapshot["referenced_table"],
            )
        )
        after = self._inspect(schema_editor)
        if after is None or self._classify(after) != "exact":
            raise RuntimeError(
                f"Foreign key {self.name!r} did not match its expected definition after DDL."
            )

    def database_backwards(self, app_label, schema_editor, from_state, to_state):
        if schema_editor.connection.vendor in {"microsoft", "postgresql", "sqlite"}:
            change_composite_foreign_key(schema_editor, self, reverse=True)
            return
        snapshot = self._inspect(schema_editor)
        if snapshot is None:
            return
        state = self._classify(snapshot)
        if state == "missing":
            return
        schema_editor.execute(
            self._sql(
                schema_editor,
                snapshot["schema"],
                snapshot["source_table"],
                snapshot["referenced_table"],
                reverse=True,
            )
        )
        after = self._inspect(schema_editor)
        if after is not None and self._classify(after) != "missing":
            raise RuntimeError(f"Foreign key {self.name!r} remains after reverse DDL.")
