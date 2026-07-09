import json
from pathlib import Path
from typing import Optional, Tuple

GPA_SCALE = 5.0
PERCENT_SCALE = 100.0
GPA_WARNING_THRESHOLD = 3.5
MAX_SEMESTERS = 10

# 五分制：成绩对应的学分获得比例
GRADE_PERCENT = {
    "优": 1.0,
    "良": 0.8,
    "中": 0.6,
    "及格": 0.4,
    "不及格": 0.0,
}

# 百分制：成绩对应分数
GRADE_SCORE = {
    "优": 95,
    "良": 85,
    "中": 75,
    "及格": 65,
    "不及格": 30,
}

GRADES = list(GRADE_PERCENT.keys())

DEFAULT_SEMESTER_NAMES = [
    "学期一", "学期二", "学期三", "学期四", "学期五",
    "学期六", "学期七", "学期八", "学期九", "学期十",
]

DATA_DIR = Path.home() / ".tongji_gpa_calculator"
DATA_FILE = DATA_DIR / "semesters.json"


def grade_index(grade: str) -> int:
    return GRADES.index(grade)


def validate_grade_range(best: str, worst: str) -> None:
    if grade_index(best) > grade_index(worst):
        raise ValueError("最好预估不能低于最坏预估")


class GpaCalculator:
    def __init__(self):
        self.base_credits = 0.0
        self.base_gpa = 0.0
        self.base_score = 0.0
        self.percent_enabled = False
        self.baseline_confirmed = False
        self.courses: list[dict] = []

    def set_baseline(
        self,
        credits: float,
        gpa: float,
        score: Optional[float] = None,
        percent_enabled: Optional[bool] = None,
    ) -> None:
        if credits < 0:
            raise ValueError("当前实修学分不能为负数")
        if gpa < 0:
            raise ValueError("当前绩点不能为负数")
        if gpa > GPA_SCALE:
            raise ValueError(f"当前绩点不能超过 {GPA_SCALE:g}（五分制）")

        if percent_enabled is not None:
            self.percent_enabled = percent_enabled

        if self.percent_enabled:
            if score is None:
                raise ValueError("已开启百分制，请输入当前百分制成绩")
            if score < 0:
                raise ValueError("当前百分制成绩不能为负数")
            if score > PERCENT_SCALE:
                raise ValueError(f"当前百分制成绩不能超过 {PERCENT_SCALE:g}")
            self.base_score = score
        elif score is not None:
            if score < 0:
                raise ValueError("当前百分制成绩不能为负数")
            if score > PERCENT_SCALE:
                raise ValueError(f"当前百分制成绩不能超过 {PERCENT_SCALE:g}")
            self.base_score = score

        self.base_credits = credits
        self.base_gpa = gpa
        self.baseline_confirmed = True

    def reset_all(self) -> None:
        self.base_credits = 0.0
        self.base_gpa = 0.0
        self.base_score = 0.0
        self.percent_enabled = False
        self.baseline_confirmed = False
        self.courses.clear()

    def add_course_single(self, credits: float, grade: str) -> None:
        if credits <= 0:
            raise ValueError("学分必须为正数")
        if grade not in GRADE_PERCENT:
            raise ValueError(f"无效成绩：{grade}")
        self.courses.append({
            "mode": "single",
            "credits": credits,
            "grade": grade,
        })

    def add_course_range(self, credits: float, grade_best: str, grade_worst: str) -> None:
        if credits <= 0:
            raise ValueError("学分必须为正数")
        if grade_best not in GRADE_PERCENT or grade_worst not in GRADE_PERCENT:
            raise ValueError("无效成绩")
        validate_grade_range(grade_best, grade_worst)
        self.courses.append({
            "mode": "range",
            "credits": credits,
            "grade_best": grade_best,
            "grade_worst": grade_worst,
        })

    def remove_course(self, index: int) -> None:
        if index < 0 or index >= len(self.courses):
            raise IndexError("科目索引无效")
        self.courses.pop(index)

    def update_course(
        self,
        index: int,
        credits: float,
        grade: Optional[str] = None,
        grade_best: Optional[str] = None,
        grade_worst: Optional[str] = None,
    ) -> None:
        if index < 0 or index >= len(self.courses):
            raise IndexError("科目索引无效")
        if credits <= 0:
            raise ValueError("学分必须为正数")

        course = self.courses[index]
        if course["mode"] == "single":
            if grade is None or grade not in GRADE_PERCENT:
                raise ValueError("请选择有效成绩")
            course["credits"] = credits
            course["grade"] = grade
        else:
            if grade_best is None or grade_worst is None:
                raise ValueError("请选择最好与最坏预估成绩")
            if grade_best not in GRADE_PERCENT or grade_worst not in GRADE_PERCENT:
                raise ValueError("无效成绩")
            validate_grade_range(grade_best, grade_worst)
            course["credits"] = credits
            course["grade_best"] = grade_best
            course["grade_worst"] = grade_worst

    def clear_courses(self) -> None:
        self.courses.clear()

    def total_credits(self) -> float:
        return self.base_credits + sum(c["credits"] for c in self.courses)

    def has_range_courses(self) -> bool:
        return any(c["mode"] == "range" for c in self.courses)

    def _course_grade(self, course: dict, use_best: bool) -> str:
        if course["mode"] == "single":
            return course["grade"]
        return course["grade_best"] if use_best else course["grade_worst"]

    def _weighted_gpa_sum(self, use_best: bool) -> float:
        weighted = self.base_credits * self.base_gpa / GPA_SCALE
        for course in self.courses:
            grade = self._course_grade(course, use_best)
            weighted += course["credits"] * GRADE_PERCENT[grade]
        return weighted

    def _weighted_score_sum(self, use_best: bool) -> float:
        # 归一化到 0~1：基线学分×百分制/100 + Σ(新课学分×对应百分制/100)
        weighted = self.base_credits * self.base_score / PERCENT_SCALE
        for course in self.courses:
            grade = self._course_grade(course, use_best)
            weighted += course["credits"] * GRADE_SCORE[grade] / PERCENT_SCALE
        return weighted

    def compute_gpa(self) -> float:
        best, _ = self.compute_gpa_range()
        return best

    def compute_gpa_range(self) -> Tuple[float, float]:
        total = self.total_credits()
        if total == 0:
            return 0.0, 0.0
        best = round(self._weighted_gpa_sum(True) / total * GPA_SCALE, 4)
        worst = round(self._weighted_gpa_sum(False) / total * GPA_SCALE, 4)
        return best, worst

    def compute_score_range(self) -> Tuple[float, float]:
        total = self.total_credits()
        if total == 0:
            return 0.0, 0.0
        best = round(self._weighted_score_sum(True) / total * PERCENT_SCALE, 4)
        worst = round(self._weighted_score_sum(False) / total * PERCENT_SCALE, 4)
        return best, worst

    def to_dict(self) -> dict:
        return {
            "base_credits": self.base_credits,
            "base_gpa": self.base_gpa,
            "base_score": self.base_score,
            "percent_enabled": self.percent_enabled,
            "baseline_confirmed": self.baseline_confirmed,
            "courses": self.courses,
        }

    def load_dict(self, data: dict) -> None:
        self.base_credits = data.get("base_credits", 0.0)
        self.base_gpa = data.get("base_gpa", 0.0)
        self.base_score = data.get("base_score", 0.0)
        self.percent_enabled = data.get("percent_enabled", False)
        self.baseline_confirmed = data.get("baseline_confirmed", False)
        self.courses = data.get("courses", [])
        for course in self.courses:
            if "mode" not in course:
                course["mode"] = "single"


