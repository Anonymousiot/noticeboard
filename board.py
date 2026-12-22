#!/usr/bin/env python3
"""IoT Notice Board screen: Firebase REST API + CustomTkinter."""
import base64, io, os, queue, threading, time
import requests
import customtkinter as ctk
from PIL import Image

URL = "https://iot-notice-board-dc1e8-default-rtdb.asia-southeast1.firebasedatabase.app/notices.json"
LOGO = "https://anonymousiot.github.io/noticeboard/logo.png"
NAVY, BLUE, WHITE, GREY = "#0b2150", "#1565d8", "#ffffff", "#eef3fb"
ICONS = {"URGENT": ("!", "#c4001d"), "GENERAL": ("i", BLUE), "EVENT": ("E", "#078a45")}
inbox = queue.Queue()

def listen():
    """Background thread: download the notices only when Firebase reports a change."""
    while True:
        try:
            with requests.get(URL, headers={"Accept": "text/event-stream"},
                              stream=True, timeout=90) as stream:
                stream.raise_for_status()
                for line in stream.iter_lines(chunk_size=1):
                    if line in (b"event: put", b"event: patch"):
                        r = requests.get(URL, timeout=90)
                        r.raise_for_status()
                        inbox.put(("data", r.json() or {}))
                    elif line == b"event: keep-alive":
                        inbox.put(("online", None))
        except Exception as e:
            print("Connection problem:", e, flush=True)
        inbox.put(("offline", None))
        time.sleep(5)

