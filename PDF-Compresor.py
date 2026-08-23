import tkinter as tk, tkinter.filedialog as fd, tkinter.messagebox as mb
from tkinterdnd2 import DND_FILES, TkinterDnD as tkd
import fitz       # PyMuPDF
import io, os
from PIL import Image

# (dpi, jpeg_quality)
PRESETS = {
    "lo-fi   (36 dpi  — ultra compact)": (36,  35),
    "minimal (54 dpi  — very small)":    (54,  45),
    "minimal2 (50 dpi  — very small)":    (50,  41),
    "screen  (72 dpi  — smallest file)": (72,  55),
    "ebook   (120 dpi — good balance)":  (120, 75),
    "print   (150 dpi — sharp text)":    (150, 85),
    "hires   (200 dpi — near-original)": (200, 90),
    "hires   (600 dpi — near-original)": (200, 90),

}
def compress():
    files = [l.get(i) for i in range(l.size())]
    if not files:
        return
    o = fd.asksaveasfilename(filetypes=[("PDF", "*.pdf")], defaultextension='.pdf')
    if not o:
        return

    dpi, jpg_q = PRESETS[quality_var.get()]
    zoom = dpi / 72.0
    mat  = fitz.Matrix(zoom, zoom)

    try:
        # Merge + rasterize every page
        out_doc = fitz.open()

        for f in files:
            src = fitz.open(f)
            for page in src:
                # Render page to RGB pixmap
                pix = page.get_pixmap(matrix=mat, alpha=False, colorspace=fitz.csRGB)
                img_bytes = pix.tobytes("jpeg", jpg_quality=jpg_q)
                pix = None

                # Re-open as PIL to get dimensions
                img = Image.open(io.BytesIO(img_bytes))
                w_pt = img.width  * 72 / dpi   # convert px → points
                h_pt = img.height * 72 / dpi

                # Create a new page the same size and insert the JPEG
                new_page = out_doc.new_page(width=w_pt, height=h_pt)
                new_page.insert_image(
                    fitz.Rect(0, 0, w_pt, h_pt),
                    stream=img_bytes,
                    keep_proportion=False,
                )
                img.close()
            src.close()

        out_doc.save(
            o,
            garbage=4,
            deflate=False,   # images are already JPEG — deflate won't help
            clean=True,
        )
        out_doc.close()

        orig  = sum(os.path.getsize(f) for f in files) / 1_048_576
        final = os.path.getsize(o) / 1_048_576
        pct   = (1 - final / orig) * 100 if orig else 0
        mb.showinfo("Done", f"Rasterized {len(files)} file(s)\n"
                            f"Input:  {orig:.1f} MB\nOutput: {final:.1f} MB\n"
                            f"Saved:  {pct:.0f}%")
    except Exception as e:
        mb.showerror("!", f"Error: {e}")

r = tkd.Tk()
r.title("PDF Compressor (Rasterize)")
r.geometry("440x430+{}+{}".format(r.winfo_screenwidth()//2-220, r.winfo_screenheight()//2-215))

tk.Label(r, text="Renders each page as an image — no black boxes, maximum compression",
         fg="gray", font=("", 8), wraplength=420).pack(pady=(6,0))

l = tk.Listbox(r)
l.pack(expand=1, fill='both', padx=6, pady=6)
l.drop_target_register(DND_FILES)
l.dnd_bind('<<Drop>>', lambda e: [l.delete(0, 'end')] + [
    l.insert('end', f) for f in sorted(
        [f for f in r.tk.splitlist(e.data) if f.lower().endswith('.pdf')], key=str.lower
    )
])

# Quality selector
qf = tk.Frame(r); qf.pack(fill='x', padx=6)
tk.Label(qf, text="Quality:").pack(side='left')
quality_var = tk.StringVar(value="ebook   (120 dpi — good balance)")
tk.OptionMenu(qf, quality_var, *PRESETS.keys()).pack(side='left', padx=4)

# Buttons
bf = tk.Frame(r); bf.pack(pady=6)
[tk.Button(bf, text=t, command=c).pack(side='left', padx=3) for t, c in [
    ("Add PDFs", lambda: [l.delete(0, 'end')] + [
        l.insert('end', f) for f in sorted(
            fd.askopenfilenames(filetypes=[("PDF", "*.pdf")]), key=str.lower
        )
    ]),
    ("Clear", lambda: l.delete(0, 'end')),
    ("Compress", compress)
]]

tk.Label(r, text="Requires: pip install pymupdf pillow tkinterdnd2",
         fg="gray", font=("", 8)).pack(pady=(0, 4))

r.mainloop()