import ctypes
import os
import sys
import json
import threading
import tkinter as tk
from tkinter import colorchooser, filedialog
from PIL import Image, ImageDraw, ImageTk
from datetime import datetime
import pystray
from pystray import MenuItem as item, Menu as menu
import traceback

# 🔽 单实例保护：全局互斥量名称
MUTEX_NAME = r"Global\ZhongZhengWallpaper_SingleInstance_Mutex"


def check_single_instance():
    """检查是否已有实例运行，返回互斥量句柄"""
    try:
        mutex = ctypes.windll.kernel32.CreateMutexW(None, False, MUTEX_NAME)
        if not mutex:
            return None
        if ctypes.windll.kernel32.GetLastError() == 183:
            ctypes.windll.kernel32.CloseHandle(mutex)
            return None
        return mutex
    except Exception:
        return None


# 🔽 路径解析器（兼容开发与打包环境）
def get_app_dir():
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def get_resource_path(filename):
    if getattr(sys, 'frozen', False):
        base = getattr(sys, '_MEIPASS', os.path.dirname(sys.executable))
        return os.path.join(base, filename)
    return os.path.join(get_app_dir(), filename)


APP_DIR = get_app_dir()
CONFIG_FILE = os.path.join(APP_DIR, "wallpaper_config.json")

# 🔽 修改：默认输出路径设为当前用户桌面（跨用户兼容）
DEFAULT_OUTPUT_DIR = os.path.join(os.path.expanduser("~"), "Desktop")

QR_CODE_PATH = get_resource_path("微信支付宝收款码.png")
LOGO_PATH = get_resource_path("logo.ico")

os.makedirs(DEFAULT_OUTPUT_DIR, exist_ok=True)

# 🔽 全局 Tkinter 根窗口（用于管理所有子窗口）
TK_ROOT = None


def show_native_msg(title, message, style=0x40 | 0x40000):
    ctypes.windll.user32.MessageBoxW(0, message, title, style)


def set_window_icon(win):
    """兼容 Toplevel 的图标设置，确保任务栏显示 logo.ico"""
    if not os.path.exists(LOGO_PATH):
        return

    # 方法1: tkinter 原生方法（基础兼容）
    try:
        win.iconbitmap(default=LOGO_PATH)  # 设置默认图标（影响任务栏）
        win.iconbitmap(LOGO_PATH)  # 设置窗口图标
        win.wm_iconbitmap(LOGO_PATH)  # 备用方法
    except:
        pass

    # 方法2: Windows API 强制设置任务栏图标（更可靠）
    try:
        LR_LOADFROMFILE = 0x00000010
        IMAGE_ICON = 1
        WM_SETICON = 0x80

        LoadImageW = ctypes.windll.user32.LoadImageW
        # 加载小图标(16x16)和大图标(32x32)
        icon_small = LoadImageW(None, LOGO_PATH, IMAGE_ICON, 16, 16, LR_LOADFROMFILE)
        icon_big = LoadImageW(None, LOGO_PATH, IMAGE_ICON, 32, 32, LR_LOADFROMFILE)

        if icon_small and icon_big:
            hwnd = win.winfo_id()  # 获取窗口句柄
            # 0=ICON_SMALL(任务栏), 1=ICON_BIG(Alt+Tab)
            ctypes.windll.user32.SendMessageW(hwnd, WM_SETICON, 0, icon_small)
            ctypes.windll.user32.SendMessageW(hwnd, WM_SETICON, 1, icon_big)
    except Exception as e:
        print(f"设置窗口图标失败 (API): {e}")
        pass


class WallpaperConfig:
    def __init__(self):
        self.load_config()

    def load_config(self):
        default_config = {
            'gap_percent': 8, 'block_colors': [[255, 255, 255]] * 4,
            'background_color': [0, 0, 0], 'gap_color': [0, 0, 0],
            'scale_factor': 16, 'height_percent': 5,
            'output_dir': DEFAULT_OUTPUT_DIR
        }
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
                    default_config.update(json.load(f))
            except Exception as e:
                print(f"加载配置失败：{e}")
        self.config = default_config

    def save_config(self):
        os.makedirs(os.path.dirname(CONFIG_FILE), exist_ok=True)
        with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
            json.dump(self.config, f, indent=2, ensure_ascii=False)

    def get(self, key, default=None):
        return self.config.get(key, default)

    def set(self, key, value):
        self.config[key] = value


