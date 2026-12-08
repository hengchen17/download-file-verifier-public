import tkinter as tk
from pathlib import Path
from tkinter import filedialog, font, ttk

from cryptography.exceptions import UnsupportedAlgorithm

from file_verify import ED25519, ML_DSA_65, load_public_key, verify_file


ALGORITHM_NAMES = {"Ed25519": ED25519, "ML-DSA-65": ML_DSA_65}


class VerifierWindow(ttk.Frame):
    def __init__(self, root: tk.Tk):
        super().__init__(root, padding=24)
        self.pack(fill="both", expand=True)
        self.columnconfigure(1, weight=1)
        root.title("下載檔案驗證器")
        root.minsize(540, 350)

        self.algorithm = tk.StringVar(value="Ed25519")
        self.file_path = tk.StringVar()
        self.signature_path = tk.StringVar()
        self.public_key_path = tk.StringVar()

        self.heading_font = font.nametofont("TkDefaultFont").copy()
        self.heading_font.configure(size=18, weight="bold")
        ttk.Label(self, text="驗證檔案簽章", font=self.heading_font).grid(
            row=0, column=0, columnspan=3, sticky="w"
        )
        ttk.Label(self, text="請使用已透過獨立管道確認的本機公鑰。").grid(
            row=1, column=0, columnspan=3, sticky="w", pady=(4, 18)
        )
        ttk.Label(self, text="簽章演算法").grid(row=2, column=0, sticky="w", padx=(0, 14))
        ttk.Combobox(
            self, textvariable=self.algorithm, values=list(ALGORITHM_NAMES), state="readonly", width=16
        ).grid(row=2, column=1, sticky="w", pady=(0, 4))

        self.add_file_picker(3, "下載檔案", self.file_path)
        self.add_file_picker(4, "簽章檔", self.signature_path)
        self.add_file_picker(5, "公鑰檔", self.public_key_path)

        self.verify_button = ttk.Button(self, text="驗證簽章", command=self.verify)
        self.verify_button.grid(row=6, column=0, columnspan=3, sticky="w", pady=(16, 10))
        self.result = ttk.Label(self, wraplength=460)
        self.result.grid(row=7, column=0, columnspan=3, sticky="w")

        for field in (self.algorithm, self.file_path, self.signature_path, self.public_key_path):
            field.trace_add("write", self.clear_result)

    def add_file_picker(self, row: int, label: str, path: tk.StringVar) -> None:
        ttk.Label(self, text=label).grid(row=row, column=0, sticky="w", padx=(0, 14))
        ttk.Entry(self, textvariable=path, state="readonly").grid(
            row=row, column=1, sticky="ew", pady=4
        )
        ttk.Button(self, text="瀏覽…", command=lambda: self.choose_file(label, path)).grid(
            row=row, column=2, padx=(8, 0)
        )

    def choose_file(self, label: str, path: tk.StringVar) -> None:
        selected = filedialog.askopenfilename(parent=self, title=f"選擇{label}")
        if selected:
            path.set(selected)

    def clear_result(self, *_args: str) -> None:
        self.result.configure(text="")

    def verify(self) -> None:
        file = self.file_path.get()
        signature = self.signature_path.get()
        public = self.public_key_path.get()
        if not all((file, signature, public)):
            self.result.configure(text="請選擇下載檔案、簽章檔和公鑰檔。")
            return

        try:
            public_key = load_public_key(Path(public), ALGORITHM_NAMES[self.algorithm.get()])
            valid = verify_file(file, Path(signature).read_bytes(), public_key)
        except (OSError, ValueError, UnsupportedAlgorithm) as exc:
            self.result.configure(text=f"無法完成驗證。{exc}")
        else:
            self.result.configure(text="簽章有效。" if valid else "簽章無效。")


def main() -> None:
    root = tk.Tk()
    VerifierWindow(root)
    root.mainloop()


if __name__ == "__main__":
    main()
