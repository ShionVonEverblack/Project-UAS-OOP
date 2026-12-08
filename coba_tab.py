import tkinter as tk
from gui.tab_study import TabStudy
from storage import Repository

root = tk.Tk()
TabStudy(root, Repository(), lambda: None).pack(fill="both", expand=True)
root.mainloop()