class ConfigDialog:
    def __init__(self, config, on_complete=None):
        self.config = config
        self.on_complete = on_complete
        self.preview_timer = None
        try:
            self.root = tk.Toplevel(TK_ROOT)
            self.root.title("《中正壁纸》")
            self.root.resizable(False, False)
            self.root.attributes('-topmost', True)
            self.root.configure(bg="#f0f0f0")
            set_window_icon(self.root)  # ✅ 设置窗口图标
            sw = TK_ROOT.winfo_screenwidth()
            sh = TK_ROOT.winfo_screenheight()
            self.root.geometry(f"420x740+{(sw - 420) // 2}+{(sh - 740) // 2}")
            self.root.protocol("WM_DELETE_WINDOW", self.on_close)
            self.create_widgets()
            self.bind_events()
            self.update_preview()
            self.root.update_idletasks()  # ✅ 强制刷新，确保图标生效
        except Exception as e:
            print(f"配置窗口初始化失败：{e}")
            traceback.print_exc()
            raise

    def create_widgets(self):
        preview_frame = tk.Frame(self.root, bg="#e0e0e0", relief="sunken", bd=1)
        preview_frame.pack(fill=tk.X, padx=15, pady=(12, 10), ipady=8)
        tk.Label(preview_frame, text="实时预览", bg="#e0e0e0", font=("宋体", 9)).pack()
        self.preview_label = tk.Label(preview_frame, bg="#000", relief="flat")
        self.preview_label.pack(padx=15, pady=8)

        ctrl_frame = tk.Frame(self.root, bg="#f0f0f0")
        ctrl_frame.pack(fill=tk.X, padx=20, pady=5)

        lbl_opt = {"font": ("宋体", 9), "anchor": "e", "bg": "#f0f0f0"}
        hex_opt = {"font": ("Consolas", 8), "fg": "#666", "bg": "#f0f0f0"}
        entry_opt = {"font": ("Consolas", 9), "relief": "solid", "bd": 1, "bg": "#fff"}

        tk.Label(ctrl_frame, text="背景颜色:", **lbl_opt).grid(row=0, column=0, sticky="e", pady=4)
        self.bg_btn = tk.Button(ctrl_frame, width=3, height=1,
                                bg=self.rgb_to_hex(self.config.get('background_color', [0, 0, 0])))
        self.bg_btn.grid(row=0, column=1, padx=6, pady=4, sticky="w")
        self.bg_btn.config(command=lambda: self.pick_color('背景', self.bg_btn, self.bg_lbl))
        self.bg_lbl = tk.Label(ctrl_frame, text=self.rgb_to_hex(self.config.get('background_color', [0, 0, 0])),
                               **hex_opt)
        self.bg_lbl.grid(row=0, column=2, padx=4, pady=4, sticky="w")

        tk.Label(ctrl_frame, text="十字线色:", **lbl_opt).grid(row=1, column=0, sticky="e", pady=4)
        self.gap_btn = tk.Button(ctrl_frame, width=3, height=1,
                                 bg=self.rgb_to_hex(self.config.get('gap_color', [0, 0, 0])))
        self.gap_btn.grid(row=1, column=1, padx=6, pady=4, sticky="w")
        self.gap_btn.config(command=lambda: self.pick_color('十字线', self.gap_btn, self.gap_lbl))
        self.gap_lbl = tk.Label(ctrl_frame, text=self.rgb_to_hex(self.config.get('gap_color', [0, 0, 0])), **hex_opt)
        self.gap_lbl.grid(row=1, column=2, padx=4, pady=4, sticky="w")

        self.vars = {}
        inputs = [("十字间隔 (%):", "gap_percent", 8), ("缩放倍数:", "scale_factor", 16),
                  ("方块高度 (%):", "height_percent", 5)]
        for i, (lbl, key, def_val) in enumerate(inputs):
            tk.Label(ctrl_frame, text=lbl, **lbl_opt).grid(row=i + 2, column=0, sticky="e", pady=4)
            var = tk.StringVar(value=str(self.config.get(key, def_val)))
            tk.Entry(ctrl_frame, textvariable=var, width=10, **entry_opt).grid(row=i + 2, column=1, padx=6, pady=4,
                                                                               sticky="w", columnspan=2)
            self.vars[key] = var

        tk.Label(ctrl_frame, text="输出路径:", **lbl_opt).grid(row=5, column=0, sticky="e", pady=4)
        self.path_var = tk.StringVar(value=self.config.get('output_dir', DEFAULT_OUTPUT_DIR))
        tk.Entry(ctrl_frame, textvariable=self.path_var, width=10, **entry_opt).grid(row=5, column=1, padx=6, pady=4,
                                                                                     sticky="w")
        tk.Button(ctrl_frame, text="浏览", command=self.browse_dir, font=("宋体", 8), width=4).grid(row=5, column=2,
                                                                                                    padx=4, pady=4)

        tk.Frame(ctrl_frame, height=1, bg="#ccc").grid(row=6, column=0, columnspan=3, pady=10, sticky="ew")
        tk.Label(ctrl_frame, text="方块颜色设置", font=("宋体", 9, "bold"), bg="#f0f0f0").grid(row=7, column=0,
                                                                                               columnspan=3, pady=4,
                                                                                               sticky="w")

        self.color_btns, self.color_lbls = [], []
        colors = self.config.get('block_colors', [[255, 255, 255]] * 4)
        for i, pos in enumerate(["左上:", "右上:", "左下:", "右下:"]):
            row = i + 8
            tk.Label(ctrl_frame, text=pos, **lbl_opt).grid(row=row, column=0, sticky="e", pady=3)
            btn = tk.Button(ctrl_frame, width=3, height=1, bg=self.rgb_to_hex(colors[i]))
            btn.grid(row=row, column=1, padx=6, pady=3, sticky="w")
            btn.config(command=lambda idx=i, b=btn: self.pick_color(f'方块{idx + 1}', b, self.color_lbls[idx]))
            self.color_btns.append(btn)
            lbl = tk.Label(ctrl_frame, text=self.rgb_to_hex(colors[i]), **hex_opt)
            lbl.grid(row=row, column=2, padx=4, pady=3, sticky="w")
            self.color_lbls.append(lbl)

        btn_frame = tk.Frame(self.root, bg="#f0f0f0")
        btn_frame.pack(pady=18)
        tk.Button(btn_frame, text="保存配置", command=self.save, width=12).pack(side=tk.LEFT, padx=8)
        tk.Button(btn_frame, text="生成壁纸", command=self.generate_hd, width=12).pack(side=tk.LEFT, padx=8)
        tk.Button(btn_frame, text="取消", command=self.on_close, width=12).pack(side=tk.LEFT, padx=8)

    def browse_dir(self):
        try:
            init_dir = self.path_var.get() if os.path.isdir(self.path_var.get()) else DEFAULT_OUTPUT_DIR
            dir_path = filedialog.askdirectory(initialdir=init_dir, title="选择输出目录")
            if dir_path: self.path_var.set(dir_path)
        except Exception as e:
            show_native_msg("错误", f"选择目录失败：{e}")

    def bind_events(self):
        for var in self.vars.values():
            var.trace_add("write", lambda *args: self.schedule_preview_update())

    def schedule_preview_update(self):
        if self.preview_timer: self.root.after_cancel(self.preview_timer)
        self.preview_timer = self.root.after(150, self.update_preview)

    def update_preview(self):
        try:
            gap_pct = float(self.vars['gap_percent'].get())
            height_pct = float(self.vars['height_percent'].get())
            bgc = self.hex_to_rgb(self.bg_btn.cget('bg'))
            gc = self.hex_to_rgb(self.gap_btn.cget('bg'))
            bcs = [self.hex_to_rgb(b.cget('bg')) for b in self.color_btns]
        except ValueError:
            return

        pw, ph = 320, 180
        work_h = ph * 0.85
        gh = work_h * (height_pct / 100.0)
        bs = gh / (2 + gap_pct / 100.0)
        g = bs * (gap_pct / 100.0)
        gw = 2 * bs + g
        cx, cy = pw / 2, ph / 2
        sx, sy = cx - gw / 2, cy - gh / 2

        img = Image.new('RGB', (pw, ph), color=tuple(bgc))
        draw = ImageDraw.Draw(img)
        draw.rectangle([sx, sy + bs, sx + gw, sy + bs + g], fill=tuple(gc))
        draw.rectangle([sx + bs, sy, sx + bs + g, sy + gh], fill=tuple(gc))
        for i, (x, y) in enumerate([(sx, sy), (sx + bs + g, sy), (sx, sy + bs + g), (sx + bs + g, sy + bs + g)]):
            draw.rectangle([x, y, x + bs, y + bs], fill=tuple(bcs[i]))

        self.preview_img = ImageTk.PhotoImage(img)
        self.preview_label.config(image=self.preview_img, width=pw, height=ph)

    def rgb_to_hex(self, rgb):
        return '#{:02x}{:02x}{:02x}'.format(*rgb) if isinstance(rgb, (list, tuple)) else rgb

    def hex_to_rgb(self, h):
        return [int(h.lstrip('#')[i:i + 2], 16) for i in (0, 2, 4)]

    def pick_color(self, title, btn, lbl):
        try:
            c = colorchooser.askcolor(title=f"选择{title}颜色")[1]
            if c: btn.config(bg=c); lbl.config(text=c); self.schedule_preview_update()
        except:
            pass

    def save(self, show_msg=True):
        try:
            self.config.set('gap_percent', float(self.vars['gap_percent'].get()))
            self.config.set('scale_factor', int(self.vars['scale_factor'].get()))
            self.config.set('height_percent', float(self.vars['height_percent'].get()))
            self.config.set('output_dir', self.path_var.get())
            self.config.set('background_color', self.hex_to_rgb(self.bg_btn.cget('bg')))
            self.config.set('gap_color', self.hex_to_rgb(self.gap_btn.cget('bg')))
            self.config.set('block_colors', [self.hex_to_rgb(b.cget('bg')) for b in self.color_btns])
            self.config.save_config()
            if show_msg: show_native_msg("成功", "配置已保存")
        except Exception as e:
            show_native_msg("错误", f"保存失败：{e}")

    def generate_hd(self):
        self.save(show_msg=False)
        try:
            path = generate_wallpaper(self.config)
            show_native_msg("成功", f"壁纸已生成\n{path}")
        except Exception as e:
            show_native_msg("错误", f"生成失败：{e}")

    def on_close(self):
        if self.on_complete: self.on_complete()
        self.root.destroy()

    def run(self):
        pass


