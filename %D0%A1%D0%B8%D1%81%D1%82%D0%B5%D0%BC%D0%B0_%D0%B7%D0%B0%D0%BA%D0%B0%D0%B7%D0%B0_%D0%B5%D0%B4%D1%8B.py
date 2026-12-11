import csv
import os
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from datetime import datetime

APP_TITLE = "Система заказа еды"
MENU_FILE = "menu.csv"
ORDERS_FILE = "orders.csv"

# Название, категория, цена (₸), время приготовления (мин), наличие
DEFAULT_MENU = [
    ("Курица с рисом", "Горячие блюда", 2200, 25, "Да"),
    ("Паста карбонара", "Горячие блюда", 2800, 20, "Да"),
    ("Бургер", "Горячие блюда", 2500, 18, "Да"),
    ("Плов", "Горячие блюда", 2000, 30, "Да"),
    ("Пицца Маргарита", "Горячие блюда", 3200, 25, "Да"),
    ("Цезарь", "Салаты", 1800, 12, "Да"),
    ("Греческий салат", "Салаты", 1600, 10, "Да"),
    ("Оливье", "Салаты", 1400, 10, "Да"),
    ("Борщ", "Супы", 1300, 20, "Да"),
    ("Куриный суп", "Супы", 1200, 15, "Да"),
    ("Том ям", "Супы", 2600, 25, "Да"),
    ("Чай", "Напитки", 400, 5, "Да"),
    ("Кофе", "Напитки", 700, 5, "Да"),
    ("Лимонад", "Напитки", 600, 5, "Да"),
    ("Чизкейк", "Десерты", 1100, 8, "Да"),
    ("Шоколадный торт", "Десерты", 900, 8, "Да"),
]

ADDONS = {
    "Дополнительный сыр": 300,
    "Соус": 150,
    "Овощи": 250,
    "Мясо": 600,
    "Хлеб": 100,
}
PICKUP_METHODS = ["Доставка курьером", "Самовывоз", "Заказ в заведении"]
PAYMENT_METHODS = ["Наличные", "Банковская карта", "Перевод", "Оплата при получении"]
ORDER_STATUSES = ["Новый", "Готовится", "Готов", "Передан курьеру", "Доставлен", "Отменён"]
CATEGORIES = ["Все", "Горячие блюда", "Салаты", "Супы", "Напитки", "Десерты"]