class Board(ctk.CTk):
    def __init__(self):
        super().__init__(fg_color=GREY)
        self.W, self.H = self.winfo_screenwidth(), self.winfo_screenheight()
        self.geometry(f"{self.W}x{self.H}+0+0")
        self.after(500, lambda: self.attributes("-fullscreen", True))
        self.bind("<Escape>", lambda e: self.destroy())
        self.config(cursor="none")
        self.data, self.shown, self.index, self.turned = {}, None, 0, 0

        head = self.box(self, 0, 0, 1, .15, WHITE)
        self.logo = self.label(head, "MTI", 40, NAVY, True)
        self.logo.place(relx=.08, rely=.5, anchor="center")
        self.label(head, "IOT BASED NOTICE BOARD", 46, NAVY, True).place(relx=.48, rely=.38, anchor="center")
        self.label(head, "M T I   T H R I S S U R", 22, NAVY, True).place(relx=.48, rely=.76, anchor="center")
        self.status = self.label(head, "Connecting...", 20, NAVY, True)
        self.status.place(relx=.89, rely=.33, anchor="center")
        self.clock = self.label(head, "", 17, NAVY)
        self.clock.place(relx=.89, rely=.7, anchor="center")
        self.box(self, 0, .15, 1, .006, BLUE)

        left = self.box(self, .01, .175, .55, .71, WHITE)
        self.box(left, 0, 0, 1, .09, NAVY)
        self.label(left, "Featured Posters", 24, WHITE, True, NAVY).place(relx=.03, rely=.045, anchor="w")
        self.poster = self.label(left, "No poster yet", 24, NAVY)
        self.poster.place(relx=.5, rely=.525, anchor="center")
        self.dots = self.label(left, "", 18, BLUE)
        self.dots.place(relx=.5, rely=.965, anchor="center")

        right = self.box(self, .57, .175, .42, .71, GREY)
        self.box(right, 0, 0, 1, .09, NAVY)
        self.label(right, "Latest Notices", 24, WHITE, True, NAVY).place(relx=.04, rely=.045, anchor="w")
        self.cards = [self.box(right, 0, .105 + i * .3, 1, .29, WHITE) for i in range(3)]

        foot = self.box(self, 0, .9, 1, .1, NAVY)
        self.net = self.label(foot, "Connecting...", 20, WHITE, True, NAVY)
        self.net.place(relx=.12, rely=.5, anchor="center")
        self.label(foot, "SMART  •  CONNECTED  •  INFORMATIVE", 20, WHITE, True, NAVY).place(relx=.5, rely=.5, anchor="center")
        self.label(foot, "MTI THRISSUR", 20, WHITE, True, NAVY).place(relx=.88, rely=.5, anchor="center")

        self.load_logo()
        threading.Thread(target=listen, daemon=True).start()
        self.after(200, self.tick)

    def px(self, n):
        return max(8, int(n * min(self.W / 1280, self.H / 720)))

    def box(self, parent, x, y, w, h, color):
        f = ctk.CTkFrame(parent, fg_color=color, corner_radius=0)
        f.place(relx=x, rely=y, relwidth=w, relheight=h)
        return f

    def label(self, parent, text, size, color, bold=False, bg="transparent"):
        font = ctk.CTkFont("DejaVu Sans", self.px(size), "bold" if bold else "normal")
        return ctk.CTkLabel(parent, text=text, font=font, text_color=color, fg_color=bg, height=0)

    def load_logo(self):
        try:
            r = requests.get(LOGO, timeout=20)
            r.raise_for_status()
            img = Image.open(io.BytesIO(r.content)).convert("RGBA")
            h = int(self.H * .13)
            self.logo.configure(text="", image=ctk.CTkImage(img, size=(img.width * h // img.height, h)))
        except Exception as e:
            print("Logo not loaded:", e, flush=True)

    def live(self):
        now = time.time() * 1000
        return [n for _, n in sorted(self.data.items(), reverse=True)
                if not n.get("expiresAt") or n["expiresAt"] > now]

    def draw_cards(self, notices):
        w, h = int(self.W * .42), int(self.H * .71 * .29)
        for i, card in enumerate(self.cards):
            for child in card.winfo_children():
                child.destroy()
            if i >= len(notices):
                continue
            n = notices[i]
            mark, color = ICONS.get(n.get("category"), ICONS["GENERAL"])
            d = int(h * .34)
            icon = ctk.CTkFrame(card, width=d, height=d, corner_radius=d // 2, fg_color=color)
            icon.place(x=int(w * .02), y=(h - d) // 2)
            ctk.CTkLabel(icon, text=mark, width=0, height=0, fg_color="transparent", text_color=WHITE,
                         font=ctk.CTkFont("DejaVu Sans", d // 2, "bold")).place(relx=.5, rely=.5, anchor="center")
            body = ctk.CTkFrame(card, fg_color="transparent")
            title = self.label(body, n.get("title", ""), 19, NAVY, True)
            text = self.label(body, n.get("text", ""), 17, NAVY)
            for lab in (title, text):
                lab.configure(wraplength=int(w * .69), justify="left", anchor="w")
                lab.pack(fill="x")
            size = 19
            while True:  # shrink the letters until the whole notice fits
                self.update_idletasks()
                if title.winfo_reqheight() + text.winfo_reqheight() <= h - 8 or size <= 9:
                    break
                size -= 1
                title.cget("font").configure(size=self.px(size))
                text.cget("font").configure(size=self.px(size - 2))
            body.place(x=int(w * .02) * 2 + d, rely=.5, anchor="w")
            self.label(card, date_of(n), 13, NAVY).place(relx=.985, rely=.5, anchor="e")

    def draw_poster(self, pics):
        if not pics:
            self.dots.configure(text="")
            self.poster.configure(image=ctk.CTkImage(Image.new("RGBA", (1, 1)), size=(1, 1)),
                                  text="No poster yet")
            return
        self.index %= len(pics)
        try:
            img = Image.open(io.BytesIO(base64.b64decode(pics[self.index]["image"].split(",", 1)[1])))
            k = min(self.W * .52 / img.width, self.H * .71 * .83 / img.height)
            size = (int(img.width * k), int(img.height * k))
            self.poster.configure(text="", image=ctk.CTkImage(img.convert("RGB").resize(size), size=size))
        except Exception as e:
            print("Bad poster:", e, flush=True)
        self.dots.configure(text=f"{self.index + 1} / {len(pics)}" if len(pics) > 1 else "")

    def set_status(self, on):
        color = "#078a45" if on else "#c4001d"
        self.status.configure(text="● Online" if on else "● Offline", text_color=color)
        self.net.configure(text="Wi-Fi Connected" if on else "No connection")

    def tick(self):
        while not inbox.empty():
            kind, value = inbox.get()
            if kind == "data":
                self.data, self.shown = value, None
            self.set_status(kind != "offline")
        self.clock.configure(text=time.strftime("%d %b %Y | %I:%M %p").upper())
        notices = self.live()
        pics = [n for n in notices if n.get("image")]
        ids = [key for key, n in self.data.items() if n in notices]
        turn = len(pics) > 1 and time.time() - self.turned >= 10
        if ids != self.shown:
            self.shown, self.index, self.turned = ids, 0, time.time()
            for n in notices:
                n["key"] = next(k for k, v in self.data.items() if v is n)
            self.draw_cards(notices)
            self.draw_poster(pics)
        elif turn:
            self.index, self.turned = self.index + 1, time.time()
            self.draw_poster(pics)
        self.after(1000, self.tick)

def date_of(n):
    """A Firebase push key starts with the time it was created."""
    chars = "-0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ_abcdefghijklmnopqrstuvwxyz"
    ms = 0
    try:
        for c in n["key"][:8]:
            ms = ms * 64 + chars.index(c)
    except (KeyError, ValueError):
        return ""
    return time.strftime("%d %b\n%Y", time.localtime(ms / 1000))

if __name__ == "__main__":
    ctk.set_appearance_mode("light")
    Board().mainloop()