def get_screen_params():
    class RECT(ctypes.Structure):
        _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long), ("right", ctypes.c_long),
                    ("bottom", ctypes.c_long)]

    wa = RECT()
    ctypes.windll.user32.SystemParametersInfoW(48, 0, ctypes.byref(wa), 0)
    return ctypes.windll.user32.GetSystemMetrics(0), ctypes.windll.user32.GetSystemMetrics(1), wa


def generate_wallpaper(config=None):
    if config is None: config = WallpaperConfig()
    sw, sh, wa = get_screen_params()
    sf, hp, gp = config.get('scale_factor', 16), config.get('height_percent', 5) / 100.0, config.get('gap_percent',
                                                                                                     8) / 100.0
    bc, bgc, gc = config.get('block_colors', [[255, 255, 255]] * 4), tuple(
        config.get('background_color', [0, 0, 0])), tuple(config.get('gap_color', [0, 0, 0]))
    out_dir = config.get('output_dir', DEFAULT_OUTPUT_DIR)
    nw, nh = sw * sf, sh * sf
    nwh, cx, cy = (wa.bottom - wa.top) * sf, (wa.left + wa.right) / 2 * sf, (wa.top + wa.bottom) / 2 * sf
    img = Image.new('RGB', (nw, nh), color=bgc)
    draw = ImageDraw.Draw(img)
    gh = nwh * hp
    bs = gh / (2 + gp)
    g = bs * gp
    gw = 2 * bs + g
    sx, sy = cx - gw / 2, cy - gh / 2
    draw.rectangle([sx, sy + bs, sx + gw, sy + bs + g], fill=gc)
    draw.rectangle([sx + bs, sy, sx + bs + g, sy + gh], fill=gc)
    for i, (x, y) in enumerate([(sx, sy), (sx + bs + g, sy), (sx, sy + bs + g), (sx + bs + g, sy + bs + g)]):
        draw.rectangle([x, y, x + bs, y + bs], fill=tuple(bc[i]))
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, f"wallpaper_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg")
    img.save(path, "JPEG", quality=95)
    return path


