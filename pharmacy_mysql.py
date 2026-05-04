import ttkbootstrap as tb
from ttkbootstrap.constants import *
from tkinter import messagebox
import mysql.connector
import webbrowser
from reportlab.pdfgen import canvas
import datetime

# ===== DATABASE =====
db = mysql.connector.connect(
    host="localhost",
    user="root",
    password="root",
    database="pharmacy"
)
cursor = db.cursor()

# ===== APP =====
app = tb.Window(themename="flatly")
app.title("💊 Pharmacy Management System")
app.geometry("1100x650")

# ===== SIDEBAR =====
sidebar = tb.Frame(app, bootstyle="dark")
sidebar.pack(side=LEFT, fill=Y)

content = tb.Frame(app)
content.pack(side=RIGHT, expand=True, fill=BOTH)

tb.Label(sidebar, text="💊 Pharmacy", font=("Arial", 18, "bold"), bootstyle="inverse-dark").pack(pady=20)

pages = {}

def show_page(name):
    for p in pages.values():
        p.pack_forget()
    pages[name].pack(fill=BOTH, expand=True)

# ===== DASHBOARD =====
dashboard = tb.Frame(content)
pages["dashboard"] = dashboard

tb.Label(dashboard, text="Dashboard", font=("Arial", 24, "bold")).pack(pady=20)
tb.Label(dashboard, text="Welcome! Use menu to manage pharmacy").pack()

# ===== ADD MEDICINE =====
add_page = tb.Frame(content)
pages["add"] = add_page

tb.Label(add_page, text="Add Medicine", font=("Arial", 20, "bold")).pack(pady=10)

form = tb.Frame(add_page)
form.pack(pady=20)

name = tb.StringVar()
price = tb.StringVar()
stock = tb.StringVar()

tb.Label(form, text="Medicine Name").grid(row=0, column=0, padx=10, pady=10)
tb.Entry(form, textvariable=name).grid(row=0, column=1)

tb.Label(form, text="Price (₹)").grid(row=1, column=0, padx=10, pady=10)
tb.Entry(form, textvariable=price).grid(row=1, column=1)

tb.Label(form, text="Stock").grid(row=2, column=0, padx=10, pady=10)
tb.Entry(form, textvariable=stock).grid(row=2, column=1)

def add_medicine():
    if not name.get() or not price.get() or not stock.get():
        messagebox.showerror("Error", "Fill all fields")
        return

    cursor.execute("INSERT INTO medicines (name, price, stock) VALUES (%s,%s,%s)",
                   (name.get(), price.get(), stock.get()))
    db.commit()
    messagebox.showinfo("Success", "Medicine Added")
    load_data()
    load_medicine_names()

tb.Button(add_page, text="Save Medicine", bootstyle="success", command=add_medicine).pack(pady=10)

# ===== MANAGE =====
manage_page = tb.Frame(content)
pages["manage"] = manage_page

tb.Label(manage_page, text="Manage Medicines", font=("Arial", 20, "bold")).pack(pady=10)

table_frame = tb.Frame(manage_page)
table_frame.pack(fill=BOTH, expand=True, padx=20, pady=10)

columns = ("ID", "Name", "Price", "Stock")
tree = tb.Treeview(table_frame, columns=columns, show="headings")

for col in columns:
    tree.heading(col, text=col)
    tree.column(col, anchor="center")

tree.pack(fill=BOTH, expand=True)

def load_data():
    for row in tree.get_children():
        tree.delete(row)
    cursor.execute("SELECT * FROM medicines")
    for row in cursor.fetchall():
        tree.insert("", END, values=row)

def delete_medicine():
    try:
        selected = tree.item(tree.selection())["values"]
        cursor.execute("DELETE FROM medicines WHERE id=%s", (selected[0],))
        db.commit()
        load_data()
    except:
        messagebox.showerror("Error", "Select row")

btn_frame = tb.Frame(manage_page)
btn_frame.pack(pady=10)

tb.Button(btn_frame, text="Refresh", command=load_data).grid(row=0, column=0, padx=10)
tb.Button(btn_frame, text="Delete", bootstyle="danger", command=delete_medicine).grid(row=0, column=1)

