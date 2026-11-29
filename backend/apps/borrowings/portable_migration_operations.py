from django.db import transaction


def change_composite_foreign_key(schema_editor, operation, *, reverse):
    connection = schema_editor.connection
    quote = schema_editor.quote_name
    columns = ", ".join(map(quote, operation.columns))
    target_columns = ", ".join(map(quote, operation.referenced_columns))
    constraint = (
        f"CONSTRAINT {quote(operation.name)} FOREIGN KEY ({columns}) "
        f"REFERENCES {quote(operation.referenced_table)} ({target_columns})"
    )
    with transaction.atomic(using=connection.alias), connection.cursor() as cursor:
        if connection.vendor == "sqlite":
            _rebuild_sqlite_table(schema_editor, cursor, operation.table, constraint, reverse)
        elif connection.vendor == "postgresql":
            _change_postgresql_constraint(schema_editor, cursor, operation, constraint, reverse)
        else:
            _change_sql_server_constraint(schema_editor, cursor, operation, constraint, reverse)


def _change_postgresql_constraint(schema_editor, cursor, operation, constraint, reverse):
    quote = schema_editor.quote_name
    table = quote(operation.table)
    cursor.execute(
        """
        SELECT source_column.attname, target_column.attname
        FROM pg_catalog.pg_constraint AS fk
        CROSS JOIN LATERAL generate_subscripts(fk.conkey, 1) AS positions(pos)
        JOIN pg_catalog.pg_attribute AS source_column ON
            source_column.attrelid = fk.conrelid AND source_column.attnum = fk.conkey[positions.pos]
        JOIN pg_catalog.pg_attribute AS target_column ON
            target_column.attrelid = fk.confrelid AND target_column.attnum = fk.confkey[positions.pos]
        WHERE fk.conrelid = to_regclass(%s) AND fk.conname = %s
          AND fk.contype = 'f' AND fk.confrelid = to_regclass(%s)
          AND fk.convalidated AND NOT fk.condeferrable
          AND fk.confupdtype = 'a' AND fk.confdeltype = 'a' AND fk.confmatchtype = 's'
        ORDER BY positions.pos
        """,
        (operation.table, operation.name, operation.referenced_table),
    )
    actual = cursor.fetchall()
    if actual:
        if actual != list(zip(operation.columns, operation.referenced_columns)):
            raise RuntimeError(f"Foreign key {operation.name!r} has an unexpected definition.")
        if reverse:
            schema_editor.execute(f"ALTER TABLE {table} DROP CONSTRAINT {quote(operation.name)}")
        return

    cursor.execute(
        "SELECT 1 FROM pg_catalog.pg_constraint WHERE conrelid = to_regclass(%s) AND conname = %s",
        (operation.table, operation.name),
    )
    if cursor.fetchone():
        raise RuntimeError(f"Foreign key {operation.name!r} has an unexpected definition.")
    if not reverse:
        schema_editor.execute(f"ALTER TABLE {table} ADD {constraint}")


def _change_sql_server_constraint(schema_editor, cursor, operation, constraint, reverse):
    quote = schema_editor.quote_name
    table = quote(operation.table)
    cursor.execute(
        """
        SELECT COL_NAME(fkc.parent_object_id, fkc.parent_column_id),
               OBJECT_NAME(fkc.referenced_object_id),
               COL_NAME(fkc.referenced_object_id, fkc.referenced_column_id),
               fk.is_disabled, fk.is_not_trusted,
               fk.delete_referential_action, fk.update_referential_action
        FROM sys.foreign_keys AS fk
        JOIN sys.foreign_key_columns AS fkc ON fkc.constraint_object_id = fk.object_id
        WHERE fk.parent_object_id = OBJECT_ID(%s) AND fk.name = %s
        ORDER BY fkc.constraint_column_id
        """,
        (operation.table, operation.name),
    )
    actual = [tuple(row) for row in cursor.fetchall()]
    expected = [
        (source, operation.referenced_table, target, 0, 0, 0, 0)
        for source, target in zip(operation.columns, operation.referenced_columns)
    ]
    if actual and actual != expected:
        raise RuntimeError(f"Foreign key {operation.name!r} has an unexpected definition.")
    if reverse and actual:
        schema_editor.execute(f"ALTER TABLE {table} DROP CONSTRAINT {quote(operation.name)}")
    if not reverse and not actual:
        schema_editor.execute(f"ALTER TABLE {table} WITH CHECK ADD {constraint}")


def _rebuild_sqlite_table(schema_editor, cursor, table, constraint, reverse):
    # SQLite changes table-level foreign keys by rebuilding the table.
    # The SQLite schema editor suspends foreign key enforcement during migrations.
    quote = schema_editor.quote_name
    old_table = quote(table)
    temporary_table = quote(f"new__{table}")
    cursor.execute("SELECT sql FROM sqlite_master WHERE type = 'table' AND name = %s", (table,))
    create_sql = cursor.fetchone()[0]
    clause = f", {constraint}"
    if reverse:
        if clause not in create_sql:
            return
        create_sql = create_sql.replace(clause, "", 1)
    else:
        if clause in create_sql:
            return
        definition, closing, suffix = create_sql.rpartition(")")
        create_sql = definition + clause + closing + suffix
    _, opening, definition = create_sql.partition("(")

    cursor.execute(
        "SELECT sql FROM sqlite_master WHERE tbl_name = %s AND type IN ('index', 'trigger') "
        "AND sql IS NOT NULL",
        (table,),
    )
    dependent_sql = [sql for (sql,) in cursor.fetchall()]
    cursor.execute(f"PRAGMA table_info({old_table})")
    columns = ", ".join(quote(row[1]) for row in cursor.fetchall())
    cursor.execute("SELECT seq FROM sqlite_sequence WHERE name = %s", (table,))
    sequence = cursor.fetchone()

    cursor.execute(f"CREATE TABLE {temporary_table} {opening}{definition}")
    cursor.execute(f"INSERT INTO {temporary_table} ({columns}) SELECT {columns} FROM {old_table}")
    cursor.execute(f"DROP TABLE {old_table}")
    cursor.execute(f"ALTER TABLE {temporary_table} RENAME TO {old_table}")
    for sql in dependent_sql:
        cursor.execute(sql)
    if sequence is not None:
        cursor.execute("DELETE FROM sqlite_sequence WHERE name = %s", (table,))
        cursor.execute("INSERT INTO sqlite_sequence (name, seq) VALUES (%s, %s)", (table, sequence[0]))
    schema_editor.connection.check_constraints(table_names=[table])