class FoodOrderApp:
    def __init__(self, root):
        self.root = root
        self.root.title(APP_TITLE)
        self.root.geometry("1250x820")
        self.root.minsize(900, 650)

        self.menu = []
        self.cart = []
        self.orders = []
        self.next_order_id = 1

        self.load_menu()
        self.load_orders()
        self.build_ui()
        self.refresh_menu()
        self.refresh_cart()
        self.refresh_orders()
        self.update_totals()

    # ---------- Интерфейс ----------
    def build_ui(self):
        self.tabs = ttk.Notebook(self.root)
        self.tabs.pack(fill="both", expand=True, padx=8, pady=8)

        self.order_tab = ttk.Frame(self.tabs)
        self.orders_tab = ttk.Frame(self.tabs)
        self.tabs.add(self.order_tab, text="Меню и оформление")
        self.tabs.add(self.orders_tab, text="Оформленные заказы")

        self.build_order_tab()
        self.build_orders_tab()

    def build_order_tab(self):
        top = ttk.Frame(self.order_tab, padding=8)
        top.pack(fill="x")

        customer = ttk.LabelFrame(top, text="Данные клиента", padding=8)
        customer.pack(side="left", fill="x", expand=True, padx=(0, 5))
        self.customer_name = self.add_labeled_entry(customer, "Ф. И. О.", 0, 0)
        self.customer_phone = self.add_labeled_entry(customer, "Телефон", 1, 0)
        self.customer_email = self.add_labeled_entry(customer, "Email", 2, 0)
        self.customer_address = self.add_labeled_entry(customer, "Адрес доставки", 3, 0)
        ttk.Label(customer, text="Комментарий к заказу").grid(row=4, column=0, sticky="w", pady=3)
        self.comment = tk.Text(customer, width=35, height=3)
        self.comment.grid(row=5, column=0, sticky="ew", pady=3)

        checkout = ttk.LabelFrame(top, text="Оформление заказа", padding=8)
        checkout.pack(side="left", fill="both", expand=True, padx=(5, 0))
        ttk.Label(checkout, text="Способ получения").grid(row=0, column=0, sticky="w", pady=4)
        self.pickup_var = tk.StringVar(value=PICKUP_METHODS[0])
        for i, method in enumerate(PICKUP_METHODS):
            ttk.Radiobutton(checkout, text=method, variable=self.pickup_var,
                            value=method, command=self.update_totals).grid(row=i + 1, column=0, sticky="w")
        ttk.Label(checkout, text="Способ оплаты").grid(row=0, column=1, sticky="w", padx=12)
        self.payment_var = tk.StringVar(value=PAYMENT_METHODS[0])
        self.payment_combo = ttk.Combobox(checkout, textvariable=self.payment_var,
                                          values=PAYMENT_METHODS, state="readonly", width=23)
        self.payment_combo.grid(row=1, column=1, sticky="w", padx=12)
        ttk.Label(checkout, text="Промокод").grid(row=2, column=1, sticky="w", padx=12, pady=(8, 0))
        self.promo_entry = ttk.Entry(checkout, width=25)
        self.promo_entry.grid(row=3, column=1, sticky="w", padx=12)
        self.promo_entry.bind("<KeyRelease>", lambda _e: self.update_totals())

        middle = ttk.Panedwindow(self.order_tab, orient="horizontal")
        middle.pack(fill="both", expand=True, padx=8, pady=5)

        menu_frame = ttk.LabelFrame(middle, text="Меню", padding=6)
        cart_frame = ttk.LabelFrame(middle, text="Корзина", padding=6)
        middle.add(menu_frame, weight=3)
        middle.add(cart_frame, weight=2)

        search = ttk.Frame(menu_frame)
        search.pack(fill="x", pady=4)
        ttk.Label(search, text="Поиск:").pack(side="left")
        self.search_entry = ttk.Entry(search, width=22)
        self.search_entry.pack(side="left", padx=4)
        self.search_entry.bind("<KeyRelease>", lambda _e: self.refresh_menu())
        ttk.Label(search, text="Категория:").pack(side="left", padx=(8, 2))
        self.category_filter = ttk.Combobox(search, values=CATEGORIES, state="readonly", width=17)
        self.category_filter.set("Все")
        self.category_filter.pack(side="left")
        self.category_filter.bind("<<ComboboxSelected>>", lambda _e: self.refresh_menu())
        self.available_only = tk.BooleanVar(value=False)
        ttk.Checkbutton(search, text="Только в наличии", variable=self.available_only,
                        command=self.refresh_menu).pack(side="left", padx=5)
        ttk.Button(search, text="Показать всё", command=self.reset_menu_filters).pack(side="left", padx=4)

        menu_columns = ("name", "category", "price", "time", "available")
        self.menu_tree = ttk.Treeview(menu_frame, columns=menu_columns, show="headings", height=12)
        menu_headers = {"name": "Название", "category": "Категория", "price": "Цена, ₸",
                        "time": "Время, мин", "available": "Наличие"}
        menu_widths = {"name": 170, "category": 120, "price": 85, "time": 90, "available": 75}
        for col in menu_columns:
            self.menu_tree.heading(col, text=menu_headers[col])
            self.menu_tree.column(col, width=menu_widths[col], anchor="center")
        menu_scroll = ttk.Scrollbar(menu_frame, orient="vertical", command=self.menu_tree.yview)
        self.menu_tree.configure(yscrollcommand=menu_scroll.set)
        self.menu_tree.pack(side="left", fill="both", expand=True)
        menu_scroll.pack(side="right", fill="y")
        ttk.Button(menu_frame, text="Добавить выбранное блюдо", command=self.add_to_cart).pack(pady=6)

        options = ttk.LabelFrame(menu_frame, text="Параметры выбранного блюда", padding=6)
        options.pack(fill="x", pady=4)
        ttk.Label(options, text="Количество порций:").grid(row=0, column=0, sticky="w")
        self.quantity_entry = ttk.Entry(options, width=8)
        self.quantity_entry.insert(0, "1")
        self.quantity_entry.grid(row=0, column=1, padx=4)
        ttk.Label(options, text="Размер порции:").grid(row=0, column=2, sticky="w", padx=5)
        self.portion_combo = ttk.Combobox(options, values=["Обычная", "Большая"], state="readonly", width=12)
        self.portion_combo.set("Обычная")
        self.portion_combo.grid(row=0, column=3, padx=4)
        self.addon_vars = {}
        for i, (name, price) in enumerate(ADDONS.items()):
            var = tk.BooleanVar(value=False)
            self.addon_vars[name] = var
            ttk.Checkbutton(options, text=f"{name} (+{price} ₸)", variable=var,
                            command=self.update_totals).grid(row=1 + i // 3, column=i % 3,
                                                            sticky="w", padx=3, pady=2)
        ttk.Label(options, text="Пожелания:").grid(row=3, column=0, sticky="w", pady=3)
        self.wishes_entry = ttk.Entry(options, width=45)
        self.wishes_entry.grid(row=3, column=1, columnspan=3, sticky="ew", padx=4)

        cart_columns = ("dish", "qty", "addons", "unit", "total")
        self.cart_tree = ttk.Treeview(cart_frame, columns=cart_columns, show="headings", height=16)
        cart_headers = {"dish": "Блюдо", "qty": "Кол-во", "addons": "Добавки",
                        "unit": "За ед., ₸", "total": "Стоимость, ₸"}
        cart_widths = {"dish": 130, "qty": 55, "addons": 120, "unit": 80, "total": 95}
        for col in cart_columns:
            self.cart_tree.heading(col, text=cart_headers[col])
            self.cart_tree.column(col, width=cart_widths[col], anchor="center")
        self.cart_tree.pack(fill="both", expand=True, pady=4)
        cart_buttons = ttk.Frame(cart_frame)
        cart_buttons.pack(fill="x")
        ttk.Button(cart_buttons, text="Изменить количество", command=self.change_cart_quantity).pack(fill="x", pady=2)
        ttk.Button(cart_buttons, text="Удалить позицию", command=self.remove_cart_item).pack(fill="x", pady=2)
        ttk.Button(cart_buttons, text="Очистить корзину", command=self.clear_cart).pack(fill="x", pady=2)

        totals = ttk.LabelFrame(self.order_tab, text="Расчёт стоимости", padding=8)
        totals.pack(fill="x", padx=8, pady=5)
        self.total_label = ttk.Label(totals, text="", font=("Arial", 11, "bold"))
        self.total_label.pack(side="left", padx=5)
        ttk.Button(totals, text="Оформить заказ", command=self.place_order).pack(side="right", padx=5)

    def build_orders_tab(self):
        frame = ttk.Frame(self.orders_tab, padding=8)
        frame.pack(fill="both", expand=True)
        columns = ("number", "client", "items", "pickup", "payment", "sum", "status")
        self.orders_tree = ttk.Treeview(frame, columns=columns, show="headings")
        headers = {"number": "Номер", "client": "Клиент", "items": "Состав заказа",
                   "pickup": "Получение", "payment": "Оплата", "sum": "Сумма, ₸", "status": "Статус"}
        widths = {"number": 90, "client": 150, "items": 260, "pickup": 140,
                  "payment": 140, "sum": 100, "status": 130}
        for col in columns:
            self.orders_tree.heading(col, text=headers[col])
            self.orders_tree.column(col, width=widths[col], anchor="center")
        yscroll = ttk.Scrollbar(frame, orient="vertical", command=self.orders_tree.yview)
        xscroll = ttk.Scrollbar(frame, orient="horizontal", command=self.orders_tree.xview)
        self.orders_tree.configure(yscrollcommand=yscroll.set, xscrollcommand=xscroll.set)
        self.orders_tree.grid(row=0, column=0, sticky="nsew")
        yscroll.grid(row=0, column=1, sticky="ns")
        xscroll.grid(row=1, column=0, sticky="ew")
        frame.rowconfigure(0, weight=1)
        frame.columnconfigure(0, weight=1)

        controls = ttk.Frame(frame)
        controls.grid(row=2, column=0, columnspan=2, sticky="ew", pady=8)
        ttk.Label(controls, text="Новый статус:").pack(side="left")
        self.status_combo = ttk.Combobox(controls, values=ORDER_STATUSES, state="readonly", width=18)
        self.status_combo.set("Готовится")
        self.status_combo.pack(side="left", padx=4)
        ttk.Button(controls, text="Изменить статус", command=self.change_order_status).pack(side="left", padx=3)
        ttk.Button(controls, text="Подробности", command=self.show_order_details).pack(side="left", padx=3)
        ttk.Button(controls, text="Изменить заказ", command=self.edit_order).pack(side="left", padx=3)
        ttk.Button(controls, text="Отменить заказ", command=self.cancel_order).pack(side="left", padx=3)
        ttk.Button(controls, text="Удалить запись", command=self.delete_order).pack(side="left", padx=3)
        ttk.Button(controls, text="Очистить форму", command=self.clear_customer_form).pack(side="left", padx=3)

    def add_labeled_entry(self, parent, label, row, column):
        ttk.Label(parent, text=label).grid(row=row, column=column, sticky="w", pady=3)
        entry = ttk.Entry(parent, width=35)
        entry.grid(row=row, column=column, sticky="ew", pady=3)
        return entry

    # ---------- Меню ----------
    def load_menu(self):
        if not os.path.exists(MENU_FILE):
            self.menu = [
                {"name": x[0], "category": x[1], "price": x[2], "time": x[3], "available": x[4]}
                for x in DEFAULT_MENU
            ]
            self.save_menu()
            return
        try:
            with open(MENU_FILE, "r", newline="", encoding="utf-8-sig") as f:
                self.menu = list(csv.DictReader(f))
            for item in self.menu:
                item["price"] = float(item["price"])
                item["time"] = int(item["time"])
        except (OSError, ValueError, KeyError, csv.Error) as exc:
            messagebox.showwarning("Меню", f"Не удалось загрузить меню. Используется стандартное.\n{exc}")
            self.menu = [{"name": x[0], "category": x[1], "price": x[2], "time": x[3], "available": x[4]}
                         for x in DEFAULT_MENU]

    def save_menu(self):
        try:
            with open(MENU_FILE, "w", newline="", encoding="utf-8-sig") as f:
                writer = csv.DictWriter(f, fieldnames=["name", "category", "price", "time", "available"])
                writer.writeheader()
                writer.writerows(self.menu)
        except (OSError, csv.Error) as exc:
            messagebox.showerror("Ошибка сохранения меню", str(exc))

    def refresh_menu(self):
        if not hasattr(self, "menu_tree"):
            return
        for row in self.menu_tree.get_children():
            self.menu_tree.delete(row)
        query = self.search_entry.get().strip().lower()
        category = self.category_filter.get()
        for item in self.menu:
            if query and query not in item["name"].lower():
                continue
            if category != "Все" and item["category"] != category:
                continue
            if self.available_only.get() and item["available"] != "Да":
                continue
            self.menu_tree.insert("", "end", iid=item["name"],
                                  values=(item["name"], item["category"], item["price"],
                                          item["time"], item["available"]))

    def reset_menu_filters(self):
        self.search_entry.delete(0, "end")
        self.category_filter.set("Все")
        self.available_only.set(False)
        self.refresh_menu()

    # ---------- Корзина и расчёт ----------
    def selected_menu_item(self):
        selected = self.menu_tree.selection()
        if not selected:
            messagebox.showwarning("Выбор блюда", "Выберите блюдо в таблице меню.")
            return None
        name = self.menu_tree.item(selected[0], "values")[0]
        return next((item for item in self.menu if item["name"] == name), None)

    def add_to_cart(self):
        item = self.selected_menu_item()
        if not item:
            return
        if item["available"] != "Да":
            messagebox.showerror("Нет в наличии", "Это блюдо сейчас недоступно.")
            return
        try:
            qty = int(self.quantity_entry.get())
            if qty <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Количество", "Количество порций должно быть целым положительным числом.")
            return

        addons = [name for name, var in self.addon_vars.items() if var.get()]
        addon_cost = sum(ADDONS[name] for name in addons)
        portion = self.portion_combo.get()
        portion_factor = 1.5 if portion == "Большая" else 1.0
        unit_price = round((float(item["price"]) * portion_factor) + addon_cost, 2)
        wishes = self.wishes_entry.get().strip()
        # Одинаковые блюда с одинаковыми параметрами объединяются.
        existing = next((x for x in self.cart if x["name"] == item["name"]
                         and x["addons"] == addons and x["portion"] == portion
                         and x["wishes"] == wishes), None)
        if existing:
            existing["quantity"] += qty
        else:
            self.cart.append({
                "name": item["name"], "quantity": qty, "addons": addons,
                "portion": portion, "wishes": wishes, "unit_price": unit_price
            })
        for var in self.addon_vars.values():
            var.set(False)
        self.wishes_entry.delete(0, "end")
        self.refresh_cart()
        self.update_totals()

    def refresh_cart(self):
        if not hasattr(self, "cart_tree"):
            return
        for row in self.cart_tree.get_children():
            self.cart_tree.delete(row)
        for i, item in enumerate(self.cart):
            addons = ", ".join(item["addons"]) if item["addons"] else "—"
            total = item["unit_price"] * item["quantity"]
            self.cart_tree.insert("", "end", iid=str(i),
                                  values=(item["name"], item["quantity"], addons,
                                          f"{item['unit_price']:.0f}", f"{total:.0f}"))

    def change_cart_quantity(self):
        selected = self.cart_tree.selection()
        if not selected:
            messagebox.showwarning("Корзина", "Выберите позицию.")
            return
        index = int(selected[0])
        new_qty = simpledialog.askinteger("Количество", "Введите новое количество:",
                                          initialvalue=self.cart[index]["quantity"], minvalue=1)
        if new_qty is not None:
            self.cart[index]["quantity"] = new_qty
            self.refresh_cart()
            self.update_totals()

    def remove_cart_item(self):
        selected = self.cart_tree.selection()
        if not selected:
            messagebox.showwarning("Корзина", "Выберите позицию для удаления.")
            return
        del self.cart[int(selected[0])]
        self.refresh_cart()
        self.update_totals()

    def clear_cart(self):
        if not self.cart:
            return
        if messagebox.askyesno("Очистка корзины", "Вы действительно хотите очистить корзину?"):
            self.cart.clear()
            self.refresh_cart()
            self.update_totals()

    def calculate_totals(self):
        food_total = sum(item["unit_price"] * item["quantity"] for item in self.cart)
        addons_total = sum(sum(ADDONS[a] for a in item["addons"]) * item["quantity"] for item in self.cart)
        delivery = 1000 if self.pickup_var.get() == "Доставка курьером" else 0
        discount = 0
        if food_total >= 20000:
            discount = food_total * 0.10
        elif food_total >= 10000:
            discount = food_total * 0.05
        promo = self.promo_entry.get().strip().upper()
        if promo == "STUDENT":
            discount += food_total * 0.05
        return food_total - addons_total, addons_total, delivery, discount, max(0, food_total + delivery - discount)

    def update_totals(self):
        if not hasattr(self, "total_label"):
            return
        dishes, addons, delivery, discount, total = self.calculate_totals()
        promo_text = " (промокод применён)" if self.promo_entry.get().strip().upper() == "STUDENT" else ""
        self.total_label.config(
            text=f"Блюда: {dishes:.0f} ₸ | Добавки: {addons:.0f} ₸ | "
                 f"Доставка: {delivery:.0f} ₸ | Скидка: {discount:.0f} ₸{promo_text} | "
                 f"ИТОГО: {total:.0f} ₸"
        )

    # ---------- Оформление заказа ----------
    def place_order(self):
        name = self.customer_name.get().strip()
        phone = self.customer_phone.get().strip()
        email = self.customer_email.get().strip()
        address = self.customer_address.get().strip()
        pickup = self.pickup_var.get()
        payment = self.payment_var.get()
        if not name or not phone:
            messagebox.showerror("Проверка данных", "Заполните Ф. И. О. и номер телефона.")
            return
        phone_digits = "".join(ch for ch in phone if ch.isdigit())
        if len(phone_digits) < 10:
            messagebox.showerror("Проверка данных", "Проверьте правильность номера телефона.")
            return
        if email and ("@" not in email or "." not in email.split("@")[-1]):
            messagebox.showerror("Проверка данных", "Проверьте электронную почту.")
            return
        if not self.cart:
            messagebox.showerror("Проверка данных", "Корзина не должна быть пустой.")
            return
        if pickup not in PICKUP_METHODS or payment not in PAYMENT_METHODS:
            messagebox.showerror("Проверка данных", "Выберите способ получения и оплаты.")
            return
        if pickup == "Доставка курьером" and not address:
            messagebox.showerror("Проверка данных", "Для курьерской доставки укажите адрес.")
            return
        promo = self.promo_entry.get().strip().upper()
        if promo and promo != "STUDENT":
            messagebox.showerror("Промокод", "Неверный промокод.")
            return

        dishes, addons, delivery, discount, total = self.calculate_totals()
        order_number = f"ORD-{self.next_order_id:06d}"
        self.next_order_id += 1
        order = {
            "number": order_number, "client": name, "phone": phone, "email": email,
            "address": address, "comment": self.comment.get("1.0", "end").strip(),
            "items": [dict(x) for x in self.cart], "pickup": pickup, "payment": payment,
            "dishes": dishes, "addons_total": addons, "delivery_cost": delivery,
            "discount": discount, "total": total, "status": "Новый",
            "date": datetime.now().strftime("%d.%m.%Y %H:%M:%S")
        }
        self.orders.append(order)
        self.save_orders()
        self.refresh_orders()
        receipt = self.make_receipt(order)
        self.show_receipt(receipt)
        self.cart.clear()
        self.refresh_cart()
        self.clear_customer_form()
        self.update_totals()

    def make_receipt(self, order):
        lines = [
            "ЭЛЕКТРОННЫЙ ЧЕК",
            f"Заказ: {order['number']}",
            f"Дата: {order['date']}",
            f"Клиент: {order['client']}",
            f"Телефон: {order['phone']}",
            f"Получение: {order['pickup']}",
            f"Оплата: {order['payment']}",
            "-" * 38,
        ]
        for item in order["items"]:
            addons = ", ".join(item["addons"]) if item["addons"] else "без добавок"
            lines.append(f"{item['name']} x{item['quantity']} ({addons})")
            lines.append(f"  {item['unit_price'] * item['quantity']:.0f} ₸")
        lines += [
            "-" * 38,
            f"Блюда: {order['dishes']:.0f} ₸",
            f"Добавки: {order['addons_total']:.0f} ₸",
            f"Доставка: {order['delivery_cost']:.0f} ₸",
            f"Скидка: {order['discount']:.0f} ₸",
            f"ИТОГО: {order['total']:.0f} ₸",
            "", "Спасибо за заказ!"
        ]
        return "\n".join(lines)

    def show_receipt(self, receipt):
        win = tk.Toplevel(self.root)
        win.title("Электронный чек")
        win.geometry("430x550")
        text = tk.Text(win, wrap="word", font=("Consolas", 10))
        text.pack(fill="both", expand=True, padx=10, pady=10)
        text.insert("1.0", receipt)
        text.config(state="disabled")
        ttk.Button(win, text="Закрыть", command=win.destroy).pack(pady=5)
        messagebox.showinfo("Заказ оформлен", "Заказ успешно оформлен!")

    def clear_customer_form(self):
        for entry in [self.customer_name, self.customer_phone, self.customer_email,
                      self.customer_address, self.promo_entry]:
            entry.delete(0, "end")
        self.comment.delete("1.0", "end")
        self.pickup_var.set(PICKUP_METHODS[0])
        self.payment_var.set(PAYMENT_METHODS[0])
        self.update_totals()

    # ---------- Управление заказами ----------
    def refresh_orders(self):
        if not hasattr(self, "orders_tree"):
            return
        for row in self.orders_tree.get_children():
            self.orders_tree.delete(row)
        for order in self.orders:
            summary = ", ".join(f"{x['name']} x{x['quantity']}" for x in order["items"])
            self.orders_tree.insert("", "end", iid=order["number"], values=(
                order["number"], order["client"], summary, order["pickup"],
                order["payment"], f"{order['total']:.0f}", order["status"]
            ))

    def selected_order(self):
        selected = self.orders_tree.selection()
        if not selected:
            messagebox.showwarning("Заказы", "Выберите заказ в таблице.")
            return None
        number = selected[0]
        return next((x for x in self.orders if x["number"] == number), None)

    def change_order_status(self):
        order = self.selected_order()
        if not order:
            return
        status = self.status_combo.get()
        if not status:
            return
        order["status"] = status
        self.save_orders()
        self.refresh_orders()

    def show_order_details(self):
        order = self.selected_order()
        if not order:
            return
        win = tk.Toplevel(self.root)
        win.title(f"Заказ {order['number']}")
        win.geometry("500x520")
        box = tk.Text(win, wrap="word")
        box.pack(fill="both", expand=True, padx=10, pady=10)
        box.insert("1.0", self.make_receipt(order) +
                   f"\n\nАдрес: {order['address']}\nКомментарий: {order['comment']}\nСтатус: {order['status']}")
        box.config(state="disabled")

    def edit_order(self):
        order = self.selected_order()
        if not order:
            return
        new_name = simpledialog.askstring("Изменение заказа", "Ф. И. О. клиента:",
                                          initialvalue=order["client"])
        if new_name is None or not new_name.strip():
            return
        new_phone = simpledialog.askstring("Изменение заказа", "Телефон:",
                                           initialvalue=order["phone"])
        if new_phone is None:
            return
        order["client"] = new_name.strip()
        order["phone"] = new_phone.strip()
        self.save_orders()
        self.refresh_orders()

    def cancel_order(self):
        order = self.selected_order()
        if not order:
            return
        if order["status"] == "Отменён":
            messagebox.showinfo("Заказ", "Заказ уже отменён.")
            return
        if messagebox.askyesno("Отмена заказа", f"Отменить заказ {order['number']}?"):
            order["status"] = "Отменён"
            self.save_orders()
            self.refresh_orders()

    def delete_order(self):
        order = self.selected_order()
        if not order:
            return
        if messagebox.askyesno("Удаление", f"Удалить запись {order['number']}?"):
            self.orders.remove(order)
            self.save_orders()
            self.refresh_orders()

    # ---------- CSV: сохранение и загрузка ----------
    def save_orders(self):
        fields = ["number", "client", "phone", "email", "address", "comment", "items",
                  "pickup", "payment", "dishes", "addons_total", "delivery_cost",
                  "discount", "total", "status", "date"]
        try:
            with open(ORDERS_FILE, "w", newline="", encoding="utf-8-sig") as f:
                writer = csv.DictWriter(f, fieldnames=fields)
                writer.writeheader()
                for order in self.orders:
                    row = dict(order)
                    row["items"] = repr(order["items"])
                    writer.writerow(row)
        except (OSError, csv.Error) as exc:
            messagebox.showerror("Сохранение заказов", str(exc))

    def load_orders(self):
        if not os.path.exists(ORDERS_FILE):
            return
        try:
            import ast
            with open(ORDERS_FILE, "r", newline="", encoding="utf-8-sig") as f:
                for row in csv.DictReader(f):
                    row["items"] = ast.literal_eval(row["items"])
                    for key in ["dishes", "addons_total", "delivery_cost", "discount", "total"]:
                        row[key] = float(row[key])
                    self.orders.append(row)
            numbers = []
            for order in self.orders:
                try:
                    numbers.append(int(order["number"].split("-")[-1]))
                except (ValueError, IndexError):
                    pass
            self.next_order_id = max(numbers, default=0) + 1
        except (OSError, ValueError, SyntaxError, KeyError, csv.Error) as exc:
            messagebox.showwarning("Загрузка заказов", f"Не удалось загрузить заказы:\n{exc}")


if __name__ == "__main__":
    root = tk.Tk()
    app = FoodOrderApp(root)
    root.mainloop()
