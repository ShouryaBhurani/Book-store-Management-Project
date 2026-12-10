from datetime import date
import mysql.connector
import pandas as pd

# -------------------- DATABASE CONNECTION --------------------

def get_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        passwd="root",
        database="bookstore"
    )

# -------------------- UTILITIES --------------------

def fetch_dataframe(cursor, query, params=None, columns=None):
    cursor.execute(query, params or ())
    data = cursor.fetchall()
    df = pd.DataFrame(data, columns=columns)
    if not df.empty:
        df.index += 1
    return df

def input_int(prompt):
    while True:
        try:
            return int(input(prompt))
        except ValueError:
            print("❌ Please enter a valid number")

# -------------------- FEATURES --------------------

def search_books(cursor):
    keys = {
        1: ("Book ID", "book_id"),
        2: ("Book Name", "book_name"),
        3: ("Author", "author"),
        4: ("Publisher", "publisher"),
        5: ("MRP", "sprice")
    }

    for k, v in keys.items():
        print(f"{k}. {v[0]}")

    choice = input_int("Search by (S.No): ")
    keyword = input("Enter keyword: ")

    column = keys[choice][1]

    query = f"""
        SELECT book_id, book_name, author, publisher, stock,
               cprice, sprice, profit
        FROM books
        WHERE {column} LIKE %s
    """

    df = fetch_dataframe(
        cursor,
        query,
        (f"%{keyword}%",),
        ["Book ID", "Book Name", "Author", "Publisher",
         "Stock", "Cost Price", "Selling Price", "Profit"]
    )

    print(df if not df.empty else "No results found")

# -------------------------------------------------

def generate_invoice(cursor, db):
    cname = input("Customer name: ")
    nob = input_int("No. of distinct books: ")
    today = str(date.today())

    items = []

    for _ in range(nob):
        bid = input_int("Book ID: ")
        qnt = input_int("Quantity: ")

        cursor.execute(
            "SELECT book_name, sprice, stock FROM books WHERE book_id=%s",
            (bid,)
        )
        book = cursor.fetchone()

        if not book:
            print("❌ Invalid book ID")
            continue

        bname, price, stock = book
        if qnt > stock:
            print("❌ Not enough stock")
            continue

        new_stock = stock - qnt
        cursor.execute(
            "UPDATE books SET stock=%s WHERE book_id=%s",
            (new_stock, bid)
        )

        total = price * qnt
        items.append((bname, price, qnt, total))

        cursor.execute("SELECT IFNULL(MAX(order_id),0)+1 FROM table_1")
        oid = cursor.fetchone()[0]

        cursor.execute(
            """INSERT INTO table_1
               VALUES (%s,%s,%s,%s,%s,%s,%s,%s)""",
            (today, cname, bid, bname, price, qnt, total, oid)
        )

    db.commit()

    df = pd.DataFrame(items, columns=["Item", "MRP", "Quantity", "Total"])
    df.index += 1
    print(df)
    print(f"\nGrand Total: {df['Total'].sum()}")

# -------------------------------------------------

def return_book(cursor, db):
    cname = input("Customer name: ")
    bid = input_int("Book ID: ")
    qnt = input_int("Quantity: ")

    cursor.execute(
        "SELECT book_name, sprice, stock FROM books WHERE book_id=%s",
        (bid,)
    )
    book = cursor.fetchone()

    if not book:
        print("❌ Invalid book ID")
        return

    bname, price, stock = book
    cursor.execute(
        "UPDATE books SET stock=%s WHERE book_id=%s",
        (stock + qnt, bid)
    )

    refund = -(price * qnt)
    today = str(date.today())

    cursor.execute("SELECT IFNULL(MAX(order_id),0)+1 FROM table_1")
    oid = cursor.fetchone()[0]

    cursor.execute(
        """INSERT INTO table_1
           VALUES (%s,%s,%s,%s,%s,%s,%s,%s)""",
        (today, cname, bid, bname, price, qnt, refund, oid)
    )

    db.commit()
    print(f"Refund Amount: {-refund}")

# -------------------------------------------------

def inventory(cursor):
    df = fetch_dataframe(
        cursor,
        """
        SELECT book_id, book_name, author, publisher, stock,
               cprice, sprice, profit
        FROM books
        """,
        columns=[
            "Book ID", "Book Name", "Author", "Publisher",
            "Stock", "Cost Price", "Selling Price", "Profit"
        ]
    )
    print(df)

# -------------------------------------------------

def accounts(cursor):
    print("1. Transaction History")
    print("2. Net profit per day")
    print("3. Net profit per month")
    choice = input_int("Choice: ")

    if choice == 1:
        d = input("Enter date (YYYY-MM-DD): ")
        df = fetch_dataframe(
            cursor,
            "SELECT * FROM table_1 WHERE DATE(order_date)=%s",
            (d,),
            ["Date", "Customer", "Book ID", "Book Name",
             "MRP", "Qty", "Total", "Order ID"]
        )
        print(df)

    elif choice == 2:
        d = input("Enter date (YYYY-MM-DD): ")
        cursor.execute(
            "SELECT SUM(total) FROM table_1 WHERE DATE(order_date)=%s",
            (d,)
        )
        print("Net Profit:", cursor.fetchone()[0])

    elif choice == 3:
        m = input_int("Month (1-12): ")
        cursor.execute(
            "SELECT SUM(total) FROM table_1 WHERE MONTH(order_date)=%s",
            (m,)
        )
        print("Net Profit:", cursor.fetchone()[0])

# -------------------------------------------------

def add_product(cursor, db):
    cursor.execute("SELECT IFNULL(MAX(book_id),0)+1 FROM books")
    bid = cursor.fetchone()[0]

    data = (
        bid,
        input("Book name: "),
        input("Author: "),
        input("Publisher: "),
        input_int("Stock: "),
        input_int("Cost price: "),
        input_int("Selling price: ")
    )

    profit = data[6] - data[5]

    cursor.execute(
        "INSERT INTO books VALUES (%s,%s,%s,%s,%s,%s,%s,%s)",
        (*data, profit)
    )
    db.commit()
    print("✅ Product added")

# -------------------------------------------------

def delete_product(cursor, db):
    bid = input_int("Book ID: ")
    cursor.execute("DELETE FROM books WHERE book_id=%s", (bid,))
    db.commit()
    print("🗑️ Product deleted")

# -------------------- MAIN LOOP --------------------

def main():
    db = get_connection()
    cursor = db.cursor()

    print("📚 Welcome to Book Store Management")

    while True:
        print("""
1. Search
2. Generate Invoice
3. Return Book
4. Inventory
5. Accounts
6. New Product
7. Delete Product
8. Exit
""")

        choice = input_int("Enter choice: ")

        if choice == 1: search_books(cursor)
        elif choice == 2: generate_invoice(cursor, db)
        elif choice == 3: return_book(cursor, db)
        elif choice == 4: inventory(cursor)
        elif choice == 5: accounts(cursor)
        elif choice == 6: add_product(cursor, db)
        elif choice == 7: delete_product(cursor, db)
        elif choice == 8:
            print("👋 Goodbye!")
            break
        else:
            print("❌ Invalid choice")

    cursor.close()
    db.close()

# -------------------- RUN --------------------

if __name__ == "__main__":
    main()
