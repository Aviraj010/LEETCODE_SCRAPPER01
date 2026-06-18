import tkinter as tk
from tkinter import ttk
import requests
import threading
import re


USERS = [
    
    "https://leetcode.com/u/aviraj",
    "https://leetcode.com/u/Awiral/",
    "",
    #INPUT THE USER NAME OR USER LIKNK HRERE;


    
]


GRAPHQL_URL = "https://leetcode.com/graphql"
QUERY = """
query getUserProfile($username: String!) {
  matchedUser(username: $username) {
    username
    profile { realName ranking reputation countryName company school jobTitle aboutMe skillTags }
    submitStats { acSubmissionNum { difficulty count submissions } }
    badges { name }
    userCalendar { streak totalActiveDays }
  }
  userContestRanking(username: $username) {
    attendedContestsCount rating globalRanking topPercentage
  }
}
"""

def extract_username(raw: str) -> str:
    raw = raw.strip().rstrip("/")
    m = re.search(r"leetcode\.com(?:/u)?/([^/?#]+)", raw)
    return m.group(1) if m else raw

def fetch_profile(username: str) -> dict:
    r = requests.post(
        GRAPHQL_URL,
        json={"query": QUERY, "variables": {"username": username}},
        headers={"Content-Type": "application/json", "Referer": "https://leetcode.com"},
        timeout=15,
    )
    r.raise_for_status()
    data = r.json()
    if "errors" in data:
        raise ValueError(data["errors"][0]["message"])
    return data["data"]

