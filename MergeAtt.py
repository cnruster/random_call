"""
Companion utility for the Random Name Call program.
Merges individual call-record CSV files into a single summary file
for convenient calculation of regular scores.

Note: "--" and "?" are non-numeric. If the teacher cannot recall the
actual situation, these symbols may be bulk-replaced with 1, treating
both uncalled students and students whose attendance was left undetermined
as present.

Author: Yiping Cheng, School of Automation and Intelligence,
        Beijing Jiaotong University
Email:  ypcheng@bjtu.edu.cn
Homepage: https://www.researchgate.net/profile/Yiping-Cheng/research
"""

import csv
import os
import sys
from glob import glob


def get_txt_file(directory: str) -> str:
    """Return the single .txt student-list file in the directory."""
    txt_files = glob(os.path.join(directory, "*.txt"))
    if len(txt_files) == 0:
        raise ValueError(
            f"No .txt file found in {os.path.abspath(directory)}. "
            "Exactly one student-list file is required."
        )
    if len(txt_files) > 1:
        raise ValueError(
            f"Found {len(txt_files)} .txt files in {os.path.abspath(directory)}. "
            "Exactly one student-list file is required."
        )
    return txt_files[0]


def extract_left(text: str, sep: str) -> str:
    """Return the part of text before the first occurrence of sep, or the whole string."""
    pos = text.find(sep)
    return text if pos == -1 else text[:pos]


def get_students(txt_file: str) -> list[str]:
    """Read student names from the list file (ANSI/GBK encoding)."""
    with open(txt_file, "r", encoding= "cp1252") as file:
        # If a line contains a comma, the name is the part before the comma.
        students = [extract_left(line, ",").rstrip() for line in file]

    if any(not s for s in students):
        raise ValueError("Empty name found in the student-list file.")
    if len(students) != len(set(students)):
        raise ValueError("Duplicate name found in the student-list file.")
    return students


def get_csv_files(directory: str) -> list[str]:
    """Return all DM*.csv call-record files, sorted by timestamp."""
    pattern = os.path.join(directory, "DM[0-9]*.csv")
    return sorted(glob(pattern))


def read_csv_data(csv_file: str, students: list[str]) -> list[str]:
    """Read one call-record CSV and verify it matches the student list."""
    with open(csv_file, "r", encoding= "cp1252") as file:
        rows = list(csv.reader(file))

    if len(students) != len(rows):
        raise ValueError(
            f"File {csv_file} has {len(rows)} rows, "
            f"but the student list has {len(students)} names."
        )

    column = [None] * len(rows)
    for index, row in enumerate(rows):
        if len(row) != 2:
            raise ValueError(
                f"File {csv_file}, line {index + 1}: "
                f"found {len(row)} columns, expected 2."
            )
        student, status = row
        if student.rstrip() != students[index]:
            raise ValueError(
                f"File {csv_file}, line {index + 1}: "
                f"name '{student.rstrip()}' does not match "
                f"student-list name '{students[index]}'."
            )
        column[index] = status.strip()
    return column


def get_field_name(path: str) -> str:
    """Return the base filename without extension (used as column header)."""
    return extract_left(os.path.basename(path), ".")


def main() -> None:
    if len(sys.argv) > 1:
        print("Using the current directory as the working directory. "
              "Command-line arguments have been ignored.")

    directory = "."
    absolute_path = os.path.abspath(directory)
    print("Working directory:", absolute_path)

    txt_file = get_txt_file(directory)
    print("Student-list file:", txt_file)
    students = get_students(txt_file)
    print("Students:", students)

    csv_files = get_csv_files(directory)
    if not csv_files:
        raise ValueError(
            "No call-record CSV files found in this directory. "
            "At least one is required."
        )
    print(f"Found {len(csv_files)} call-record file(s):", csv_files)

    # Map each call-record filename (without extension) to its status column
    attendance: dict[str, list[str]] = {}
    for csv_file in csv_files:
        field_name = get_field_name(csv_file)
        attendance[field_name] = read_csv_data(csv_file, students)

    base_name = os.path.basename(txt_file)
    merged_file = "Attendance_Summary_" + base_name.replace(".txt", ".csv")
    if os.path.exists(merged_file):
        raise FileExistsError(
            f"Summary file '{merged_file}' already exists. "
            "Please rename, move, or delete it."
        )

    field_names = sorted(attendance.keys())
    with open(merged_file, "w", encoding= "cp1252", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["Name"] + field_names)
        for index in range(len(students)):
            row = [students[index]]
            for field_name in field_names:
                row.append(attendance[field_name][index])
            writer.writerow(row)

    print(f"Successfully wrote the merged attendance data to '{merged_file}'.")
    print("You can open it with Excel or any text editor.")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)
