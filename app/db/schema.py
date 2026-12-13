SCHEMA_STATEMENTS = (
    """
    CREATE TABLE IF NOT EXISTS businesses (
        id integer PRIMARY KEY,
        name text NOT NULL,
        description text NOT NULL DEFAULT '',
        address text NOT NULL DEFAULT '',
        phone text NOT NULL DEFAULT '',
        website text NOT NULL DEFAULT '',
        working_hours text NOT NULL DEFAULT '',
        updated_at timestamptz NOT NULL DEFAULT now()
    )
    """,
    """
    INSERT INTO businesses (id, name, description)
    VALUES (1, 'Моя визитка', 'Расскажите клиентам о вашем бизнесе.')
    ON CONFLICT (id) DO NOTHING
    """,
    """
    CREATE TABLE IF NOT EXISTS services (
        id bigserial PRIMARY KEY,
        title text NOT NULL,
        price text NOT NULL DEFAULT '',
        description text NOT NULL DEFAULT '',
        sort_order integer NOT NULL DEFAULT 0,
        created_at timestamptz NOT NULL DEFAULT now()
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS leads (
        id bigserial PRIMARY KEY,
        chat_id bigint NOT NULL,
        user_id bigint,
        name text NOT NULL,
        contact text NOT NULL,
        question text NOT NULL,
        status text NOT NULL DEFAULT 'new',
        created_at timestamptz NOT NULL DEFAULT now()
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS dialog_states (
        chat_id bigint PRIMARY KEY,
        state text NOT NULL,
        payload jsonb NOT NULL DEFAULT '{}'::jsonb,
        updated_at timestamptz NOT NULL DEFAULT now()
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS max_updates (
        id bigserial PRIMARY KEY,
        update_type text NOT NULL,
        event_timestamp bigint,
        chat_id bigint,
        user_id bigint,
        message_id text,
        message_text text,
        payload jsonb NOT NULL,
        received_at timestamptz NOT NULL DEFAULT now(),
        CONSTRAINT max_updates_event_key
            UNIQUE NULLS NOT DISTINCT (update_type, event_timestamp, chat_id, message_id)
    )
    """,
)

INSERT_SQL = """
INSERT INTO max_updates (
    update_type,
    event_timestamp,
    chat_id,
    user_id,
    message_id,
    message_text,
    payload
) VALUES ($1, $2, $3, $4, $5, $6, $7::jsonb)
ON CONFLICT DO NOTHING
"""
