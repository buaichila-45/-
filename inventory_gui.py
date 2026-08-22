#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
产品库存管理系统 v2.0 - GUI版
"""

import tkinter as tk
from tkinter import ttk, messagebox
import datetime
import os
import json


# ============================================================
#  全局配置
# ============================================================
DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "inventory_data.json")
RESET_PASSWORD = "123456"
LOW_STOCK_THRESHOLD = 10
WINDOW_WIDTH = 820
WINDOW_HEIGHT = 620


# ============================================================
#  数据层
# ============================================================
products = {}
daily_sales = {}


def save_data():
    data = {"products": products, "daily_sales": daily_sales}
    try:
        with open(DATA_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        return True
    except Exception as e:
        messagebox.showerror("错误", f"保存数据失败：{e}")
        return False


def load_data():
    global products, daily_sales
    if not os.path.exists(DATA_FILE):
        return False
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        products = data.get("products", {})
        daily_sales = data.get("daily_sales", {})
        return True
    except Exception as e:
        messagebox.showerror("错误", f"加载数据失败：{e}")
        return False


def get_today():
    return datetime.date.today().strftime("%Y-%m-%d")


def init_daily_sales(date_str):
    if date_str not in daily_sales:
        daily_sales[date_str] = {}


# ============================================================
#  主应用类
# ============================================================
class InventoryApp:
    def __init__(self, root):
        self.root = root
        self.root.title("产品库存管理系统 v2.0")
        self.root.geometry(f"{WINDOW_WIDTH}x{WINDOW_HEIGHT}")
        self.root.minsize(650, 500)

        self._setup_styles()
        self._build_header()
        self._build_scroll_buttons()
        self._build_inventory_table()
        self._build_status_bar()
        self.refresh_all()

    # ---------- 样式 ----------
    def _setup_styles(self):
        style = ttk.Style()
        style.configure("Treeview", font=("Microsoft YaHei", 10), rowheight=28)
        style.configure("Treeview.Heading", font=("Microsoft YaHei", 10, "bold"))
        style.configure("TButton", font=("Microsoft YaHei", 10), padding=6)
        style.configure("TLabel", font=("Microsoft YaHei", 10))

    # ---------- 顶部标题 ----------
    def _build_header(self):
        top_frame = ttk.Frame(self.root, padding="12 10 12 5")
        top_frame.pack(fill=tk.X)
        ttk.Label(top_frame, text="📦 产品库存管理系统",
                  font=("Microsoft YaHei", 18, "bold")).pack(side=tk.LEFT)
        ttk.Label(top_frame, text=f"📅 今天：{get_today()}",
                  foreground="#666").pack(side=tk.RIGHT)

    # ---------- 可滚动按钮区 ----------
    def _build_scroll_buttons(self):
        container = ttk.Frame(self.root, padding="12 0 12 8")
        container.pack(fill=tk.X)

        self.left_arrow = ttk.Button(container, text="◀", width=3, command=self._scroll_left)
        self.left_arrow.pack(side=tk.LEFT, padx=(0, 4))

        self.btn_canvas = tk.Canvas(container, height=42, highlightthickness=0)
        self.btn_frame = ttk.Frame(self.btn_canvas)
        self.btn_canvas.create_window((0, 0), window=self.btn_frame, anchor="nw")
        self.btn_canvas.pack(side=tk.LEFT, fill=tk.X, expand=True)

        self.right_arrow = ttk.Button(container, text="▶", width=3, command=self._scroll_right)
        self.right_arrow.pack(side=tk.LEFT, padx=(4, 0))

        button_defs = [
            ("➕ 添加产品", self.add_product),
            ("💰 销售产品", self.sell_product),
            ("↩️ 回退销售", self.undo_sale),
            ("📊 今日统计", self.show_daily_stats),
            ("📜 历史记录", self.show_history),
            ("🔄 刷新", self.refresh_all),
            ("⚠️ 恢复出厂", self.factory_reset),
        ]
        for text, cmd in button_defs:
            ttk.Button(self.btn_frame, text=text, command=cmd, width=14).pack(side=tk.LEFT, padx=3)

        self.btn_frame.bind("<Configure>", lambda e: self._on_frame_configure())
        self.btn_canvas.bind("<Configure>", lambda e: self._update_arrow_state())
        self.btn_canvas.bind_all("<MouseWheel>", self._on_mousewheel)
        self.root.after(150, self._update_arrow_state)

    def _scroll_left(self):
        self.btn_canvas.xview_scroll(-1, "units")
        self._update_arrow_state()

    def _scroll_right(self):
        self.btn_canvas.xview_scroll(1, "units")
        self._update_arrow_state()

    def _on_frame_configure(self):
        self.btn_canvas.configure(scrollregion=self.btn_canvas.bbox("all"))
        self._update_arrow_state()

    def _on_mousewheel(self, event):
        x, y = self.root.winfo_pointerxy()
        cy = self.btn_canvas.winfo_rooty()
        ch = self.btn_canvas.winfo_height()
        if cy <= y <= cy + ch:
            delta = -1 if event.delta > 0 else 1
            self.btn_canvas.xview_scroll(delta, "units")
            self._update_arrow_state()

    def _update_arrow_state(self):
        try:
            xview = self.btn_canvas.xview()
            self.left_arrow.state(["disabled"] if xview[0] <= 0.01 else ["!disabled"])
            self.right_arrow.state(["disabled"] if xview[1] >= 0.99 else ["!disabled"])
        except Exception:
            pass

    # ---------- 库存表格 ----------
    def _build_inventory_table(self):
        table_frame = ttk.LabelFrame(self.root, text=" 实时库存 ", padding="10")
        table_frame.pack(fill=tk.BOTH, expand=True, padx=12, pady=5)

        columns = ("name", "price", "stock", "value")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings")
        self.tree.heading("name", text="产品名称")
        self.tree.heading("price", text="单价 (元)")
        self.tree.heading("stock", text="当前库存")
        self.tree.heading("value", text="库存价值 (元)")
        self.tree.column("name", width=220, anchor=tk.CENTER)
        self.tree.column("price", width=160, anchor=tk.CENTER)
        self.tree.column("stock", width=160, anchor=tk.CENTER)
        self.tree.column("value", width=180, anchor=tk.CENTER)

        scrollbar = ttk.Scrollbar(table_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self.tree.tag_configure("normal", foreground="#333")
        self.tree.tag_configure("low", foreground="#e67e22")
        self.tree.tag_configure("empty", foreground="#e74c3c")

    # ---------- 状态栏 ----------
    def _build_status_bar(self):
        status_frame = ttk.Frame(self.root, padding="12 8 12 12")
        status_frame.pack(fill=tk.X, side=tk.BOTTOM)
        self.status_label = ttk.Label(status_frame, text="就绪")
        self.status_label.pack(side=tk.LEFT)
        self.total_label = ttk.Label(status_frame, text="", font=("Microsoft YaHei", 10, "bold"))
        self.total_label.pack(side=tk.RIGHT)

    # ---------- 数据刷新 ----------
    def refresh_all(self):
        self._refresh_table()
        self._set_status("就绪")

    def _refresh_table(self):
        for item in self.tree.get_children():
            self.tree.delete(item)

        total_stock = 0
        total_value = 0.0
        for name, info in products.items():
            stock = info["stock"]
            value = info["price"] * stock
            total_stock += stock
            total_value += value

            if stock <= 0:
                tag = "empty"
            elif stock < LOW_STOCK_THRESHOLD:
                tag = "low"
            else:
                tag = "normal"

            self.tree.insert("", tk.END, values=(
                name, f"{info['price']:.2f}", stock, f"{value:.2f}"
            ), tags=(tag,))

        self.total_label.config(
            text=f"产品种类：{len(products)} 种  |  总库存：{total_stock} 件  |  总价值：{total_value:.2f} 元"
        )

    def _set_status(self, msg, success=True):
        prefix = "✅ " if success else "❌ "
        self.status_label.config(text=prefix + msg if msg else "就绪")

    # ---------- 添加产品 ----------
    def add_product(self):
        dlg = AddProductDialog(self.root)
        self.root.wait_window(dlg.top)
        if not dlg.result:
            return
        name, price, stock = dlg.result
        if name in products:
            products[name]["stock"] += stock
            msg = f"已为「{name}」追加 {stock} 件库存"
        else:
            products[name] = {"price": price, "stock": stock}
            msg = f"已添加新产品「{name}」"
        save_data()
        self.refresh_all()
        self._set_status(msg)

    # ---------- 销售产品 ----------
    def sell_product(self):
        if not products:
            messagebox.showwarning("提示", "暂无产品，请先添加产品！")
            return
        dlg = SellProductDialog(self.root, products)
        self.root.wait_window(dlg.top)
        if not dlg.result:
            return
        name, qty = dlg.result
        p = products[name]
        if qty > p["stock"]:
            messagebox.showerror("错误", f"库存不足！「{name}」当前仅 {p['stock']} 件。")
            return
        p["stock"] -= qty
        today = get_today()
        init_daily_sales(today)
        daily_sales[today][name] = daily_sales[today].get(name, 0) + qty
        save_data()
        self.refresh_all()
        amount = qty * p["price"]
        self._set_status(f"销售成功：{name} × {qty} 件 = {amount:.2f} 元")

    # ---------- 回退销售 ----------
    def undo_sale(self):
        if not daily_sales:
            messagebox.showinfo("提示", "暂无销售记录，无法回退！")
            return
        dlg = UndoSaleDialog(self.root, products, daily_sales)
        self.root.wait_window(dlg.top)
        if not dlg.result:
            return
        date_str, name, qty = dlg.result
        products[name]["stock"] += qty
        daily_sales[date_str][name] -= qty
        if daily_sales[date_str][name] <= 0:
            del daily_sales[date_str][name]
        if not daily_sales[date_str]:
            del daily_sales[date_str]
        save_data()
        self.refresh_all()
        amount = qty * products[name]["price"]
        self._set_status(f"已回退：{name} × {qty} 件，退还 {amount:.2f} 元")
        messagebox.showinfo("成功",
            f"✅ 回退成功！\n\n产品：{name}\n数量：{qty} 件\n退还金额：{amount:.2f} 元\n当前库存：{products[name]['stock']} 件")

    # ---------- 今日统计 ----------
    def show_daily_stats(self):
        today = get_today()
        sales = daily_sales.get(today, {})
        win = tk.Toplevel(self.root)
        win.title(f"📊 {today} 销售统计")
        win.geometry("560x480")
        win.transient(self.root)
        win.grab_set()

        frame = ttk.Frame(win, padding="15")
        frame.pack(fill=tk.BOTH, expand=True)
        ttk.Label(frame, text=f"📅 {today} 销售明细",
                  font=("Microsoft YaHei", 13, "bold")).pack(pady=(0, 12))

        if not sales:
            ttk.Label(frame, text="今日暂无销售记录",
                      font=("Microsoft YaHei", 11)).pack(pady=30)
        else:
            cols = ("name", "qty", "price", "amount")
            tree = ttk.Treeview(frame, columns=cols, show="headings", height=10)
            for col, text, w in [("name", "产品名称", 160), ("qty", "卖出数量", 100),
                                 ("price", "单价 (元)", 130), ("amount", "销售额 (元)", 130)]:
                tree.heading(col, text=text)
                tree.column(col, width=w, anchor=tk.CENTER)
            total_qty = 0
            total_amount = 0.0
            for name, qty in sales.items():
                price = products[name]["price"] if name in products else 0
                amount = qty * price
                total_qty += qty
                total_amount += amount
                tree.insert("", tk.END, values=(name, qty, f"{price:.2f}", f"{amount:.2f}"))
            tree.pack(fill=tk.BOTH, expand=True)
            ttk.Label(frame, text=f"💵 合计：卖出 {total_qty} 件  |  总销售额 {total_amount:.2f} 元",
                      font=("Microsoft YaHei", 11, "bold"), foreground="#27ae60").pack(pady=10)

        ttk.Separator(frame, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=10)
        ttk.Label(frame, text="📦 剩余库存汇总",
                  font=("Microsoft YaHei", 11, "bold")).pack(anchor=tk.W)
        rem_qty = sum(p["stock"] for p in products.values())
        rem_val = sum(p["price"] * p["stock"] for p in products.values())
        ttk.Label(frame, text=f"剩余总数量：{rem_qty} 件").pack(anchor=tk.W, pady=2)
        ttk.Label(frame, text=f"剩余总价值：{rem_val:.2f} 元").pack(anchor=tk.W, pady=2)
        ttk.Button(frame, text="关闭", command=win.destroy, width=15).pack(pady=15)

    # ---------- 历史记录 ----------
    def show_history(self):
        win = tk.Toplevel(self.root)
        win.title("📜 历史销售记录")
        win.geometry("620x520")
        win.transient(self.root)
        win.grab_set()

        frame = ttk.Frame(win, padding="15")
        frame.pack(fill=tk.BOTH, expand=True)
        ttk.Label(frame, text="历史销售记录（按日期倒序）",
                  font=("Microsoft YaHei", 13, "bold")).pack(pady=(0, 12))

        if not daily_sales:
            ttk.Label(frame, text="暂无任何销售记录",
                      font=("Microsoft YaHei", 11)).pack(pady=30)
        else:
            text_frame = ttk.Frame(frame)
            text_frame.pack(fill=tk.BOTH, expand=True)
            text_widget = tk.Text(text_frame, font=("Microsoft YaHei", 10), wrap=tk.WORD, height=18)
            scrollbar = ttk.Scrollbar(text_frame, orient=tk.VERTICAL, command=text_widget.yview)
            text_widget.configure(yscrollcommand=scrollbar.set, state=tk.DISABLED)
            text_widget.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
            scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

            text_widget.configure(state=tk.NORMAL)
            for date in sorted(daily_sales.keys(), reverse=True):
                sales = daily_sales[date]
                if not sales:
                    continue
                total_qty = sum(sales.values())
                total_amount = sum(qty * products[n]["price"] for n, qty in sales.items() if n in products)
                text_widget.insert(tk.END, f"\n{'═'*50}\n")
                text_widget.insert(tk.END, f"📅 {date}  |  共 {total_qty} 件  |  销售额 {total_amount:.2f} 元\n")
                text_widget.insert(tk.END, f"{'─'*50}\n")
                for name, qty in sales.items():
                    price = products[name]["price"] if name in products else 0
                    text_widget.insert(tk.END, f"  • {name}：{qty} 件 × {price:.2f} = {qty*price:.2f} 元\n")
            text_widget.configure(state=tk.DISABLED)

        ttk.Button(frame, text="关闭", command=win.destroy, width=15).pack(pady=15)

    # ---------- 恢复出厂设置 ----------
    def factory_reset(self):
        pwd_dlg = PasswordDialog(self.root, "请输入管理员密码")
        self.root.wait_window(pwd_dlg.top)
        if not pwd_dlg.result or pwd_dlg.result != RESET_PASSWORD:
            if pwd_dlg.result:
                messagebox.showerror("错误", "密码错误！")
            return
        if not messagebox.askyesno("⚠️ 确认恢复出厂设置",
                "此操作将清空所有产品数据和销售记录，且不可恢复！\n\n确定要继续吗？",
                icon=messagebox.WARNING):
            return
        if not messagebox.askyesno("最后确认",
                "真的确定要清空所有数据吗？\n\n所有产品、库存、销售记录都将被永久删除！",
                icon=messagebox.WARNING):
            return
        global products, daily_sales
        products.clear()
        daily_sales.clear()
        save_data()
        self.refresh_all()
        self._set_status("已恢复出厂设置，所有数据已清空")
        messagebox.showinfo("完成", "✅ 已恢复出厂设置，所有数据已清空！")


# ============================================================
#  对话框：密码
# ============================================================
class PasswordDialog:
    def __init__(self, parent, title="密码验证"):
        self.result = None
        self.top = tk.Toplevel(parent)
        self.top.title(title)
        self.top.geometry("300x160")
        self.top.transient(parent)
        self.top.grab_set()
        self.top.resizable(False, False)

        frame = ttk.Frame(self.top, padding="20")
        frame.pack(fill=tk.BOTH, expand=True)
        ttk.Label(frame, text="🔒 请输入密码：", font=("Microsoft YaHei", 11)).pack(pady=(5, 10))
        self.entry = ttk.Entry(frame, show="*", width=25, justify=tk.CENTER)
        self.entry.pack(pady=5)
        self.entry.focus()

        btn_frame = ttk.Frame(frame)
        btn_frame.pack(pady=15)
        ttk.Button(btn_frame, text="确定", command=self._ok, width=10).pack(side=tk.LEFT, padx=8)
        ttk.Button(btn_frame, text="取消", command=self.top.destroy, width=10).pack(side=tk.LEFT, padx=8)
        self.top.bind("<Return>", lambda e: self._ok())
        self.top.bind("<Escape>", lambda e: self.top.destroy())

    def _ok(self):
        pwd = self.entry.get().strip()
        if not pwd:
            messagebox.showwarning("提示", "密码不能为空！")
            return
        self.result = pwd
        self.top.destroy()


# ============================================================
#  对话框：添加产品
# ============================================================
class AddProductDialog:
    def __init__(self, parent):
        self.result = None
        self.top = tk.Toplevel(parent)
        self.top.title("添加产品 / 追加库存")
        self.top.geometry("360x260")
        self.top.transient(parent)
        self.top.grab_set()
        self.top.resizable(False, False)

        frame = ttk.Frame(self.top, padding="20")
        frame.pack(fill=tk.BOTH, expand=True)

        ttk.Label(frame, text="产品名称：").grid(row=0, column=0, sticky=tk.W, pady=8)
        self.name_entry = ttk.Entry(frame, width=25)
        self.name_entry.grid(row=0, column=1, pady=8)
        self.name_entry.focus()

        ttk.Label(frame, text="单价 (元)：").grid(row=1, column=0, sticky=tk.W, pady=8)
        self.price_entry = ttk.Entry(frame, width=25)
        self.price_entry.grid(row=1, column=1, pady=8)

        ttk.Label(frame, text="库存数量：").grid(row=2, column=0, sticky=tk.W, pady=8)
        self.stock_entry = ttk.Entry(frame, width=25)
        self.stock_entry.grid(row=2, column=1, pady=8)

        ttk.Label(frame, text="💡 若产品已存在，将追加库存", foreground="#888").grid(row=3, column=0, columnspan=2, pady=5)

        btn_frame = ttk.Frame(frame)
        btn_frame.grid(row=4, column=0, columnspan=2, pady=12)
        ttk.Button(btn_frame, text="确定", command=self._ok, width=10).pack(side=tk.LEFT, padx=10)
        ttk.Button(btn_frame, text="取消", command=self.top.destroy, width=10).pack(side=tk.LEFT, padx=10)
        self.top.bind("<Return>", lambda e: self._ok())
        self.top.bind("<Escape>", lambda e: self.top.destroy())

    def _ok(self):
        name = self.name_entry.get().strip()
        price_str = self.price_entry.get().strip()
        stock_str = self.stock_entry.get().strip()
        if not name:
            messagebox.showwarning("提示", "产品名称不能为空！")
            return
        if name in products:
            try:
                stock = int(stock_str)
                if stock <= 0:
                    raise ValueError
            except ValueError:
                messagebox.showwarning("提示", "请输入有效的库存数量（正整数）！")
                return
            self.result = (name, 0, stock)
        else:
            try:
                price = float(price_str)
                if price < 0:
                    raise ValueError
            except ValueError:
                messagebox.showwarning("提示", "请输入有效的单价（非负数字）！")
                return
            try:
                stock = int(stock_str)
                if stock < 0:
                    raise ValueError
            except ValueError:
                messagebox.showwarning("提示", "请输入有效的库存数量（非负整数）！")
                return
            self.result = (name, price, stock)
        self.top.destroy()


# ============================================================
#  对话框：销售产品
# ============================================================
class SellProductDialog:
    def __init__(self, parent, products_dict):
        self.result = None
        self.products = products_dict
        self.top = tk.Toplevel(parent)
        self.top.title("销售产品")
        self.top.geometry("380x280")
        self.top.transient(parent)
        self.top.grab_set()
        self.top.resizable(False, False)

        frame = ttk.Frame(self.top, padding="20")
        frame.pack(fill=tk.BOTH, expand=True)

        ttk.Label(frame, text="选择产品：").grid(row=0, column=0, sticky=tk.W, pady=8)
        self.names = list(products_dict.keys())
        self.var = tk.StringVar()
        self.combo = ttk.Combobox(frame, textvariable=self.var, values=self.names, state="readonly", width=23)
        self.combo.grid(row=0, column=1, pady=8)
        if self.names:
            self.combo.current(0)
        self.combo.bind("<<ComboboxSelected>>", self._on_select)

        ttk.Label(frame, text="当前库存：").grid(row=1, column=0, sticky=tk.W, pady=8)
        self.stock_lbl = ttk.Label(frame, text="-", foreground="#27ae60")
        self.stock_lbl.grid(row=1, column=1, sticky=tk.W, pady=8)

        ttk.Label(frame, text="单价：").grid(row=2, column=0, sticky=tk.W, pady=8)
        self.price_lbl = ttk.Label(frame, text="-")
        self.price_lbl.grid(row=2, column=1, sticky=tk.W, pady=8)

        ttk.Label(frame, text="销售数量：").grid(row=3, column=0, sticky=tk.W, pady=8)
        self.qty_entry = ttk.Entry(frame, width=25)
        self.qty_entry.grid(row=3, column=1, pady=8)
        self.qty_entry.focus()

        btn_frame = ttk.Frame(frame)
        btn_frame.grid(row=4, column=0, columnspan=2, pady=12)
        ttk.Button(btn_frame, text="确定销售", command=self._ok, width=12).pack(side=tk.LEFT, padx=10)
        ttk.Button(btn_frame, text="取消", command=self.top.destroy, width=10).pack(side=tk.LEFT, padx=10)
        self.top.bind("<Return>", lambda e: self._ok())
        self.top.bind("<Escape>", lambda e: self.top.destroy())
        if self.names:
            self._on_select(None)

    def _on_select(self, _event):
        name = self.var.get()
        if name and name in self.products:
            p = self.products[name]
            self.stock_lbl.config(text=f"{p['stock']} 件")
            self.price_lbl.config(text=f"{p['price']:.2f} 元")

    def _ok(self):
        name = self.var.get()
        if not name:
            messagebox.showwarning("提示", "请选择产品！")
            return
        try:
            qty = int(self.qty_entry.get().strip())
            if qty <= 0:
                raise ValueError
        except ValueError:
            messagebox.showwarning("提示", "请输入有效的销售数量（正整数）！")
            return
        self.result = (name, qty)
        self.top.destroy()


# ============================================================
#  对话框：回退销售
# ============================================================
class UndoSaleDialog:
    def __init__(self, parent, products_dict, sales_data):
        self.result = None
        self.products = products_dict
        self.sales = sales_data
        self.top = tk.Toplevel(parent)
        self.top.title("回退销售记录")
        self.top.geometry("460x440")
        self.top.transient(parent)
        self.top.grab_set()
        self.top.resizable(False, False)

        frame = ttk.Frame(self.top, padding="15")
        frame.pack(fill=tk.BOTH, expand=True)

        ttk.Label(frame, text="选择日期：", font=("Microsoft YaHei", 10, "bold")).grid(row=0, column=0, sticky=tk.W, pady=5)
        self.dates = sorted(sales_data.keys(), reverse=True)
        self.date_var = tk.StringVar()
        self.date_combo = ttk.Combobox(frame, textvariable=self.date_var, values=self.dates, state="readonly", width=20)
        self.date_combo.grid(row=0, column=1, sticky=tk.W, pady=5, padx=5)
        if self.dates:
            self.date_combo.current(0)
        self.date_combo.bind("<<ComboboxSelected>>", self._on_date_change)

        ttk.Label(frame, text="销售记录：", font=("Microsoft YaHei", 10, "bold")).grid(row=1, column=0, sticky=tk.NW, pady=5)
        list_frame = ttk.Frame(frame)
        list_frame.grid(row=1, column=1, pady=5, padx=5, sticky=tk.W)

        cols = ("name", "qty", "amount")
        self.tree = ttk.Treeview(list_frame, columns=cols, show="headings", height=9)
        self.tree.heading("name", text="产品名称")
        self.tree.heading("qty", text="卖出数量")
        self.tree.heading("amount", text="销售额")
        self.tree.column("name", width=130, anchor=tk.CENTER)
        self.tree.column("qty", width=80, anchor=tk.CENTER)
        self.tree.column("amount", width=100, anchor=tk.CENTER)
        self.tree.pack(fill=tk.BOTH, expand=True)
        self.tree.bind("<<TreeviewSelect>>", self._on_select)

        ttk.Label(frame, text="回退数量：", font=("Microsoft YaHei", 10, "bold")).grid(row=2, column=0, sticky=tk.W, pady=5)
        self.qty_entry = ttk.Entry(frame, width=22)
        self.qty_entry.grid(row=2, column=1, sticky=tk.W, pady=5, padx=5)

        ttk.Label(frame, text="💡 选中记录后自动填入全部数量，可修改", foreground="#888").grid(row=3, column=0, columnspan=2, pady=5, sticky=tk.W)

        btn_frame = ttk.Frame(frame)
        btn_frame.grid(row=4, column=0, columnspan=2, pady=12)
        ttk.Button(btn_frame, text="确认回退", command=self._ok, width=12).pack(side=tk.LEFT, padx=10)
        ttk.Button(btn_frame, text="取消", command=self.top.destroy, width=10).pack(side=tk.LEFT, padx=10)
        self.top.bind("<Return>", lambda e: self._ok())
        self.top.bind("<Escape>", lambda e: self.top.destroy())
        if self.dates:
            self._on_date_change(None)

    def _on_date_change(self, _event):
        for item in self.tree.get_children():
            self.tree.delete(item)
        date_str = self.date_var.get()
        if date_str and date_str in self.sales:
            for name, qty in self.sales[date_str].items():
                price = self.products[name]["price"] if name in self.products else 0
                self.tree.insert("", tk.END, values=(name, qty, f"{qty*price:.2f}"))

    def _on_select(self, _event):
        selected = self.tree.selection()
        if selected:
            qty = self.tree.item(selected[0])["values"][1]
            self.qty_entry.delete(0, tk.END)
            self.qty_entry.insert(0, str(qty))

    def _ok(self):
        date_str = self.date_var.get()
        if not date_str:
            messagebox.showwarning("提示", "请选择日期！")
            return
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("提示", "请选择要回退的销售记录！")
            return
        item = self.tree.item(selected[0])
        name = item["values"][0]
        max_qty = item["values"][1]
        try:
            qty = int(self.qty_entry.get().strip())
            if qty <= 0:
                raise ValueError
            if qty > max_qty:
                messagebox.showwarning("提示", f"回退数量不能超过当天卖出数量（{max_qty} 件）！")
                return
        except ValueError:
            messagebox.showwarning("提示", "请输入有效的回退数量（正整数）！")
            return
        if not messagebox.askyesno("确认回退",
                f"确定要回退以下销售记录吗？\n\n日期：{date_str}\n产品：{name}\n回退数量：{qty} 件\n\n库存将相应增加。"):
            return
        self.result = (date_str, name, qty)
        self.top.destroy()


# ============================================================
#  入口
# ============================================================
def main():
    load_data()
    root = tk.Tk()
    app = InventoryApp(root)

    def _on_closing():
        save_data()
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", _on_closing)
    root.mainloop()


if __name__ == "__main__":
    main()
