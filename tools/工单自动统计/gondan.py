import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import os
import sys
import json
import re

# --- 全局配置 ---


def get_path(relative_path):
    if hasattr(sys, '_MEIPASS'):
        base_path = sys._MEIPASS
    else:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

# --- Matplotlib中文显示配置 ---


def setup_matplotlib_font():
    try:
        plt.rcParams['font.sans-serif'] = ['SimHei']
        plt.rcParams['axes.unicode_minus'] = False
    except Exception as e:
        print(f"设置中文字体失败, 图表中的中文可能无法正常显示: {e}")


# --- 配置文件管理 ---
CONFIG_FILE = 'config.json'


def load_settings():
    defaults = {'conclusion_column': '结论'}
    if not os.path.exists(CONFIG_FILE):
        return defaults
    try:
        with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
            settings = json.load(f)
            for key, value in defaults.items():
                settings.setdefault(key, value)
            return settings
    except (json.JSONDecodeError, IOError):
        return defaults


def save_settings(settings):
    try:
        with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
            json.dump(settings, f, ensure_ascii=False, indent=4)
    except IOError as e:
        messagebox.showerror("保存失败", f"无法保存设置: {e}")

# --- 核心数据处理函数 ---


def clean_column_value(text):
    text = str(text)
    return re.sub(r'\s+[A-Za-z]+$', '', text).strip()


def make_autopct(values):
    def my_autopct(pct):
        total = sum(values)
        val = int(round(pct * total / 100.0))
        return f'{val}\n({pct:.1f}%)'
    return my_autopct

# --- GUI 窗口类 ---


class SettingsWindow(tk.Toplevel):
    def __init__(self, parent, settings, save_callback):
        super().__init__(parent)
        self.title("设置")
        self.geometry("350x150")
        self.transient(parent)
        self.grab_set()

        self.settings = settings
        self.save_callback = save_callback

        main_frame = ttk.Frame(self, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)

        ttk.Label(main_frame, text="“结论”所在列的名称:").grid(
            row=0, column=0, padx=5, pady=5, sticky="w")
        self.conclusion_col_entry = ttk.Entry(main_frame, width=25)
        self.conclusion_col_entry.insert(
            0, self.settings.get('conclusion_column', '结论'))
        self.conclusion_col_entry.grid(
            row=0, column=1, padx=5, pady=5, sticky="ew")

        save_button = ttk.Button(
            main_frame, text="保存并关闭", command=self.save_and_close)
        save_button.grid(row=1, column=0, columnspan=2, pady=20)

        main_frame.columnconfigure(1, weight=1)

    def save_and_close(self):
        self.settings['conclusion_column'] = self.conclusion_col_entry.get()
        self.save_callback(self.settings)
        messagebox.showinfo("成功", "设置已保存！", parent=self)
        self.destroy()


