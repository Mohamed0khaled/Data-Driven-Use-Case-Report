from pathlib import Path
import re

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


USD_TO_EGP = 50
MIN_SALARY_EGP = 3000
MAX_SALARY_EGP = 200000
MAX_EXPERIENCE_YEARS = 20


def parse_salary_to_egp(raw_value):
	if pd.isna(raw_value):
		return np.nan

	text = str(raw_value).strip().lower()
	if not text:
		return np.nan

	text = text.replace(",", "")
	text = text.replace("\u066b", ".")

	# Avoid forcing assumptions for clearly non-monthly / non-numeric entries.
	if "freelance" in text:
		return np.nan

	# Report explicitly defines USD conversion only.
	unsupported_currency_markers = ["eur", "euro", "sar", "aed", "gbp"]
	if any(marker in text for marker in unsupported_currency_markers):
		return np.nan

	number_match = re.search(r"\d+(?:\.\d+)?", text)
	if not number_match:
		return np.nan

	value = float(number_match.group())

	# Handle shorthand forms such as 25k, 50 k.
	if re.search(r"\d+(?:\.\d+)?\s*k", text):
		value *= 1000

	is_usd = any(marker in text for marker in ["usd", "dollar", "$"])
	if is_usd:
		value *= USD_TO_EGP
	elif value < 100:
		# Report guidance: values like 25 are interpreted as 25,000.
		value *= 1000

	return value


def parse_experience_years(raw_value):
	if pd.isna(raw_value):
		return np.nan

	text = str(raw_value).strip().lower()
	if not text:
		return np.nan

	text = text.replace(",", "")

	if "less than" in text or "<" in text:
		return 0.5
	if "half" in text:
		return 0.5

	number_match = re.search(r"\d+(?:\.\d+)?", text)
	if not number_match:
		return np.nan

	value = float(number_match.group())

	if "month" in text or "mo" in text:
		value /= 12

	if value < 0 or value > MAX_EXPERIENCE_YEARS:
		return np.nan

	return value


def normalize_job_role(raw_title):
	if pd.isna(raw_title):
		return "Other"

	title = str(raw_title).strip().lower()
	if not title:
		return "Other"

	if any(k in title for k in ["full stack", "fullstack", "full-stack", "mern", "mean"]):
		return "Full Stack"
	if any(k in title for k in ["flutter", "android", "ios", "mobile", "react native"]):
		return "Mobile"
	if any(k in title for k in ["data engineer", "bigdata", "data engineering"]):
		return "Data Engineer"
	if any(
		k in title
		for k in [
			"data scientist",
			"machine learning",
			"ml engineer",
			"ai engineer",
			"ai developer",
			"computer vision",
			"nlp",
			"generative ai",
		]
	):
		return "Data Scientist / AI"
	if any(
		k in title
		for k in ["data analyst", "data visualization", "bi", "business intelligence", "analytics"]
	):
		return "Data Analyst / BI"
	if any(k in title for k in ["devops", "sre", "cloud"]):
		return "DevOps / Cloud"
	if any(k in title for k in ["qa", "qc", "tester", "testing", "quality control", "uat"]):
		return "QA / Testing"
	if any(
		k in title
		for k in ["front end", "frontend", "front-end", "react", "vue", "angular", "next", "nuxt"]
	):
		return "Frontend"
	if any(
		k in title
		for k in [
			"backend",
			"back end",
			"back-end",
			"php",
			"laravel",
			"node",
			"java",
			".net",
			"dot net",
			"django",
			"spring",
			"golang",
		]
	):
		return "Backend"
	if any(k in title for k in ["software engineer", "software developer"]):
		return "Software Engineer"

	return "Other"


def normalize_work_type(raw_value):
	if pd.isna(raw_value):
		return np.nan

	text = str(raw_value).strip().lower()
	if not text:
		return np.nan

	if "remot" in text:
		return "Remote"
	if "hyb" in text or "depends on project" in text:
		return "Hybrid"
	if "on site" in text or "onsite" in text or "on-site" in text:
		return "On Site"

	return np.nan


def normalize_company_type(raw_value):
	if pd.isna(raw_value):
		return np.nan

	text = str(raw_value).strip().lower()
	if not text:
		return np.nan

	if "egy" in text and "not" not in text:
		return "Egyptian"
	return "Non-Egyptian"


