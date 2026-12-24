import tkinter as tk
from tkinter import filedialog, ttk
from collections import defaultdict
import webbrowser, re, os, struct, ctypes

BG, CARD, INP, BTN, ACC = "#121215", "#1A1A1F", "#24242B", "#2C2C35", "#E91E63"
FG, MUTED, BDR = "#E4E4E7", "#8E8E98", "#27272F"
F_UI, F_BLD, F_SM = ("Segoe UI", 9), ("Segoe UI", 9, "bold"), ("Segoe UI", 8)

class CombinedApp:
    def __init__(self, r):
        r.title("osu!mania RC Checker"); r.geometry("1020x780"); r.configure(bg=BG)
        self.fps = []; self.diff_vars = {}; self.dp = None; self.pb = {}
        try:
            r.update()
            hwnd = ctypes.windll.user32.GetParent(r.winfo_id())
            ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(ctypes.c_int(1)), 4)
        except: pass

        st = ttk.Style(); st.theme_use("clam")
        for ori in ("Vertical", "Horizontal"):
            st.configure(f"Dark.{ori}.TScrollbar", gripcount=0, background="#32323C", darkcolor="#32323C", lightcolor="#32323C", troughcolor="#0E0E11", bordercolor="#0E0E11", arrowcolor="#8E8E98", relief="flat", width=10)
            st.map(f"Dark.{ori}.TScrollbar", background=[("active", "#4A4A58")])
        st.configure("TNotebook", background=BG, bordercolor=BG, lightcolor=BG, darkcolor=BG, borderwidth=0, tabmargins=[0, 0, 0, 0])
        st.configure("TNotebook.Tab", background=CARD, foreground=MUTED, padding=[14, 4], font=("Segoe UI", 9, "bold"), borderwidth=0, lightcolor=CARD, darkcolor=CARD, bordercolor=BG, focuscolor=ACC)
        st.map("TNotebook.Tab", background=[("selected", ACC)], foreground=[("selected", "white")])
        st.layout("TNotebook", [("Notebook.client", {"sticky": "nswe"})])

        nb = ttk.Notebook(r); nb.pack(fill=tk.BOTH, expand=True, padx=6, pady=4)
        t1 = tk.Frame(nb, bg=BG, bd=0, highlightthickness=0)
        t2 = tk.Frame(nb, bg=BG, bd=0, highlightthickness=0)
        nb.add(t1, text="Mania RC"); nb.add(t2, text="General RC")
        self.build_pattern(t1); self.build_general(t2)

    def card(self, parent, pady=3):
        c = tk.Frame(parent, bg=CARD, bd=0, highlightbackground=BDR, highlightthickness=1, padx=8, pady=4)
        c.pack(fill=tk.X, padx=6, pady=pady)
        return c

    def mk(self, p, n, tx, vl, cmd=None, w=3):
        r = tk.Frame(p, bg=CARD, bd=0, highlightthickness=0); r.pack(fill=tk.X, pady=0)
        tk.Label(r, text=f"{n:02d}", font=("Consolas", 8), width=2, anchor="w", bg=CARD, fg="#5C5C66").pack(side=tk.LEFT)
        c = tk.IntVar(value=1)
        tk.Checkbutton(r, variable=c, command=cmd, bg=CARD, fg="white", selectcolor=INP, activebackground=CARD, activeforeground="white", bd=0, highlightthickness=0, padx=2, pady=0).pack(side=tk.LEFT)
        vs = []
        for i, t in enumerate(tx):
            tk.Label(r, text=t, bg=CARD, fg=FG, font=F_UI, pady=0).pack(side=tk.LEFT)
            if i < len(vl):
                v = tk.StringVar(value=vl[i])
                e = tk.Entry(r, textvariable=v, width=w, justify="center", bg=INP, fg="#7CC4FA", insertbackground="white", relief="flat", bd=0, font=F_BLD, highlightthickness=0)
                e.pack(side=tk.LEFT, padx=3, ipady=1)
                if cmd: e.bind("<KeyRelease>", cmd)
                vs.append(v)
        return c, (vs[0] if len(vs) == 1 else (vs or None))

    def make_out(self, parent):
        tf = tk.Frame(parent, bg="#0E0E11", bd=0, highlightbackground=BDR, highlightthickness=1)
        tf.pack(fill=tk.BOTH, expand=True, padx=6, pady=4)
        sb = ttk.Scrollbar(tf, style="Dark.Vertical.TScrollbar"); sb.pack(side=tk.RIGHT, fill=tk.Y)
        out = tk.Text(tf, font=("Consolas", 10), bg="#0E0E11", fg="#D4D4DC", insertbackground="white", relief="flat", bd=0, highlightthickness=0, padx=8, pady=6, yscrollcommand=sb.set)
        out.pack(side=tk.LEFT, fill=tk.BOTH, expand=True); sb.config(command=out.yview)
        out.tag_config("lnk", foreground="#4DA6FF", underline=1, font=("Consolas", 10, "bold"))
        out.tag_config("ok", foreground="#4ADE80", font=("Consolas", 10, "bold"))
        out.tag_config("err", foreground="#F87171", font=("Consolas", 10, "bold"))
        out.tag_config("dis", foreground="#646470")
        out.tag_config("hdr", foreground="#FBBF24", font=("Consolas", 10, "bold"))
        out.tag_bind("lnk", "<Enter>", lambda e, w=out: (w.config(cursor="hand2"), w.tag_config("lnk", foreground="#93C5FD")))
        out.tag_bind("lnk", "<Leave>", lambda e, w=out: (w.config(cursor=""), w.tag_config("lnk", foreground="#4DA6FF")))
        out.tag_bind("lnk", "<Button-1>", lambda e, w=out: self.jmp(e, w))
        return out
    def fmt(self, m): m = max(0, int(round(m))); return f"{m//60000:02d}:{(m%60000)//1000:02d}:{m%1000:03d}"
    def jmp(self, e, w):
        idx = w.index(f"@{e.x},{e.y}")
        ranges = w.tag_ranges("lnk")
        for i in range(0, len(ranges), 2):
            if w.compare(ranges[i], "<=", idx) and w.compare(idx, "<=", ranges[i+1]):
                ts = w.get(ranges[i], ranges[i+1])
                w.clipboard_clear(); w.clipboard_append(ts); webbrowser.open(f"osu://edit/{ts}")
                return "break"
    def ins(self, w, txt, tag=""):
        for p in re.split(r"(\d{2}:\d{2}:\d{3})", txt):
            w.insert(tk.END, p, "lnk" if re.match(r"^\d{2}:\d{2}:\d{3}$", p) else tag)

    PRESETS = {
        "Easy": [(1,("7","7")),(1,"4"),(1,"1"),(1,"1"),(1,"1"),(1,("5","2")),(1,0),(1,"3"),(1,0),(1,("2","1")),(1,"9"),(1,"2"),(1,0),(1,"2"),(1,"28"),(1,"35"),(1,"24")],
        "Normal": [(1,("7.5","7.5")),(1,"6"),(1,"2"),(1,"2"),(1,"2"),(1,("5","4")),(1,0),(1,"3"),(1,0),(1,("2","1")),(1,"9"),(1,"4"),(1,0),(1,"2"),(1,"28"),(1,"35"),(1,"24")],
        "Hard": [(1,("8","8")),(1,"8"),(1,"4"),(0,0),(0,0),(0,0),(0,0),(1,"5"),(1,0),(1,("4","2")),(1,"9"),(1,"6"),(1,0),(1,"3"),(1,"28"),(1,"35"),(1,"24")],
        "Insane": [(0,0),(0,0),(0,0),(0,0),(0,0),(0,0),(0,0),(0,0),(0,0),(0,0),(0,0),(1,"8"),(0,0),(0,0),(1,"28"),(1,"35"),(1,"24")]
    }

    def guess_pre(self, ver):
        v = ver.lower()
        if any(w in v for w in ("easy", "beginner", "basic", "novice", "light")): return "Easy"
        if any(w in v for w in ("normal", "standard", "intermediate")): return "Normal"
        if any(w in v for w in ("hard", "hyper", "advanced")): return "Hard"
        return "Insane"


    def build_pattern(self, r):
        grid = self.card(r, pady=2)
        L = tk.Frame(grid, bg=CARD); L.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 4))
        R = tk.Frame(grid, bg=CARD); R.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(4, 0))

        self.c0, (self.v_hp, self.v_od) = self.mk(L, 1, ["HP / OD should not exceed", "/", "."], ["7", "7"], self.clr)
        self.c1, self.v_sx = self.mk(L, 2, ["Note snappings of consecutive 1/", "and higher should not be used."], ["4"], self.clr)
        self.c2, self.v_ld = self.mk(L, 3, ["Long notes should be held for at least 1/", "beat."], ["1"], self.clr)
        self.c7, self.v_hx = self.mk(L, 4, ["Objects should not be placed during a 1/", "long note's hold duration."], ["1"], self.clr)
        self.c3, self.v_rd = self.mk(L, 5, ["Long note releases should be at least 1/", "beat apart."], ["1"], self.clr)
        self.c5, (self.v_mcx, self.v_cx) = self.mk(L, 6, ["Avoid using more than", "consecutive 1/", "notes."], ["5", "2"], self.clr)
        self.c14, _ = self.mk(L, 7, ["Avoid using any form of 1/4 shield pattern."], [], self.clr)
        self.c8, self.v_anc = self.mk(L, 8, ["Avoid 1/2 anchors consisting of", "or more notes."], ["3"], self.clr)
        self.c9, _ = self.mk(L, 9, ["1/4 Jack usage is discouraged."], [], self.clr)

        self.c15, (self.v_std, self.v_psd) = self.mk(R, 10, ["Long streams (8/1) of 1/", "notes should include at least a 1/", "pause."], ["2", "1"], self.clr)
        self.c16, self.v_trl = self.mk(R, 11, ["Avoid using more than", "consecutive notes in a 1/4 trill."], ["9"], self.clr)
        self.c6, self.v_stx = self.mk(R, 12, ["Avoid using chords during consecutive 1/", "note patterns."], ["2"], self.clr)
        self.c10, _ = self.mk(R, 13, ["Chords within 1/4 streams should be at least 1/1 beat apart from each other."], [], self.clr)
        self.c4, self.v_mc = self.mk(R, 14, ["Avoid chords with more than", "notes."], ["2"], self.clr)
        self.c11, self.v_mln = self.mk(R, 15, ["Long notes should be held for at least", "milliseconds."], ["28"], self.clr)
        self.c12, self.v_mgp = self.mk(R, 16, ["There should be at least", "milliseconds between objects (same column)."], ["35"], self.clr)
        self.c13, self.v_mrl = self.mk(R, 17, ["There should be at least", "milliseconds between LN end and next object on same column."], ["24"], self.clr)


        bar = self.card(r, pady=2)
        top = tk.Frame(bar, bg=CARD); top.pack(fill=tk.X)
        for n, cfg in self.PRESETS.items():
            b = tk.Button(top, text=n, command=lambda m=n, g=cfg: self.pre(m, g), bg=BTN, fg=FG, font=F_BLD, width=6, relief="flat", bd=0, pady=1, cursor="hand2")
            b.pack(side=tk.LEFT, padx=2); self.pb[n] = b

        tk.Button(top, text="Check", command=self.run_p, bg=ACC, fg="white", font=F_BLD, padx=12, pady=1, relief="flat", bd=0, cursor="hand2").pack(side=tk.RIGHT, padx=2)
        tk.Button(top, text="Select .osu", command=self.sel_p, bg="#323846", fg="white", font=F_BLD, padx=10, pady=1, relief="flat", bd=0, cursor="hand2").pack(side=tk.RIGHT, padx=4)

        self.lbl_p = tk.Label(bar, text="No file selected", fg=MUTED, bg=CARD, font=F_SM, anchor="w")
        self.lbl_p.pack(fill=tk.X, pady=(2, 0))

        sc_wrap = tk.Frame(bar, bg=CARD, bd=0, highlightthickness=0); sc_wrap.pack(fill=tk.X)
        self.cv = tk.Canvas(sc_wrap, height=22, bg=CARD, bd=0, highlightthickness=0)
        hsb = ttk.Scrollbar(sc_wrap, orient=tk.HORIZONTAL, command=self.cv.xview, style="Dark.Horizontal.TScrollbar")
        self.cv.configure(xscrollcommand=hsb.set)
        self.cv.pack(fill=tk.X)
        self.df = tk.Frame(self.cv, bg=CARD, bd=0, highlightthickness=0)
        self.cv.create_window((0, 0), window=self.df, anchor="nw")
        self.df.bind("<Configure>", lambda e: self.cv.configure(scrollregion=self.cv.bbox("all")))
        self.hsb = hsb

        self.out_p = self.make_out(r)
        self.pre("Easy", self.PRESETS["Easy"])

    def sel_p(self):
        ps = filedialog.askopenfilenames(filetypes=[("osu", "*.osu")])
        if not ps: return
        folders = sorted({os.path.dirname(p) for p in ps})
        rank = {"Easy": 0, "Normal": 1, "Hard": 2, "Insane": 3}
        items = []
        for d in folders:
            for fn in os.listdir(d):
                if not fn.lower().endswith(".osu"): continue
                p = os.path.join(d, fn)
                ver, objs, sec = os.path.basename(p), 0, ""
                for l in open(p, encoding="utf-8", errors="ignore"):
                    s = l.strip()
                    if s.startswith("["): sec = s
                    elif sec == "[Metadata]" and s.startswith("Version:"): ver = s.split(":", 1)[1].strip()
                    elif sec == "[HitObjects]" and s and not s.startswith("//"): objs += 1
                pre = self.guess_pre(ver)
                is_hs = bool(re.search(r"\b(hitsounds?|hs)\b", ver, re.I)) or objs == 0
                items.append((1 if is_hs else 0, rank[pre], objs, p, ver, pre, is_hs))

        items.sort(key=lambda x: (x[0], x[1], x[2], x[4].lower()))
        self.fps = [x[3] for x in items]
        for w in self.df.winfo_children(): w.destroy()
        self.diff_vars.clear()
        self.lbl_p.config(text=f"Detected {len(items)} diff(s) — sorted Easy → Insane (hitsound diffs unchecked):", fg="#A3BE8C")

        for _, _, _, p, ver, pre, is_hs in items:
            cell = tk.Frame(self.df, bg=INP, highlightbackground=BDR, highlightthickness=1, padx=4, pady=1)
            cell.pack(side=tk.LEFT, padx=(0, 6))
            v = tk.IntVar(value=0 if is_hs else 1)
            pv = tk.StringVar(value=pre)
            self.diff_vars[p] = (v, pv)
            tk.Checkbutton(cell, text=ver[:16], variable=v, bg=INP, fg=MUTED if is_hs else FG, selectcolor=CARD, activebackground=INP, activeforeground="white", font=F_SM, bd=0).pack(side=tk.LEFT)
            om = tk.OptionMenu(cell, pv, "Easy", "Normal", "Hard", "Insane", "Custom")
            om.config(bg=BTN, fg="#80C4FF", highlightthickness=0, bd=0, font=("Segoe UI", 8, "bold"), padx=3, pady=0)
            om["menu"].config(bg=INP, fg="white", font=F_SM)
            om.pack(side=tk.LEFT, padx=(2, 0))
        self.df.update_idletasks()
        if self.df.winfo_reqwidth() > self.cv.winfo_width(): self.hsb.pack(fill=tk.X)
        else: self.hsb.pack_forget()

    def clr(self, *a):
        for b in self.pb.values(): b.config(bg=BTN, fg=FG)
    def pre(self, m, cfg):
        self.clr(); self.pb[m].config(bg="#2563EB", fg="white")
        rows = [(self.c0,(self.v_hp,self.v_od)),(self.c1,self.v_sx),(self.c2,self.v_ld),(self.c7,self.v_hx),(self.c3,self.v_rd),(self.c5,(self.v_mcx,self.v_cx)),(self.c14,None),(self.c8,self.v_anc),(self.c9,None),(self.c15,(self.v_std,self.v_psd)),(self.c16,self.v_trl),(self.c6,self.v_stx),(self.c10,None),(self.c4,self.v_mc),(self.c11,self.v_mln),(self.c12,self.v_mgp),(self.c13,self.v_mrl)]
        for (c, v), (s, val) in zip(rows, cfg):
            c.set(s)
            if val and v: (v[0].set(val[0]), v[1].set(val[1])) if isinstance(v, tuple) else v.set(val)


    def guess_pre(self, ver):
        v = ver.lower()
        if any(w in v for w in ("easy", "beginner", "basic", "novice", "light")): return "Easy"
        if any(w in v for w in ("normal", "standard", "intermediate")): return "Normal"
        if any(w in v for w in ("hard", "hyper", "advanced")): return "Hard"
        return "Insane"

    def sel_p(self):
        ps = filedialog.askopenfilenames(filetypes=[("osu", "*.osu")])
        if not ps: return
        folders = sorted({os.path.dirname(p) for p in ps})
        rank = {"Easy": 0, "Normal": 1, "Hard": 2, "Insane": 3}
        items = []
        for d in folders:
            for fn in os.listdir(d):
                if not fn.lower().endswith(".osu"): continue
                p = os.path.join(d, fn)
                ver, objs, sec = os.path.basename(p), 0, ""
                for l in open(p, encoding="utf-8", errors="ignore"):
                    s = l.strip()
                    if s.startswith("["): sec = s
                    elif sec == "[Metadata]" and s.startswith("Version:"): ver = s.split(":", 1)[1].strip()
                    elif sec == "[HitObjects]" and s and not s.startswith("//"): objs += 1
                pre = self.guess_pre(ver)
                is_hs = bool(re.search(r"\b(hitsounds?|hs)\b", ver, re.I)) or objs == 0
                items.append((1 if is_hs else 0, rank[pre], objs, p, ver, pre, is_hs))

        items.sort(key=lambda x: (x[0], x[1], x[2], x[4].lower()))
        self.fps = [x[3] for x in items]
        for w in self.df.winfo_children(): w.destroy()
        self.diff_vars.clear()
        self.lbl_p.config(text=f"Detected {len(items)} diff(s) (sorted Easy → Insane, hitsound diffs unchecked):", fg="#FFFFFF")

        row = tk.Frame(self.df, bg=BG); row.pack(fill=tk.X, pady=1)
        for _, _, _, p, ver, pre, is_hs in items:
            cell = tk.Frame(row, bg=BG); cell.pack(side=tk.LEFT, padx=3)
            v = tk.IntVar(value=0 if is_hs else 1)
            pv = tk.StringVar(value=pre)
            self.diff_vars[p] = (v, pv)
            tk.Checkbutton(cell, text=ver[:14], variable=v, bg=BG, fg="#757575" if is_hs else "#E0E0E0", selectcolor=INP, activebackground=BG, activeforeground="white", font=("Arial",8)).pack(side=tk.LEFT)
            om = tk.OptionMenu(cell, pv, "Easy", "Normal", "Hard", "Insane", "Custom")
            om.config(bg=BTN, fg="#80C4FF", highlightthickness=0, bd=0, font=("Arial",8,"bold"), padx=2, pady=0)
            om["menu"].config(bg=INP, fg="white", font=("Arial",8))
            om.pack(side=tk.LEFT)

    def clr(self, *a):
        for b in self.pb.values(): b.config(relief="raised", bd=2, bg=BTN, fg=FG)
    def pre(self, m, cfg):
        self.clr(); self.pb[m].config(relief="sunken", bd=3, bg="#1976D2", fg="white")
        rows = [(self.c0,(self.v_hp,self.v_od)),(self.c1,self.v_sx),(self.c2,self.v_ld),(self.c7,self.v_hx),(self.c3,self.v_rd),(self.c5,(self.v_mcx,self.v_cx)),(self.c14,None),(self.c8,self.v_anc),(self.c9,None),(self.c15,(self.v_std,self.v_psd)),(self.c16,self.v_trl),(self.c6,self.v_stx),(self.c10,None),(self.c4,self.v_mc),(self.c11,self.v_mln),(self.c12,self.v_mgp),(self.c13,self.v_mrl)]
        for (c, v), (s, val) in zip(rows, cfg):
            c.set(s)
            if val and v: (v[0].set(val[0]), v[1].set(val[1])) if isinstance(v, tuple) else v.set(val)
    def get_cfg(self, mode):
        if mode in self.PRESETS:
            on, vals = [], {}
            keys = ["hp_od","sx","ld","hx","rd","cx_g","sh","anc","jk","st_g","trl","stx","chd","mc","mln","mgp","mrl"]
            for k, (s, val) in zip(keys, self.PRESETS[mode]):
                on.append(bool(s))
                vals[k] = val
            mhp, mod = map(float, vals["hp_od"] or ("8", "8"))
            mcx, cx = (int(vals["cx_g"][0]), float(vals["cx_g"][1])) if vals["cx_g"] else (5, 4.0)
            std, psd = map(float, vals["st_g"] or ("4", "2"))
            return on, (mhp, mod, float(vals["sx"] or 8), float(vals["ld"] or 4), float(vals["hx"] or 1), float(vals["rd"] or 1),
                        int(vals["anc"] or 5), cx, mcx, int(vals["mc"] or 3), float(vals["stx"] or 8), float(vals["mln"] or 28),
                        float(vals["mgp"] or 35), float(vals["mrl"] or 24), std, psd, int(vals["trl"] or 9))
        on = [bool(c.get()) for c in (self.c0,self.c1,self.c2,self.c7,self.c3,self.c5,self.c14,self.c8,self.c9,self.c15,self.c16,self.c6,self.c10,self.c4,self.c11,self.c12,self.c13)]
        nums = (float(self.v_hp.get()), float(self.v_od.get()), float(self.v_sx.get()), float(self.v_ld.get()), float(self.v_hx.get()),
                float(self.v_rd.get()), int(self.v_anc.get()), float(self.v_cx.get()), int(self.v_mcx.get()), int(self.v_mc.get()),
                float(self.v_stx.get()), float(self.v_mln.get()), float(self.v_mgp.get()), float(self.v_mrl.get()),
                float(self.v_std.get()), float(self.v_psd.get()), int(self.v_trl.get()))
        return on, nums



    def run_p(self):
        self.out_p.delete(1.0, tk.END)
        sel = [(p, pv.get()) for p, (v, pv) in self.diff_vars.items() if v.get() and os.path.exists(p)]
        if not sel:
            return self.ins(self.out_p, "Please select at least one .osu file first.\n")
        self.ins(self.out_p, f"Checking {len(sel)} selected diff(s)...\n\n", "hdr")
        for fp, mode in sel:
            try:
                on, nums = self.get_cfg(mode)
                self.check_one_p(fp, mode, on, *nums)
            except Exception as ex:
                self.ins(self.out_p, f"=== [{os.path.basename(fp)}] Error: {ex} ===\n\n", "err")
            

    def check_one_p(self, fp, mode, on, mhp, mod, sx, ld, hx, rd, manc, cx, mcx, mc, stx, mln, mgp, mrl, std, psd, mtrl):
        k, hp, od, ver, tps, objs, sec = 4, 5.0, 5.0, os.path.basename(fp), [], [], ""
        for l in open(fp, encoding="utf-8", errors="ignore"):
            l = l.strip()
            if not l or l.startswith("//"): continue
            if l.startswith("["): sec = l; continue
            if sec == "[Metadata]" and l.startswith("Version:"): ver = l.split(":", 1)[1].strip()
            elif sec == "[Difficulty]":
                if l.startswith("CircleSize:"): k = int(float(l.split(":")[1]))
                elif l.startswith("HPDrainRate:"): hp = float(l.split(":")[1])
                elif l.startswith("OverallDifficulty:"): od = float(l.split(":")[1])
            elif sec == "[TimingPoints]":
                a = l.split(",")
                if len(a) >= 2 and float(a[1]) > 0 and (len(a) < 7 or int(a[6]) == 1):
                    tps.append((float(a[0]), float(a[1])))
            elif sec == "[HitObjects]":
                a = l.split(",")
                if len(a) >= 5:
                    ln = (int(a[3]) & 128) != 0; st = int(a[2])
                    col = min(max(int(int(a[0])*k/512), 0), k-1) + 1
                    end = int(a[5].split(":")[0]) if ln and len(a) >= 6 else st
                    objs.append({"c": col, "s": st, "e": end, "ln": ln})

        if not tps:
            return self.ins(self.out_p, f"=== [{ver}] ({mode}) ===\nError: No uninherited timing points found.\n\n", "hdr")
        tps.sort(); objs.sort(key=lambda x: (x["s"], x["c"])); TOL = 4.0
        bl = lambda t: next((b for tp, b in reversed(tps) if tp <= t + 2), tps[0][1])
        rows = defaultdict(list)
        for o in objs: rows[o["s"]].append(o)
        ts, lns = sorted(rows), [o for o in objs if o["ln"]]
        act = {t: sorted({o["c"] for o in objs if o["s"] == t or (o["ln"] and o["s"] <= t < o["e"] - TOL)}) for t in ts}
        e0, e1, e2, e3, e4, e5, e6, e7, e8, e9, e10, e11, e12, e13, e14, e15, e16 = ([] for _ in range(17))
        if on[0]:
            if hp > mhp: e0.append(f"HP is {hp:g} (max allowed: {mhp:g})")
            if od > mod: e0.append(f"OD is {od:g} (max allowed: {mod:g})")

        for o in lns:
            b, d = bl(o["s"]), o["e"] - o["s"]
            if on[2] and d < b/ld - TOL: e2.append(f"{self.fmt(o['s'])} Col {o['c']} ({d}ms < {b/ld:.0f}ms)")
            if on[14] and d < mln: e11.append(f"{self.fmt(o['s'])} Col {o['c']} ({d}ms < {mln:g}ms)")
            if on[3] and abs(d - b/hx) <= TOL:
                for x in objs:
                    if x is not o and ((o["s"]+TOL < x["s"] < o["e"]-TOL) or (x["ln"] and o["s"]+TOL < x["e"] < o["e"]-TOL)):
                        e7.append(f"Col {o['c']} 1/{hx:g} LN ({self.fmt(o['s'])}~{self.fmt(o['e'])}) | Obj Col {x['c']} at {self.fmt(x['s'])}")

        if on[4]:
            ends = sorted({o["e"] for o in lns})
            for i in range(len(ends)-1):
                b = bl(ends[i])
                if ends[i+1] - ends[i] < b/rd - TOL: e3.append(f"{self.fmt(ends[i])} & {self.fmt(ends[i+1])} (Gap: {ends[i+1]-ends[i]}ms < {b/rd:.0f}ms)")
        col_objs = defaultdict(list)
        for o in objs: col_objs[o["c"]].append(o)
        for col, cobjs in sorted(col_objs.items()):
            sts = [o["s"] for o in cobjs]
            if on[8]:
                for i in range(len(sts)-1):
                    if abs((sts[i+1]-sts[i]) - bl(sts[i])/4) <= TOL:
                        e9.append(f"{self.fmt(sts[i])} -> {self.fmt(sts[i+1])} Col {col} (1/4 jack)")
            if on[7] and len(sts) >= manc:
                i = 0
                while i < len(sts)-1:
                    j, b2 = i+1, bl(sts[i])/2
                    if abs((sts[i+1]-sts[i]) - b2) <= TOL:
                        while j+1 < len(sts) and abs((sts[j+1]-sts[j]) - bl(sts[j])/2) <= TOL: j += 1
                        if (j - i + 1) >= manc:
                            e8.append(f"{self.fmt(sts[i])} ~ {self.fmt(sts[j])} Col {col} ({j-i+1}-note 1/2 anchor)")
                            i = j; continue
                    i += 1
            for i in range(len(cobjs)-1):
                o1, o2 = cobjs[i], cobjs[i+1]
                if on[15] and (o2["s"] - o1["s"]) < mgp:
                    e12.append(f"{self.fmt(o1['s'])} -> {self.fmt(o2['s'])} Col {col} (Gap: {o2['s']-o1['s']}ms < {mgp:g}ms)")
                if on[16] and o1["ln"] and (o2["s"] - o1["e"]) < mrl:
                    e13.append(f"{self.fmt(o1['e'])} -> {self.fmt(o2['s'])} Col {col} (LN release gap: {o2['s']-o1['e']}ms < {mrl:g}ms)")

        ints = [(ts[i], ts[i+1], ts[i+1]-ts[i], bl(ts[i])) for i in range(len(ts)-1)]
        if on[1]:
            for i in range(len(ints)-1):
                if ints[i][2] <= ints[i][3]/sx + TOL and ints[i+1][2] <= ints[i+1][3]/sx + TOL:
                    e1.append(f"{self.fmt(ints[i][0])} -> {self.fmt(ints[i][1])} -> {self.fmt(ints[i+1][1])}")

        def chn(div):
            cs, cur = [], []
            for t1, t2, dt, b in ints:
                if abs(dt - b/div) <= TOL: cur = [t1, t2] if not cur else cur + [t2]
                else:
                    if len(cur) >= 3: cs.append(cur)
                    cur = []
            return cs + ([cur] if len(cur) >= 3 else [])

        if on[5]:
            for c in chn(cx):
                if len(c) > mcx:
                    e4.append(f"{self.fmt(c[0])} ~ {self.fmt(c[-1])} ({len(c)} consecutive 1/{cx:g} notes)")
        if on[6]:
            for i in range(len(ints)):
                t1, t2, dt, b = ints[i]
                if abs(dt - b/4) <= TOL:
                    c1, c2 = {o["c"] for o in rows[t1]}, {o["c"] for o in rows[t2]}
                    if (len(c1) > 1 or len(c2) > 1) and (c1 & c2):
                        e14.append(f"{self.fmt(t1)} -> {self.fmt(t2)} (1/4 shield on col {sorted(c1 & c2)})")
        if on[9]:
            for c in chn(std):
                if (c[-1] - c[0]) >= bl(c[0])*8 - TOL:
                    idx = ts.index(c[-1])
                    gap = (ts[idx+1] - c[-1]) if idx + 1 < len(ts) else 99999
                    if gap < bl(c[-1])/psd - TOL:
                        e15.append(f"{self.fmt(c[0])} ~ {self.fmt(c[-1])} ({len(c)} notes, {gap:.0f}ms pause < {bl(c[-1])/psd:.0f}ms)")
        if on[10]:
            for c in chn(4):
                i = 0
                while i < len(c) - 2:
                    if len(rows[c[i]]) == 1 and len(rows[c[i+1]]) == 1:
                        ca, cb = rows[c[i]][0]["c"], rows[c[i+1]][0]["c"]
                        if ca != cb:
                            j = i + 1
                            while j + 1 < len(c) and len(rows[c[j+1]]) == 1 and rows[c[j+1]][0]["c"] == (ca if (j+1-i)%2==0 else cb): j += 1
                            if (j - i + 1) > mtrl:
                                e16.append(f"{self.fmt(c[i])} ~ {self.fmt(c[j])} Cols {ca}/{cb} ({j-i+1}-note 1/4 trill)")
                                i = j; continue
                    i += 1
        if on[11]:
            for c in chn(stx):
                for m in c[1:-1]:
                    if len(rows[m]) > 1:
                        e5.append(f"{self.fmt(m)} ({len(rows[m])}-note chord during consecutive 1/{stx:g} note pattern)")
        if on[12]:
            for c in chn(4):
                chds = [t for t in c if len(rows[t]) > 1]
                for i in range(len(chds)-1):
                    if chds[i+1] - chds[i] < bl(chds[i]) - TOL:
                        e10.append(f"{self.fmt(chds[i])} & {self.fmt(chds[i+1])} (Gap: {chds[i+1]-chds[i]}ms < {bl(chds[i]):.0f}ms in 1/4 stream)")
        if on[13]:
            for t in ts:
                if len(act[t]) > mc:
                    e6.append(f"{self.fmt(t)} ({len(act[t])} notes/holds: {act[t]})")

        snaps, tot = defaultdict(int), max(len(ints), 1)
        for _, _, dt, b in ints:
            if abs(dt - b) <= TOL: snaps["1/1"] += 1
            elif dt > b + TOL: snaps["1/1 or slower"] += 1
            else:
                m = next((d for d in (2, 3, 4, 6, 8, 12, 16) if abs(dt - b/d) <= TOL), None)
                snaps[f"1/{m}" if m else "Other"] += 1
        r_str = " | ".join(f"{s} {snaps[s]/tot*100:.1f}%" for s in ("1/1 or slower","1/1","1/2","1/3","1/4","1/6","1/8","1/12","1/16","Other") if snaps[s])
        self.ins(self.out_p, f"=== [{ver}] [{mode}] ({k}K | HP: {hp:g} | OD: {od:g}) ===\nRatio: {r_str}\n\n", "hdr")

        rules = [
            (on[0], f"1. HP / OD should not exceed {mhp:g} / {mod:g}.", e0),
            (on[1], f"2. Note snappings of consecutive 1/{sx:g} and higher should not be used.", e1),
            (on[2], f"3. Long notes should be held for at least 1/{ld:g} beat.", e2),
            (on[3], f"4. Objects should not be placed during a 1/{hx:g} long note's hold duration.", e7),
            (on[4], f"5. Long note releases should be at least 1/{rd:g} beat apart.", e3),
            (on[5], f"6. Avoid using more than {mcx} consecutive 1/{cx:g} notes.", e4),
            (on[6], "7. Avoid using any form of 1/4 shield pattern.", e14),
            (on[7], f"8. Avoid 1/2 anchors consisting of {manc} or more notes.", e8),
            (on[8], "9. 1/4 Jack usage is discouraged.", e9),
            (on[9], f"10. Long streams (8/1) of 1/{std:g} notes should include at least a 1/{psd:g} pause.", e15),
            (on[10], f"11. Avoid using more than {mtrl} consecutive notes in a 1/4 trill.", e16),
            (on[11], f"12. Avoid using chords during consecutive 1/{stx:g} note patterns.", e5),
            (on[12], "13. Chords within 1/4 streams should be at least 1/1 beat apart from each other.", e10),
            (on[13], f"14. Avoid chords with more than {mc} notes.", e6),
            (on[14], f"15. Long notes should be held for at least {mln:g} milliseconds.", e11),
            (on[15], f"16. There should be at least {mgp:g} milliseconds between objects.", e12),
            (on[16], f"17. There should be at least {mrl:g} milliseconds between LN end and next object on same column.", e13)
        ]
        for a, ttl, err in rules:
            self.ins(self.out_p, f"[{ttl}] -> ")
            st, tag = ("⏭️ Disabled", "dis") if not a else (("✅ Passed", "ok") if not err else (f"❌ {len(err)} issue(s)", "err"))
            self.out_p.insert(tk.END, st + "\n", tag)
            for i in err: self.ins(self.out_p, f"  • {i}\n")
        self.ins(self.out_p, "\n")

    def build_general(self, r):
        f = self.card(r, pady=5)
        self.g1, _ = self.mk(f, 1, ["Check unsnapped notes/Preview/green lines & stacked notes."], [], w=5)
        self.g2, _ = self.mk(f, 2, ["Epilepsy warning must be on if there is a storyboard."], [], w=5)
        self.g3, _ = self.mk(f, 3, ["Consistency of audio, video, Preview Point, red lines & Metadata."], [], w=5)
        self.g4, _ = self.mk(f, 4, ["Check hitnormal audio files in folder."], [], w=5)
        self.g5, (self.v_bgw, self.v_bgh, self.v_bgm) = self.mk(f, 5, ["BG max size:", "x", ", max file size:", "MB."], ["2560", "1440", "2.5"], w=5)
        self.g6, (self.v_mp3, self.v_ogg, self.v_sr, self.v_minb) = self.mk(f, 6, ["Audio max MP3:", "kbps, OGG:", "kbps, SR:", "Hz, min:", "kbps."], ["192", "208", "48000", "128"], w=5)
        self.g7, _ = self.mk(f, 7, ["Scroll normalisation (SV) check on variable BPM."], [], w=5)
        self.g8, (self.v_d1, self.v_d2, self.v_d3) = self.mk(f, 8, ["Spread min diffs (<2:00 / 2:00-2:45 / 2:45-3:30):", "/", "/", "."], ["4", "3", "2"], w=4)
        self.g9, _ = self.mk(f, 9, ["Potential missing GD tag when 's diff is detected."], [], w=5)
        self.g10, _ = self.mk(f, 10, ["Check missing Genre and Language tags."], [], w=5)
        self.g11, _ = self.mk(f, 11, ["Metadata formatting: strictly 'vs.' and 'feat.'."], [], w=5)
        self.g12, _ = self.mk(f, 12, ["Check if multiple diffs share identical HP or OD (forgot to adjust)."], [], w=5)

        bar = self.card(r, pady=3)
        top = tk.Frame(bar, bg=CARD); top.pack(fill=tk.X)
        self.lbl_g = tk.Label(top, text="No folder selected", fg=MUTED, bg=CARD, font=F_UI, anchor="w")
        self.lbl_g.pack(side=tk.LEFT, fill=tk.X, expand=True)
        tk.Button(top, text="Check General RC", command=self.run_g, bg=ACC, fg="white", font=F_BLD, padx=14, pady=3, relief="flat", cursor="hand2").pack(side=tk.RIGHT, padx=2)
        tk.Button(top, text="Select Mapset Folder", command=self.sel_g, bg="#3B4252", fg="white", font=F_BLD, padx=12, pady=3, relief="flat", cursor="hand2").pack(side=tk.RIGHT, padx=6)
        self.out_g = self.make_out(r)

    def sel_g(self):
        if d := filedialog.askdirectory(): self.dp = d; self.lbl_g.config(text=d, fg="#FFFFFF")

    def img_sz(self, p):
        try:
            with open(p, "rb") as f:
                h = f.read(24)
                if h.startswith(b"\x89PNG"): return struct.unpack(">LL", h[16:24])
                f.seek(0)
                if f.read(2) == b"\xff\xd8":
                    while (b := f.read(1)):
                        while b == b"\xff": b = f.read(1)
                        if ord(b) in (0xC0, 0xC1, 0xC2): f.read(3); return struct.unpack(">HH", f.read(4))[::-1]
                        if ord(b) in (0xD9, 0xDA): break
                        f.seek(struct.unpack(">H", f.read(2)) - 2, 1)
        except: pass

    def aud_inf(self, p):
        ext = p.rsplit(".", 1)[-1].lower()
        try:
            with open(p, "rb") as f: d = f.read(1048576)
            if ext == "mp3":
                o = (((d[6]&127)<<21)|((d[7]&127)<<14)|((d[8]&127)<<7)|(d[9]&127))+10 if d[:3]==b"ID3" else 0
                srs = {3:[44100,48000,32000], 2:[22050,24000,16000], 0:[11025,12000,8000]}
                br1 = [0,32,40,48,56,64,80,96,112,128,160,192,224,256,320]
                br2 = [0,8,16,24,32,40,48,56,64,80,96,112,128,144,160]
                tot = cnt = sr = 0
                while o < len(d)-4 and cnt < 2000:
                    if d[o]==255 and (d[o+1]&224)==224:
                        v, l, bi, si, pad = (d[o+1]>>3)&3, (d[o+1]>>1)&3, (d[o+2]>>4)&15, (d[o+2]>>2)&3, (d[o+2]>>1)&1
                        if v!=1 and l==1 and 0<bi<15 and si<3:
                            sr, br = srs[v][si], (br1[bi] if v==3 else br2[bi]); tot += br; cnt += 1
                            o += (((144000 if v==3 else 72000)*br)//sr)+pad; continue
                    o += 1
                return ext, sr, round(tot/cnt) if cnt else None
            if ext == "ogg" and (i := d.find(b"\x01vorbis")) != -1:
                return ext, struct.unpack("<I", d[i+12:i+16])[0], round(struct.unpack("<i", d[i+20:i+24])[0]/1000)
        except: pass
        return ext, None, None

    def show_rules(self, title, rlist):
        self.ins(self.out_g, f"=== {title} ===\n", "hdr")
        for on, name, errs in rlist:
            st, tag = ("⏭️ Disabled", "dis") if not on else (("✅ Passed", "ok") if not errs else (f"❌ {len(errs)} issue(s)", "err"))
            self.ins(self.out_g, f"  [{name}] -> ")
            self.out_g.insert(tk.END, st + "\n", tag)
            for e in errs: self.ins(self.out_g, f"      • {e}\n")
        self.ins(self.out_g, "\n")
    def run_g(self):
        self.out_g.delete(1.0, tk.END)
        if not self.dp or not os.path.isdir(self.dp):
            return self.ins(self.out_g, "Please select a mapset folder first.\n")
        try:
            bgw, bgh, bgm = int(self.v_bgw.get()), int(self.v_bgh.get()), float(self.v_bgm.get())
            mp3m, oggm, srm, minb = int(self.v_mp3.get()), int(self.v_ogg.get()), int(self.v_sr.get()), int(self.v_minb.get())
            d1, d2, d3 = int(self.v_d1.get()), int(self.v_d2.get()), int(self.v_d3.get())
        except:
            return self.ins(self.out_g, "Invalid number input.\n")

        fmap, osus, sb_file = {}, [], False
        for r, _, fs in os.walk(self.dp):
            for fn in fs:
                fp = os.path.join(r, fn); rel = os.path.relpath(fp, self.dp).replace("\\", "/").lower(); fmap[rel] = fp
                if rel.endswith(".osb"): sb_file = True
                elif rel.endswith(".osu"): osus.append(fp)
        if not osus:
            return self.ins(self.out_g, "No .osu files found in folder.\n")

        maps = []
        for p in osus:
            m = {"fn": os.path.basename(p), "g":{}, "m":{}, "d":{}, "ev":[], "sb":sb_file, "bg":None, "vid":None, "tp":[], "obj":[]}
            sec = ""
            for line in open(p, encoding="utf-8-sig", errors="ignore"):
                s = line.strip()
                if not s or s.startswith("//"): continue
                if s.startswith("["): sec = s; continue
                if sec in ("[General]","[Metadata]","[Difficulty]") and ":" in s:
                    k, v = map(str.strip, s.split(":", 1))
                    (m["g"] if sec=="[General]" else m["m"] if sec=="[Metadata]" else m["d"])[k] = v
                elif sec == "[Events]":
                    m["ev"].append(s); parts = s.split(",")
                    if len(parts)>=3 and parts[:2]==["0","0"]: m["bg"] = parts[2].strip('"')
                    elif len(parts)>=3 and parts[0] in ("Video","1"): m["vid"] = parts[2].strip('"')
                    elif parts[0] in ("Sprite","Animation","4","5","6"): m["sb"] = True
                elif sec == "[TimingPoints]" and len(parts := s.split(",")) >= 2:
                    m["tp"].append((float(parts[0]), float(parts[1]), int(parts[6])==1 if len(parts)>=7 else float(parts[1])>0))
                elif sec == "[HitObjects]" and len(parts := s.split(",")) >= 5:
                    ks = round(float(m["d"].get("CircleSize", 4)))
                    col = min(ks-1, max(0, int(parts[0])*ks//512)) + 1
                    t, tp, hs = int(parts[2]), int(parts[3]), int(parts[4]); ln = (tp & 128) != 0
                    m["obj"].append((col, t, int(parts[5].split(":")[0]) if ln and len(parts)>=6 else t, ln, hs))
            m["tp"].sort(); m["obj"].sort(key=lambda x: (x[1], x[0])); maps.append(m)
        rank = {"Easy": 0, "Normal": 1, "Hard": 2, "Insane": 3}
        maps.sort(key=lambda m: (1 if (re.search(r"\b(hitsounds?|hs)\b", m["m"].get("Version",""), re.I) or not m["obj"]) else 0, rank[self.guess_pre(m["m"].get("Version",""))], len(m["obj"]), m["m"].get("Version","").lower()))

        e3, e4f, e5, e6, e8 = [], [], [], [], []
        if self.g3.get():
            if len(set(m["g"].get("AudioFilename","").lower() for m in maps)) > 1: e3.append("Inconsistent AudioFilename")
            if len(set((m["vid"] or "").lower() for m in maps)) > 1: e3.append("Inconsistent Video file")
            if len(set(m["g"].get("PreviewTime","-1") for m in maps)) > 1: e3.append("Inconsistent PreviewTime across diffs")
            red_sigs = {tuple((round(t[0]), round(t[1], 4)) for t in m["tp"] if t[2]) for m in maps}
            if len(red_sigs) > 1: e3.append("Inconsistent red lines (BPM / offset) across diffs")
            for mf in ("Title","TitleUnicode","Artist","ArtistUnicode","Creator","Source","Tags"):
                if len(set(m["m"].get(mf,"") for m in maps)) > 1: e3.append(f"Inconsistent Metadata '{mf}' across diffs")
        if self.g4.get() and not [k for k in fmap if re.search(r"(normal|soft|drum)-hitnormal\.(wav|ogg|mp3)$", k)]:
            e4f.append("No custom hitnormal file (normal/soft/drum-hitnormal) found in folder")
        if self.g5.get():
            for bg in set(m["bg"] for m in maps if m["bg"]):
                if not (bp := fmap.get(bg.lower())): e5.append(f"Missing BG: {bg}")
                else:
                    if os.path.getsize(bp) > bgm * 1048576: e5.append(f"BG > {bgm:g}MB: {bg}")
                    if (sz := self.img_sz(bp)) and (sz[0]>bgw or sz[1]>bgh): e5.append(f"BG {sz[0]}x{sz[1]} > {bgw}x{bgh}: {bg}")
        if self.g6.get():
            for au in set(m["g"].get("AudioFilename") for m in maps if m["g"].get("AudioFilename")):
                if not (ap := fmap.get(au.lower())): e6.append(f"Missing Audio: {au}")
                else:
                    ext, sr, br = self.aud_inf(ap)
                    if sr and sr > srm: e6.append(f"Sample rate {sr}Hz > {srm}Hz: {au}")
                    if br and (br < minb or (ext=="mp3" and br>mp3m) or (ext=="ogg" and br>oggm)): e6.append(f"Bitrate {br}kbps out of range: {au}")
        if self.g8.get():
            by_k = defaultdict(list)
            for m in maps: by_k[round(float(m["d"].get("CircleSize",4)))].append(m)
            for k, grp in sorted(by_k.items()):
                md = max(((max(o[2] for o in m["obj"]) - m["obj"][0][1] - sum(int(e.split(",")[2])-int(e.split(",")[1]) for e in m["ev"] if e.split(",")[0] in ("2","Break")))/1000 if m["obj"] else 0) for m in grp)
                cnt, m_s, diffs = len(grp), f"{int(md//60)}:{int(md%60):02d}", ", ".join(m["m"].get("Version", m["fn"]) for m in grp)
                if md < 120 and cnt < d1: e8.append(f"{k}K Drain {m_s} (<2:00) has {cnt} diff(s) [{diffs}] -> Must include Normal or lower diff, or >= {d1} diffs")
                elif 120 <= md < 165 and cnt < d2: e8.append(f"{k}K Drain {m_s} (2:00-2:45) has {cnt} diff(s) [{diffs}] -> Must include Hard or lower diff, or >= {d2} diffs")
                elif 165 <= md < 210 and cnt < d3: e8.append(f"{k}K Drain {m_s} (2:45-3:30) has {cnt} diff(s) [{diffs}] -> Must include Insane or lower diff, or >= {d3} diffs")
        e12 = []
        if self.g12.get():
            valid_maps = [m for m in maps if m["obj"] and not re.search(r"\b(hitsounds?|hs)\b", m["m"].get("Version",""), re.I)]
            hp_grp, od_grp = defaultdict(list), defaultdict(list)
            for m in valid_maps:
                ver = m["m"].get("Version", m["fn"])
                hp_grp[float(m["d"].get("HPDrainRate", 5))].append(ver)
                od_grp[float(m["d"].get("OverallDifficulty", 5))].append(ver)
            for val, vs in sorted(hp_grp.items()):
                if len(vs) > 1: e12.append(f"Identical HP {val:g} across diffs: {', '.join(vs)}")
            for val, vs in sorted(od_grp.items()):
                if len(vs) > 1: e12.append(f"Identical OD {val:g} across diffs: {', '.join(vs)}")

        self.show_rules("MAPSET CHECKS", [
            (self.g3.get(),"3. Audio/Video/Preview/Red lines/Metadata consistency",e3),
            (self.g4.get(),"4. Hitnormal audio files in folder",e4f),
            (self.g5.get(),f"5. BG <= {bgw}x{bgh} & <= {bgm:g}MB",e5),
            (self.g6.get(),f"6. Audio MP3<={mp3m}/OGG<={oggm}, SR<={srm}, min>={minb}",e6),
            (self.g8.get(),"8. Drain time & spread / lowest diff check",e8),
            (self.g12.get(),"12. Identical HP / OD across diffs",e12)
        ])

        SNAPS = (1, 2, 3, 4, 6, 8, 12, 16)
        def snapped(t, reds):
            if not reds: return False
            rl = next((r for r in reversed(reds) if r[0] <= t + 2), reds[0])
            return rl[1] > 0 and any(min(abs(t-rl[0])%(rl[1]/s), (rl[1]/s)-(abs(t-rl[0])%(rl[1]/s))) <= 2.1 for s in SNAPS)

        for m in maps:
            ks, ver = round(float(m["d"].get("CircleSize",4))), m["m"].get("Version", m["fn"])
            e1, e2, e4o, e7, e9, e10, e11 = [], [], [], [], [], [], []
            reds, greens = [t for t in m["tp"] if t[2]], [t for t in m["tp"] if not t[2]]
            if self.g1.get():
                pt = int(m["g"].get("PreviewTime", -1))
                if pt < 0 or not snapped(pt, reds): e1.append(f"Unset/unsnapped PreviewPoint at {self.fmt(pt)}")
                if bg_l := [self.fmt(g[0]) for g in greens if not snapped(g[0], reds)]: e1.append(f"Unsnapped Green: {', '.join(bg_l[:8])}")
                if bn_l := [self.fmt(o[1]) for o in m["obj"] if not snapped(o[1], reds) or (o[3] and not snapped(o[2], reds))]: e1.append(f"Unsnapped Note ({len(bn_l)}): {', '.join(bn_l[:8])}")
                for c in range(1, ks+1):
                    co = [o for o in m["obj"] if o[0]==c]
                    for i in range(len(co)-1):
                        if co[i+1][1] <= co[i][2]: e1.append(f"Col {c} Stacked Note at {self.fmt(co[i][1])}")
            if self.g2.get() and m["sb"] and m["g"].get("EpilepsyWarning") != "1": e2.append("Storyboard detected without EpilepsyWarning")
            if self.g7.get() and len(set(round(r[1]*1000) for r in reds)) > 1:
                base_bl = max(reds, key=lambda r: sum(
                    (reds[i+1][0] if i+1 < len(reds) else (m["obj"][-1][2] if m["obj"] else r[0]+1)) - r[0]
                    for i, x in enumerate(reds) if x == r
                ))[1]
                base_bpm = 60000.0 / base_bl
                for r in reds:
                    req_sv = r[1] / base_bl
                    cur_bpm = 60000.0 / r[1]
                    gs = [g for g in greens if abs(g[0] - r[0]) <= 2]
                    cur_sv = (-100.0 / gs[-1][1]) if (gs and gs[-1][1] < 0) else 1.0
                    if abs(cur_sv - req_sv) > 0.015:
                        e7.append(f"{self.fmt(r[0])} ({cur_bpm:g} BPM, base {base_bpm:g} BPM): SV is {cur_sv:.2f}x -> set to {req_sv:.2f}x")
            tags = m["m"].get("Tags","").lower()
            if self.g9.get() and (gd := re.match(r"^([a-zA-Z0-9_\- ]+)'s\s", ver)) and gd.group(1).strip().lower() not in (m["m"].get("Creator","").lower(), tags): e9.append(f"Missing GD tag: '{gd.group(1).strip()}'")
            if self.g10.get():
                if not any(g in tags for g in ("video game","anime","rock","pop","novelty","hip hop","electronic","metal","classical","folk","jazz")): e10.append("Missing Genre tag")
                if not any(l in tags.split() for l in ("english","japanese","chinese","instrumental","korean","french","german","swedish","spanish","italian","russian","polish","other")): e10.append("Missing Language tag")
            if self.g11.get():
                for f in ("Title","TitleUnicode","Artist","ArtistUnicode","Version"):
                    v = m["m"].get(f,"")
                    if re.search(r"\b(vs|versus)\b(?!\.)", v, re.I) or re.search(r"\b(Vs\.|VS\.)", v): e11.append(f"{f} invalid vs: {v}")
                    if re.search(r"\b(ft\.?|featuring|feat)\b(?!\.)", v, re.I) or re.search(r"\b(Feat\.|FEAT\.)", v): e11.append(f"{f} invalid feat: {v}")
            self.show_rules(f"[{ver}] ({ks}K)", [(self.g1.get(),"1. Unsnapped & Stacked notes",e1),(self.g2.get(),"2. Storyboard Epilepsy Warning",e2),(self.g7.get(),"7. Variable BPM Scroll Normalisation",e7),(self.g9.get(),"9. GD Tag check",e9),(self.g10.get(),"10. Genre & Language tags",e10),(self.g11.get(),"11. Metadata 'vs.' & 'feat.' format",e11)])


root = tk.Tk(); CombinedApp(root); root.mainloop()