class ChartWindow(tk.Toplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.title("图表分析")
        self.geometry("900x700")
        self.parent = parent
        self.figures = []

        top_frame = ttk.Frame(self, padding="5")
        top_frame.pack(fill=tk.X)

        ttk.Label(top_frame, text="选择报告文件:").pack(side=tk.LEFT, padx=(0, 5))
        self.report_path_var = tk.StringVar()
        report_path_entry = ttk.Entry(
            top_frame, textvariable=self.report_path_var, state='readonly')
        report_path_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)

        ttk.Button(top_frame, text="浏览...", command=self.select_report_file).pack(
            side=tk.LEFT, padx=5)
        ttk.Button(top_frame, text="生成图表", command=self.generate_charts).pack(
            side=tk.LEFT, padx=5)
        self.save_button = ttk.Button(
            top_frame, text="保存所有图表", state="disabled", command=self.save_charts)
        self.save_button.pack(side=tk.LEFT, padx=5)

        canvas_frame = ttk.Frame(self)
        canvas_frame.pack(fill=tk.BOTH, expand=True, pady=5)

        self.canvas = tk.Canvas(canvas_frame)
        scrollbar = ttk.Scrollbar(
            canvas_frame, orient="vertical", command=self.canvas.yview)
        self.scrollable_frame = ttk.Frame(self.canvas)

        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: self.canvas.configure(
                scrollregion=self.canvas.bbox("all"))
        )

        self.canvas.create_window(
            (0, 0), window=self.scrollable_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=scrollbar.set)

        self.canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)

    def _on_mousewheel(self, event):
        self.canvas.yview_scroll(int(-1*(event.delta/120)), "units")

    def select_report_file(self):
        output_dir = os.path.join(os.getcwd(), "Output")
        filepath = filedialog.askopenfilename(
            title="选择一个报告Excel文件",
            initialdir=output_dir,
            filetypes=[("Excel files", "*.xlsx"), ("All files", "*.*")]
        )
        if filepath:
            self.report_path_var.set(filepath)

    def clear_charts(self):
        for widget in self.scrollable_frame.winfo_children():
            widget.destroy()
        self.figures = []
        self.save_button.config(state="disabled")

    def generate_charts(self):
        report_path = self.report_path_var.get()
        if not report_path:
            messagebox.showwarning("提示", "请先选择一个报告文件！", parent=self)
            return

        self.clear_charts()

        try:
            df = pd.read_excel(report_path)
            settings = load_settings()
            conclusion_col = settings.get('conclusion_column', '结论')

            if conclusion_col not in df.columns:
                messagebox.showerror(
                    "错误", f"报告文件中未找到指定的结论列: '{conclusion_col}'", parent=self)
                return

            conclusions = df[conclusion_col].unique()

            for conclusion in conclusions:
                df_subset = df[df[conclusion_col] == conclusion].copy()

                if df_subset.empty:
                    continue

                # *** 修改点 1: 按数量降序排序 ***
                df_subset = df_subset.sort_values(by='数量', ascending=False)

                # 提取排序后的数据
                labels_original = df_subset['问题分类']
                sizes = df_subset['数量']

                # *** 修改点 2: 计算总数和百分比，为图例做准备 ***
                total_count = sizes.sum()
                percentages = (
                    sizes / total_count * 100) if total_count > 0 else pd.Series([0]*len(sizes))

                # *** 修改点 3: 创建包含数量和百分比的新图例标签 ***
                legend_labels = [
                    f"{label}: {size} ({percent:.1f}%)"
                    for label, size, percent in zip(labels_original, sizes, percentages)
                ]

                # *** 修改点 4: 创建包含总数的图例标题 ***
                legend_title = f"问题分类 (总数: {total_count})"

                fig, ax = plt.subplots(figsize=(8, 6))

                autopct_func = make_autopct(sizes)
                wedges, texts, autotexts = ax.pie(sizes,
                                                  autopct=autopct_func,
                                                  startangle=90,
                                                  pctdistance=0.8,
                                                  labeldistance=None
                                                  )

                ax.axis('equal')
                ax.set_title(f"结论: {conclusion} - 问题分布", pad=20)

                # *** 修改点 5: 使用新的标签和标题更新图例 ***
                ax.legend(wedges, legend_labels,
                          title=legend_title,
                          loc="center left",
                          bbox_to_anchor=(1, 0, 0.5, 1))

                plt.tight_layout()

                self.figures.append((fig, conclusion))

                chart_canvas = FigureCanvasTkAgg(
                    fig, master=self.scrollable_frame)
                chart_canvas.draw()
                chart_canvas.get_tk_widget().pack(pady=10, padx=10, fill=tk.X)

            if self.figures:
                self.save_button.config(state="normal")
                messagebox.showinfo(
                    "成功", f"已为 {len(conclusions)} 个结论生成图表。", parent=self)
            else:
                messagebox.showinfo("提示", "未找到可生成图表的数据。", parent=self)

        except Exception as e:
            messagebox.showerror("错误", f"生成图表时发生错误: {e}", parent=self)

    def save_charts(self):
        if not self.figures:
            messagebox.showwarning("提示", "没有可保存的图表。", parent=self)
            return

        save_dir = filedialog.askdirectory(title="选择保存图表的文件夹")
        if not save_dir:
            return

        try:
            for fig, conclusion in self.figures:
                safe_conclusion = re.sub(r'[\\/*?:"<>|]', "", str(conclusion))
                filename = f"图表_{safe_conclusion}.png"
                save_path = os.path.join(save_dir, filename)
                fig.savefig(save_path, bbox_inches='tight')

            messagebox.showinfo("成功", f"所有图表已成功保存到:\n{save_dir}", parent=self)
        except Exception as e:
            messagebox.showerror("保存失败", f"保存图表时发生错误: {e}", parent=self)


