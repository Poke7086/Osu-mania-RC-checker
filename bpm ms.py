import os
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

BG, CARD, INPUT_BG, BORDER = "#141419", "#1d1d24", "#272730", "#2f2f3b"
FG, MUTED, ACCENT = "#eae8f0", "#8e899e", "#ff66ab"
SNAPS = [1, 2, 3, 4, 5, 6, 7, 8, 9, 12, 16]

class SlimScrollbar(tk.Canvas):
    def __init__(self, parent, command, **kw):
        super().__init__(parent, width=6, bg=CARD, highlightthickness=0, bd=0, **kw)
        self.command = command
        self.thumb = self.create_rectangle(1, 0, 5, 40, fill="#3c3c4a", outline="")
        self.bind("<ButtonPress-1>", self._drag)
        self.bind("<B1-Motion>", self._drag)

    def set(self, lo, hi):
        lo, hi = float(lo), float(hi)
        if lo <= 0.0 and hi >= 1.0:
            self.coords(self.thumb, 0, 0, 0, 0)
            return
        h = max(self.winfo_height(), 1)
        self.coords(self.thumb, 1, lo * h, 5, max(hi * h, lo * h + 24))

    def _drag(self, e):
        h = max(self.winfo_height(), 1)
        self.command("moveto", max(0.0, min(1.0, e.y / h)))

def setup_style():
    st = ttk.Style()
    st.theme_use("clam")
    st.configure("Treeview", background=CARD, foreground=FG, fieldbackground=CARD, borderwidth=0, rowheight=25, font=("Consolas", 10))
    st.configure("Treeview.Heading", background="#24242d", foreground=ACCENT, borderwidth=0, font=("Segoe UI", 9, "bold"))
    st.map("Treeview", background=[("selected", "#31313d")])
    st.layout("Treeview", [("Treeview.treearea", {"sticky": "nswe"})])

