import csv

# Define the data
students = [
    {"first_name": "bridget", "second_name": "smith", "username": "bridget284", "git_repo": "https://github.com/bridget284/CMEECourseWork.git"}
]

# Define the CSV file name
csv_filename = "students.csv"

# Write data to the CSV file
with open(csv_filename, mode="w", newline="") as file:
    writer = csv.DictWriter(file, fieldnames=["first_name", "second_name", "username", "git_repo"])
    writer.writeheader()
    writer.writerows(students)

print(f"✅ CSV file '{csv_filename}' created successfully!")