class App:
    def __init__(self, root):
        self.root = root
        self.root.title("Excel数据分类统计工具")
        self.root.geometry("600x250")

        self.settings = load_settings()
        self.initialize_folders()
        setup_matplotlib_font()

        style = ttk.Style()
        style.configure("TButton", padding=6, relief="flat", background="#ccc")
        style.configure("TLabel", padding=2)
        style.configure("TEntry", padding=4)

        main_frame = ttk.Frame(root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)

        file_frame = ttk.Frame(main_frame)
        file_frame.pack(fill=tk.X, pady=5)
        ttk.Label(file_frame, text="选择Excel文件:").pack(side=tk.LEFT)
        self.filepath_var = tk.StringVar()
        filepath_entry = ttk.Entry(
            file_frame, textvariable=self.filepath_var, state='readonly')
        filepath_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
        ttk.Button(file_frame, text="浏览...",
                   command=self.select_input_file).pack(side=tk.LEFT)

        period_frame = ttk.Frame(main_frame)
        period_frame.pack(fill=tk.X, pady=5)
        ttk.Label(period_frame, text="输入统计周期:").pack(side=tk.LEFT)
        self.period_entry = ttk.Entry(period_frame)
        self.period_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)

        action_frame = ttk.Frame(main_frame)
        action_frame.pack(fill=tk.X, pady=20)
        ttk.Button(action_frame, text="生成报告", command=self.generate_report).pack(
            side=tk.LEFT, expand=True, padx=5)
        ttk.Button(action_frame, text="图表分析", command=self.open_chart_window).pack(
            side=tk.LEFT, expand=True, padx=5)
        ttk.Button(action_frame, text="设置", command=self.open_settings_window).pack(
            side=tk.LEFT, expand=True, padx=5)

    def initialize_folders(self):
        try:
            os.makedirs("Excel", exist_ok=True)
            os.makedirs("Output", exist_ok=True)
        except OSError as e:
            messagebox.showerror("初始化失败", f"创建文件夹失败: {e}")
            self.root.destroy()

    def select_input_file(self):
        excel_dir = os.path.join(os.getcwd(), "Excel")
        filepath = filedialog.askopenfilename(
            title="选择源Excel文件",
            initialdir=excel_dir,
            filetypes=[("Excel files", "*.xlsx;*.xls"), ("All files", "*.*")]
        )
        if filepath:
            self.filepath_var.set(filepath)

    def generate_report(self):
        input_file = self.filepath_var.get()
        statistic_period = self.period_entry.get().strip()

        if not input_file:
            messagebox.showwarning("输入错误", "请选择一个Excel文件！")
            return
        if not statistic_period:
            messagebox.showwarning("输入错误", "请输入统计周期！")
            return

        try:
            df = pd.read_excel(input_file)

            required_cols = [
                '统计周期', self.settings['conclusion_column'], '处理进度', '问题合并大分类', '问题合并小归类']
            missing_cols = [
                col for col in required_cols if col not in df.columns]
            if missing_cols:
                messagebox.showerror(
                    "列名错误", f"Excel文件中缺少以下列: {', '.join(missing_cols)}")
                return

            df_filtered = df[df['统计周期'] == statistic_period].copy()
            if df_filtered.empty:
                messagebox.showinfo(
                    "无数据", f"在统计周期 '{statistic_period}' 内未找到任何数据。")
                return

            df_filtered['问题合并大分类_cleaned'] = df_filtered['问题合并大分类'].apply(
                clean_column_value)
            df_filtered['问题合并小归类_cleaned'] = df_filtered['问题合并小归类'].apply(
                clean_column_value)
            df_filtered['问题分类'] = df_filtered['问题合并大分类_cleaned'] + \
                '-' + df_filtered['问题合并小归类_cleaned']

            group_by_cols = [
                self.settings['conclusion_column'], '处理进度', '问题分类']
            result_df = df_filtered.groupby(
                group_by_cols).size().reset_index(name='数量')

            output_dir = "Output"
            base_filename = os.path.splitext(os.path.basename(input_file))[0]
            safe_period = re.sub(r'[\\/*?:"<>|]', "_", statistic_period)
            output_filename = f"报告_{base_filename}_{safe_period}.xlsx"
            output_path = os.path.join(output_dir, output_filename)

            result_df.to_excel(output_path, index=False)

            messagebox.showinfo("成功", f"报告已生成！\n文件保存在: {output_path}")

        except FileNotFoundError:
            messagebox.showerror("文件错误", f"找不到文件: {input_file}")
        except Exception as e:
            messagebox.showerror("处理失败", f"处理Excel文件时发生错误: {e}")

    def open_chart_window(self):
        ChartWindow(self.root)

    def open_settings_window(self):
        SettingsWindow(self.root, self.settings, self.update_and_save_settings)

    def update_and_save_settings(self, new_settings):
        self.settings = new_settings
        save_settings(self.settings)


# --- 程序入口 ---
if __name__ == "__main__":
    root = tk.Tk()
    app = App(root)
    root.mainloop()


# 编译
# pyinstaller .\工单自动统计.spec