class App:
    def __init__(self, root):
        self.root = root
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.root.geometry("510x530+200+150")
        self.root.configure(bg=BORDER)
        setup_style()

        self.red_lines = []
        self.collapsed = set()
        self._drag_pos = (0, 0)

        shell = tk.Frame(root, bg=BG)
        shell.pack(fill=tk.BOTH, expand=True, padx=1, pady=1)

        # Dark Mode Title Bar
        tbar = tk.Frame(shell, bg="#191920", height=28)
        tbar.pack(fill=tk.X)
        tbar.pack_propagate(False)
        lbl_t = tk.Label(tbar, text="  osu!mania BPM & Snap ms", bg="#191920", fg=ACCENT, font=("Segoe UI", 9, "bold"))
        lbl_t.pack(side=tk.LEFT)
        for w in (tbar, lbl_t):
            w.bind("<ButtonPress-1>", self._start_move)
            w.bind("<B1-Motion>", self._do_move)

        tk.Button(tbar, text="✕", command=root.destroy, bg="#191920", fg=MUTED, activebackground="#ff5c5c", activeforeground="#fff", relief=tk.FLAT, bd=0, padx=10).pack(side=tk.RIGHT, fill=tk.Y)
        self.top_btn = tk.Button(tbar, text="Pin: ON", command=self.toggle_top, bg="#191920", fg=ACCENT, activebackground="#272730", activeforeground=FG, relief=tk.FLAT, bd=0, padx=8, font=("Segoe UI", 8, "bold"))
        self.top_btn.pack(side=tk.RIGHT, fill=tk.Y)

        # Compact Control Card
        top = tk.Frame(shell, bg=CARD, padx=10, pady=8)
        top.pack(fill=tk.X, padx=8, pady=8)

        btn_p = {"bg": ACCENT, "fg": "#fff", "activebackground": "#e05292", "activeforeground": "#fff", "relief": tk.FLAT, "padx": 8, "pady": 2, "font": ("Segoe UI", 9, "bold")}
        btn_s = {"bg": "#30303c", "fg": FG, "activebackground": "#404050", "activeforeground": "#fff", "relief": tk.FLAT, "padx": 8, "pady": 2, "font": ("Segoe UI", 9)}
        ent_c = {"bg": INPUT_BG, "fg": FG, "insertbackground": "#fff", "relief": tk.FLAT, "font": ("Consolas", 10), "highlightbackground": BORDER, "highlightthickness": 1}

        r1 = tk.Frame(top, bg=CARD)
        r1.pack(fill=tk.X)
        tk.Button(r1, text="Select .osu", command=self.load_osu, **btn_p).pack(side=tk.LEFT)
        self.info_lbl = tk.Label(r1, text="", bg=CARD, fg=MUTED, font=("Segoe UI", 9))
        self.info_lbl.pack(side=tk.LEFT, padx=(8, 0))

        r2 = tk.Frame(top, bg=CARD)
        r2.pack(fill=tk.X, pady=(7, 0))

        tk.Label(r2, text="BPM:", bg=CARD, fg=FG, font=("Segoe UI", 9)).pack(side=tk.LEFT)
        self.bpm_var = tk.StringVar(value="180")
        e_bpm = tk.Entry(r2, textvariable=self.bpm_var, width=6, **ent_c)
        e_bpm.pack(side=tk.LEFT, padx=(3, 10))
        e_bpm.bind("<Return>", lambda _: self.calc_manual())

        tk.Label(r2, text="Base:", bg=CARD, fg=FG, font=("Segoe UI", 9)).pack(side=tk.LEFT)
        self.base_var = tk.StringVar(value="180")
        e_base = tk.Entry(r2, textvariable=self.base_var, width=5, **ent_c)
        e_base.pack(side=tk.LEFT, padx=(3, 10))
        for ev in ("<Return>", "<FocusOut>"):
            e_base.bind(ev, lambda _: self.render())

        tk.Label(r2, text="RC (Red/Yel):", bg=CARD, fg=FG, font=("Segoe UI", 9)).pack(side=tk.LEFT)
        self.rc_red = tk.StringVar(value="28")
        self.rc_yel = tk.StringVar(value="35")
        for idx, var in enumerate((self.rc_red, self.rc_yel)):
            ent = tk.Entry(r2, textvariable=var, width=3, **ent_c)
            ent.pack(side=tk.LEFT, padx=(3, 0) if idx == 0 else (3, 10))
            for ev in ("<Return>", "<FocusOut>"):
                ent.bind(ev, lambda _: self.render())

        tk.Button(r2, text="Calc", command=self.calc_manual, **btn_s).pack(side=tk.LEFT)

        # Slim Side-by-Side Tables
        main = tk.Frame(shell, bg=BG)
        main.pack(fill=tk.BOTH, expand=True, padx=8, pady=(0, 8))
        main.columnconfigure(0, weight=3)
        main.columnconfigure(1, weight=2)
        main.rowconfigure(0, weight=1)

        self.tree_l = self._make_panel(main, 0, "Selected Diff / BPM", [("bpm", "BPM", 96), ("snap", "Snap", 56), ("ms", "ms", 85)])
        self.tree_l.bind("<ButtonRelease-1>", self._on_left_click)
        self.tree_r, self.lbl_r = self._make_panel(main, 1, "180 BPM Base", [("snap", "Snap", 58), ("ms", "Base ms", 85)], ret_lbl=True)
        self.calc_manual()
    def _start_move(self, e):
        self._drag_pos = (e.x_root - self.root.winfo_x(), e.y_root - self.root.winfo_y())

    def _do_move(self, e):
        self.root.geometry(f"+{e.x_root - self._drag_pos[0]}+{e.y_root - self._drag_pos[1]}")

    def toggle_top(self):
        cur = not bool(self.root.attributes("-topmost"))
        self.root.attributes("-topmost", cur)
        self.top_btn.config(text=f"Pin: {'ON' if cur else 'OFF'}", fg=ACCENT if cur else MUTED)

    def _make_panel(self, parent, col, title, cols, ret_lbl=False):
        box = tk.Frame(parent, bg=CARD, padx=6, pady=6)
        box.grid(row=0, column=col, sticky="nsew", padx=(0, 4) if col == 0 else (4, 0))
        lbl = tk.Label(box, text=title, bg=CARD, fg=ACCENT, font=("Segoe UI", 9, "bold"))
        lbl.pack(anchor="w", pady=(0, 4))
        tree = ttk.Treeview(box, columns=[c[0] for c in cols], show="headings")
        for c, t, w in cols:
            tree.heading(c, text=t)
            tree.column(c, width=w, anchor="w" if c == "bpm" else "center")
        sb = SlimScrollbar(box, tree.yview)
        tree.configure(yscrollcommand=sb.set)
        tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        sb.pack(side=tk.RIGHT, fill=tk.Y, padx=(3, 0))
        tree.tag_configure("hdr", background="#282834", foreground="#79c0ff", font=("Consolas", 9, "bold"))
        tree.tag_configure("ok", foreground="#7ee787")
        tree.tag_configure("warn", foreground="#ffb84d")
        tree.tag_configure("bad", foreground="#ff5c5c")
        return (tree, lbl) if ret_lbl else tree

    def _on_left_click(self, e):
        row_id = self.tree_l.identify_row(e.y)
        if not row_id:
            return
        tags = self.tree_l.item(row_id, "tags")
        for t in tags:
            if t.startswith("grp:"):
                key = t[4:]
                if key in self.collapsed:
                    self.collapsed.remove(key)
                else:
                    self.collapsed.add(key)
                self.render()
                break

    def load_osu(self):
        path = filedialog.askopenfilename(filetypes=[("osu! Beatmap", "*.osu")])
        if not path:
            return
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            lines = f.readlines()

        sec, title, ver, rls = "", "", "", []
        for raw in lines:
            s = raw.strip()
            if not s or s.startswith("//"):
                continue
            if s.startswith("[") and s.endswith("]"):
                sec = s
                continue
            if sec == "[Metadata]":
                if s.startswith("Title:"):
                    title = s[6:].strip()
                elif s.startswith("Version:"):
                    ver = s[8:].strip()
            elif sec == "[TimingPoints]":
                p = s.split(",")
                if len(p) >= 2:
                    try:
                        off, bl = float(p[0]), float(p[1])
                        uninh = int(p[6]) if len(p) >= 7 else (1 if bl > 0 else 0)
                        if uninh == 1 and bl > 0:
                            rls.append((off, bl, 60000.0 / bl))
                    except ValueError:
                        pass

        if not rls:
            messagebox.showwarning("No Red Lines", "No uninherited BPM timing points found.")
            return
        self.red_lines = rls
        self.collapsed.clear()
        self.info_lbl.config(text=f"{title or os.path.basename(path)} [{ver}] ({len(rls)} red lines)")
        self.render()

    def calc_manual(self):
        try:
            bpm = float(self.bpm_var.get())
            if bpm <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Error", "Please enter a BPM greater than 0.")
            return
        self.red_lines = [(0.0, 60000.0 / bpm, bpm)]
        self.collapsed.clear()
        self.info_lbl.config(text="")
        self.render()

    def _tag(self, ms, r_th, y_th):
        return "bad" if ms < r_th else ("warn" if ms < y_th else "ok")

    def render(self):
        try:
            base_bpm = float(self.base_var.get())
            r_th = float(self.rc_red.get())
            y_th = float(self.rc_yel.get())
            if base_bpm <= 0 or r_th < 0 or y_th < 0:
                raise ValueError
        except ValueError:
            return

        base_bl = 60000.0 / base_bpm
        self.lbl_r.config(text=f"{base_bpm:g} BPM Base ({base_bl:.1f}ms/beat)")
        self.tree_l.delete(*self.tree_l.get_children())
        self.tree_r.delete(*self.tree_r.get_children())

        for s in SNAPS:
            b_ms = base_bl / s
            self.tree_r.insert("", tk.END, values=(f"1/{s}", f"{b_ms:.2f} ms"), tags=(self._tag(b_ms, r_th, y_th),))

        groups = {}
        for off, bl, bpm in self.red_lines:
            k = f"{bpm:.3f}"
            if k not in groups:
                groups[k] = {"bpm": bpm, "bl": bl}

        multi = len(groups) > 1
        for k, g in groups.items():
            bpm, bl = g["bpm"], g["bl"]
            if multi:
                is_closed = k in self.collapsed
                arrow = "▶" if is_closed else "▼"
                self.tree_l.insert("", tk.END, values=(f"{arrow} {bpm:g}", f"{bpm/base_bpm:.2f}x", f"{bl:.1f}ms"), tags=("hdr", f"grp:{k}"))
                if not is_closed:
                    for s in SNAPS:
                        ms = bl / s
                        self.tree_l.insert("", tk.END, values=(f"  {bpm:g}", f"1/{s}", f"{ms:.2f} ms"), tags=(self._tag(ms, r_th, y_th),))
            else:
                for s in SNAPS:
                    ms = bl / s
                    self.tree_l.insert("", tk.END, values=(f"{bpm:g}", f"1/{s}", f"{ms:.2f} ms"), tags=(self._tag(ms, r_th, y_th),))

if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()
