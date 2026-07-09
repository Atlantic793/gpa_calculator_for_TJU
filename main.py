import tkinter as tk
from tkinter import messagebox, simpledialog, ttk
from typing import Optional

from gpa_core import GPA_WARNING_THRESHOLD, GRADES, MAX_SEMESTERS, SemesterManager

NORMAL_COLOR = "#1a1a1a"
WARNING_COLOR = "#d32f2f"


class GpaApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("同济大学绩点计算器")
        self.root.geometry("560x780")
        self.root.resizable(False, False)

        self.manager = SemesterManager()
        self.estimate_mode = tk.StringVar(value="single")
        self._last_estimate_mode = "single"
        self.percent_enabled_var = tk.BooleanVar(value=False)

        self._center_window()
        self._ensure_semester()
        self._build_ui()
        self._load_current_semester_to_ui()
        self._refresh_display()

    def _center_window(self):
        self.root.update_idletasks()
        w, h = 560, 780
        x = (self.root.winfo_screenwidth() - w) // 2
        y = (self.root.winfo_screenheight() - h) // 2
        self.root.geometry(f"{w}x{h}+{x}+{y}")

    def _ensure_semester(self):
        if not self.manager.semesters:
            self._create_semester(first=True)

    def _build_ui(self):
        main = ttk.Frame(self.root, padding=12)
        main.pack(fill=tk.BOTH, expand=True)

        semester_frame = ttk.LabelFrame(main, text="学期管理", padding=10)
        semester_frame.pack(fill=tk.X, pady=(0, 8))

        ttk.Label(semester_frame, text="当前学期：").grid(row=0, column=0, sticky=tk.W, pady=4)
        self.semester_var = tk.StringVar()
        self.semester_combo = ttk.Combobox(
            semester_frame,
            textvariable=self.semester_var,
            state="readonly",
            width=18,
        )
        self.semester_combo.grid(row=0, column=1, sticky=tk.W, padx=(4, 8), pady=4)
        self.semester_combo.bind("<<ComboboxSelected>>", self._on_semester_changed)

        ttk.Button(semester_frame, text="新建学期", command=self._create_semester).grid(
            row=0, column=2, padx=4, pady=4
        )
        ttk.Button(semester_frame, text="重命名", command=self._rename_semester).grid(
            row=0, column=3, padx=4, pady=4
        )
        ttk.Button(semester_frame, text="一键清空", command=self._clear_all).grid(
            row=0, column=4, padx=4, pady=4
        )

        baseline_frame = ttk.LabelFrame(main, text="输入当前实修学分和当前绩点", padding=10)
        baseline_frame.pack(fill=tk.X, pady=(0, 8))

        ttk.Label(baseline_frame, text="当前实修学分：").grid(row=0, column=0, sticky=tk.W, pady=4)
        self.base_credits_var = tk.StringVar()
        ttk.Entry(baseline_frame, textvariable=self.base_credits_var, width=12).grid(
            row=0, column=1, sticky=tk.W, padx=(4, 16), pady=4
        )

        ttk.Label(baseline_frame, text="当前绩点（五分制）：").grid(row=0, column=2, sticky=tk.W, pady=4)
        self.base_gpa_var = tk.StringVar()
        ttk.Entry(baseline_frame, textvariable=self.base_gpa_var, width=12).grid(
            row=0, column=3, sticky=tk.W, padx=4, pady=4
        )

        self.percent_check = ttk.Checkbutton(
            baseline_frame,
            text="开启百分制计算",
            variable=self.percent_enabled_var,
            command=self._on_percent_toggled,
        )
        self.percent_check.grid(row=1, column=0, columnspan=2, sticky=tk.W, pady=(8, 4))

        self.score_label = ttk.Label(baseline_frame, text="当前百分制成绩：")
        self.base_score_var = tk.StringVar()
        self.score_entry = ttk.Entry(baseline_frame, textvariable=self.base_score_var, width=12)

        btn_row = ttk.Frame(baseline_frame)
        btn_row.grid(row=3, column=0, columnspan=4, pady=(8, 0))
        ttk.Button(btn_row, text="确认", command=self._confirm_baseline).pack(side=tk.LEFT, padx=(0, 8))
        ttk.Button(btn_row, text="从零开始", command=self._start_from_zero).pack(side=tk.LEFT)

        self.baseline_status = ttk.Label(baseline_frame, text="请先输入并确认", foreground="gray")
        self.baseline_status.grid(row=4, column=0, columnspan=4, pady=(6, 0))

        add_frame = ttk.LabelFrame(main, text="添加科目", padding=10)
        add_frame.pack(fill=tk.X, pady=(0, 8))

        mode_row = ttk.Frame(add_frame)
        mode_row.grid(row=0, column=0, columnspan=4, sticky=tk.W, pady=(0, 8))
        ttk.Label(mode_row, text="预估模式：").pack(side=tk.LEFT)
        ttk.Radiobutton(
            mode_row, text="单一预估", variable=self.estimate_mode, value="single",
            command=self._on_mode_changed,
        ).pack(side=tk.LEFT, padx=(8, 4))
        ttk.Radiobutton(
            mode_row, text="区间预估", variable=self.estimate_mode, value="range",
            command=self._on_mode_changed,
        ).pack(side=tk.LEFT, padx=4)

        ttk.Label(add_frame, text="学分：").grid(row=1, column=0, sticky=tk.W, pady=4)
        self.course_credits_var = tk.StringVar()
        ttk.Entry(add_frame, textvariable=self.course_credits_var, width=10).grid(
            row=1, column=1, sticky=tk.W, padx=(4, 16), pady=4
        )

        self.single_grade_frame = ttk.Frame(add_frame)
        self.single_grade_frame.grid(row=1, column=2, columnspan=2, sticky=tk.W, pady=4)
        ttk.Label(self.single_grade_frame, text="预估成绩：").pack(side=tk.LEFT)
        self.course_grade_var = tk.StringVar(value=GRADES[0])
        ttk.Combobox(
            self.single_grade_frame,
            textvariable=self.course_grade_var,
            values=GRADES,
            state="readonly",
            width=10,
        ).pack(side=tk.LEFT, padx=(4, 0))

        self.range_grade_frame = ttk.Frame(add_frame)
        ttk.Label(self.range_grade_frame, text="最好：").pack(side=tk.LEFT)
        self.course_grade_best_var = tk.StringVar(value=GRADES[0])
        ttk.Combobox(
            self.range_grade_frame,
            textvariable=self.course_grade_best_var,
            values=GRADES,
            state="readonly",
            width=8,
        ).pack(side=tk.LEFT, padx=(4, 12))
        ttk.Label(self.range_grade_frame, text="最坏：").pack(side=tk.LEFT)
        self.course_grade_worst_var = tk.StringVar(value=GRADES[2])
        ttk.Combobox(
            self.range_grade_frame,
            textvariable=self.course_grade_worst_var,
            values=GRADES,
            state="readonly",
            width=8,
        ).pack(side=tk.LEFT, padx=(4, 0))

        ttk.Button(add_frame, text="添加科目", command=self._add_course).grid(
            row=2, column=0, columnspan=4, pady=(8, 0)
        )
        self._on_mode_changed()
        self._on_percent_toggled()

        result_frame = ttk.LabelFrame(main, text="预估结果", padding=8)
        result_frame.pack(fill=tk.X, pady=(0, 8))
        result_font = ("Microsoft YaHei UI", 9)

        # 第一行：绩点
        gpa_row = ttk.Frame(result_frame)
        gpa_row.pack(fill=tk.X, pady=(0, 2))
        self.gpa_label = ttk.Label(gpa_row, text="最好打算绩点：--", font=result_font)
        self.gpa_label.pack(side=tk.LEFT, padx=(0, 24))
        self.gpa_range_label = ttk.Label(gpa_row, text="最坏打算绩点：--", font=result_font)
        self.gpa_range_label.pack(side=tk.LEFT)

        # 第二行：百分制成绩
        score_row = ttk.Frame(result_frame)
        score_row.pack(fill=tk.X, pady=(0, 2))
        self.score_result_label = ttk.Label(score_row, text="", font=result_font)
        self.score_result_label.pack(side=tk.LEFT, padx=(0, 24))
        self.score_range_label = ttk.Label(score_row, text="", font=result_font)
        self.score_range_label.pack(side=tk.LEFT)

        # 第三行：总学分 + 预警
        info_row = ttk.Frame(result_frame)
        info_row.pack(fill=tk.X)
        self.credits_label = ttk.Label(info_row, text="预估总学分：--", font=result_font)
        self.credits_label.pack(side=tk.LEFT, padx=(0, 24))
        self.warning_hint = ttk.Label(
            info_row, text="", font=result_font, foreground=WARNING_COLOR
        )
        self.warning_hint.pack(side=tk.LEFT)

        list_frame = ttk.LabelFrame(main, text="已添加科目", padding=10)
        list_frame.pack(fill=tk.BOTH, expand=True)

        tree_wrap = ttk.Frame(list_frame)
        tree_wrap.pack(fill=tk.BOTH, expand=True)

        columns = ("index", "credits", "grade", "mode")
        self.tree = ttk.Treeview(tree_wrap, columns=columns, show="headings", height=12)
        self.tree.heading("index", text="序号")
        self.tree.heading("credits", text="学分")
        self.tree.heading("grade", text="预估成绩")
        self.tree.heading("mode", text="模式")
        self.tree.column("index", width=50, anchor=tk.CENTER)
        self.tree.column("credits", width=60, anchor=tk.CENTER)
        self.tree.column("grade", width=120, anchor=tk.CENTER)
        self.tree.column("mode", width=70, anchor=tk.CENTER)

        scrollbar = ttk.Scrollbar(tree_wrap, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.tree.bind("<<TreeviewSelect>>", self._on_course_selected)
        self.tree.bind("<Double-1>", self._on_course_double_click)

        btn_frame = ttk.Frame(list_frame)
        btn_frame.pack(fill=tk.X, pady=(8, 0))
        self.edit_btn = ttk.Button(btn_frame, text="修改选中", command=self._edit_course, state=tk.DISABLED)
        self.edit_btn.pack(side=tk.LEFT, padx=(0, 8))
        self.delete_btn = ttk.Button(btn_frame, text="删除该科目", command=self._remove_course, state=tk.DISABLED)
        self.delete_btn.pack(side=tk.LEFT, padx=(0, 8))
        ttk.Button(btn_frame, text="清空科目", command=self._clear_courses).pack(side=tk.LEFT)

        self._refresh_semester_combo()

    def _on_percent_toggled(self):
        if self.percent_enabled_var.get():
            self.score_label.grid(row=2, column=0, sticky=tk.W, pady=4)
            self.score_entry.grid(row=2, column=1, sticky=tk.W, padx=(4, 16), pady=4)
        else:
            self.score_label.grid_forget()
            self.score_entry.grid_forget()
        # 构建界面过程中 tree 尚未创建，跳过刷新
        if hasattr(self, "tree"):
            self._refresh_display()

    def _apply_mode_ui(self):
        if self.estimate_mode.get() == "single":
            self.range_grade_frame.grid_forget()
            self.single_grade_frame.grid(row=1, column=2, columnspan=2, sticky=tk.W, pady=4)
        else:
            self.single_grade_frame.grid_forget()
            self.range_grade_frame.grid(row=1, column=2, columnspan=2, sticky=tk.W, pady=4)

    def _on_mode_changed(self):
        new_mode = self.estimate_mode.get()
        if new_mode == self._last_estimate_mode:
            self._apply_mode_ui()
            return

        semester = self.manager.current
        has_courses = bool(semester and semester.calc.courses)

        if has_courses and hasattr(self, "tree"):
            clear = messagebox.askyesnocancel(
                "切换预估模式",
                "当前已有添加的科目。\n\n"
                "是：清空科目后切换（两种模式隔离）\n"
                "否：保留科目并混用（单一科目对最好/最坏贡献相同）\n"
                "取消：不切换模式",
                parent=self.root,
            )
            if clear is None:
                self.estimate_mode.set(self._last_estimate_mode)
                self._apply_mode_ui()
                return
            if clear:
                semester.calc.clear_courses()
                self.manager.save()
                self._refresh_display()

        self._last_estimate_mode = new_mode
        self._apply_mode_ui()

    def _refresh_semester_combo(self):
        names = [s.name for s in self.manager.semesters]
        self.semester_combo["values"] = names
        if self.manager.current:
            self.semester_var.set(self.manager.current.name)

    def _save_ui_to_current_semester(self):
        self.manager.save()

    def _status_text(self, calc) -> str:
        text = f"已确认：实修学分 {calc.base_credits:g}，绩点 {calc.base_gpa:g}"
        if calc.percent_enabled:
            text += f"，百分制成绩 {calc.base_score:g}"
        return text

    def _load_current_semester_to_ui(self):
        semester = self.manager.current
        if not semester:
            return
        calc = semester.calc
        self.base_credits_var.set(str(calc.base_credits) if calc.baseline_confirmed else "")
        self.base_gpa_var.set(str(calc.base_gpa) if calc.baseline_confirmed else "")
        self.percent_enabled_var.set(calc.percent_enabled)
        self.base_score_var.set(
            str(calc.base_score) if calc.baseline_confirmed and calc.percent_enabled else ""
        )
        self._on_percent_toggled()
        if calc.baseline_confirmed:
            self.baseline_status.config(text=self._status_text(calc), foreground="green")
        else:
            self.baseline_status.config(text="请先输入并确认", foreground="gray")
        self._refresh_semester_combo()

    def _on_semester_changed(self, _event=None):
        selected = self.semester_var.get()
        for index, semester in enumerate(self.manager.semesters):
            if semester.name == selected:
                self._save_ui_to_current_semester()
                self.manager.switch_to(index)
                self._load_current_semester_to_ui()
                self._refresh_display()
                return

    def _create_semester(self, first: bool = False):
        if not self.manager.can_create():
            messagebox.showwarning("提示", f"最多只能创建 {MAX_SEMESTERS} 个学期")
            return

        default_name = self.manager.default_name()
        if first:
            prompt = (
                f"欢迎使用！请输入学期名称。\n"
                f"留空则默认使用「{default_name}」。"
            )
        else:
            prompt = f"请输入新学期名称。\n留空则默认使用「{default_name}」。"

        name = simpledialog.askstring("新建学期", prompt, parent=self.root)
        if name is None and not first:
            return

        try:
            self._save_ui_to_current_semester()
            self.manager.create_semester(name)
            self._load_current_semester_to_ui()
            self._refresh_display()
            if not first:
                messagebox.showinfo("成功", f"已创建学期「{self.manager.current.name}」")
        except ValueError as exc:
            messagebox.showerror("错误", str(exc))

    def _rename_semester(self):
        semester = self.manager.current
        if not semester:
            return

        new_name = simpledialog.askstring(
            "重命名学期",
            f"请输入新的学期名称：\n当前名称：{semester.name}",
            initialvalue=semester.name,
            parent=self.root,
        )
        if new_name is None:
            return

        try:
            self.manager.rename_semester(self.manager.current_index, new_name)
            self._refresh_semester_combo()
            self.semester_var.set(self.manager.current.name)
        except ValueError as exc:
            messagebox.showerror("输入错误", str(exc))

    def _parse_float(self, value: str, field_name: str, allow_zero: bool = False) -> float:
        value = value.strip()
        if not value:
            raise ValueError(f"{field_name}不能为空")
        try:
            num = float(value)
        except ValueError as exc:
            raise ValueError(f"{field_name}必须是有效数字") from exc
        if num < 0 or (not allow_zero and num == 0):
            raise ValueError(
                f"{field_name}必须为正数" if not allow_zero else f"{field_name}不能为负数"
            )
        return num

    def _confirm_baseline(self):
        semester = self.manager.current
        if not semester:
            return
        try:
            credits = self._parse_float(self.base_credits_var.get(), "当前实修学分", allow_zero=True)
            gpa = self._parse_float(self.base_gpa_var.get(), "当前绩点", allow_zero=True)
            percent_enabled = self.percent_enabled_var.get()
            score = None
            if percent_enabled:
                score = self._parse_float(self.base_score_var.get(), "当前百分制成绩", allow_zero=True)
            semester.calc.set_baseline(credits, gpa, score=score, percent_enabled=percent_enabled)
            self.baseline_status.config(text=self._status_text(semester.calc), foreground="green")
            self.manager.save()
            self._refresh_display()
        except ValueError as exc:
            messagebox.showerror("输入错误", str(exc))

    def _start_from_zero(self):
        semester = self.manager.current
        if not semester:
            return
        percent_enabled = self.percent_enabled_var.get()
        self.base_credits_var.set("0")
        self.base_gpa_var.set("0")
        if percent_enabled:
            self.base_score_var.set("0")
        semester.calc.set_baseline(0, 0, score=0 if percent_enabled else None, percent_enabled=percent_enabled)
        if percent_enabled:
            self.baseline_status.config(
                text="已确认：从零开始（实修学分 0，绩点 0，百分制成绩 0）",
                foreground="green",
            )
        else:
            self.baseline_status.config(
                text="已确认：从零开始（实修学分 0，绩点 0）",
                foreground="green",
            )
        self.manager.save()
        self._refresh_display()

    def _add_course(self):
        semester = self.manager.current
        if not semester or not semester.calc.baseline_confirmed:
            messagebox.showwarning("提示", "请先输入并确认当前实修学分和绩点")
            return
        try:
            credits = self._parse_float(self.course_credits_var.get(), "学分")
            if self.estimate_mode.get() == "single":
                semester.calc.add_course_single(credits, self.course_grade_var.get())
            else:
                semester.calc.add_course_range(
                    credits,
                    self.course_grade_best_var.get(),
                    self.course_grade_worst_var.get(),
                )
            self.course_credits_var.set("")
            self.manager.save()
            self._refresh_display()
        except ValueError as exc:
            messagebox.showerror("输入错误", str(exc))

    def _selected_course_index(self) -> Optional[int]:
        selected = self.tree.selection()
        if not selected:
            return None
        return self.tree.index(selected[0])

    def _on_course_selected(self, _event=None):
        has_selection = bool(self.tree.selection())
        state = tk.NORMAL if has_selection else tk.DISABLED
        self.edit_btn.config(state=state)
        self.delete_btn.config(state=state)

    def _on_course_double_click(self, _event=None):
        if self.tree.selection():
            self._edit_course()

    def _edit_course(self):
        semester = self.manager.current
        if not semester:
            return
        index = self._selected_course_index()
        if index is None:
            messagebox.showwarning("提示", "请先选择要修改的科目")
            return
        course = semester.calc.courses[index]
        self._open_edit_dialog(index, course)

    def _open_edit_dialog(self, index: int, course: dict):
        dialog = tk.Toplevel(self.root)
        dialog.title(f"编辑科目 #{index + 1}")
        dialog.resizable(False, False)
        dialog.transient(self.root)
        dialog.grab_set()

        frame = ttk.Frame(dialog, padding=12)
        frame.pack(fill=tk.BOTH, expand=True)

        ttk.Label(frame, text="学分：").grid(row=0, column=0, sticky=tk.W, pady=4)
        credits_var = tk.StringVar(value=str(course["credits"]))
        ttk.Entry(frame, textvariable=credits_var, width=12).grid(
            row=0, column=1, sticky=tk.W, padx=(4, 0), pady=4
        )

        grade_var = None
        best_var = None
        worst_var = None

        if course["mode"] == "single":
            ttk.Label(frame, text="预估成绩：").grid(row=1, column=0, sticky=tk.W, pady=4)
            grade_var = tk.StringVar(value=course["grade"])
            ttk.Combobox(
                frame, textvariable=grade_var, values=GRADES, state="readonly", width=10
            ).grid(row=1, column=1, sticky=tk.W, padx=(4, 0), pady=4)
        else:
            ttk.Label(frame, text="最好打算：").grid(row=1, column=0, sticky=tk.W, pady=4)
            best_var = tk.StringVar(value=course["grade_best"])
            ttk.Combobox(
                frame, textvariable=best_var, values=GRADES, state="readonly", width=10
            ).grid(row=1, column=1, sticky=tk.W, padx=(4, 0), pady=4)

            ttk.Label(frame, text="最坏打算：").grid(row=2, column=0, sticky=tk.W, pady=4)
            worst_var = tk.StringVar(value=course["grade_worst"])
            ttk.Combobox(
                frame, textvariable=worst_var, values=GRADES, state="readonly", width=10
            ).grid(row=2, column=1, sticky=tk.W, padx=(4, 0), pady=4)

        def save():
            try:
                credits = self._parse_float(credits_var.get(), "学分")
                if course["mode"] == "single":
                    self.manager.current.calc.update_course(
                        index, credits, grade=grade_var.get()
                    )
                else:
                    self.manager.current.calc.update_course(
                        index,
                        credits,
                        grade_best=best_var.get(),
                        grade_worst=worst_var.get(),
                    )
                self.manager.save()
                self._refresh_display()
                dialog.destroy()
            except ValueError as exc:
                messagebox.showerror("输入错误", str(exc), parent=dialog)

        def delete_course():
            grade_text = self.manager.course_display_grade(course)
            if not messagebox.askyesno(
                "删除该科目",
                f"确定删除第 {index + 1} 门课？\n学分 {course['credits']:g}，成绩 {grade_text}",
                parent=dialog,
            ):
                return
            self.manager.current.calc.remove_course(index)
            self.manager.save()
            self._refresh_display()
            self._on_course_selected()
            dialog.destroy()

        btn_row = ttk.Frame(frame)
        btn_row.grid(row=3, column=0, columnspan=2, pady=(12, 0))
        ttk.Button(btn_row, text="保存修改", command=save).pack(side=tk.LEFT, padx=(0, 8))
        ttk.Button(btn_row, text="删除该科目", command=delete_course).pack(side=tk.LEFT, padx=(0, 8))
        ttk.Button(btn_row, text="取消", command=dialog.destroy).pack(side=tk.LEFT)

        dialog.update_idletasks()
        w, h = dialog.winfo_reqwidth(), dialog.winfo_reqheight()
        x = self.root.winfo_rootx() + (self.root.winfo_width() - w) // 2
        y = self.root.winfo_rooty() + (self.root.winfo_height() - h) // 2
        dialog.geometry(f"+{x}+{y}")
        dialog.wait_window()

    def _remove_course(self):
        semester = self.manager.current
        if not semester:
            return
        index = self._selected_course_index()
        if index is None:
            messagebox.showwarning("提示", "请先选择要删除的科目")
            return
        course = semester.calc.courses[index]
        grade_text = self.manager.course_display_grade(course)
        if not messagebox.askyesno(
            "删除该科目",
            f"确定删除第 {index + 1} 门课？\n学分 {course['credits']:g}，成绩 {grade_text}",
        ):
            return
        semester.calc.remove_course(index)
        self.manager.save()
        self._refresh_display()
        self._on_course_selected()

    def _clear_courses(self):
        semester = self.manager.current
        if not semester or not semester.calc.courses:
            return
        if messagebox.askyesno("确认", "确定要清空当前学期已添加的科目吗？"):
            semester.calc.clear_courses()
            self.manager.save()
            self._refresh_display()
            self._on_course_selected()

    def _clear_all(self):
        semester = self.manager.current
        if not semester:
            return
        if not messagebox.askyesno(
            "一键清空",
            "确定要清空当前学期的所有数据吗？\n包括实修学分、绩点、百分制成绩和已添加科目。",
        ):
            return
        semester.calc.reset_all()
        self.base_credits_var.set("")
        self.base_gpa_var.set("")
        self.base_score_var.set("")
        self.percent_enabled_var.set(False)
        self.course_credits_var.set("")
        self._on_percent_toggled()
        self.baseline_status.config(text="请先输入并确认", foreground="gray")
        self.manager.save()
        self._refresh_display()

    def _gpa_color(self, value: float) -> str:
        return WARNING_COLOR if value < GPA_WARNING_THRESHOLD else NORMAL_COLOR

    def _refresh_display(self):
        for item in self.tree.get_children():
            self.tree.delete(item)

        semester = self.manager.current
        if not semester:
            return

        calc = semester.calc
        for i, course in enumerate(calc.courses, start=1):
            mode_text = "区间" if course["mode"] == "range" else "单一"
            self.tree.insert(
                "",
                tk.END,
                values=(
                    i,
                    course["credits"],
                    self.manager.course_display_grade(course),
                    mode_text,
                ),
            )

        if not calc.baseline_confirmed:
            self.gpa_label.config(text="最好打算绩点：--", foreground=NORMAL_COLOR)
            self.gpa_range_label.config(text="最坏打算绩点：--", foreground=NORMAL_COLOR)
            self.score_result_label.config(text="")
            self.score_range_label.config(text="")
            self.credits_label.config(text="预估总学分：--")
            self.warning_hint.config(text="")
            return

        total = calc.total_credits()
        self.credits_label.config(text=f"预估总学分：{total:g}")
        best, worst = calc.compute_gpa_range()
        show_range = calc.has_range_courses() and best != worst

        if show_range:
            self.gpa_label.config(
                text=f"最好打算绩点：{best:.4f}",
                foreground=self._gpa_color(best),
            )
            self.gpa_range_label.config(
                text=f"最坏打算绩点：{worst:.4f}",
                foreground=self._gpa_color(worst),
            )
        else:
            # 单一结果时左右两格都显示同一绩点，保持横向布局一致
            self.gpa_label.config(
                text=f"预估总绩点：{best:.4f}",
                foreground=self._gpa_color(best),
            )
            self.gpa_range_label.config(text="", foreground=NORMAL_COLOR)

        if calc.percent_enabled:
            score_best, score_worst = calc.compute_score_range()
            if show_range:
                self.score_result_label.config(text=f"最好打算百分制成绩：{score_best:.4f}")
                self.score_range_label.config(text=f"最坏打算百分制成绩：{score_worst:.4f}")
            else:
                self.score_result_label.config(text=f"预估百分制成绩：{score_best:.4f}")
                self.score_range_label.config(text="")
        else:
            self.score_result_label.config(text="")
            self.score_range_label.config(text="")

        warn_values = [best] + ([worst] if show_range else [])
        if any(v < GPA_WARNING_THRESHOLD for v in warn_values):
            self.warning_hint.config(text=f"预警：五分制绩点低于 {GPA_WARNING_THRESHOLD}")
        else:
            self.warning_hint.config(text="")


def main():
    root = tk.Tk()
    GpaApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
