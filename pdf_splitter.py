"""
PDF Splitter GUI Application
Finds today's date PDF, splits page by page, previews pages,
and saves to a user-selected folder.
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog
import os
import json
from datetime import datetime, timedelta
from PyPDF2 import PdfReader, PdfWriter
import fitz  # PyMuPDF
from PIL import Image, ImageTk
import io
import tempfile

CONFIG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pdf_splitter_config.json")


class PDFSplitterApp:
    def __init__(self, root):
        self.root = root
        self.root.title("PDF Splitter v1.0")
        self.root.geometry("950x850")
        self.root.minsize(750, 650)
        self.root.state('zoomed')
        
        try:
            icon_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "icon.ico")
            self.root.iconbitmap(icon_path)
        except Exception:
            pass

        # State
        self.source_folder = tk.StringVar()
        self.save_parent_folder = tk.StringVar()
        self.selected_save_folder = tk.StringVar()
        self.current_page = 0
        self.total_pages = 0
        self.pdf_path = None
        self.page_images = []
        self.pdf_reader = None
        self.current_photo = None
        self.saved_pages = {}  # {page_index: folder_name}
        self.skipped_pages = set() # {page_index}
        self.target_date = tk.StringVar(value=(datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d"))
        self.selected_pdf = tk.StringVar()
        self.all_pdfs = []

        self._setup_styles()
        self._build_menu()
        self._build_ui()
        self._load_config()
        
        self.root.after(100, self._show_welcome_screen)

    def _show_welcome_screen(self):
        self.canvas.delete("all")
        self.canvas.update_idletasks()
        cw = max(self.canvas.winfo_width() - 4, 400)
        ch = max(self.canvas.winfo_height() - 4, 300)
        
        # Center coordinates
        cx = cw // 2
        cy = ch // 2
        
        self.canvas.create_text(
            cx, cy - 60,
            text="PDF Splitter v1.0",
            font=("Segoe UI", 28, "bold"),
            fill="#2c3e50"
        )
        self.canvas.create_text(
            cx, cy - 10,
            text="Developed by Sahan Kaushalya",
            font=("Segoe UI", 18),
            fill="#34495e"
        )
        self.canvas.create_text(
            cx, cy + 30,
            text="Email: sahankaushalya1234@gmail.com",
            font=("Segoe UI", 14),
            fill="#7f8c8d"
        )
        self.canvas.create_text(
            cx, cy + 60,
            text="Contact: 0763708504",
            font=("Segoe UI", 14),
            fill="#7f8c8d"
        )
        self.canvas.create_text(
            cx, cy + 90,
            text="GitHub: https://github.com/sksahan",
            font=("Segoe UI", 14),
            fill="#3498db"
        )
        self.canvas.create_text(
            cx, cy + 140,
            text="Select a Source Folder and click 'Find & Load' to begin.",
            font=("Segoe UI", 12, "italic"),
            fill="#95a5a6"
        )

    def _build_menu(self):
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)

        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Help", menu=help_menu)
        help_menu.add_command(label="User Guide", command=self._show_help)
        help_menu.add_command(label="About", command=self._show_about)

    def _show_help(self):
        help_text = (
            "PDF Splitter - User Guide\n\n"
            "1. SET SOURCE: Select the folder where your PDF is located.\n"
            "2. SET DESTINATION: Select where you want to save the split pages.\n"
            "3. LOAD PDF: Click '🔍 Load PDF' (found in Page Actions).\n"
            "4. NAVIGATE: Use Previous/Next to view pages.\n"
            "5. ACTIONS: \n"
            "   - SAVE: Saves current page to selected destination.\n"
            "   - SKIP: Moves to next page without saving.\n"
            "   - PRINT: Sends current page to your default printer.\n\n"
            "Developer GitHub: https://github.com/sksahan"
        )
        messagebox.showinfo("User Guide", help_text)

    def _show_about(self):
        about_text = (
            "PDF Splitter\n"
            "Version: 1.0.1\n\n"
            "Developed by Sahan Kaushalya\n"
            "Email: sahankaushalya1234@gmail.com\n"
            "Contact: 0763708504\n"
            "GitHub: https://github.com/sksahan"
        )
        messagebox.showinfo("About PDF Splitter", about_text)

    def _setup_styles(self):
        self.style = ttk.Style()
        self.style.theme_use('clam')  # Use a theme that supports more styling

        # Colors
        self.primary_blue = "#3498db"
        self.success_green = "#2ecc71"
        self.warning_orange = "#f39c12"
        self.danger_red = "#e74c3c"
        self.bg_light = "#f8f9fa"
        self.text_dark = "#2c3e50"

        # General styles
        self.style.configure("Main.TLabelframe", background=self.bg_light)
        self.style.configure("Main.TLabelframe.Label", font=("Segoe UI", 10, "bold"), foreground=self.text_dark)
        
        # Button styles
        self.style.configure("Action.TButton", font=("Segoe UI", 10, "bold"), padding=5)
        self.style.configure("Find.TButton", background=self.primary_blue, foreground="white", font=("Segoe UI", 11, "bold"))
        self.style.map("Find.TButton", background=[('active', '#2980b9')])
        
        self.style.configure("Save.TButton", background=self.success_green, foreground="white")
        self.style.map("Save.TButton", background=[('active', '#27ae60')])
        
        self.style.configure("Skip.TButton", background=self.warning_orange, foreground="white")
        self.style.map("Skip.TButton", background=[('active', '#e67e22')])
        
        self.style.configure("Print.TButton", background="#95a5a6", foreground="white")
        self.style.map("Print.TButton", background=[('active', '#7f8c8d')])

        self.style.configure("Nav.TButton", font=("Segoe UI", 10))

        # Progress bar style
        self.style.configure("Green.Horizontal.TProgressbar", foreground=self.success_green, background=self.success_green)

    def _build_ui(self):
        # ── Settings Container ──────────────────────────────────────────
        settings_frame = ttk.Frame(self.root, padding=10)
        settings_frame.pack(fill=tk.X)

        # ── Group 1: Source PDF Selection ───────────────────────────────
        source_group = ttk.LabelFrame(settings_frame, text=" ❶ Source PDF Selection ", padding=10)
        source_group.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 5))

        # Row: Source folder
        row1 = ttk.Frame(source_group)
        row1.pack(fill=tk.X, pady=2)
        ttk.Label(row1, text="Source Dir:", width=12).pack(side=tk.LEFT)
        ttk.Entry(row1, textvariable=self.source_folder).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=4)
        ttk.Button(row1, text="Browse", width=8, command=self._browse_source).pack(side=tk.LEFT)

        # Row: Date + PDF Dropdown
        row2 = ttk.Frame(source_group)
        row2.pack(fill=tk.X, pady=4)
        ttk.Label(row2, text="PDF Date:", width=12).pack(side=tk.LEFT)
        ttk.Entry(row2, textvariable=self.target_date, width=12).pack(side=tk.LEFT)
        
        ttk.Label(row2, text="Select PDF:", width=10).pack(side=tk.LEFT, padx=(10, 2))
        self.pdf_dropdown = ttk.Combobox(row2, textvariable=self.selected_pdf, state="readonly")
        self.pdf_dropdown.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=4)
        ttk.Button(row2, text="↻", width=3, command=self._refresh_pdfs).pack(side=tk.LEFT)

        # ── Group 2: Save Destination ───────────────────────────────────
        dest_group = ttk.LabelFrame(settings_frame, text=" ❷ Save Destination ", padding=10)
        dest_group.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(5, 0))

        # Row: Save parent folder
        row3 = ttk.Frame(dest_group)
        row3.pack(fill=tk.X, pady=2)
        ttk.Label(row3, text="Parent Dir:", width=12).pack(side=tk.LEFT)
        ttk.Entry(row3, textvariable=self.save_parent_folder).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=4)
        ttk.Button(row3, text="Browse", width=8, command=self._browse_save_parent).pack(side=tk.LEFT)

        # Row: Dropdown + New Folder
        row4 = ttk.Frame(dest_group)
        row4.pack(fill=tk.X, pady=4)
        ttk.Label(row4, text="Save To:", width=12).pack(side=tk.LEFT)
        self.folder_dropdown = ttk.Combobox(row4, textvariable=self.selected_save_folder)
        self.folder_dropdown.bind("<KeyRelease>", self._filter_folders)
        self.folder_dropdown.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=4)
        
        btn_frame = ttk.Frame(row4)
        btn_frame.pack(side=tk.LEFT)
        ttk.Button(btn_frame, text="↻", width=3, command=self._refresh_folders).pack(side=tk.LEFT, padx=1)
        ttk.Button(btn_frame, text="+ New", width=6, command=self._create_new_folder).pack(side=tk.LEFT, padx=1)

        # ── Page Control & Navigation ───────────────────────────────────
        page_actions = ttk.LabelFrame(self.root, text=" ❸ Actions & Preview ", padding=8)
        page_actions.pack(fill=tk.X, padx=10, pady=5)

        # Nav on left
        nav_left = ttk.Frame(page_actions)
        nav_left.pack(side=tk.LEFT)
        
        self.btn_prev = ttk.Button(nav_left, text="◀ Prev", style="Nav.TButton", 
                                   command=self._prev_page, state="disabled", width=6)
        self.btn_prev.pack(side=tk.LEFT, padx=1)

        # Status in middle
        self.page_label = ttk.Label(page_actions, text="No PDF loaded", font=("Segoe UI", 11, "bold"))
        self.page_label.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)

        # Actions on right
        act_right = ttk.Frame(page_actions)
        act_right.pack(side=tk.RIGHT)
        
        self.btn_find = ttk.Button(act_right, text="🔍 Load PDF", 
                                   style="Find.TButton", command=self._find_and_split)
        self.btn_find.pack(side=tk.LEFT, padx=5)
        
        ttk.Button(act_right, text="🖨️ Print", style="Print.TButton", 
                   command=self._print_current_page, width=8).pack(side=tk.LEFT, padx=1)
        ttk.Button(act_right, text="⏭ Skip", style="Skip.TButton", 
                   command=self._skip_current_page, width=8).pack(side=tk.LEFT, padx=1)
        ttk.Button(act_right, text="💾 SAVE", style="Save.TButton", 
                   command=self._save_current_page, width=10).pack(side=tk.LEFT, padx=1)
        
        self.btn_next = ttk.Button(act_right, text="Next ▶", style="Nav.TButton", 
                                   command=self._next_page, state="disabled", width=7)
        self.btn_next.pack(side=tk.LEFT, padx=(5, 0))

        # Status label for saved/skipped
        self.saved_label = ttk.Label(self.root, text="", font=("Segoe UI", 10, "italic"))
        self.saved_label.pack(pady=(0, 2))

        # Progress
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(self.root, variable=self.progress_var, maximum=100, style="Green.Horizontal.TProgressbar")
        self.progress_bar.pack(fill=tk.X, padx=10, pady=(0, 5))

        # ── Page viewer (scrollable) ────────────────────────────────────
        viewer_frame = ttk.Frame(self.root)
        viewer_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 5))

        self.canvas = tk.Canvas(viewer_frame, bg="#ecf0f1", highlightthickness=1,
                                highlightbackground="#bdc3c7")
        scrollbar = ttk.Scrollbar(viewer_frame, orient=tk.VERTICAL, command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=scrollbar.set)

        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.canvas.bind("<MouseWheel>", self._on_mousewheel)
        self.canvas.bind("<Configure>", self._on_canvas_resize)

        # ── Status bar ──────────────────────────────────────────────────
        self.status_var = tk.StringVar(value="Ready — Select PDF and click Load")
        status_bar = ttk.Frame(self.root)
        status_bar.pack(fill=tk.X)
        ttk.Label(status_bar, textvariable=self.status_var, relief="flat",
                  anchor="w", padding=(10, 4), foreground="#7f8c8d").pack(fill=tk.X)

    # ── Events ──────────────────────────────────────────────────────────
    def _filter_folders(self, event):
        if event.keysym in ('Up', 'Down', 'Left', 'Right', 'Return', 'Escape', 'Tab'):
            return
        
        typed_text = self.folder_dropdown.get()
        cursor_pos = self.folder_dropdown.index(tk.INSERT)
        
        upper_text = typed_text.upper()
        
        # Auto-capitalize without breaking cursor
        if typed_text != upper_text:
            self.selected_save_folder.set(upper_text)
            self.folder_dropdown.icursor(cursor_pos)
            typed_text = upper_text

        if not hasattr(self, 'all_folders'):
            return
            
        if typed_text == "":
            self.folder_dropdown["values"] = self.all_folders
            self.folder_dropdown.event_generate('<Escape>') # close dropdown
        else:
            filtered = [f for f in self.all_folders if typed_text.lower() in f.lower()]
            self.folder_dropdown["values"] = filtered
            try:
                # This opens the combobox list natively without selecting an item and ruining typing
                self.folder_dropdown.tk.call('ttk::combobox::Post', self.folder_dropdown)
            except Exception:
                pass

    def _on_mousewheel(self, event):
        self.canvas.yview_scroll(-1 * (event.delta // 120), "units")

    def _on_canvas_resize(self, event):
        """Re-render current page when canvas resizes."""
        if self.page_images:
            self._show_page(self.current_page)

    # ── Config ───────────────────────────────────────────────────────────
    def _load_config(self):
        """Load saved paths from config file."""
        try:
            if os.path.exists(CONFIG_FILE):
                with open(CONFIG_FILE, "r") as f:
                    cfg = json.load(f)
                src = cfg.get("source_folder", "")
                sav = cfg.get("save_parent_folder", "")
                if src and os.path.isdir(src):
                    self.source_folder.set(src)
                if sav and os.path.isdir(sav):
                    self.save_parent_folder.set(sav)
                    self._refresh_folders()
                self._refresh_pdfs()
        except Exception:
            pass

    def _save_config(self):
        """Save current paths to config file."""
        try:
            cfg = {
                "source_folder": self.source_folder.get().strip(),
                "save_parent_folder": self.save_parent_folder.get().strip(),
            }
            with open(CONFIG_FILE, "w") as f:
                json.dump(cfg, f, indent=2)
        except Exception:
            pass

    # ── Callbacks ───────────────────────────────────────────────────────
    def _browse_source(self):
        folder = filedialog.askdirectory(title="Select Source Folder")
        if folder:
            self.source_folder.set(folder)
            self._save_config()
            self._refresh_pdfs()

    def _refresh_pdfs(self):
        folder = self.source_folder.get().strip()
        if not folder or not os.path.isdir(folder):
            return
        
        pdfs = sorted([
            f for f in os.listdir(folder)
            if f.lower().endswith(".pdf")
        ])
        self.all_pdfs = pdfs
        self.pdf_dropdown["values"] = pdfs
        if pdfs:
            # Try to match the date pattern if possible
            date_str = self.target_date.get().strip()
            matched = False
            for p in pdfs:
                if date_str in p:
                    self.selected_pdf.set(p)
                    matched = True
                    break
            if not matched:
                self.pdf_dropdown.current(0)
        else:
            self.selected_pdf.set("")
        
        self.status_var.set(f"Found {len(pdfs)} PDF(s) in source")

    def _browse_save_parent(self):
        folder = filedialog.askdirectory(title="Select Parent Folder for Save Destinations")
        if folder:
            self.save_parent_folder.set(folder)
            self._refresh_folders()
            self._save_config()

    def _refresh_folders(self):
        parent = self.save_parent_folder.get().strip()
        if not parent or not os.path.isdir(parent):
            messagebox.showwarning("Warning", "Please set a valid Save Folders Parent Directory first.")
            return
        folders = sorted([
            d for d in os.listdir(parent)
            if os.path.isdir(os.path.join(parent, d))
        ])
        self.all_folders = folders
        self.folder_dropdown["values"] = folders
        if folders:
            self.folder_dropdown.current(0)
        self.status_var.set(f"Found {len(folders)} folder(s)")

    def _create_new_folder(self):
        parent = self.save_parent_folder.get().strip()
        if not parent or not os.path.isdir(parent):
            messagebox.showwarning("Warning", "Please set a valid Save Parent Dir first.")
            return
            
        new_name = simpledialog.askstring("New Folder", "Enter new folder name:", parent=self.root)
        if new_name and new_name.strip():
            new_dir = os.path.join(parent, new_name.strip())
            try:
                os.makedirs(new_dir, exist_ok=True)
                self._refresh_folders()
                self.selected_save_folder.set(new_name.strip())
                self.folder_dropdown.icursor(tk.END)
            except Exception as e:
                messagebox.showerror("Error", f"Failed to create folder:\n{e}")

    # ── Core Logic ──────────────────────────────────────────────────────
    def _find_target_pdf(self, folder):
        date_str = self.target_date.get().strip()
        if not date_str:
            date_str = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
        
        try:
            dt = datetime.strptime(date_str, "%Y-%m-%d")
            patterns = [
                dt.strftime("%Y %m %d"),
                dt.strftime("%Y-%m-%d"),
                dt.strftime("%Y_%m_%d"),
                dt.strftime("%Y.%m.%d"),
                dt.strftime("%Y%m%d"),
                dt.strftime("%d %m %Y"),
                dt.strftime("%d-%m-%Y"),
                dt.strftime("%d_%m_%Y"),
            ]
        except ValueError:
            patterns = [date_str]
            
        for filename in os.listdir(folder):
            if not filename.lower().endswith(".pdf"):
                continue
            for pat in patterns:
                if pat in filename:
                    self.matched_date_pattern = pat
                    return os.path.join(folder, filename)
        return None

    def _find_and_split(self):
        folder = self.source_folder.get().strip()
        if not folder or not os.path.isdir(folder):
            messagebox.showwarning("Warning", "Please select a valid source folder.")
            return

        self.status_var.set(f"Searching for PDF...")
        self.root.update_idletasks()

        # Check if a PDF is selected in the dropdown
        selected = self.selected_pdf.get().strip()
        if selected and os.path.isfile(os.path.join(folder, selected)):
            pdf_path = os.path.join(folder, selected)
            # Try to extract a date pattern from the filename for naming outputs
            self.matched_date_pattern = selected.replace(".pdf", "").replace(".PDF", "")
        else:
            pdf_path = self._find_target_pdf(folder)
            
        if not pdf_path:
            messagebox.showinfo("Not Found",
                                f"No PDF matching search criteria found in:\n{folder}")
            self.status_var.set("No matching PDF found.")
            return

        self.pdf_path = pdf_path
        self.status_var.set(f"Loading: {os.path.basename(pdf_path)}...")
        self.root.update_idletasks()

        self.is_loading = True
        self.loading_angle = 0
        self.canvas.delete("all")
        self._animate_loading()

        import threading
        threading.Thread(target=self._load_pdf_thread, args=(pdf_path,), daemon=True).start()

    def _animate_loading(self):
        if not getattr(self, 'is_loading', False):
            return
            
        self.canvas.delete("loading")
        cw = max(self.canvas.winfo_width() - 4, 400)
        ch = max(self.canvas.winfo_height() - 4, 300)
        cx, cy = cw // 2, ch // 2
        
        # Draw spinning arc
        self.canvas.create_arc(
            cx - 30, cy - 30, cx + 30, cy + 30,
            start=self.loading_angle, extent=120,
            outline="#3498db", width=6, style=tk.ARC, tags="loading"
        )
        self.canvas.create_text(
            cx, cy + 50, text="Loading PDF pages...",
            font=("Segoe UI", 12), fill="#7f8c8d", tags="loading"
        )
        
        self.loading_angle = (self.loading_angle - 15) % 360
        self.root.after(50, self._animate_loading)

    def _load_pdf_thread(self, pdf_path):
        try:
            self.pdf_reader = PdfReader(pdf_path)
            self._render_all_pages(pdf_path)
            self.root.after(0, self._on_pdf_loaded, pdf_path)
        except Exception as e:
            self.root.after(0, self._on_pdf_error, e)

    def _on_pdf_loaded(self, pdf_path):
        self.is_loading = False
        self.canvas.delete("loading")
        try:
            self.total_pages = len(self.pdf_reader.pages)
            self.saved_pages = {}
            self.skipped_pages = set()
            if hasattr(self, 'progress_var'):
                self.progress_var.set(0)
            self.current_page = 0
            self._show_page(0)
            self.status_var.set(
                f"Loaded: {os.path.basename(pdf_path)}  •  {self.total_pages} page(s)")
        except Exception as e:
            self._on_pdf_error(e)

    def _on_pdf_error(self, e):
        self.is_loading = False
        self.canvas.delete("loading")
        messagebox.showerror("Error", f"Failed to load PDF:\n{e}")
        self.status_var.set("Error loading PDF.")

    def _render_all_pages(self, pdf_path):
        self.page_images = []
        doc = fitz.open(pdf_path)
        for page_num in range(len(doc)):
            page = doc.load_page(page_num)
            mat = fitz.Matrix(2.0, 2.0)
            pix = page.get_pixmap(matrix=mat)
            img = Image.open(io.BytesIO(pix.tobytes("png")))
            self.page_images.append(img)
        doc.close()

    def _show_page(self, page_index):
        if not self.page_images or page_index < 0 or page_index >= len(self.page_images):
            return

        self.current_page = page_index
        img = self.page_images[page_index]

        # Fit width to canvas, keep aspect ratio
        self.canvas.update_idletasks()
        cw = max(self.canvas.winfo_width() - 4, 400)

        iw, ih = img.size
        ratio = cw / iw
        new_w = int(iw * ratio)
        new_h = int(ih * ratio)

        resized = img.resize((new_w, new_h), Image.LANCZOS)
        self.current_photo = ImageTk.PhotoImage(resized)

        self.canvas.delete("all")
        # Anchor to top-center
        self.canvas.create_image(cw // 2, 0, image=self.current_photo, anchor=tk.N)
        self.canvas.configure(scrollregion=(0, 0, cw, new_h))
        # Scroll to top
        self.canvas.yview_moveto(0)

        # Update nav
        self.page_label.config(text=f"  Page {page_index + 1} / {self.total_pages}")
        self.btn_prev.config(state="normal" if page_index > 0 else "disabled")
        self.btn_next.config(state="normal" if page_index < self.total_pages - 1 else "disabled")

        # Saved status
        if page_index in self.saved_pages:
            self.saved_label.config(text=f"Saved → {self.saved_pages[page_index]}",
                                    foreground="green")
        elif hasattr(self, 'skipped_pages') and page_index in self.skipped_pages:
            self.saved_label.config(text="⏭ Skipped", foreground="orange")
        else:
            self.saved_label.config(text="", foreground="gray")

    def _prev_page(self):
        if self.current_page > 0:
            self._show_page(self.current_page - 1)

    def _next_page(self):
        if self.current_page < self.total_pages - 1:
            self._show_page(self.current_page + 1)

    # ── Save ────────────────────────────────────────────────────────────
    def _save_current_page(self):
        if not self.pdf_reader or self.total_pages == 0:
            messagebox.showwarning("Warning", "No PDF loaded. Find & Split a PDF first.")
            return

        parent = self.save_parent_folder.get().strip()
        folder_name = self.selected_save_folder.get().strip()
        if not parent or not folder_name:
            messagebox.showwarning("Warning",
                                   "Please set the Save Folders Parent Directory and select a folder.")
            return

        save_dir = os.path.join(parent, folder_name)
        if not os.path.isdir(save_dir):
            messagebox.showerror("Error", f"Folder does not exist:\n{save_dir}")
            return

        page_num = self.current_page

        if hasattr(self, 'matched_date_pattern') and self.matched_date_pattern:
            out_name = f"{self.matched_date_pattern}.pdf"
        else:
            out_name = f"{datetime.now().strftime('%Y-%m-%d')}.pdf"

        try:
            writer = PdfWriter()
            writer.add_page(self.pdf_reader.pages[page_num])
            out_path = os.path.join(save_dir, out_name)
            with open(out_path, "wb") as f:
                writer.write(f)

            self.saved_pages[page_num] = folder_name
            
            self.status_var.set(f"Saved Page {page_num + 1} → {folder_name}")
            self._advance_or_close()

        except Exception as e:
            messagebox.showerror("Error", f"Failed to save page:\n{e}")
            self.status_var.set("Error saving page.")

    def _print_current_page(self):
        if not self.pdf_reader or self.total_pages == 0:
            messagebox.showwarning("Warning", "No PDF loaded. Find & Split a PDF first.")
            return

        page_num = self.current_page
        temp_dir = tempfile.gettempdir()
        temp_path = os.path.join(temp_dir, f"PDF_Splitter_print_page_{page_num + 1}.pdf")

        try:
            writer = PdfWriter()
            writer.add_page(self.pdf_reader.pages[page_num])
            with open(temp_path, "wb") as f:
                writer.write(f)

            os.startfile(temp_path, "print")
            self.status_var.set(f"🖨️ Sent Page {page_num + 1} to printer.")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to print page:\n{e}")

    def _skip_current_page(self):
        if not self.pdf_reader or self.total_pages == 0:
            return

        page_num = self.current_page
        self.skipped_pages.add(page_num)
        
        self.status_var.set(f"⏭ Skipped Page {page_num + 1}")
        self._advance_or_close()

    def _advance_or_close(self):
        # Update progress
        processed = len(self.saved_pages) + len(self.skipped_pages)
        if self.total_pages > 0:
            self.progress_var.set((processed / self.total_pages) * 100)

        # Check for completion
        if processed == self.total_pages:
            self.saved_label.config(text="All Done!", foreground="green")
            self.status_var.set("All pages processed! Closing application...")
            self.root.update_idletasks()
            self.root.after(1500, self.root.destroy)
        else:
            # Advance to next page
            if self.current_page < self.total_pages - 1:
                self._show_page(self.current_page + 1)


# ── Entry Point ─────────────────────────────────────────────────────────
if __name__ == "__main__":
    root = tk.Tk()
    app = PDFSplitterApp(root)
    root.mainloop()