def plot_bar(series, title, xlabel, ylabel, output_name, rotate_xticks=False):
	chart_data = series.dropna()
	plt.figure(figsize=(10, 6))
	plt.bar(chart_data.index.astype(str), chart_data.values)
	plt.title(title)
	plt.xlabel(xlabel)
	plt.ylabel(ylabel)
	if rotate_xticks:
		plt.xticks(rotation=30, ha="right")
	plt.tight_layout()
	plt.savefig(output_name, dpi=150)
	plt.close()


def main():
	base_dir = Path(__file__).resolve().parent
	data_path = base_dir / "data.csv"

	df = pd.read_csv(data_path, encoding="utf-8-sig")
	df.columns = [col.strip() for col in df.columns]

	df["salary_egp"] = df["Salary"].apply(parse_salary_to_egp)
	df["experience_years"] = df["Years of Experiences"].apply(parse_experience_years)
	df["job_role"] = df["Title"].apply(normalize_job_role)
	df["work_type_clean"] = df["Work Type"].apply(normalize_work_type)
	df["company_type_clean"] = df["What Is your Company"].apply(normalize_company_type)

	df = df.dropna(subset=["salary_egp", "experience_years"])
	df = df[(df["salary_egp"] >= MIN_SALARY_EGP) & (df["salary_egp"] <= MAX_SALARY_EGP)]

	experience_labels = ["0-1", "2-3", "4-5", "6+"]
	df["experience_group"] = pd.cut(
		df["experience_years"],
		bins=[-0.001, 1, 3, 5, np.inf],
		labels=experience_labels,
	)

	experience_salary = (
		df.groupby("experience_group", observed=False)["salary_egp"].mean().reindex(experience_labels)
	)

	top_role_count = 10
	role_counts = df.loc[df["job_role"] != "Other", "job_role"].value_counts()
	top_roles = role_counts.head(top_role_count).index
	role_salary = (
		df[df["job_role"].isin(top_roles)]
		.groupby("job_role")["salary_egp"]
		.mean()
		.sort_values(ascending=False)
	)

	work_type_salary = (
		df.groupby("work_type_clean")["salary_egp"]
		.mean()
		.reindex(["Remote", "Hybrid", "On Site"])
	)

	company_type_salary = (
		df.groupby("company_type_clean")["salary_egp"].mean().reindex(["Egyptian", "Non-Egyptian"])
	)

	plot_bar(
		experience_salary,
		title="Average Salary by Experience Level",
		xlabel="Experience Level (Years)",
		ylabel="Average Salary (EGP)",
		output_name="experience_salary.png",
	)

	plot_bar(
		role_salary,
		title="Average Salary by Job Role (Top Roles)",
		xlabel="Job Role",
		ylabel="Average Salary (EGP)",
		output_name="job_role_salary.png",
		rotate_xticks=True,
	)

	plot_bar(
		work_type_salary,
		title="Average Salary by Work Type",
		xlabel="Work Type",
		ylabel="Average Salary (EGP)",
		output_name="work_type_salary.png",
	)

	plot_bar(
		company_type_salary,
		title="Average Salary by Company Type",
		xlabel="Company Type",
		ylabel="Average Salary (EGP)",
		output_name="company_type_salary.png",
	)

	plt.figure(figsize=(10, 6))
	plt.scatter(df["experience_years"], df["salary_egp"], alpha=0.6)
	plt.title("Experience vs Salary")
	plt.xlabel("Years of Experience")
	plt.ylabel("Salary (EGP)")
	plt.tight_layout()
	plt.savefig("scatter_experience_salary.png", dpi=150)
	plt.close()

	print("Cleaned rows used for analysis:", len(df))
	print("\nAverage salary by experience level (EGP):")
	print(experience_salary.round(2))
	print("\nAverage salary by top job roles (EGP):")
	print(role_salary.round(2))
	print("\nAverage salary by work type (EGP):")
	print(work_type_salary.round(2))
	print("\nAverage salary by company type (EGP):")
	print(company_type_salary.round(2))
	print("\nSaved charts:")
	print("- experience_salary.png")
	print("- job_role_salary.png")
	print("- work_type_salary.png")
	print("- company_type_salary.png")
	print("- scatter_experience_salary.png")


if __name__ == "__main__":
	main()
