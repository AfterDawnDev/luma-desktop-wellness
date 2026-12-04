"""Local Windows release builder for Luma."""

import os
from pathlib import Path
import re
import subprocess
from tempfile import NamedTemporaryFile
import tkinter as tk
from tkinter import ttk
import tomllib
from uuid import uuid4

SCRIPTS = Path(__file__).resolve().parent
ROOT = SCRIPTS.parent
FORMATS = {"安装版和便携版": "Both", "安装版": "Installer", "便携版": "Portable"}


def main():
    window = tk.Tk()
    window.title("Luma 打包")
    window.iconbitmap(str(SCRIPTS / "Luma.ico"))
    window.resizable(False, False)
    form = ttk.Frame(window, padding=20)
    form.grid()
    version = tk.StringVar(value=tomllib.loads((ROOT / "pyproject.toml").read_text("utf-8"))["project"]["version"])
    kind = tk.StringVar(value=next(iter(FORMATS)))
    status = tk.StringVar(value="发布文件保存在项目的 dist 目录。")
    ttk.Label(form, text="版本号").grid(row=0, column=0, sticky="w", pady=5)
    ttk.Entry(form, textvariable=version, width=26).grid(row=0, column=1, sticky="ew")
    ttk.Label(form, text="打包格式").grid(row=1, column=0, sticky="w", pady=5)
    ttk.Combobox(form, textvariable=kind, values=tuple(FORMATS), state="readonly").grid(row=1, column=1, sticky="ew")
    ttk.Label(form, textvariable=status, width=45).grid(row=2, columnspan=2, pady=8)
    output = ttk.Button(form, text="打开输出目录", state="disabled")
    output.grid(row=3, column=1, sticky="e")

    def start():
        selected_version = version.get().strip()
        if not re.fullmatch(r"[0-9]{1,5}(\.[0-9]{1,5}){2}", selected_version):
            status.set("请输入三段版本号，例如 1.0.0。")
            return
        target = ROOT / "dist" / f"v{selected_version}"
        suffix = uuid4().hex[:8] if target.exists() else None
        (ROOT / "build").mkdir(exist_ok=True)
        with NamedTemporaryFile(dir=ROOT / "build", prefix="package-", suffix=".log", delete=False) as log:
            args = ["powershell.exe", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
                    "-File", str(SCRIPTS / "build-windows.ps1"),
                    "-Version", selected_version, "-Package", FORMATS[kind.get()]]
            if suffix:
                args.extend(["-OutputSuffix", suffix])
            process = subprocess.Popen(args, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT,
                                       creationflags=subprocess.CREATE_NO_WINDOW)
        status.set(f"正在打包，日志 {Path(log.name).name}")
        run.state(["disabled"])
        output.state(["disabled"])

        def poll():
            code = process.poll()
            if code is None:
                window.after(250, poll)
                return
            status.set("打包完成。" if code == 0 else f"打包失败，查看 {Path(log.name).name}")
            built = target.with_name(f"{target.name}-{suffix}") if suffix else target
            path = built if code == 0 else Path(log.name)
            output.configure(text="打开输出目录" if code == 0 else "查看日志", command=lambda: os.startfile(path))
            output.state(["!disabled"])
            run.state(["!disabled"])

        window.after(250, poll)

    run = ttk.Button(form, text="开始打包", command=start)
    run.grid(row=3, column=0, sticky="w")
    window.mainloop()


if __name__ == "__main__":
    main()