# ===== BILLING =====
billing_page = tb.Frame(content)
pages["billing"] = billing_page

tb.Label(billing_page, text="Billing System", font=("Arial", 20, "bold")).pack(pady=10)

bill_frame = tb.Frame(billing_page)
bill_frame.pack(pady=10)

customer = tb.StringVar()
phone = tb.StringVar()

tb.Label(bill_frame, text="Customer Name").grid(row=0, column=0, padx=10, pady=5)
tb.Entry(bill_frame, textvariable=customer).grid(row=0, column=1)

tb.Label(bill_frame, text="Phone").grid(row=1, column=0, padx=10, pady=5)
tb.Entry(bill_frame, textvariable=phone).grid(row=1, column=1)

# ===== ITEMS =====
items_frame = tb.Frame(billing_page)
items_frame.pack(pady=10)

item_rows = []

def load_medicine_names():
    cursor.execute("SELECT name FROM medicines")
    meds = [m[0] for m in cursor.fetchall()]
    return meds

def add_item_row():
    row = tb.Frame(items_frame)
    row.pack(pady=5)

    med_var = tb.StringVar()
    qty_var = tb.StringVar()

    dropdown = tb.Combobox(row, textvariable=med_var, values=load_medicine_names(), width=25)
    dropdown.pack(side=LEFT, padx=5)

    tb.Entry(row, textvariable=qty_var, width=10).pack(side=LEFT, padx=5)

    item_rows.append((med_var, qty_var))

tb.Button(billing_page, text="+ Add Medicine", command=add_item_row).pack()

add_item_row()

# ===== GENERATE BILL =====
def generate_bill():
    cust = customer.get()
    ph = phone.get()

    if not cust or not ph:
        messagebox.showerror("Error", "Enter customer details")
        return

    total_amount = 0
    bill_items = []

    for med_var, qty_var in item_rows:
        try:
            med = med_var.get()
            qty = int(qty_var.get())

            cursor.execute("SELECT id, price, stock FROM medicines WHERE name=%s", (med,))
            result = cursor.fetchone()

            if not result:
                continue

            med_id, price, stock = result

            if qty > stock:
                messagebox.showerror("Error", f"Not enough stock for {med}")
                return

            total = qty * price
            total_amount += total

            bill_items.append((med_id, med, qty, total))

        except:
            messagebox.showerror("Error", "Invalid input")
            return

    if not bill_items:
        messagebox.showerror("Error", "No valid medicines added")
        return

    filename = f"bill_{datetime.datetime.now().strftime('%H%M%S')}.pdf"
    c = canvas.Canvas(filename)

    c.drawString(50, 800, "Pharmacy Bill")
    c.drawString(50, 780, f"Customer: {cust}")
    c.drawString(50, 760, f"Phone: {ph}")

    y = 720
    for item in bill_items:
        c.drawString(50, y, f"{item[1]} x{item[2]} = ₹{item[3]}")
        y -= 20

    c.drawString(50, y-20, f"Total: ₹{total_amount}")
    c.save()

    for item in bill_items:
        cursor.execute("UPDATE medicines SET stock = stock - %s WHERE id=%s",
                       (item[2], item[0]))
    db.commit()

    url = f"https://wa.me/91{ph}?text=Your bill is ₹{total_amount}"
    webbrowser.open(url)

    messagebox.showinfo("Success", f"Bill saved as {filename}")

    load_data()

tb.Button(billing_page, text="Generate Bill", bootstyle="success", command=generate_bill).pack(pady=10)

# ===== SIDEBAR =====
tb.Button(sidebar, text="Dashboard", command=lambda: show_page("dashboard")).pack(fill=X, pady=5)
tb.Button(sidebar, text="Add Medicine", command=lambda: show_page("add")).pack(fill=X, pady=5)
tb.Button(sidebar, text="Manage", command=lambda: show_page("manage")).pack(fill=X, pady=5)
tb.Button(sidebar, text="Billing", command=lambda: show_page("billing")).pack(fill=X, pady=5)

# START
show_page("dashboard")
load_data()
app.mainloop()