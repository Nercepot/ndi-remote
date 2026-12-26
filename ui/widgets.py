"""
Современные виджеты для NDI Remote Panel.
"""

import tkinter as tk


class ModernButton(tk.Button):
    """Современная кнопка с закруглёнными углами."""
    
    def __init__(self, parent, text="", bg="#3B82F6", fg="#FFFFFF", 
                font=("Segoe UI", 12), command=None, **kwargs):
        super().__init__(parent, text=text, bg=bg, fg=fg, 
                        font=font, bd=0, relief="flat", 
                        activebackground=bg, activeforeground=fg,
                        command=command, **kwargs)
        
        self.original_bg = bg
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
    
    def _on_enter(self, event):
        self.configure(bg=self.cget("activebackground"))
    
    def _on_leave(self, event):
        self.configure(bg=self.original_bg)


class ModernLabel(tk.Label):
    """Современная метка."""
    
    def __init__(self, parent, text="", bg="#1E293B", fg="#F8FAFC", 
                font=("Segoe UI", 10), **kwargs):
        super().__init__(parent, text=text, bg=bg, fg=fg, 
                        font=font, **kwargs)


class ModernFrame(tk.Frame):
    """Современный фрейм с закруглёнными углами."""
    
    def __init__(self, parent, bg="#1E293B", **kwargs):
        super().__init__(parent, bg=bg, **kwargs)
