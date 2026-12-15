"""
随机点名配套程序。目的在于将每次随机点名生成的分立的csv文件汇总成一个文件，便于计算平时成绩。
因为 -- 和 ? 不是数值，如果教师实在记不起当时的情况，可将它们整体替换成1，也就是没有点到的，或者点到但是没有确定到勤状态的都算为到勤。
作者： 程轶平，北京交通大学自动化与智能学院
Email: ypcheng@bjtu.edu.cn
主页: https://www.researchgate.net/profile/Yiping-Cheng/research
"""

import csv
import os
import sys
from glob import glob


def get_txt_file(directory: str) -> str:
    """返回指定目录下唯一的txt学生名单文件。"""
    txt_files = glob(os.path.join(directory, "*.txt"))
    if len(txt_files) == 0:
        raise ValueError(
            f"在目录 {os.path.abspath(directory)} 下没有txt文件。应有一个。"
        )
    if len(txt_files) > 1:
        raise ValueError(
            f"在目录 {os.path.abspath(directory)} 下发现{len(txt_files)}个txt文件。应只有一个。"
        )
    return txt_files[0]


def extract_left(text: str, sep: str) -> str:
    """返回text中第一个sep之前的部分；若无sep则返回原字符串。"""
    pos = text.find(sep)
    return text if pos == -1 else text[:pos]


def get_students(txt_file: str) -> list[str]:
    """从txt文件读取学生名单（ANSI/GBK编码）。"""
    with open(txt_file, "r", encoding="gbk") as file:
        # 考虑到txt文件可能含有逗号。如果有逗号，逗号之前是姓名
        students = [extract_left(line, ",").rstrip() for line in file]

    if any(not s for s in students):
        raise ValueError("在txt文件中发现空姓名。")
    if len(students) != len(set(students)):
        raise ValueError("在txt文件中发现重复姓名。")
    return students


def get_csv_files(directory: str) -> list[str]:
    """返回本目录下所有DM开头且后面跟数字的CSV文件，按时间戳排序。"""
    pattern = os.path.join(directory, "DM[0-9]*.csv")
    return sorted(glob(pattern))


def read_csv_data(csv_file: str, students: list[str]) -> list[str]:
    """从CSV文件读取考勤数据，并确认姓名与学生名单一致。"""
    with open(csv_file, "r", encoding="gbk") as file:
        rows = list(csv.reader(file))

    if len(students) != len(rows):
        raise ValueError(
            f"文件 {csv_file} 的行数（{len(rows)}）与学生名单的行数（{len(students)}）不一致。"
        )

    column = [None] * len(rows)
    for index, row in enumerate(rows):
        if len(row) != 2:
            raise ValueError(
                f"在文件 {csv_file} 的第 {index + 1} 行发现 {len(row)} 列，应为2列。"
            )
        student, status = row
        if student.rstrip() != students[index]:
            raise ValueError(
                f"文件 {csv_file} 的第 {index + 1} 行的姓名"
                f"“{student.rstrip()}”与学生名单中的“{students[index]}”不一致。"
            )
        column[index] = status.strip()
    return column


def get_field_name(path: str) -> str:
    """返回不含扩展名的文件名，用作汇总表的列名。"""
    return extract_left(os.path.basename(path), ".")


def main() -> None:
    if len(sys.argv) > 1:
        print("选用当前目录作为工作目录。命令行参数已被忽略。")

    directory = "."
    absolute_path = os.path.abspath(directory)
    print("工作目录：", absolute_path)

    txt_file = get_txt_file(directory)
    print("班级学生名单文件：", txt_file)
    students = get_students(txt_file)
    print("班级学生名单：", students)

    csv_files = get_csv_files(directory)
    if not csv_files:
        raise ValueError("本目录下没有发现相关CSV文件。应至少有一个。")
    print(f"本目录下发现{len(csv_files)}个相关CSV文件：", csv_files)

    # 一个CSV文件对应一列
    attendance: dict[str, list[str]] = {}
    for csv_file in csv_files:
        field_name = get_field_name(csv_file)
        attendance[field_name] = read_csv_data(csv_file, students)

    base_name = os.path.basename(txt_file)
    merged_file = "考勤汇总_" + base_name.replace(".txt", ".csv")
    if os.path.exists(merged_file):
        raise FileExistsError(
            f"拟定的汇总文件名 {merged_file} 在本目录已经存在，请将其改名、转移或删除。"
        )

    field_names = sorted(attendance.keys())
    with open(merged_file, "w", encoding="gbk", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["姓名"] + field_names)
        for index in range(len(students)):
            row = [students[index]]
            for field_name in field_names:
                row.append(attendance[field_name][index])
            writer.writerow(row)

    print(f"成功将汇总后的考勤数据写入汇总文件，文件名为 {merged_file}。")
    print("可用Excel或文本编辑器打开。")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"错误：{e}")
        sys.exit(1)