def get_current_output_dir():
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
                return json.load(f).get('output_dir', DEFAULT_OUTPUT_DIR)
        except:
            pass
    return DEFAULT_OUTPUT_DIR


def show_config(icon, item):
    def task():
        try:
            ConfigDialog(WallpaperConfig())
        except Exception as e:
            print(f"配置窗口异常：{e}")
            traceback.print_exc()
            show_native_msg("错误", f"配置窗口启动失败：{e}")

    if TK_ROOT: TK_ROOT.after(0, task)


def show_donate_qr(icon, item):
    def task():
        try:
            if not os.path.exists(QR_CODE_PATH):
                show_native_msg("提示", "未找到收款码图片，请检查打包配置。")
                return
            win = tk.Toplevel(TK_ROOT)
            win.title("捐赠支持")
            win.resizable(False, False)
            win.attributes('-topmost', True)
            win.configure(bg="#f5f5f5")
            set_window_icon(win)  # ✅ 设置窗口图标
            img = Image.open(QR_CODE_PATH)
            img.thumbnail((450, 450), Image.Resampling.LANCZOS)
            photo = ImageTk.PhotoImage(img)
            lbl = tk.Label(win, image=photo, bg="#f5f5f5")
            lbl.image = photo
            lbl.pack(padx=15, pady=15)
            tk.Label(win, text="扫码支持开发者", font=("宋体", 10), bg="#f5f5f5", fg="#555").pack(pady=(0, 15))
            win.update_idletasks()
            w = win.winfo_width()
            h = win.winfo_height()
            x = (TK_ROOT.winfo_screenwidth() // 2) - (w // 2)
            y = (TK_ROOT.winfo_screenheight() // 2) - (h // 2)
            win.geometry(f"{w}x{h}+{x}+{y}")
            win.update_idletasks()  # ✅ 强制刷新，确保图标生效
        except Exception as e:
            print(f"捐赠窗口错误：{e}")
            traceback.print_exc()
            show_native_msg("错误", f"捐赠窗口显示失败：{e}")

    if TK_ROOT: TK_ROOT.after(0, task)


def show_help(icon, item):
    threading.Thread(target=lambda: show_native_msg("使用帮助",
                                                    "1. 右键托盘图标打开菜单\n2. 配置：自定义颜色/间隔/路径\n3. 支持：查看捐赠二维码\n4. 生成壁纸：在配置窗口内操作\n5. 配置自动保存，重启保留\n\n《强迫症大师系列 - 中正壁纸》\n作者：强迫症大师"),
                     daemon=True).start()


def show_about(icon, item):
    threading.Thread(target=lambda: show_native_msg("关于软件",
                                                    "《强迫症大师系列 - 中正壁纸》\n\n功能介绍：\n免费生成自动对中强迫症壁纸，终于知道屏幕中心位置了，可用 Win11 自动 4 分屏验证。根据有效分辨率自动对中，多参数定制，无限清晰，强迫症患者必备。\n\n软件作者：强迫症大师\n版本日期：2026.05.19"),
                     daemon=True).start()


def exit_app(icon, item):
    def _confirm_and_exit():
        res = ctypes.windll.user32.MessageBoxW(0, "感谢使用！", "退出确认", 0x1 | 0x40000 | 0x1000)
        if res == 1:
            try:
                if icon: icon.visible = False; icon.stop()
            except:
                pass
            os._exit(0)

    threading.Thread(target=_confirm_and_exit, daemon=True).start()


def main():
    global TK_ROOT

    if getattr(sys, 'frozen', False):
        mutex = check_single_instance()
        if not mutex:
            show_native_msg("提示", "《中正壁纸》已在托盘运行，请勿重复启动。")
            sys.exit(0)
    else:
        mutex = None

    tk_ready = threading.Event()

    def run_tkinter():
        global TK_ROOT
        TK_ROOT = tk.Tk()
        TK_ROOT.withdraw()
        TK_ROOT.protocol("WM_DELETE_WINDOW", lambda: None)
        # ✅ 设置主窗口图标（虽然隐藏，但影响子窗口继承）
        set_window_icon(TK_ROOT)
        tk_ready.set()
        TK_ROOT.mainloop()

    threading.Thread(target=run_tkinter, daemon=True).start()
    tk_ready.wait()

    if os.path.exists(LOGO_PATH):
        try:
            icon_img = Image.open(LOGO_PATH)
        except:
            icon_img = None
    else:
        icon_img = None

    if icon_img is None:
        icon_img = Image.new('RGB', (64, 64), color=(30, 30, 30))
        d = ImageDraw.Draw(icon_img)
        d.rectangle([8, 8, 56, 56], fill=(80, 80, 80))
        for x, y in [(14, 14), (34, 14), (14, 34), (34, 34)]:
            d.rectangle([x, y, x + 14, y + 14], fill=(255, 255, 255))

    tray_menu = menu(
        item("配置壁纸 ...", show_config),
        menu.SEPARATOR,
        item("支持", show_donate_qr),
        item("帮助", show_help),
        item("关于", show_about),
        menu.SEPARATOR,
        item("退出", exit_app)
    )

    icon = pystray.Icon("WallpaperGenerator", icon_img, "《中正壁纸》", tray_menu)
    print("《中正壁纸》已启动")
    print(f"默认输出路径：{DEFAULT_OUTPUT_DIR}")
    print("右键点击托盘图标打开菜单")

    try:
        icon.run()
    finally:
        if mutex:
            ctypes.windll.kernel32.ReleaseMutex(mutex)
            ctypes.windll.kernel32.CloseHandle(mutex)


if __name__ == "__main__":
    main()