# ── theme ─────────────────────────────────────────────────────────────────────
BG, CARD, CARD2 = "#0f0f0f", "#1a1a1a", "#222222"
ACCENT, GREEN, RED, GOLD = "#ffa116", "#00b8a3", "#ef4743", "#ffb700"
TEXT, MUTED, DIV = "#e8e8e8", "#6b6b6b", "#2a2a2a"
F_SM    = ("JetBrains Mono", 8)
F_BODY  = ("JetBrains Mono", 9)
F_HEAD  = ("JetBrains Mono", 12, "bold")
F_STAT  = ("JetBrains Mono", 18, "bold")
F_TITLE = ("JetBrains Mono", 16, "bold")


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("LeetCode Multi-Profile Viewer")
        self.configure(bg=BG)
        self.geometry("1100x750")
        self.resizable(True, True)
        self._pending = 0
        self._results = {}
        self._build_header()
        self._build_tabs()
        self.after(100, self._search)   # auto-fetch on launch

    def _build_header(self):
        top = tk.Frame(self, bg=BG, padx=24, pady=16)
        top.pack(fill="x")
        tk.Label(top, text="⚡ LeetCode", font=F_TITLE, fg=ACCENT, bg=BG).pack(side="left")
        self.btn = tk.Button(top, text="Refresh", font=("JetBrains Mono", 10, "bold"),
                             bg=ACCENT, fg="#000", relief="flat",
                             activebackground="#e8920f", cursor="hand2",
                             padx=18, pady=10, command=self._search)
        self.btn.pack(side="right")
        self.status = tk.Label(top, text="", font=F_BODY, fg=MUTED, bg=BG)
        self.status.pack(side="right", padx=16)

    def _build_tabs(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Dark.TNotebook", background=BG, borderwidth=0)
        style.configure("Dark.TNotebook.Tab", background=CARD, foreground=MUTED,
                        font=F_BODY, padding=[14, 6])
        style.map("Dark.TNotebook.Tab",
                  background=[("selected", CARD2)],
                  foreground=[("selected", ACCENT)])
        self.nb = ttk.Notebook(self, style="Dark.TNotebook")
        self.nb.pack(fill="both", expand=True, padx=24, pady=(0, 20))
        self.overview_sf = self._scrollable()
        self.nb.add(self.overview_sf["outer"], text="  Overview  ")

    def _scrollable(self):
        outer = tk.Frame(self, bg=BG)
        canvas = tk.Canvas(outer, bg=BG, highlightthickness=0)
        sb = ttk.Scrollbar(outer, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)
        inner = tk.Frame(canvas, bg=BG)
        wid = canvas.create_window((0, 0), window=inner, anchor="nw")
        inner.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>", lambda e: canvas.itemconfig(wid, width=e.width))
        canvas.bind_all("<MouseWheel>", lambda e: canvas.yview_scroll(-1*(e.delta//120), "units"))
        return {"outer": outer, "inner": inner}

    def _search(self):
        usernames = list(dict.fromkeys(extract_username(u) for u in USERS))
        self._results = {}
        self._pending = len(usernames)
        self.btn.config(state="disabled")
        self.status.config(text=f"Fetching 0 / {len(usernames)}…", fg=MUTED)
        for tab in self.nb.tabs()[1:]:
            self.nb.forget(tab)
        for w in self.overview_sf["inner"].winfo_children():
            w.destroy()
        for u in usernames:
            threading.Thread(target=self._fetch_one, args=(u, usernames), daemon=True).start()

    def _fetch_one(self, username, ordered):
        try:
            self._results[username] = fetch_profile(username)
        except Exception as exc:
            self._results[username] = exc
        self.after(0, self._on_result, username, ordered)

    def _on_result(self, username, ordered):
        done = len(self._results)
        total = len(ordered)
        self.status.config(text=f"Fetching {done} / {total}…")
        sf = self._scrollable()
        result = self._results[username]
        if isinstance(result, Exception):
            tk.Label(sf["inner"], text=f"Error: {result}", font=F_BODY,
                     fg=RED, bg=BG).pack(padx=20, pady=20)
        else:
            self._render_profile(sf["inner"], result)
        self.nb.add(sf["outer"], text=f"  {username}  ")
        if done == total:
            self.btn.config(state="normal")
            self.status.config(text=f"✓ {total} profile{'s' if total>1 else ''} loaded", fg=GREEN)
            self._render_overview(ordered)
            self.nb.select(0)

    def _render_overview(self, ordered):
        f = self.overview_sf["inner"]
        for w in f.winfo_children():
            w.destroy()

        self._sec(f, "Comparison")
        cols = ["User", "Solved", "Easy", "Medium", "Hard", "Rank", "Streak", "Contest Rating", "Top %"]
        tbl = tk.Frame(f, bg=CARD, highlightthickness=1, highlightbackground=DIV)
        tbl.pack(fill="x", padx=16, pady=(0, 16))
        for i, col in enumerate(cols):
            tk.Label(tbl, text=col, font=("JetBrains Mono", 8, "bold"),
                     fg=ACCENT, bg=CARD2, padx=10, pady=8).grid(
                row=0, column=i, sticky="nsew", padx=1, pady=1)

        for r_idx, uname in enumerate(ordered, 1):
            result = self._results.get(uname)
            bg_row = CARD if r_idx % 2 == 0 else "#1e1e1e"
            def cell(ci, txt, fg=TEXT, bg=bg_row):
                tk.Label(tbl, text=str(txt), font=F_BODY, fg=fg,
                         bg=bg, padx=10, pady=7).grid(
                    row=r_idx, column=ci, sticky="nsew", padx=1, pady=1)
            if isinstance(result, Exception):
                cell(0, uname, ACCENT); [cell(i, "error", RED) for i in range(1, len(cols))]
                continue
            user    = result.get("matchedUser") or {}
            profile = user.get("profile") or {}
            contest = result.get("userContestRanking") or {}
            stats   = {s["difficulty"]: s["count"] for s in user.get("submitStats", {}).get("acSubmissionNum", [])}
            cal     = user.get("userCalendar") or {}
            rating  = contest.get("rating")
            top     = contest.get("topPercentage")
            cell(0, uname, ACCENT); cell(1, stats.get("All","—"))
            cell(2, stats.get("Easy","—"), GREEN); cell(3, stats.get("Medium","—"), GOLD)
            cell(4, stats.get("Hard","—"), RED);   cell(5, profile.get("ranking","—"))
            cell(6, f"{cal.get('streak',0)}d");    cell(7, f"{rating:.0f}" if rating else "—", GOLD if rating else MUTED)
            cell(8, f"{top:.1f}%" if top else "—")
        for i in range(len(cols)):
            tbl.columnconfigure(i, weight=1)

        self._sec(f, "Profiles")
        grid = tk.Frame(f, bg=BG)
        grid.pack(fill="x", padx=16)
        for idx, uname in enumerate(ordered):
            result = self._results.get(uname)
            mini = tk.Frame(grid, bg=CARD, highlightthickness=1,
                            highlightbackground=DIV, padx=14, pady=12)
            mini.grid(row=idx//3, column=idx%3, padx=6, pady=6, sticky="nsew")
            grid.columnconfigure(idx%3, weight=1)
            if isinstance(result, Exception):
                tk.Label(mini, text=uname, font=F_HEAD, fg=ACCENT, bg=CARD).pack(anchor="w")
                tk.Label(mini, text=str(result), font=F_SM, fg=RED, bg=CARD, wraplength=260).pack(anchor="w")
                continue
            user    = result.get("matchedUser") or {}
            profile = user.get("profile") or {}
            stats   = user.get("submitStats", {}).get("acSubmissionNum", [])
            cal     = user.get("userCalendar") or {}
            contest = result.get("userContestRanking") or {}
            tk.Label(mini, text=profile.get("realName") or uname,
                     font=F_HEAD, fg=TEXT, bg=CARD).pack(anchor="w")
            tk.Label(mini, text=f"@{uname}", font=F_SM, fg=ACCENT, bg=CARD).pack(anchor="w")
            row_f = tk.Frame(mini, bg=CARD)
            row_f.pack(fill="x", pady=(8,0))
            dc = {"All": TEXT, "Easy": GREEN, "Medium": GOLD, "Hard": RED}
            for s in stats:
                c = tk.Frame(row_f, bg=CARD); c.pack(side="left", expand=True)
                tk.Label(c, text=str(s["count"]), font=F_STAT, fg=dc.get(s["difficulty"], TEXT), bg=CARD).pack()
                tk.Label(c, text=s["difficulty"], font=F_SM, fg=MUTED, bg=CARD).pack()
            extras = []
            if cal.get("streak"):     extras.append(f"🔥 {cal['streak']}d streak")
            if contest.get("rating"): extras.append(f"⭐ {contest['rating']:.0f} rating")
            if extras:
                tk.Label(mini, text="  ".join(extras), font=F_SM, fg=GOLD, bg=CARD).pack(anchor="w", pady=(6,0))

    def _render_profile(self, f, data):
        user    = data.get("matchedUser") or {}
        profile = user.get("profile") or {}
        contest = data.get("userContestRanking") or {}
        stats   = user.get("submitStats", {}).get("acSubmissionNum", [])
        cal     = user.get("userCalendar") or {}
        badges  = user.get("badges") or []

        hdr = self._card(f)
        tk.Label(hdr, text=profile.get("realName") or user.get("username","—"),
                 font=F_HEAD, fg=TEXT, bg=CARD).pack(anchor="w")
        tk.Label(hdr, text=f"@{user.get('username','')}", font=F_BODY, fg=ACCENT, bg=CARD).pack(anchor="w")
        meta = "  ·  ".join(x for x in [profile.get("countryName"), profile.get("company"),
                                          profile.get("school"), profile.get("jobTitle")] if x)
        if meta:
            tk.Label(hdr, text=meta, font=F_SM, fg=MUTED, bg=CARD, wraplength=900).pack(anchor="w", pady=(4,0))
        if profile.get("aboutMe"):
            tk.Label(hdr, text=profile["aboutMe"], font=F_SM, fg=TEXT,
                     bg=CARD, wraplength=900).pack(anchor="w", pady=(4,0))

        self._sec(f, "Solved")
        row = tk.Frame(f, bg=CARD, highlightthickness=1, highlightbackground=DIV)
        row.pack(fill="x", pady=(0,10))
        dc = {"All": TEXT, "Easy": GREEN, "Medium": GOLD, "Hard": RED}
        for s in stats:
            cell = tk.Frame(row, bg=CARD, padx=20, pady=12); cell.pack(side="left", expand=True, fill="x")
            tk.Label(cell, text=str(s["count"]), font=F_STAT, fg=dc.get(s["difficulty"], TEXT), bg=CARD).pack()
            tk.Label(cell, text=s["difficulty"], font=F_SM, fg=MUTED, bg=CARD).pack()
            tk.Label(cell, text=f"{s['submissions']} submissions", font=F_SM, fg=MUTED, bg=CARD).pack()

        self._sec(f, "Ranking & Activity")
        rk = self._card(f, pad=0)
        for k, v in [("Global Rank", profile.get("ranking","—")), ("Reputation", profile.get("reputation","—")),
                     ("Streak", f"{cal.get('streak',0)} days"), ("Active Days", cal.get("totalActiveDays","—"))]:
            self._kv(rk, k, v)

        if contest:
            self._sec(f, "Contest")
            ct = self._card(f, pad=0)
            rating = contest.get("rating", 0)
            for k, v in [("Rating", f"{rating:.1f}" if rating else "—"),
                         ("Global Rank", contest.get("globalRanking","—")),
                         ("Contests", contest.get("attendedContestsCount","—")),
                         ("Top %", f"{contest.get('topPercentage',0):.2f}%")]:
                self._kv(ct, k, v)

        skills = profile.get("skillTags") or []
        if skills:
            self._sec(f, "Skills")
            sc = self._card(f); wrap = tk.Frame(sc, bg=CARD); wrap.pack(fill="x")
            for s in skills:
                tk.Label(wrap, text=s, font=F_SM, fg="#000", bg=ACCENT,
                         padx=7, pady=3).pack(side="left", padx=2, pady=2)

        if badges:
            self._sec(f, f"Badges ({len(badges)})")
            bc = self._card(f); wrap = tk.Frame(bc, bg=CARD); wrap.pack(fill="x")
            for b in badges[:30]:
                tk.Label(wrap, text=b["name"], font=F_SM, fg=GOLD,
                         bg="#2a2200", padx=7, pady=3).pack(side="left", padx=2, pady=2)

    def _card(self, parent, pad=12):
        c = tk.Frame(parent, bg=CARD, pady=pad, padx=pad,
                     highlightthickness=1, highlightbackground=DIV)
        c.pack(fill="x", pady=(0,8))
        return c

    def _sec(self, parent, title):
        tk.Label(parent, text=title.upper(), font=("JetBrains Mono", 8, "bold"),
                 fg=ACCENT, bg=BG).pack(anchor="w", padx=16, pady=(10,2))

    def _kv(self, parent, key, val):
        row = tk.Frame(parent, bg=CARD); row.pack(fill="x", padx=12, pady=3)
        tk.Label(row, text=key, font=F_BODY, fg=MUTED, bg=CARD, width=16, anchor="w").pack(side="left")
        tk.Label(row, text=str(val), font=F_BODY, fg=TEXT, bg=CARD).pack(side="left")


if __name__ == "__main__":
    App().mainloop()