from db import get_conn


def list_todos(user_id: int):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, title, done, created_at FROM todos "
                "WHERE user_id = %s ORDER BY done ASC, created_at DESC",
                (user_id,),
            )
            return cur.fetchall()


def add_todo(user_id: int, title: str):
    title = title.strip()
    if not title:
        return
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO todos (user_id, title) VALUES (%s, %s)",
                (user_id, title),
            )


def set_done(user_id: int, todo_id: int, done: bool):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE todos SET done = %s WHERE id = %s AND user_id = %s",
                (done, todo_id, user_id),
            )


def delete_todo(user_id: int, todo_id: int):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "DELETE FROM todos WHERE id = %s AND user_id = %s",
                (todo_id, user_id),
            )
