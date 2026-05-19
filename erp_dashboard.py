import json
from pathlib import Path
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime
import tkinter as tk
from tkinter import messagebox, ttk

import matplotlib
matplotlib.use("TkAgg")
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure


DATA_FILE = Path(__file__).with_name("erp_data.json")


@dataclass
class Product:
    name: str
    price: float
    cost: float
    stock: int = 0
    sold: int = 0

    @property
    def margin(self) -> float:
        return self.price - self.cost


@dataclass
class Sale:
    timestamp: datetime
    product: str
    quantity: int
    payment_method: str
    total: float
    profit: float


class ERPDemoApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("ERP Demo - Dashboard de Vendas e Estoque")
        self.geometry("1360x860")
        self.minsize(1240, 780)

        self.products: dict[str, Product] = {}
        self.sales: list[Sale] = []

        self._setup_style()
        self._load_data()
        self._build_ui()
        self._refresh_all()
        self.protocol("WM_DELETE_WINDOW", self.on_close)

    def _setup_style(self):
        self.configure(bg="#eef2f7")
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        style.configure("TButton", font=("Segoe UI", 10, "bold"), padding=10)
        style.configure("TCombobox", padding=6)
        style.configure("TSpinbox", padding=6)
        style.configure("Treeview", rowheight=28, font=("Segoe UI", 10))
        style.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"), padding=6)

    def _default_products(self) -> dict[str, Product]:
        return {
            "Cappuccino": Product("Cappuccino", price=12.00, cost=4.10, stock=0),
            "Pão de queijo": Product("Pão de queijo", price=6.50, cost=2.10, stock=0),
            "Expresso": Product("Expresso", price=8.00, cost=2.30, stock=0),
            "Bolo de cenoura": Product("Bolo de cenoura", price=11.50, cost=4.60, stock=0),
            "Sanduíche": Product("Sanduíche", price=18.00, cost=7.40, stock=0),
            "Chocolate quente": Product("Chocolate quente", price=10.50, cost=3.20, stock=0),
        }

    def _load_data(self):
        self.products = self._default_products()
        self.sales = []

        if not DATA_FILE.exists():
            return

        try:
            with DATA_FILE.open("r", encoding="utf-8") as f:
                raw = json.load(f)
        except Exception as exc:
            messagebox.showwarning("Aviso", f"Não foi possível ler o arquivo de dados.\n\n{exc}")
            return

        for item in raw.get("products", []):
            try:
                name = str(item.get("name", "")).strip()
                if not name:
                    continue
                self.products[name] = Product(
                    name=name,
                    price=float(item.get("price", 0.0)),
                    cost=float(item.get("cost", 0.0)),
                    stock=int(item.get("stock", 0)),
                    sold=int(item.get("sold", 0)),
                )
            except Exception:
                continue

        for item in raw.get("sales", []):
            try:
                self.sales.append(
                    Sale(
                        timestamp=datetime.fromisoformat(item["timestamp"]),
                        product=str(item["product"]),
                        quantity=int(item["quantity"]),
                        payment_method=str(item["payment_method"]),
                        total=float(item["total"]),
                        profit=float(item["profit"]),
                    )
                )
            except Exception:
                continue

    def _save_data(self):
        payload = {
            "saved_at": datetime.now().isoformat(timespec="seconds"),
            "products": [
                {
                    "name": p.name,
                    "price": p.price,
                    "cost": p.cost,
                    "stock": p.stock,
                    "sold": p.sold,
                }
                for p in self.products.values()
            ],
            "sales": [
                {
                    "timestamp": s.timestamp.isoformat(timespec="seconds"),
                    "product": s.product,
                    "quantity": s.quantity,
                    "payment_method": s.payment_method,
                    "total": s.total,
                    "profit": s.profit,
                }
                for s in self.sales
            ],
        }
        with DATA_FILE.open("w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)

    def _fmt_money(self, value: float) -> str:
        return f"R$ {value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")

    def _build_ui(self):
        header = tk.Frame(self, bg="#102a43", height=78)
        header.grid(row=0, column=0, sticky="nsew")
        header.grid_propagate(False)
        header.columnconfigure(0, weight=1)

        tk.Label(
            header,
            text="ERP | Dashboard de Vendas, Estoque e Lucro",
            bg="#102a43",
            fg="white",
            font=("Segoe UI", 25, "bold"),
        ).grid(row=0, column=0, sticky="w", padx=20, pady=(10, 0))

        tk.Label(
            header,
            bg="#102a43",
            fg="#d9e2ec",
            font=("Segoe UI", 10),
        ).grid(row=1, column=0, sticky="w", padx=20, pady=(0, 10))

        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        body = tk.Frame(self, bg="#eef2f7")
        body.grid(row=1, column=0, sticky="nsew", padx=14, pady=14)
        body.columnconfigure(0, weight=0)
        body.columnconfigure(1, weight=1)
        body.rowconfigure(1, weight=1)

        left = tk.Frame(body, bg="white", bd=1, relief="solid")
        left.grid(row=0, column=0, rowspan=2, sticky="nsw", padx=(0, 14))
        left.configure(width=350)
        left.grid_propagate(False)
        left.columnconfigure(0, weight=1)
        left.rowconfigure(7, weight=1)

        right_top = tk.Frame(body, bg="#eef2f7")
        right_top.grid(row=0, column=1, sticky="new")
        right_top.columnconfigure((0, 1, 2, 3), weight=1)

        self.metric_vars = {
            "revenue": tk.StringVar(value="R$ 0,00"),
            "profit": tk.StringVar(value="R$ 0,00"),
            "tickets": tk.StringVar(value="0"),
            "stock_value": tk.StringVar(value="R$ 0,00"),
        }

        metric_specs = [
            ("Faturamento", "revenue"),
            ("Lucro", "profit"),
            ("Itens vendidos", "tickets"),
            ("Valor em estoque", "stock_value"),
        ]
        for idx, (label_text, key) in enumerate(metric_specs):
            card = tk.Frame(right_top, bg="white", bd=1, relief="solid")
            card.grid(row=0, column=idx, sticky="nsew", padx=(0 if idx == 0 else 8, 8))
            tk.Label(card, text=label_text, bg="white", fg="#627d98", font=("Segoe UI", 10)).grid(
                row=0, column=0, sticky="w", padx=14, pady=(12, 2)
            )
            tk.Label(card, textvariable=self.metric_vars[key], bg="white", fg="#102a43", font=("Segoe UI", 20, "bold")).grid(
                row=1, column=0, sticky="w", padx=14, pady=(0, 12)
            )

        charts = tk.Frame(body, bg="#eef2f7")
        charts.grid(row=1, column=1, sticky="nsew", pady=(12, 0))
        charts.columnconfigure((0, 1), weight=1)
        charts.rowconfigure(0, weight=1)

        chart_left = tk.Frame(charts, bg="white", bd=1, relief="solid")
        chart_left.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        chart_left.rowconfigure(0, weight=1)
        chart_left.columnconfigure(0, weight=1)

        chart_right = tk.Frame(charts, bg="white", bd=1, relief="solid")
        chart_right.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        chart_right.rowconfigure(0, weight=1)
        chart_right.columnconfigure(0, weight=1)

        self.fig1 = Figure(figsize=(5.3, 4), dpi=100)
        self.ax1 = self.fig1.add_subplot(111)
        self.canvas1 = FigureCanvasTkAgg(self.fig1, master=chart_left)
        self.canvas1.get_tk_widget().grid(row=0, column=0, sticky="nsew")

        self.fig2 = Figure(figsize=(5.3, 4), dpi=100)
        self.ax2 = self.fig2.add_subplot(111)
        self.canvas2 = FigureCanvasTkAgg(self.fig2, master=chart_right)
        self.canvas2.get_tk_widget().grid(row=0, column=0, sticky="nsew")

        self._build_left_panel(left)

    def _build_left_panel(self, parent):
        tk.Label(parent, text="Registrar venda", bg="white", fg="#102a43", font=("Segoe UI", 14, "bold")).grid(
            row=0, column=0, sticky="w", padx=16, pady=(16, 8)
        )

        form = tk.Frame(parent, bg="white")
        form.grid(row=1, column=0, sticky="ew", padx=16)
        form.columnconfigure(1, weight=1)

        tk.Label(form, text="Produto", bg="white", fg="#334e68").grid(row=0, column=0, sticky="w", pady=6)
        self.product_var = tk.StringVar(value=next(iter(self.products)))
        self.product_combo = ttk.Combobox(form, textvariable=self.product_var, values=list(self.products.keys()), state="readonly")
        self.product_combo.grid(row=0, column=1, sticky="ew", pady=6)
        self.product_combo.bind("<<ComboboxSelected>>", lambda e: self._update_preview())

        tk.Label(form, text="Quantidade", bg="white", fg="#334e68").grid(row=1, column=0, sticky="w", pady=6)
        self.qty_var = tk.IntVar(value=1)
        self.qty_spin = ttk.Spinbox(form, from_=1, to=999, textvariable=self.qty_var, width=10, command=self._update_preview)
        self.qty_spin.grid(row=1, column=1, sticky="w", pady=6)

        tk.Label(form, text="Pagamento", bg="white", fg="#334e68").grid(row=2, column=0, sticky="w", pady=6)
        self.payment_var = tk.StringVar(value="Pix")
        self.payment_combo = ttk.Combobox(form, textvariable=self.payment_var, values=["Pix", "Cartão", "Dinheiro"], state="readonly")
        self.payment_combo.grid(row=2, column=1, sticky="ew", pady=6)

        self.preview_var = tk.StringVar(value="Total: R$ 0,00 | Lucro: R$ 0,00")
        tk.Label(form, textvariable=self.preview_var, bg="white", fg="#627d98", font=("Segoe UI", 10, "italic")).grid(
            row=3, column=0, columnspan=2, sticky="w", pady=(8, 10)
        )

        btns = tk.Frame(parent, bg="white")
        btns.grid(row=2, column=0, sticky="ew", padx=16, pady=(0, 12))
        btns.columnconfigure((0, 1), weight=1)
        ttk.Button(btns, text="Pagar / Registrar venda", command=self.register_sale).grid(row=0, column=0, sticky="ew", padx=(0, 6), pady=4)
        ttk.Button(btns, text="Limpar seleção", command=self.clear_selection).grid(row=0, column=1, sticky="ew", padx=(6, 0), pady=4)

        tk.Label(parent, text="Reestoque", bg="white", fg="#102a43", font=("Segoe UI", 14, "bold")).grid(
            row=3, column=0, sticky="w", padx=16, pady=(8, 8)
        )

        stock_frame = tk.Frame(parent, bg="white")
        stock_frame.grid(row=4, column=0, sticky="ew", padx=16)
        stock_frame.columnconfigure(1, weight=1)

        tk.Label(stock_frame, text="Produto", bg="white", fg="#334e68").grid(row=0, column=0, sticky="w", pady=6)
        self.restock_product_var = tk.StringVar(value=next(iter(self.products)))
        self.restock_combo = ttk.Combobox(stock_frame, textvariable=self.restock_product_var, values=list(self.products.keys()), state="readonly")
        self.restock_combo.grid(row=0, column=1, sticky="ew", pady=6)

        tk.Label(stock_frame, text="Quantidade", bg="white", fg="#334e68").grid(row=1, column=0, sticky="w", pady=6)
        self.restock_qty_var = tk.IntVar(value=10)
        ttk.Spinbox(stock_frame, from_=1, to=9999, textvariable=self.restock_qty_var, width=10).grid(row=1, column=1, sticky="w", pady=6)

        ttk.Button(parent, text="Repor estoque", command=self.restock_product).grid(row=5, column=0, sticky="ew", padx=16, pady=(8, 14))

        tk.Label(parent, text="Produtos e estoque", bg="white", fg="#102a43", font=("Segoe UI", 14, "bold")).grid(
            row=6, column=0, sticky="w", padx=16, pady=(4, 8)
        )

        table_frame = tk.Frame(parent, bg="white")
        table_frame.grid(row=7, column=0, sticky="nsew", padx=16, pady=(0, 10))
        table_frame.rowconfigure(0, weight=1)
        table_frame.columnconfigure(0, weight=1)

        columns = ("produto", "preco", "estoque", "vendido", "margem")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings", height=10)

        headings = {
            "produto": "Produto",
            "preco": "Preço",
            "estoque": "Estoque",
            "vendido": "Vendido",
            "margem": "Margem",
        }

        widths = {
            "produto": 180,
            "preco": 110,
            "estoque": 110,
            "vendido": 110,
            "margem": 110,
        }

        for col in columns:
            self.tree.heading(col, text=headings[col])
            self.tree.column(col, width=widths[col], anchor="center", stretch=False)

        self.tree.grid(row=0, column=0, sticky="nsew")

        v_scroll = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        v_scroll.grid(row=0, column=1, sticky="ns")

        h_scroll = ttk.Scrollbar(table_frame, orient="horizontal", command=self.tree.xview)
        h_scroll.grid(row=1, column=0, sticky="ew")

        self.tree.configure(yscrollcommand=v_scroll.set, xscrollcommand=h_scroll.set)

        tk.Label(parent, text="Alertas", bg="white", fg="#102a43", font=("Segoe UI", 14, "bold")).grid(
            row=8, column=0, sticky="w", padx=16, pady=(4, 6)
        )
        self.alerts_var = tk.StringVar(value="Sem alertas no momento.")
        self.alerts_label = tk.Label(parent, textvariable=self.alerts_var, bg="white", fg="#1f7a4f", wraplength=290, justify="left")
        self.alerts_label.grid(row=9, column=0, sticky="ew", padx=16, pady=(0, 16))

        self._update_preview()

    def _register_sale(self, product_name: str, quantity: int, payment_method: str, timestamp: datetime | None = None):
        product = self.products[product_name]
        if quantity <= 0:
            raise ValueError("Quantidade inválida.")
        if product.stock < quantity:
            raise ValueError(f"Estoque insuficiente para {product_name}. Restam {product.stock} unidades.")

        product.stock -= quantity
        product.sold += quantity
        total = product.price * quantity
        profit = product.margin * quantity
        self.sales.append(
            Sale(
                timestamp=timestamp or datetime.now(),
                product=product_name,
                quantity=quantity,
                payment_method=payment_method,
                total=total,
                profit=profit,
            )
        )
        self._save_data()
        self._refresh_all()

    def register_sale(self):
        try:
            self._register_sale(self.product_var.get(), int(self.qty_var.get()), self.payment_var.get())
            messagebox.showinfo("Venda registrada", "Venda registrada com sucesso.")
        except Exception as exc:
            messagebox.showerror("Erro ao registrar venda", str(exc))
        finally:
            self._update_preview()

    def restock_product(self):
        try:
            product = self.restock_product_var.get()
            qty = int(self.restock_qty_var.get())
            if qty <= 0:
                raise ValueError("A quantidade de reestoque precisa ser maior que zero.")
            self.products[product].stock += qty
            self._save_data()
            self._refresh_all()
            messagebox.showinfo("Estoque atualizado", f"{qty} unidades adicionadas ao estoque de {product}.")
        except Exception as exc:
            messagebox.showerror("Erro", str(exc))

    def clear_selection(self):
        self.product_var.set(next(iter(self.products)))
        self.qty_var.set(1)
        self.payment_var.set("Pix")
        self._update_preview()

    def _update_preview(self):
        product = self.products[self.product_var.get()]
        qty = max(1, int(self.qty_var.get()))
        total = product.price * qty
        profit = product.margin * qty
        self.preview_var.set(f"Total: {self._fmt_money(total)} | Lucro: {self._fmt_money(profit)}")

    def _refresh_all(self):
        self._update_metrics()
        self._refresh_table()
        self._refresh_charts()
        self._refresh_alerts()
        self._update_preview()

    def _update_metrics(self):
        revenue = sum(s.total for s in self.sales)
        profit = sum(s.profit for s in self.sales)
        tickets = sum(s.quantity for s in self.sales)
        stock_value = sum(p.stock * p.cost for p in self.products.values())

        self.metric_vars["revenue"].set(self._fmt_money(revenue))
        self.metric_vars["profit"].set(self._fmt_money(profit))
        self.metric_vars["tickets"].set(str(tickets))
        self.metric_vars["stock_value"].set(self._fmt_money(stock_value))

    def _refresh_table(self):
        for item in self.tree.get_children():
            self.tree.delete(item)

        for product in self.products.values():
            self.tree.insert(
                "",
                "end",
                values=(product.name, self._fmt_money(product.price), product.stock, product.sold, self._fmt_money(product.margin)),
            )

    def _refresh_charts(self):
        top_sales = Counter()
        for s in self.sales:
            top_sales[s.product] += s.quantity
        top_items = top_sales.most_common(5)

        self.ax1.clear()
        self.ax1.set_facecolor("white")
        if top_items:
            names = [x[0] for x in top_items]
            values = [x[1] for x in top_items]
            self.ax1.bar(names, values)
            self.ax1.set_title("Produtos mais vendidos")
            self.ax1.set_ylabel("Unidades")
            self.ax1.tick_params(axis="x", rotation=18)
        else:
            self.ax1.set_title("Produtos mais vendidos")
            self.ax1.text(0.5, 0.5, "Sem vendas ainda", ha="center", va="center")
            self.ax1.set_xticks([])
            self.ax1.set_yticks([])

        hour_counter = defaultdict(int)
        for s in self.sales:
            hour_counter[s.timestamp.hour] += s.quantity

        self.ax2.clear()
        self.ax2.set_facecolor("white")
        if hour_counter:
            hours = sorted(hour_counter.keys())
            counts = [hour_counter[h] for h in hours]
            self.ax2.plot(hours, counts, marker="o")
            self.ax2.set_title("Horário de maior procura")
            self.ax2.set_xlabel("Hora")
            self.ax2.set_ylabel("Unidades vendidas")
            self.ax2.set_xticks(hours)
            busiest = max(hour_counter, key=hour_counter.get)
            self.ax2.annotate(
                f"Pico: {busiest:02d}h",
                xy=(busiest, hour_counter[busiest]),
                xytext=(busiest, hour_counter[busiest] + 0.5),
                ha="center",
            )
        else:
            self.ax2.set_title("Horário de maior procura")
            self.ax2.text(0.5, 0.5, "Sem vendas ainda", ha="center", va="center")
            self.ax2.set_xticks([])
            self.ax2.set_yticks([])

        self.fig1.tight_layout()
        self.fig2.tight_layout()
        self.canvas1.draw()
        self.canvas2.draw()

    def _refresh_alerts(self):
        low_stock = [p.name for p in self.products.values() if p.stock <= 10]
        if low_stock:
            self.alerts_var.set("Estoque baixo em: " + ", ".join(low_stock) + ".")
            self.alerts_label.config(fg="#9a5b00")
        else:
            self.alerts_var.set("Sem alertas no momento.")
            self.alerts_label.config(fg="#1f7a4f")

    def on_close(self):
        try:
            self._save_data()
        except Exception:
            pass
        self.destroy()


if __name__ == "__main__":
    app = ERPDemoApp()
    app.mainloop()