class Semester:
    def __init__(self, name: str):
        self.name = name
        self.calc = GpaCalculator()

    def to_dict(self) -> dict:
        return {"name": self.name, **self.calc.to_dict()}

    def load_dict(self, data: dict) -> None:
        self.name = data.get("name", "未命名学期")
        self.calc.load_dict(data)


class SemesterManager:
    def __init__(self):
        self.semesters: list[Semester] = []
        self.current_index = 0
        self.load()

    @property
    def current(self) -> Optional[Semester]:
        if not self.semesters:
            return None
        return self.semesters[self.current_index]

    def default_name(self) -> str:
        used = {s.name for s in self.semesters}
        for name in DEFAULT_SEMESTER_NAMES:
            if name not in used:
                return name
        return f"学期{len(self.semesters) + 1}"

    def can_create(self) -> bool:
        return len(self.semesters) < MAX_SEMESTERS

    def create_semester(self, name: Optional[str] = None) -> Semester:
        if not self.can_create():
            raise ValueError(f"最多只能创建 {MAX_SEMESTERS} 个学期")
        semester_name = (name or "").strip() or self.default_name()
        semester = Semester(semester_name)
        self.semesters.append(semester)
        self.current_index = len(self.semesters) - 1
        self.save()
        return semester

    def switch_to(self, index: int) -> None:
        if index < 0 or index >= len(self.semesters):
            raise IndexError("学期索引无效")
        self.current_index = index
        self.save()

    def rename_semester(self, index: int, new_name: str) -> None:
        if index < 0 or index >= len(self.semesters):
            raise IndexError("学期索引无效")
        name = new_name.strip()
        if not name:
            raise ValueError("学期名称不能为空")
        for i, semester in enumerate(self.semesters):
            if i != index and semester.name == name:
                raise ValueError(f"已存在名为「{name}」的学期")
        self.semesters[index].name = name
        self.save()

    def save(self) -> None:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        payload = {
            "current_index": self.current_index,
            "semesters": [s.to_dict() for s in self.semesters],
        }
        DATA_FILE.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    def load(self) -> None:
        if not DATA_FILE.exists():
            return
        try:
            payload = json.loads(DATA_FILE.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return
        self.semesters.clear()
        for item in payload.get("semesters", []):
            semester = Semester(item.get("name", "未命名学期"))
            semester.load_dict(item)
            self.semesters.append(semester)
        index = payload.get("current_index", 0)
        if self.semesters:
            self.current_index = min(max(index, 0), len(self.semesters) - 1)

    def course_display_grade(self, course: dict) -> str:
        if course["mode"] == "single":
            return course["grade"]
        return f"{course['grade_best']} ~ {course['grade_worst']}"
