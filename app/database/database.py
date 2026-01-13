import sqlite3
import json
from typing import Any
from contextlib import contextmanager

from app.api.schemas.shipment import ShipmentCreate, ShipmentUpdate

class Database:

    def connect_to_db(self):
        # Connect to the SQLite database
        self.conn = sqlite3.connect("sqlite.db", check_same_thread=False)
        self.cur = self.conn.cursor()
        print("Connected to the database successfully.")

    def create_table(self):
        # Create a table if it does not exist
        self.cur.execute("CREATE TABLE IF NOT EXISTS shipment (id INTEGER PRIMARY KEY, content TEXT, weight REAL, status TEXT)")
        self.conn.commit()


    def drop_table(self):
        # Drop the table if it exists
        self.connect_to_db()
        print("Dropping tables")
        self.cur.execute("DROP SCHEMA public CASCADE")
        self.conn.commit()
        self.close()


    def set_shipment(self):
        # Insert a new shipment into the table

        with open("shipments.json", "r") as f:
         shipments = json.load(f)

        for shipment in shipments:
            self.cur.execute(
                "INSERT INTO shipment (id, content, weight, status) VALUES (?, ?, ?, ?)",
                (shipment["id"], shipment["content"], shipment["weight"], shipment["status"])
            )

        # Commit the changes
        self.conn.commit()


    def update_shipment(self, id: int, shipment: ShipmentUpdate) -> dict[str, Any] | None:
        # Update an existing shipment
        self.cur.execute(
            "UPDATE shipment SET status = :status WHERE id = :id",
            {
                "id": id,
                **shipment.model_dump()
            }
        )

        id_lastrow = self.cur.lastrowid

        print(f"Last row ID: {id_lastrow}")
        self.conn.commit()

        return self.get_shipment(id)

    def create_shipment(self, shipment: ShipmentCreate) -> int:
        # Create a new ID
        self.cur.execute("SELECT MAX(id) FROM shipment")
        result = self.cur.fetchone()

        new_id = (result[0] + 1) if result[0] is not None else 1
        # Create a new shipment entry
        self.cur.execute(
            "INSERT INTO shipment (id, content, weight, status) VALUES (:id, :content, :weight, :status)",
            {
                "id": new_id,
                **shipment.model_dump(),
                "status": "placed" 
            }
        )
        self.conn.commit()

        return new_id
    
    def get_shipment(self, shipment_id: int) -> dict[str, Any] | None:
        # Retrieve a shipment by its ID
        self.conn
        self.cur.execute("SELECT * FROM shipment WHERE id = ?", (shipment_id,))
        shipment = self.cur.fetchone()
        if shipment:
            return {
                "id": shipment[0],
                "content": shipment[1],
                "weight": shipment[2],
                "status": shipment[3]
            }
        return None
    
    def delete_shipment(self, shipment_id: int) -> int:
        # Delete a shipment by its ID
        self.cur.execute("DELETE FROM shipment WHERE id = ?", (shipment_id,))
        filas_afectadas = self.cur.rowcount
        self.conn.commit()

        return filas_afectadas

    def close(self):
        # Close the connection
        print("Closing the database connection.")
        self.conn.close()

    # def __enter__(self):
    #     self.connect_to_db()
    #     self.create_table()
    #     return self
    
    # def __exit__(self, *arg):
    #     self.close()

@contextmanager
def manage_db():
    db = Database()
    print("Starting database management context.")
    db.connect_to_db()
    db.create_table()

    yield db

    print("Ending database management context.")
    # Dispose
    db.close()
    
# Usage
with manage_db() as db:
    pass