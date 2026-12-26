"""
FIFINE D6 Button Configuration Editor.
Редактор конфигурации кнопок для Fifine D6 Stream Deck.

Позволяет:
- Редактировать действия кнопок
- Добавлять новые кнопки
- Удалить кнопки
- Сохранить/загрузить конфигурацию
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import json
import os


class FifineD6ConfigEditor:
    """Редактор конфигурации кнопок Fifine D6."""
    
    def __init__(self, root, app=None):
        self.root = root
        self.app = app  # ссылка на главное приложение
        self.root.title("FIFINE D6 Button Configuration")
        self.root.geometry("900x700")
        
        self.config_file = os.path.join(
            os.path.dirname(os.path.abspath(__file__)), "config_d6.json"
        )
        self.config = self.load_config()
        
        self._setup_ui()
    
    def load_config(self):
        """Загружает конфигурацию из файла."""
        try:
            with open(self.config_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            print(f"Config load error: {e}")
            return {
                "version": "1.0",
                "device": "FIFINE D6",
                "layout": "2x5",
                "buttons": {
                    "row1_col1": {"id": "0", "row": 1, "col": 1, "action": "pgm", "label": "PGM 1", "source_index": 0},
                    "row1_col2": {"id": "1", "row": 1, "col": 2, "action": "pgm", "label": "PGM 2", "source_index": 1},
                    "row1_col3": {"id": "2", "row": 1, "col": 3, "action": "pgm", "label": "PGM 3", "source_index": 2},
                    "row1_col4": {"id": "3", "row": 1, "col": 4, "action": "pgm", "label": "PGM 4", "source_index": 3},
                    "row1_col5": {"id": "4", "row": 1, "col": 5, "action": "cut", "label": "CUT"},
                    "row2_col1": {"id": "5", "row": 2, "col": 1, "action": "pvs", "label": "PVS 1", "source_index": 0},
                    "row2_col2": {"id": "6", "row": 2, "col": 2, "action": "pvs", "label": "PVS 2", "source_index": 1},
                    "row2_col3": {"id": "7", "row": 2, "col": 3, "action": "pvs", "label": "PVS 3", "source_index": 2},
                    "row2_col4": {"id": "8", "row": 2, "col": 4, "action": "pvs", "label": "PVS 4", "source_index": 3},
                    "row2_col5": {"id": "9", "row": 2, "col": 5, "action": "fade", "label": "FADE"},
                }
            }
    
    def save_config(self):
        """Сохраняет конфигурацию в файл."""
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(self.config, f, indent=2, ensure_ascii=False)
            print(f"Config saved to {self.config_file}")
            return True
        except Exception as e:
            print(f"Config save error: {e}")
            return False
    
    def _setup_ui(self):
        """Создаёт интерфейс редактора."""
        # Верхняя панель
        top_frame = tk.Frame(self.root, bg='#2a2a2a')
        top_frame.pack(fill="x", padx=10, pady=10)
        
        tk.Label(
            top_frame,
            text="FIFINE D6 Button Configuration Editor",
            bg='#2a2a2a',
            fg='white',
            font=("Segoe UI", 12, "bold")
        ).pack(anchor="w")
        
        # Кнопки управления
        btn_frame = tk.Frame(top_frame, bg='#2a2a2a')
        btn_frame.pack(anchor="w", pady=5)
        
        tk.Button(btn_frame, text="💾 Save", command=self._on_save, bg='#4CAF50', fg='white').pack(side="left", padx=2)
        tk.Button(btn_frame, text="📂 Load", command=self._on_load, bg='#2196F3', fg='white').pack(side="left", padx=2)
        tk.Button(btn_frame, text="➕ Add Button", command=self._on_add_button, bg='#FF9800', fg='white').pack(side="left", padx=2)
        tk.Button(btn_frame, text="🔄 Reset", command=self._on_reset, bg='#f44336', fg='white').pack(side="left", padx=2)
        
        # Таблица кнопок
        tree_frame = tk.Frame(self.root, bg='#1a1a1a')
        tree_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        columns = ("id", "row", "col", "action", "label", "source_index", "description")
        self.tree = ttk.Treeview(tree_frame, columns=columns, show="headings", height=15)
        
        # Заголовки
        self.tree.heading("id", text="ID")
        self.tree.heading("row", text="Row")
        self.tree.heading("col", text="Col")
        self.tree.heading("action", text="Action")
        self.tree.heading("label", text="Label")
        self.tree.heading("source_index", text="Source Index")
        self.tree.heading("description", text="Description")
        
        self.tree.column("id", width=50)
        self.tree.column("row", width=50)
        self.tree.column("col", width=50)
        self.tree.column("action", width=100)
        self.tree.column("label", width=100)
        self.tree.column("source_index", width=100)
        self.tree.column("description", width=300)
        
        scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscroll=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        self.tree.pack(side="left", fill="both", expand=True)
        
        # Заполняем таблицу
        self._populate_tree()
        
        # Привязываем события
        self.tree.bind("<Double-1>", self._on_double_click)
        self.tree.bind("<Delete>", self._on_delete)
        
        # Нижняя панель
        bottom_frame = tk.Frame(self.root, bg='#2a2a2a')
        bottom_frame.pack(fill="x", padx=10, pady=10)
        
        tk.Label(
            bottom_frame,
            text="Double-click to edit | Delete to remove | 10 buttons + 2 knobs",
            bg='#2a2a2a',
            fg='#aaaaaa',
            font=("Segoe UI", 9)
        ).pack(anchor="w")
    
    def _populate_tree(self):
        """Заполняет таблицу данными из config."""
        # Очистить
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # Добавить кнопки
        for key, btn in self.config["buttons"].items():
            self.tree.insert("", "end", values=(
                btn.get("id", ""),
                btn.get("row", ""),
                btn.get("col", ""),
                btn.get("action", ""),
                btn.get("label", ""),
                btn.get("source_index", ""),
                btn.get("description", ""),
            ), tags=(key,))
    
    def _on_save(self):
        """Обработка кнопки Save."""
        if self.save_config():
            # Обновляем таблицу
            self._populate_tree()
            messagebox.showinfo("Success", "Configuration saved successfully!")
    
    def _on_load(self):
        """Обработка кнопки Load."""
        file_path = filedialog.askopenfilename(
            title="Load Configuration",
            filetypes=[("JSON Files", "*.json")],
            initialdir=os.path.dirname(os.path.abspath(__file__))
        )
        if file_path:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    self.config = json.load(f)
                self._populate_tree()
                messagebox.showinfo("Success", "Configuration loaded successfully!")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to load config: {e}")
    
    def _on_add_button(self):
        """Обработка кнопки Add Button."""
        # Создаём диалог для добавления кнопки
        dialog = tk.Toplevel(self.root)
        dialog.title("Add New Button")
        dialog.geometry("400x400")
        dialog.configure(bg='#2a2a2a')
        
        tk.Label(dialog, text="Button ID (0-9):", bg='#2a2a2a', fg='white').pack(pady=5)
        entry_id = tk.Entry(dialog, width=30)
        entry_id.pack(pady=5)
        
        tk.Label(dialog, text="Action (pgm/pvs/cut/fade/source_prev/source_next):", bg='#2a2a2a', fg='white').pack(pady=5)
        entry_action = tk.Entry(dialog, width=30)
        entry_action.pack(pady=5)
        
        tk.Label(dialog, text="Label:", bg='#2a2a2a', fg='white').pack(pady=5)
        entry_label = tk.Entry(dialog, width=30)
        entry_label.pack(pady=5)
        
        tk.Label(dialog, text="Source Index (0-9):", bg='#2a2a2a', fg='white').pack(pady=5)
        entry_source = tk.Entry(dialog, width=30)
        entry_source.pack(pady=5)
        
        tk.Label(dialog, text="Description:", bg='#2a2a2a', fg='white').pack(pady=5)
        entry_desc = tk.Entry(dialog, width=30)
        entry_desc.pack(pady=5)
        
        def on_confirm():
            btn_id = entry_id.get().strip()
            action = entry_action.get().strip()
            label = entry_label.get().strip()
            source_index = entry_source.get().strip()
            description = entry_desc.get().strip()
            
            if btn_id and action and label:
                new_btn = {
                    "id": btn_id,
                    "action": action,
                    "label": label,
                    "description": description,
                }
                if source_index:
                    new_btn["source_index"] = int(source_index)
                
                # Добавляем в config
                self.config["buttons"][f"custom_{btn_id}"] = new_btn
                self._populate_tree()
                dialog.destroy()
            else:
                messagebox.showerror("Error", "ID, Action, and Label are required!")
        
        tk.Button(dialog, text="Add", command=on_confirm, bg='#4CAF50', fg='white').pack(pady=10)
        tk.Button(dialog, text="Cancel", command=dialog.destroy, bg='#f44336', fg='white').pack(pady=5)
    
    def _on_delete(self, event=None):
        """Обработка удаления кнопки."""
        selected = self.tree.selection()
        if selected:
            item = self.tree.item(selected[0])
            tags = item["tags"]
            if tags:
                tag = tags[0]
                if tag in self.config["buttons"]:
                    del self.config["buttons"][tag]
                    self._populate_tree()
    
    def _on_double_click(self, event):
        """Обработка двойного клика — редактирование."""
        selected = self.tree.selection()
        if selected:
            item = self.tree.item(selected[0])
            values = item["values"]
            tag = item["tags"][0] if item["tags"] else None
            
            if tag and tag in self.config["buttons"]:
                btn = self.config["buttons"][tag]
                
                # Создаём диалог редактирования
                dialog = tk.Toplevel(self.root)
                dialog.title(f"Edit Button: {btn.get('label', '')}")
                dialog.geometry("400x350")
                dialog.configure(bg='#2a2a2a')
                
                tk.Label(dialog, text="Action:", bg='#2a2a2a', fg='white').pack(pady=5)
                entry_action = tk.Entry(dialog, width=30)
                entry_action.insert(0, btn.get("action", ""))
                entry_action.pack(pady=5)
                
                tk.Label(dialog, text="Label:", bg='#2a2a2a', fg='white').pack(pady=5)
                entry_label = tk.Entry(dialog, width=30)
                entry_label.insert(0, btn.get("label", ""))
                entry_label.pack(pady=5)
                
                tk.Label(dialog, text="Source Index:", bg='#2a2a2a', fg='white').pack(pady=5)
                entry_source = tk.Entry(dialog, width=30)
                entry_source.insert(0, str(btn.get("source_index", "")))
                entry_source.pack(pady=5)
                
                tk.Label(dialog, text="Description:", bg='#2a2a2a', fg='white').pack(pady=5)
                entry_desc = tk.Entry(dialog, width=30)
                entry_desc.insert(0, btn.get("description", ""))
                entry_desc.pack(pady=5)
                
                def on_update():
                    btn["action"] = entry_action.get().strip() or btn["action"]
                    btn["label"] = entry_label.get().strip() or btn["label"]
                    btn["description"] = entry_desc.get().strip()
                    
                    source = entry_source.get().strip()
                    if source:
                        btn["source_index"] = int(source)
                    elif "source_index" in btn:
                        del btn["source_index"]
                    
                    self._populate_tree()
                    dialog.destroy()
                
                tk.Button(dialog, text="Update", command=on_update, bg='#4CAF50', fg='white').pack(pady=10)
                tk.Button(dialog, text="Cancel", command=dialog.destroy, bg='#f44336', fg='white').pack(pady=5)
    
    def _on_reset(self):
        """Обработка кнопки Reset."""
        if messagebox.askyesno("Reset", "Reset to default configuration?"):
            self.config = self.load_config()
            self._populate_tree()
            self.save_config()
    
    def get_action_map(self):
        """Возвращает маппинг кнопки -> действие для Stream Deck plugin."""
        action_map = {}
        for key, btn in self.config["buttons"].items():
            action_uuid = f"com.ndi.remote.action.{btn['action']}"
            action_map[key] = {
                "uuid": action_uuid,
                "action": btn["action"],
                "label": btn["label"],
            }
        return action_map


def get_d6_config():
    """Загружает конфигурацию Fifine D6."""
    config_file = os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "config_d6.json"
    )
    try:
        with open(config_file, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        print(f"Config load error: {e}")
        return None


if __name__ == "__main__":
    root = tk.Tk()
    editor = FifineD6ConfigEditor(root)
    root.mainloop()
