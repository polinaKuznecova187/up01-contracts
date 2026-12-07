import customtkinter as ctk
from tkinter import ttk, messagebox, filedialog
import requests

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

API_URL = "http://127.0.0.1:8000"

class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Учет договоров сервисной компании")
        self.geometry("1100x750")
        
        # --- ЛЕВОЕ МЕНЮ ---
        self.sidebar_frame = ctk.CTkFrame(self, width=200, corner_radius=0)
        self.sidebar_frame.pack(side="left", fill="y")
        self.logo_label = ctk.CTkLabel(self.sidebar_frame, text="СЕРВИС\nКОМПАНИЯ", font=ctk.CTkFont(size=20, weight="bold"))
        self.logo_label.pack(pady=30, padx=20)
        self.btn_nav_cp = ctk.CTkButton(self.sidebar_frame, text="Контрагенты", command=lambda: self.tabview.set("Контрагенты"))
        self.btn_nav_cp.pack(pady=10, padx=20)
        self.btn_nav_contracts = ctk.CTkButton(self.sidebar_frame, text="Договоры", command=lambda: self.tabview.set("Договоры"))
        self.btn_nav_contracts.pack(pady=10, padx=20)
        self.btn_nav_stages = ctk.CTkButton(self.sidebar_frame, text="Этапы работ", command=lambda: self.tabview.set("Этапы"))
        self.btn_nav_stages.pack(pady=10, padx=20)
        self.btn_nav_reports = ctk.CTkButton(self.sidebar_frame, text="Отчеты", command=lambda: self.tabview.set("Отчеты"), fg_color="#FF9800")
        self.btn_nav_reports.pack(pady=10, padx=20)

        # --- ВКЛАДКИ ---
        self.tabview = ctk.CTkTabview(self)
        self.tabview.pack(side="right", fill="both", expand=True, padx=20, pady=20)
        self.tab_cp = self.tabview.add("Контрагенты")
        self.tab_contracts = self.tabview.add("Договоры")
        self.tab_stages = self.tabview.add("Этапы")
        self.tab_reports = self.tabview.add("Отчеты")

        # Настройка стилей таблиц
        style = ttk.Style()
        style.theme_use("default")
        style.configure("Treeview", background="#2b2b2b", foreground="white", fieldbackground="#2b2b2b", borderwidth=0)
        style.configure("Treeview.Heading", background="#1f1f1f", foreground="white", font=('Arial', 10, 'bold'))

        self.setup_cp_tab()
        self.setup_contracts_tab()
        self.setup_stages_tab()
        self.setup_reports_tab()

        self.cp_dict = {}
        self.contract_dict = {}

        self.load_counterparties()
        self.load_contracts()
        self.load_stages()

    def refresh_dropdowns(self):
        try:
            resp = requests.get(f"{API_URL}/counterparties")
            if resp.status_code == 200:
                self.cp_dict = {item['id']: item['name'] for item in resp.json()}
                self.cb_cp_contract.configure(values=[f"{k} - {v}" for k, v in self.cp_dict.items()])
        except: pass
        try:
            resp = requests.get(f"{API_URL}/contracts")
            if resp.status_code == 200:
                self.contract_dict = {item['id']: item['contract_number'] for item in resp.json()}
                self.cb_contract_stage.configure(values=[f"{k} - {v}" for k, v in self.contract_dict.items()])
        except: pass

    # --- ВКЛАДКА КОНТРАГЕНТЫ ---
    def setup_cp_tab(self):
        columns = ("id", "name", "inn", "contact_person", "phone")
        self.tree_cp = ttk.Treeview(self.tab_cp, columns=columns, show="headings", height=10)
        for col, text in zip(columns, ["ID", "Наименование", "ИНН", "Контактное лицо", "Телефон"]):
            self.tree_cp.heading(col, text=text)
        self.tree_cp.column("id", width=40, anchor="center")
        self.tree_cp.column("name", width=250)
        self.tree_cp.pack(fill="both", expand=True, padx=10, pady=10)
        self.tree_cp.bind("<Double-1>", self.on_cp_double_click)

        self.form_cp = ctk.CTkFrame(self.tab_cp, fg_color="transparent")
        self.form_cp.pack(fill="x", padx=10, pady=5)
        self.entry_cp_id = ctk.CTkEntry(self.form_cp, width=50, placeholder_text="ID")
        self.entry_cp_id.grid(row=0, column=0, padx=5, pady=5)
        self.entry_cp_name = ctk.CTkEntry(self.form_cp, width=200, placeholder_text="Наименование")
        self.entry_cp_name.grid(row=0, column=1, padx=5, pady=5)
        self.entry_cp_inn = ctk.CTkEntry(self.form_cp, width=120, placeholder_text="ИНН")
        self.entry_cp_inn.grid(row=0, column=2, padx=5, pady=5)
        self.entry_cp_contact = ctk.CTkEntry(self.form_cp, width=150, placeholder_text="Контактное лицо")
        self.entry_cp_contact.grid(row=1, column=0, columnspan=2, padx=5, pady=5)
        self.entry_cp_phone = ctk.CTkEntry(self.form_cp, width=150, placeholder_text="Телефон")
        self.entry_cp_phone.grid(row=1, column=2, padx=5, pady=5)

        self.btn_cp_frame = ctk.CTkFrame(self.tab_cp, fg_color="transparent")
        self.btn_cp_frame.pack(fill="x", padx=10, pady=10)
        ctk.CTkButton(self.btn_cp_frame, text="Обновить", command=self.load_counterparties, fg_color="#2196F3").pack(side="left", padx=5)
        ctk.CTkButton(self.btn_cp_frame, text="Добавить", command=self.add_counterparty, fg_color="#4CAF50").pack(side="left", padx=5)
        ctk.CTkButton(self.btn_cp_frame, text="Редактировать", command=self.update_counterparty, fg_color="#FF9800").pack(side="left", padx=5)
        ctk.CTkButton(self.btn_cp_frame, text="Удалить", command=self.delete_counterparty, fg_color="#f44336").pack(side="left", padx=5)

    def load_counterparties(self):
        try:
            response = requests.get(f"{API_URL}/counterparties")
            if response.status_code == 200:
                data = response.json()
                for row in self.tree_cp.get_children(): self.tree_cp.delete(row)
                for item in data:
                    self.tree_cp.insert("", "end", values=(item.get("id"), item.get("name"), item.get("inn"), item.get("contact_person"), item.get("phone")))
        except: pass
        self.refresh_dropdowns()

    def on_cp_double_click(self, event):
        selected = self.tree_cp.selection()
        if selected:
            item = self.tree_cp.item(selected[0])['values']
            self.entry_cp_id.delete(0, 'end'); self.entry_cp_id.insert(0, item[0])
            self.entry_cp_name.delete(0, 'end'); self.entry_cp_name.insert(0, item[1])
            self.entry_cp_inn.delete(0, 'end'); self.entry_cp_inn.insert(0, item[2])
            self.entry_cp_contact.delete(0, 'end'); self.entry_cp_contact.insert(0, item[3])
            self.entry_cp_phone.delete(0, 'end'); self.entry_cp_phone.insert(0, item[4])

    def clear_cp_form(self):
        for e in [self.entry_cp_id, self.entry_cp_name, self.entry_cp_inn, self.entry_cp_contact, self.entry_cp_phone]: e.delete(0, 'end')

    def add_counterparty(self):
        data = {"name": self.entry_cp_name.get(), "inn": self.entry_cp_inn.get(), "contact_person": self.entry_cp_contact.get(), "phone": self.entry_cp_phone.get()}
        try: requests.post(f"{API_URL}/counterparties", json=data); self.load_counterparties(); self.clear_cp_form()
        except: messagebox.showerror("Ошибка", "Не удалось добавить")

    def update_counterparty(self):
        cp_id = self.entry_cp_id.get()
        if not cp_id: return messagebox.showwarning("Внимание", "Выберите запись!")
        data = {"name": self.entry_cp_name.get(), "inn": self.entry_cp_inn.get(), "contact_person": self.entry_cp_contact.get(), "phone": self.entry_cp_phone.get()}
        try: requests.put(f"{API_URL}/counterparties/{cp_id}", json=data); self.load_counterparties(); self.clear_cp_form()
        except: messagebox.showerror("Ошибка", "Не удалось обновить")

    def delete_counterparty(self):
        cp_id = self.entry_cp_id.get()
        if not cp_id: return messagebox.showwarning("Внимание", "Выберите запись!")
        if messagebox.askyesno("Подтверждение", "Удалить запись?"):
            try: requests.delete(f"{API_URL}/counterparties/{cp_id}"); self.load_counterparties(); self.clear_cp_form()
            except: messagebox.showerror("Ошибка", "Нельзя удалить (возможно, есть договоры)")

    # --- ВКЛАДКА ДОГОВОРЫ ---
    def setup_contracts_tab(self):
        columns = ("id", "number", "counterparty", "subject", "amount", "status")
        self.tree_contracts = ttk.Treeview(self.tab_contracts, columns=columns, show="headings", height=10)
        for col, text in zip(columns, ["ID", "Номер", "Контрагент", "Предмет", "Сумма", "Статус"]):
            self.tree_contracts.heading(col, text=text)
        self.tree_contracts.column("id", width=40, anchor="center")
        self.tree_contracts.pack(fill="both", expand=True, padx=10, pady=10)
        self.tree_contracts.bind("<Double-1>", self.on_contract_double_click)

        self.form_c = ctk.CTkFrame(self.tab_contracts, fg_color="transparent")
        self.form_c.pack(fill="x", padx=10, pady=5)
        self.entry_c_id = ctk.CTkEntry(self.form_c, width=50, placeholder_text="ID")
        self.entry_c_id.grid(row=0, column=0, padx=5, pady=5)
        self.entry_c_number = ctk.CTkEntry(self.form_c, width=150, placeholder_text="Номер договора")
        self.entry_c_number.grid(row=0, column=1, padx=5, pady=5)
        ctk.CTkLabel(self.form_c, text="Контрагент:").grid(row=0, column=2, padx=5)
        self.cb_cp_contract = ctk.CTkComboBox(self.form_c, values=[], width=200)
        self.cb_cp_contract.grid(row=0, column=3, padx=5, pady=5)
        self.entry_c_subject = ctk.CTkEntry(self.form_c, width=250, placeholder_text="Предмет договора")
        self.entry_c_subject.grid(row=1, column=0, columnspan=2, padx=5, pady=5)
        self.entry_c_amount = ctk.CTkEntry(self.form_c, width=120, placeholder_text="Сумма")
        self.entry_c_amount.grid(row=1, column=2, padx=5, pady=5)
        self.entry_c_status = ctk.CTkEntry(self.form_c, width=120, placeholder_text="Статус")
        self.entry_c_status.grid(row=1, column=3, padx=5, pady=5)
        self.entry_c_sign_date = ctk.CTkEntry(self.form_c, width=120, placeholder_text="Дата подписания")
        self.entry_c_sign_date.grid(row=2, column=0, padx=5, pady=5)
        self.entry_c_start_date = ctk.CTkEntry(self.form_c, width=120, placeholder_text="Дата начала")
        self.entry_c_start_date.grid(row=2, column=1, padx=5, pady=5)
        self.entry_c_end_date = ctk.CTkEntry(self.form_c, width=120, placeholder_text="Дата окончания")
        self.entry_c_end_date.grid(row=2, column=2, padx=5, pady=5)

        self.btn_c_frame = ctk.CTkFrame(self.tab_contracts, fg_color="transparent")
        self.btn_c_frame.pack(fill="x", padx=10, pady=10)
        ctk.CTkButton(self.btn_c_frame, text="Обновить", command=self.load_contracts, fg_color="#2196F3").pack(side="left", padx=5)
        ctk.CTkButton(self.btn_c_frame, text="Добавить", command=self.add_contract, fg_color="#4CAF50").pack(side="left", padx=5)
        ctk.CTkButton(self.btn_c_frame, text="Редактировать", command=self.update_contract, fg_color="#FF9800").pack(side="left", padx=5)
        ctk.CTkButton(self.btn_c_frame, text="Удалить", command=self.delete_contract, fg_color="#f44336").pack(side="left", padx=5)

    def load_contracts(self):
        try:
            response = requests.get(f"{API_URL}/contracts")
            if response.status_code == 200:
                data = response.json()
                for row in self.tree_contracts.get_children(): self.tree_contracts.delete(row)
                for item in data:
                    self.tree_contracts.insert("", "end", values=(item.get("id"), item.get("contract_number"), item.get("counterparty_name"), item.get("subject"), item.get("total_amount"), item.get("status")))
        except: pass
        self.refresh_dropdowns()

    def on_contract_double_click(self, event):
        selected = self.tree_contracts.selection()
        if selected:
            item = self.tree_contracts.item(selected[0])['values']
            self.entry_c_id.delete(0, 'end'); self.entry_c_id.insert(0, item[0])
            self.entry_c_number.delete(0, 'end'); self.entry_c_number.insert(0, item[1])
            for k, v in self.cp_dict.items():
                if v == item[2]: self.cb_cp_contract.set(f"{k} - {v}"); break
            self.entry_c_subject.delete(0, 'end'); self.entry_c_subject.insert(0, item[3])
            self.entry_c_amount.delete(0, 'end'); self.entry_c_amount.insert(0, item[4])
            self.entry_c_status.delete(0, 'end'); self.entry_c_status.insert(0, item[5])

    def clear_c_form(self):
        for e in [self.entry_c_id, self.entry_c_number, self.entry_c_subject, self.entry_c_amount, self.entry_c_status, self.entry_c_sign_date, self.entry_c_start_date, self.entry_c_end_date]: e.delete(0, 'end')
        self.cb_cp_contract.set("")

    def _get_contract_data(self):
        cp_str = self.cb_cp_contract.get()
        if not cp_str: return messagebox.showwarning("Внимание", "Выберите контрагента!")
        return {
            "contract_number": self.entry_c_number.get(),
            "counterparty_id": int(cp_str.split(" - ")[0]),
            "subject": self.entry_c_subject.get(),
            "total_amount": float(self.entry_c_amount.get() or 0),
            "sign_date": self.entry_c_sign_date.get() or "2024-01-01",
            "start_date": self.entry_c_start_date.get() or "2024-01-01",
            "end_date": self.entry_c_end_date.get() or "2024-12-31",
            "status": self.entry_c_status.get() or "Active"
        }

    def add_contract(self):
        data = self._get_contract_data()
        if not data: return
        try: requests.post(f"{API_URL}/contracts", json=data); self.load_contracts(); self.clear_c_form()
        except Exception as e: messagebox.showerror("Ошибка", f"Проверьте формат дат (ГГГГ-ММ-ДД).\n{e}")

    def update_contract(self):
        c_id = self.entry_c_id.get()
        if not c_id: return messagebox.showwarning("Внимание", "Выберите запись!")
        data = self._get_contract_data()
        if not data: return
        try: requests.put(f"{API_URL}/contracts/{c_id}", json=data); self.load_contracts(); self.clear_c_form()
        except Exception as e: messagebox.showerror("Ошибка", f"Не удалось обновить.\n{e}")

    def delete_contract(self):
        c_id = self.entry_c_id.get()
        if not c_id: return messagebox.showwarning("Внимание", "Выберите запись!")
        if messagebox.askyesno("Подтверждение", "Удалить договор?"):
            try: requests.delete(f"{API_URL}/contracts/{c_id}"); self.load_contracts(); self.clear_c_form()
            except: messagebox.showerror("Ошибка", "Нельзя удалить (возможно, есть этапы)")

    # --- ВКЛАДКА ЭТАПЫ ---
    def setup_stages_tab(self):
        columns = ("id", "contract", "stage_name", "cost", "deadline", "status")
        self.tree_stages = ttk.Treeview(self.tab_stages, columns=columns, show="headings", height=10)
        for col, text in zip(columns, ["ID", "Договор", "Название этапа", "Стоимость", "Срок", "Статус"]):
            self.tree_stages.heading(col, text=text)
        self.tree_stages.column("id", width=40, anchor="center")
        self.tree_stages.pack(fill="both", expand=True, padx=10, pady=10)
        self.tree_stages.bind("<Double-1>", self.on_stage_double_click)

        self.form_s = ctk.CTkFrame(self.tab_stages, fg_color="transparent")
        self.form_s.pack(fill="x", padx=10, pady=5)
        self.entry_s_id = ctk.CTkEntry(self.form_s, width=50, placeholder_text="ID")
        self.entry_s_id.grid(row=0, column=0, padx=5, pady=5)
        ctk.CTkLabel(self.form_s, text="Договор:").grid(row=0, column=1, padx=5)
        self.cb_contract_stage = ctk.CTkComboBox(self.form_s, values=[], width=200)
        self.cb_contract_stage.grid(row=0, column=2, padx=5, pady=5)
        self.entry_s_name = ctk.CTkEntry(self.form_s, width=200, placeholder_text="Название этапа")
        self.entry_s_name.grid(row=0, column=3, padx=5, pady=5)
        self.entry_s_cost = ctk.CTkEntry(self.form_s, width=100, placeholder_text="Стоимость")
        self.entry_s_cost.grid(row=1, column=0, columnspan=2, padx=5, pady=5)
        self.entry_s_deadline = ctk.CTkEntry(self.form_s, width=120, placeholder_text="Срок (ГГГГ-ММ-ДД)")
        self.entry_s_deadline.grid(row=1, column=2, padx=5, pady=5)
        self.entry_s_status = ctk.CTkEntry(self.form_s, width=120, placeholder_text="Статус")
        self.entry_s_status.grid(row=1, column=3, padx=5, pady=5)

        self.btn_s_frame = ctk.CTkFrame(self.tab_stages, fg_color="transparent")
        self.btn_s_frame.pack(fill="x", padx=10, pady=10)
        ctk.CTkButton(self.btn_s_frame, text="Обновить", command=self.load_stages, fg_color="#2196F3").pack(side="left", padx=5)
        ctk.CTkButton(self.btn_s_frame, text="Добавить", command=self.add_stage, fg_color="#4CAF50").pack(side="left", padx=5)
        ctk.CTkButton(self.btn_s_frame, text="Редактировать", command=self.update_stage, fg_color="#FF9800").pack(side="left", padx=5)
        ctk.CTkButton(self.btn_s_frame, text="Удалить", command=self.delete_stage, fg_color="#f44336").pack(side="left", padx=5)

    def load_stages(self):
        try:
            response = requests.get(f"{API_URL}/stages")
            if response.status_code == 200:
                data = response.json()
                for row in self.tree_stages.get_children(): self.tree_stages.delete(row)
                for item in data:
                    self.tree_stages.insert("", "end", values=(item.get("id"), item.get("contract_number"), item.get("stage_name"), item.get("planned_cost"), item.get("deadline"), item.get("status")))
        except: pass
        self.refresh_dropdowns()

    def on_stage_double_click(self, event):
        selected = self.tree_stages.selection()
        if selected:
            item = self.tree_stages.item(selected[0])['values']
            self.entry_s_id.delete(0, 'end'); self.entry_s_id.insert(0, item[0])
            for k, v in self.contract_dict.items():
                if v == item[1]: self.cb_contract_stage.set(f"{k} - {v}"); break
            self.entry_s_name.delete(0, 'end'); self.entry_s_name.insert(0, item[2])
            self.entry_s_cost.delete(0, 'end'); self.entry_s_cost.insert(0, item[3])
            self.entry_s_deadline.delete(0, 'end'); self.entry_s_deadline.insert(0, item[4])
            self.entry_s_status.delete(0, 'end'); self.entry_s_status.insert(0, item[5])

    def clear_s_form(self):
        for e in [self.entry_s_id, self.entry_s_name, self.entry_s_cost, self.entry_s_deadline, self.entry_s_status]: e.delete(0, 'end')
        self.cb_contract_stage.set("")

    def _get_stage_data(self):
        c_str = self.cb_contract_stage.get()
        if not c_str: return messagebox.showwarning("Внимание", "Выберите договор!")
        return {
            "contract_id": int(c_str.split(" - ")[0]),
            "stage_name": self.entry_s_name.get(),
            "planned_cost": float(self.entry_s_cost.get() or 0),
            "deadline": self.entry_s_deadline.get() or "2024-12-31",
            "status": self.entry_s_status.get() or "In Progress"
        }

    def add_stage(self):
        data = self._get_stage_data()
        if not data: return
        try: requests.post(f"{API_URL}/stages", json=data); self.load_stages(); self.clear_s_form()
        except Exception as e: messagebox.showerror("Ошибка", f"Проверьте дату (ГГГГ-ММ-ДД).\n{e}")

    def update_stage(self):
        s_id = self.entry_s_id.get()
        if not s_id: return messagebox.showwarning("Внимание", "Выберите запись!")
        data = self._get_stage_data()
        if not data: return
        try: requests.put(f"{API_URL}/stages/{s_id}", json=data); self.load_stages(); self.clear_s_form()
        except Exception as e: messagebox.showerror("Ошибка", f"Не удалось обновить.\n{e}")

    def delete_stage(self):
        s_id = self.entry_s_id.get()
        if not s_id: return messagebox.showwarning("Внимание", "Выберите запись!")
        if messagebox.askyesno("Подтверждение", "Удалить этап?"):
            try: requests.delete(f"{API_URL}/stages/{s_id}"); self.load_stages(); self.clear_s_form()
            except: messagebox.showerror("Ошибка", "Не удалось удалить")

    # --- ВКЛАДКА ОТЧЕТЫ ---
    def setup_reports_tab(self):
        frame_export = ctk.CTkFrame(self.tab_reports)
        frame_export.pack(fill="x", padx=20, pady=20)
        ctk.CTkLabel(frame_export, text="Экспорт документов", font=ctk.CTkFont(size=16, weight="bold")).pack(pady=10)
        
        frame_id = ctk.CTkFrame(frame_export, fg_color="transparent")
        frame_id.pack(pady=5)
        ctk.CTkLabel(frame_id, text="ID записи:").pack(side="left", padx=5)
        self.entry_export_id = ctk.CTkEntry(frame_id, width=100)
        self.entry_export_id.pack(side="left", padx=5)

        ctk.CTkButton(frame_export, text="📄 Скачать договор (Word)", command=self.export_word, fg_color="#2196F3").pack(pady=5)
        ctk.CTkButton(frame_export, text="📊 Скачать реестр (Excel)", command=self.export_excel, fg_color="#4CAF50").pack(pady=5)
        ctk.CTkButton(frame_export, text="📑 Скачать акт (PDF)", command=self.export_pdf, fg_color="#f44336").pack(pady=5)

        ctk.CTkLabel(self.tab_reports, text="Импорт данных", font=ctk.CTkFont(size=16, weight="bold")).pack(pady=(20, 10))
        frame_import = ctk.CTkFrame(self.tab_reports)
        frame_import.pack(fill="x", padx=20, pady=10)
        ctk.CTkButton(frame_import, text="📥 Импортировать контрагентов (CSV)", command=self.import_csv, fg_color="#FF9800").pack(pady=10)

    def export_word(self):
        c_id = self.entry_export_id.get()
        if not c_id: return messagebox.showwarning("Внимание", "Введите ID договора!")
        try:
            response = requests.get(f"{API_URL}/export/contract/{c_id}/docx")
            if response.status_code == 200:
                with open(f"Договор_{c_id}.docx", "wb") as f: f.write(response.content)
                messagebox.showinfo("Успех", f"Файл сохранен в папку с проектом!")
            else: messagebox.showerror("Ошибка", "Договор не найден")
        except Exception as e: messagebox.showerror("Ошибка", f"{e}")

    def export_excel(self):
        try:
            response = requests.get(f"{API_URL}/export/contracts/xlsx")
            if response.status_code == 200:
                with open("Реестр_договоров.xlsx", "wb") as f: f.write(response.content)
                messagebox.showinfo("Успех", "Файл сохранен в папку с проектом!")
            else: messagebox.showerror("Ошибка", "Ошибка сервера")
        except Exception as e: messagebox.showerror("Ошибка", f"{e}")

    def export_pdf(self):
        s_id = self.entry_export_id.get()
        if not s_id: return messagebox.showwarning("Внимание", "Введите ID этапа!")
        try:
            response = requests.get(f"{API_URL}/export/stage/{s_id}/pdf")
            if response.status_code == 200:
                with open(f"Акт_этапа_{s_id}.pdf", "wb") as f: f.write(response.content)
                messagebox.showinfo("Успех", f"Файл сохранен в папку с проектом!")
            else: messagebox.showerror("Ошибка", "Этап не найден")
        except Exception as e: messagebox.showerror("Ошибка", f"{e}")

    def import_csv(self):
        filepath = filedialog.askopenfilename(title="Выберите CSV файл", filetypes=(("CSV files", "*.csv"), ("All files", "*.*")))
        if not filepath: return
        try:
            with open(filepath, 'rb') as f:
                files = {'file': (filepath.split('/')[-1], f, 'text/csv')}
                response = requests.post(f"{API_URL}/import/counterparties/csv", files=files)
            if response.status_code == 200:
                result = response.json()
                messagebox.showinfo("Успех", result['message'])
                self.load_counterparties()
            else:
                messagebox.showerror("Ошибка", f"Не удалось импортировать:\n{response.json().get('detail')}")
        except Exception as e: messagebox.showerror("Ошибка", f"{e}")

if __name__ == "__main__":
    app = App()
    app.mainloop()