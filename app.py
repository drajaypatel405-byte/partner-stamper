"""Partner Stamper - joins each partner's header and footer onto your image(s)."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from PIL import Image, ImageTk

import merge

APP_NAME = "Partner Stamper"

if getattr(sys, "frozen", False):          # running as .exe
    BASE_DIR = os.path.dirname(sys.executable)
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

PARTNERS_DIR = os.path.join(BASE_DIR, "partners")
DEFAULT_OUT = os.path.join(BASE_DIR, "output")
FILETYPES = [("Images", "*.png *.jpg *.jpeg *.webp *.bmp *.tif *.tiff"), ("All files", "*.*")]


def open_folder(path: str) -> None:
    os.makedirs(path, exist_ok=True)
    if sys.platform.startswith("win"):
        os.startfile(path)  # type: ignore[attr-defined]
    elif sys.platform == "darwin":
        subprocess.Popen(["open", path])
    else:
        subprocess.Popen(["xdg-open", path])


class PartnerDialog(tk.Toplevel):
    """Add a new partner or replace an existing partner's header/footer."""

    def __init__(self, master, name: str = ""):
        super().__init__(master)
        self.title("Partner")
        self.resizable(False, False)
        self.transient(master)
        self.result = False
        self.header = tk.StringVar()
        self.footer = tk.StringVar()
        self.name = tk.StringVar(value=name)

        f = ttk.Frame(self, padding=12)
        f.pack(fill="both")
        ttk.Label(f, text="Partner name:").grid(row=0, column=0, sticky="w")
        e = ttk.Entry(f, textvariable=self.name, width=40)
        e.grid(row=0, column=1, columnspan=2, sticky="we", pady=3)
        if name:
            e.state(["disabled"])
        for r, (label, var) in enumerate([("Header image:", self.header), ("Footer image:", self.footer)], 1):
            ttk.Label(f, text=label).grid(row=r, column=0, sticky="w")
            ttk.Entry(f, textvariable=var, width=40).grid(row=r, column=1, sticky="we", pady=3)
            ttk.Button(f, text="Browse…", command=lambda v=var: self._pick(v)).grid(row=r, column=2, padx=(6, 0))
        ttk.Label(f, text="Leave header or footer empty to keep the current one.",
                  foreground="#666").grid(row=3, column=0, columnspan=3, sticky="w", pady=(4, 8))
        b = ttk.Frame(f)
        b.grid(row=4, column=0, columnspan=3, sticky="e")
        ttk.Button(b, text="Cancel", command=self.destroy).pack(side="right")
        ttk.Button(b, text="Save", command=self._save).pack(side="right", padx=6)
        self.grab_set()
        e.focus_set()

    def _pick(self, var):
        p = filedialog.askopenfilename(parent=self, filetypes=FILETYPES)
        if p:
            var.set(p)

    def _save(self):
        name = self.name.get().strip()
        bad = set('\\/:*?"<>|')
        if not name or any(c in bad for c in name):
            messagebox.showerror(APP_NAME, 'Enter a partner name (no \\ / : * ? " < > |).', parent=self)
            return
        folder = os.path.join(PARTNERS_DIR, name)
        is_new = not os.path.isdir(folder)
        if is_new and not (self.header.get() or self.footer.get()):
            messagebox.showerror(APP_NAME, "Pick at least a header or a footer image.", parent=self)
            return
        os.makedirs(folder, exist_ok=True)
        for kind, var in (("header", self.header), ("footer", self.footer)):
            src = var.get().strip()
            if not src:
                continue
            for old in os.listdir(folder):  # remove previous header/footer
                if old.lower().startswith(kind):
                    os.remove(os.path.join(folder, old))
            shutil.copy2(src, os.path.join(folder, kind + os.path.splitext(src)[1].lower()))
        self.result = True
        self.destroy()


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(APP_NAME)
        self.geometry("900x620")
        self.minsize(780, 520)
        self.images: list[str] = []
        self.partners: list[merge.Partner] = []
        self.mode = tk.StringVar(value=merge.MODE_STACK)
        self.fmt = tk.StringVar(value="same")
        self.out_dir = tk.StringVar(value=DEFAULT_OUT)
        self._build()
        self.refresh_partners()

    # ---------- layout ----------
    def _build(self):
        root = ttk.Frame(self, padding=10)
        root.pack(fill="both", expand=True)
        root.columnconfigure(0, weight=1)
        root.columnconfigure(1, weight=1)
        root.rowconfigure(0, weight=1)

        # Step 1: images
        left = ttk.LabelFrame(root, text=" 1. Your image(s) ", padding=8)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        left.rowconfigure(0, weight=1)
        left.columnconfigure(0, weight=1)
        self.img_list = tk.Listbox(left, selectmode="extended", activestyle="none")
        self.img_list.grid(row=0, column=0, columnspan=3, sticky="nsew")
        ttk.Button(left, text="Add images…", command=self.add_images).grid(row=1, column=0, sticky="w", pady=(6, 0))
        ttk.Button(left, text="Remove selected", command=self.remove_images).grid(row=1, column=1, pady=(6, 0))
        ttk.Button(left, text="Clear", command=self.clear_images).grid(row=1, column=2, sticky="e", pady=(6, 0))

        # Step 2: partners
        right = ttk.LabelFrame(root, text=" 2. Partners (header + footer) ", padding=8)
        right.grid(row=0, column=1, sticky="nsew", padx=(6, 0))
        right.rowconfigure(0, weight=1)
        right.columnconfigure(0, weight=1)
        self.tree = ttk.Treeview(right, columns=("header", "footer"), show="tree headings", selectmode="extended")
        self.tree.heading("#0", text="Partner")
        self.tree.heading("header", text="Header")
        self.tree.heading("footer", text="Footer")
        self.tree.column("#0", width=170)
        self.tree.column("header", width=70, anchor="center")
        self.tree.column("footer", width=70, anchor="center")
        self.tree.grid(row=0, column=0, columnspan=4, sticky="nsew")
        self.tree.bind("<Double-1>", lambda e: self.edit_partner())
        btns = ttk.Frame(right)
        btns.grid(row=1, column=0, columnspan=4, sticky="we", pady=(6, 0))
        ttk.Button(btns, text="Select all", command=self.select_all).pack(side="left")
        ttk.Button(btns, text="+ Add partner", command=self.add_partner).pack(side="left", padx=4)
        ttk.Button(btns, text="Edit", command=self.edit_partner).pack(side="left")
        ttk.Button(btns, text="Delete", command=self.delete_partner).pack(side="left", padx=4)
        ttk.Button(btns, text="Open folder", command=lambda: open_folder(PARTNERS_DIR)).pack(side="right")
        ttk.Button(btns, text="Refresh", command=self.refresh_partners).pack(side="right", padx=4)

        # Step 3: options + run
        opt = ttk.LabelFrame(root, text=" 3. Output ", padding=8)
        opt.grid(row=1, column=0, columnspan=2, sticky="we", pady=(10, 0))
        opt.columnconfigure(1, weight=1)
        ttk.Label(opt, text="Placement:").grid(row=0, column=0, sticky="w")
        m = ttk.Frame(opt)
        m.grid(row=0, column=1, columnspan=3, sticky="w")
        ttk.Radiobutton(m, text="Add above & below image (image gets taller)",
                        variable=self.mode, value=merge.MODE_STACK).pack(side="left")
        ttk.Radiobutton(m, text="Place over image's top & bottom edge",
                        variable=self.mode, value=merge.MODE_OVERLAY).pack(side="left", padx=12)
        ttk.Label(opt, text="Format:").grid(row=1, column=0, sticky="w", pady=4)
        ttk.Combobox(opt, textvariable=self.fmt, values=["same", "png", "jpg"], width=8,
                     state="readonly").grid(row=1, column=1, sticky="w")
        ttk.Label(opt, text="Save to:").grid(row=2, column=0, sticky="w")
        ttk.Entry(opt, textvariable=self.out_dir).grid(row=2, column=1, sticky="we")
        ttk.Button(opt, text="Browse…", command=self.pick_out).grid(row=2, column=2, padx=4)
        ttk.Button(opt, text="Open", command=lambda: open_folder(self.out_dir.get())).grid(row=2, column=3)

        run = ttk.Frame(root)
        run.grid(row=2, column=0, columnspan=2, sticky="we", pady=(10, 0))
        run.columnconfigure(1, weight=1)
        ttk.Button(run, text="Preview", command=self.preview).grid(row=0, column=0)
        self.progress = ttk.Progressbar(run, mode="determinate")
        self.progress.grid(row=0, column=1, sticky="we", padx=10)
        self.go_btn = ttk.Button(run, text="▶  Generate", command=self.generate)
        self.go_btn.grid(row=0, column=2)
        self.status = ttk.Label(root, text="", foreground="#444")
        self.status.grid(row=3, column=0, columnspan=2, sticky="w", pady=(6, 0))

    # ---------- images ----------
    def add_images(self):
        for p in filedialog.askopenfilenames(filetypes=FILETYPES):
            if p not in self.images:
                self.images.append(p)
                self.img_list.insert("end", os.path.basename(p))
        self._status()

    def remove_images(self):
        for i in reversed(self.img_list.curselection()):
            self.img_list.delete(i)
            del self.images[i]
        self._status()

    def clear_images(self):
        self.images.clear()
        self.img_list.delete(0, "end")
        self._status()

    # ---------- partners ----------
    def refresh_partners(self):
        selected = set(self.tree.selection())
        self.tree.delete(*self.tree.get_children())
        self.partners = merge.load_partners(PARTNERS_DIR)
        for p in self.partners:
            self.tree.insert("", "end", iid=p.name, text=p.name,
                             values=("✔" if p.header else "—", "✔" if p.footer else "—"))
        keep = [s for s in selected if self.tree.exists(s)]
        if keep:
            self.tree.selection_set(keep)
        self._status()

    def select_all(self):
        self.tree.selection_set(self.tree.get_children())

    def add_partner(self):
        d = PartnerDialog(self)
        self.wait_window(d)
        if d.result:
            self.refresh_partners()

    def edit_partner(self):
        sel = self.tree.selection()
        if len(sel) != 1:
            messagebox.showinfo(APP_NAME, "Select one partner to edit.")
            return
        d = PartnerDialog(self, name=sel[0])
        self.wait_window(d)
        if d.result:
            self.refresh_partners()

    def delete_partner(self):
        sel = self.tree.selection()
        if not sel:
            return
        if messagebox.askyesno(APP_NAME, f"Delete {len(sel)} partner(s) and their header/footer files?\n\n"
                               + "\n".join(sel)):
            for name in sel:
                shutil.rmtree(os.path.join(PARTNERS_DIR, name), ignore_errors=True)
            self.refresh_partners()

    def chosen_partners(self) -> list[merge.Partner]:
        sel = set(self.tree.selection())
        return [p for p in self.partners if p.name in sel and p.ok]

    # ---------- output ----------
    def pick_out(self):
        d = filedialog.askdirectory(initialdir=self.out_dir.get())
        if d:
            self.out_dir.set(d)

    def _status(self, text: str | None = None):
        if text is None:
            text = (f"{len(self.images)} image(s) • {len(self.partners)} partner(s) found in: {PARTNERS_DIR}")
        self.status.config(text=text)

    def _check(self) -> list[merge.Partner] | None:
        if not self.images:
            messagebox.showwarning(APP_NAME, "Add at least one image (step 1).")
            return None
        parts = self.chosen_partners()
        if not parts:
            messagebox.showwarning(APP_NAME, "Select at least one partner (step 2).\nTip: click 'Select all'.")
            return None
        return parts

    def preview(self):
        parts = self._check()
        if not parts:
            return
        idx = self.img_list.curselection()
        src = self.images[idx[0] if idx else 0]
        try:
            img = merge.compose(src, parts[0], self.mode.get())
        except Exception as e:
            messagebox.showerror(APP_NAME, f"Could not build preview:\n{e}")
            return
        win = tk.Toplevel(self)
        win.title(f"Preview – {parts[0].name} – {os.path.basename(src)}")
        maxw, maxh = int(self.winfo_screenwidth() * 0.8), int(self.winfo_screenheight() * 0.8)
        img.thumbnail((maxw, maxh), Image.LANCZOS)
        photo = ImageTk.PhotoImage(img)
        lbl = ttk.Label(win, image=photo)
        lbl.image = photo
        lbl.pack()

    def generate(self):
        parts = self._check()
        if not parts:
            return
        jobs = [(s, p) for p in parts for s in self.images]
        mode, fmt, out = self.mode.get(), self.fmt.get(), self.out_dir.get()
        self.go_btn.state(["disabled"])
        self.progress.config(maximum=len(jobs), value=0)

        def work():
            errors = []
            for i, (src, p) in enumerate(jobs, 1):
                try:
                    merge.save(merge.compose(src, p, mode), merge.output_path(out, p, src, fmt), src)
                except Exception as e:
                    errors.append(f"{p.name} / {os.path.basename(src)}: {e}")
                self.after(0, self._tick, i, len(jobs), p.name)
            self.after(0, self._done, len(jobs), errors, out)

        threading.Thread(target=work, daemon=True).start()

    def _tick(self, i, n, name):
        self.progress.config(value=i)
        self._status(f"Working… {i}/{n}  ({name})")

    def _done(self, n, errors, out):
        self.go_btn.state(["!disabled"])
        ok = n - len(errors)
        self._status(f"Done: {ok} file(s) saved to {out}")
        if errors:
            messagebox.showwarning(APP_NAME, f"{ok} saved, {len(errors)} failed:\n\n" + "\n".join(errors[:15]))
        elif messagebox.askyesno(APP_NAME, f"Done! {ok} image(s) created.\n\nOpen the output folder?"):
            open_folder(out)


if __name__ == "__main__":
    App().mainloop()
