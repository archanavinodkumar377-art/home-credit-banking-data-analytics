import duckdb
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

con = duckdb.connect()

file_path = str(BASE_DIR / "application_train.csv")

schema = con.execute(
    f"DESCRIBE SELECT * FROM read_csv_auto('{file_path}')"
).fetchdf()

columns = schema["column_name"].tolist()

print("Database connected successfully!")
print("Total columns:", len(columns))

# STEP 1: Dataset Overview

total_records = con.execute(
    f"SELECT COUNT(*) FROM read_csv_auto('{file_path}')"
).fetchone()[0]

print("Total Records:", total_records)
print("Total Columns:", len(columns))


# STEP 2: Unique ID Check

id_check = con.execute(f"""
SELECT
    COUNT(*) AS total_records,
    COUNT(DISTINCT SK_ID_CURR) AS unique_ids
FROM read_csv_auto('{file_path}')
""").fetchdf()

print(id_check)


# STEP 3: Full Row Duplicate Check

duplicate_check = con.execute(f"""
SELECT COUNT(*) AS duplicate_groups
FROM (
    SELECT *
    FROM read_csv_auto('{file_path}')
    GROUP BY ALL
    HAVING COUNT(*) > 1
)
""").fetchdf()

print(duplicate_check)

# STEP 4: NULL Value Analysis

expressions = ", ".join([
    f'COUNT(*) FILTER (WHERE "{col}" IS NULL) AS "{col}_nulls"'
    for col in columns
])

nulls_wide = con.execute(
    f"SELECT {expressions} FROM read_csv_auto('{file_path}')"
).fetchdf()

nulls = nulls_wide.melt(
    var_name="column_name",
    value_name="null_count"
)

nulls["null_percentage"] = (
    nulls["null_count"] / total_records
) * 100

nulls = nulls.sort_values(
    by="null_percentage",
    ascending=False
)

nulls.to_csv("application_train_null_analysis.csv", index=False)

print("\nNULL ANALYSIS - TOP 10 COLUMNS")
print(nulls.head(10).to_string(index=False))

print("\nNULL analysis report saved successfully!")

# STEP 5: Data Type Summary

data_type_summary = schema["column_type"].value_counts()

print("\nDATA TYPE SUMMARY")
print(data_type_summary)

# STEP 6: Identify BOOLEAN Column

print("\nBOOLEAN COLUMN")
print(schema[schema["column_type"] == "BOOLEAN"])

# STEP 7: BOOLEAN Value Distribution

boolean_values = con.execute(f"""
SELECT
    EMERGENCYSTATE_MODE,
    COUNT(*) AS record_count
FROM read_csv_auto('{file_path}')
GROUP BY EMERGENCYSTATE_MODE
ORDER BY record_count DESC
""").fetchdf()

print("\nEMERGENCY STATE MODE DISTRIBUTION")
print(boolean_values)
# STEP 8: TARGET Distribution

target_distribution = con.execute(f"""
SELECT
    TARGET,
    COUNT(*) AS record_count
FROM read_csv_auto('{file_path}')
GROUP BY TARGET
ORDER BY TARGET
""").fetchdf()

print("\nTARGET DISTRIBUTION")
print(target_distribution)



# STEP 9: Average Income by TARGET

income_analysis = con.execute(f"""
SELECT
    TARGET,
    COUNT(*) AS applicant_count,
    ROUND(AVG(AMT_INCOME_TOTAL), 2) AS average_income
FROM read_csv_auto('{file_path}')
GROUP BY TARGET
ORDER BY TARGET
""").fetchdf()

print("\nAVERAGE INCOME BY TARGET")
print(income_analysis)

# STEP 10: Average and Median Income by TARGET

income_comparison = con.execute(f"""
SELECT
    TARGET,
    ROUND(AVG(AMT_INCOME_TOTAL), 2) AS average_income,
    ROUND(MEDIAN(AMT_INCOME_TOTAL), 2) AS median_income
FROM read_csv_auto('{file_path}')
GROUP BY TARGET
ORDER BY TARGET
""").fetchdf()

print("\nAVERAGE VS MEDIAN INCOME")
print(income_comparison)

# STEP 11: Minimum and Maximum Income by TARGET

income_range = con.execute(f"""
SELECT
    TARGET,
    MIN(AMT_INCOME_TOTAL) AS minimum_income,
    MAX(AMT_INCOME_TOTAL) AS maximum_income
FROM read_csv_auto('{file_path}')
GROUP BY TARGET
ORDER BY TARGET
""").fetchdf()

print("\nMINIMUM AND MAXIMUM INCOME BY TARGET")
print(income_range)

# STEP 12: High-Income Applicant Analysis

high_income = con.execute(f"""
SELECT
    TARGET,
    COUNT(*) AS applicant_count,
    MIN(AMT_INCOME_TOTAL) AS minimum_income,
    MAX(AMT_INCOME_TOTAL) AS maximum_income
FROM read_csv_auto('{file_path}')
WHERE AMT_INCOME_TOTAL > 1000000
GROUP BY TARGET
ORDER BY TARGET
""").fetchdf()

print("\nHIGH-INCOME APPLICANT ANALYSIS")
print(high_income)

# STEP 13: Top 10 Highest-Income Applicants

top_income = con.execute(f"""
SELECT
    SK_ID_CURR,
    TARGET,
    AMT_INCOME_TOTAL
FROM read_csv_auto('{file_path}')
ORDER BY AMT_INCOME_TOTAL DESC
LIMIT 10
""").fetchdf()

print("\nTOP 10 HIGHEST-INCOME APPLICANTS")
print(top_income)

# STEP 14: Inspect the Highest-Income Applicant

applicant_record = con.execute(f"""
SELECT *
FROM read_csv_auto('{file_path}')
WHERE SK_ID_CURR = 114967
""").fetchdf()

print("\nHIGHEST-INCOME APPLICANT DETAILS")
print(applicant_record.T.to_string())
# STEP 15: Check Frequency of the Extreme Income Value

income_frequency = con.execute(f"""
SELECT
    AMT_INCOME_TOTAL,
    COUNT(*) AS applicant_count
FROM read_csv_auto('{file_path}')
WHERE AMT_INCOME_TOTAL = 117000000
GROUP BY AMT_INCOME_TOTAL
""").fetchdf()

print("\nEXTREME INCOME FREQUENCY")
print(income_frequency)

# STEP 16: Credit-to-Income Ratio

credit_income_ratio = con.execute(f"""
SELECT
    SK_ID_CURR,
    AMT_INCOME_TOTAL,
    AMT_CREDIT,
    ROUND(
        AMT_CREDIT / AMT_INCOME_TOTAL,
        6
    ) AS credit_to_income_ratio
FROM read_csv_auto('{file_path}')
WHERE SK_ID_CURR = 114967
""").fetchdf()

print("\nCREDIT-TO-INCOME RATIO")
print(credit_income_ratio)

# STEP 17: Credit-to-Income Ratio for All Applicants

all_credit_income_ratios = con.execute(f"""
SELECT
    SK_ID_CURR,
    TARGET,
    AMT_INCOME_TOTAL,
    AMT_CREDIT,
    ROUND(
        AMT_CREDIT / NULLIF(AMT_INCOME_TOTAL, 0),
        6
    ) AS credit_to_income_ratio
FROM read_csv_auto('{file_path}')
""").fetchdf()

all_credit_income_ratios.to_csv(
    "credit_to_income_ratio_report.csv",
    index=False
)

print("\nCREDIT-TO-INCOME RATIO REPORT")
print("Total applicants:", len(all_credit_income_ratios))
print("Report saved successfully!")

# STEP 18: Average Credit-to-Income Ratio by TARGET

average_ratio = con.execute(f"""
SELECT
    TARGET,
    COUNT(*) AS applicant_count,
    ROUND(AVG(credit_to_income_ratio), 6) AS average_ratio
FROM (
    SELECT
        TARGET,
        AMT_CREDIT / NULLIF(AMT_INCOME_TOTAL, 0)
            AS credit_to_income_ratio
    FROM read_csv_auto('{file_path}')
)
GROUP BY TARGET
ORDER BY TARGET
""").fetchdf()

print("\nAVERAGE CREDIT-TO-INCOME RATIO BY TARGET")
print(average_ratio)

# STEP 19: Overall Credit-to-Income Ratio

overall_ratio = con.execute(f"""
SELECT
    ROUND(
        SUM(AMT_CREDIT) / SUM(AMT_INCOME_TOTAL),
        6
    ) AS overall_credit_to_income_ratio
FROM read_csv_auto('{file_path}')
""").fetchdf()

print("\nOVERALL CREDIT-TO-INCOME RATIO")
print(overall_ratio)

# STEP 20: Credit-to-Income Ratio Distribution

ratio_distribution = con.execute(f"""
SELECT
    COUNT(credit_to_income_ratio) AS valid_ratios,
    ROUND(MIN(credit_to_income_ratio), 6) AS minimum_ratio,
    ROUND(QUANTILE_CONT(credit_to_income_ratio, 0.25), 6) AS q1,
    ROUND(MEDIAN(credit_to_income_ratio), 6) AS median_ratio,
    ROUND(QUANTILE_CONT(credit_to_income_ratio, 0.75), 6) AS q3,
    ROUND(MAX(credit_to_income_ratio), 6) AS maximum_ratio
FROM (
    SELECT
        AMT_CREDIT / NULLIF(AMT_INCOME_TOTAL, 0)
        AS credit_to_income_ratio
    FROM read_csv_auto('{file_path}')
)
""").fetchdf()

print("\nCREDIT-TO-INCOME RATIO DISTRIBUTION")
print(ratio_distribution)
# STEP 21: Applicant with Highest Credit-to-Income Ratio

highest_ratio_applicant = con.execute(f"""
SELECT
    SK_ID_CURR,
    TARGET,
    AMT_INCOME_TOTAL,
    AMT_CREDIT,
    ROUND(
        AMT_CREDIT / NULLIF(AMT_INCOME_TOTAL, 0),
        6
    ) AS credit_to_income_ratio
FROM read_csv_auto('{file_path}')
ORDER BY credit_to_income_ratio DESC
LIMIT 1
""").fetchdf()

print("\nHIGHEST CREDIT-TO-INCOME RATIO APPLICANT")
print(highest_ratio_applicant)

# STEP 22: Count Applicants with High Credit-to-Income Ratios

high_ratio_count = con.execute(f"""
SELECT
    COUNT(*) AS applicant_count
FROM read_csv_auto('{file_path}')
WHERE
    AMT_CREDIT / NULLIF(AMT_INCOME_TOTAL, 0) > 10
""").fetchdf()

print("\nAPPLICANTS WITH CREDIT-TO-INCOME RATIO ABOVE 10")
print(high_ratio_count)
# STEP 23: High Ratio Applicants by TARGET

high_ratio_target = con.execute(f"""
SELECT
    TARGET,
    COUNT(*) AS applicant_count
FROM read_csv_auto('{file_path}')
WHERE
    AMT_CREDIT / NULLIF(AMT_INCOME_TOTAL, 0) > 10
GROUP BY TARGET
ORDER BY TARGET
""").fetchdf()

print("\nHIGH RATIO APPLICANTS BY TARGET")
print(high_ratio_target)

# STEP 24: Payment Difficulty Rate by Credit-to-Income Group

risk_rate = con.execute(f"""
SELECT
    CASE
        WHEN AMT_CREDIT / NULLIF(AMT_INCOME_TOTAL, 0) > 10
        THEN 'Above 10'
        ELSE '10 or Below'
    END AS ratio_group,

    COUNT(*) AS total_applicants,

    SUM(CASE WHEN TARGET = 1 THEN 1 ELSE 0 END)
    AS applicants_with_payment_difficulty,

    ROUND(
        100.0 * SUM(CASE WHEN TARGET = 1 THEN 1 ELSE 0 END)
        / COUNT(*),
        2
    ) AS payment_difficulty_rate

FROM read_csv_auto('{file_path}')

GROUP BY ratio_group
ORDER BY ratio_group
""").fetchdf()

print("\nPAYMENT DIFFICULTY RATE BY CREDIT-TO-INCOME GROUP")
print(risk_rate)

# STEP 25: Payment Difficulty Rate by Income Group

income_risk = con.execute(f"""
SELECT
    CASE
        WHEN AMT_INCOME_TOTAL < 100000 THEN 'Below 100K'
        WHEN AMT_INCOME_TOTAL < 200000 THEN '100K-200K'
        WHEN AMT_INCOME_TOTAL < 300000 THEN '200K-300K'
        ELSE '300K and Above'
    END AS income_group,

    COUNT(*) AS total_applicants,

    SUM(CASE WHEN TARGET = 1 THEN 1 ELSE 0 END)
    AS applicants_with_payment_difficulty,

    ROUND(
        100.0 * SUM(CASE WHEN TARGET = 1 THEN 1 ELSE 0 END)
        / COUNT(*),
        2
    ) AS payment_difficulty_rate

FROM read_csv_auto('{file_path}')

GROUP BY income_group
ORDER BY income_group
""").fetchdf()

print("\nPAYMENT DIFFICULTY RATE BY INCOME GROUP")
print(income_risk)

# STEP 26: Payment Difficulty Rate by Income Type

income_type_risk = con.execute(f"""
SELECT
    NAME_INCOME_TYPE AS income_type,

    COUNT(*) AS total_applicants,

    SUM(CASE WHEN TARGET = 1 THEN 1 ELSE 0 END)
    AS applicants_with_payment_difficulty,

    ROUND(
        100.0 * SUM(CASE WHEN TARGET = 1 THEN 1 ELSE 0 END)
        / COUNT(*),
        2
    ) AS payment_difficulty_rate

FROM read_csv_auto('{file_path}')

GROUP BY NAME_INCOME_TYPE
ORDER BY payment_difficulty_rate DESC
""").fetchdf()

print("\nPAYMENT DIFFICULTY RATE BY INCOME TYPE")
print(income_type_risk)

# STEP 27: Payment Difficulty Rate by Education Level

education_risk = con.execute(f"""
SELECT
    NAME_EDUCATION_TYPE AS education_level,

    COUNT(*) AS total_applicants,

    SUM(CASE WHEN TARGET = 1 THEN 1 ELSE 0 END)
    AS applicants_with_payment_difficulty,

    ROUND(
        100.0 * SUM(CASE WHEN TARGET = 1 THEN 1 ELSE 0 END)
        / COUNT(*),
        2
    ) AS payment_difficulty_rate

FROM read_csv_auto('{file_path}')

GROUP BY NAME_EDUCATION_TYPE
ORDER BY payment_difficulty_rate DESC
""").fetchdf()

print("\\nPAYMENT DIFFICULTY RATE BY EDUCATION LEVEL")
print(education_risk)

# STEP 28: Inspect Occupation Categories

occupation_summary = con.execute(f"""
SELECT
    OCCUPATION_TYPE,
    COUNT(*) AS applicant_count
FROM read_csv_auto('{file_path}')
GROUP BY OCCUPATION_TYPE
ORDER BY applicant_count DESC
""").fetchdf()

print("\nOCCUPATION TYPE DISTRIBUTION")
print(occupation_summary)

# STEP 29: Payment Difficulty Rate by Occupation

occupation_risk = con.execute(f"""
SELECT
    COALESCE(OCCUPATION_TYPE, 'Unknown') AS occupation,

    COUNT(*) AS total_applicants,

    SUM(CASE WHEN TARGET = 1 THEN 1 ELSE 0 END)
    AS applicants_with_payment_difficulty,

    ROUND(
        100.0 * SUM(CASE WHEN TARGET = 1 THEN 1 ELSE 0 END)
        / COUNT(*),
        2
    ) AS payment_difficulty_rate

FROM read_csv_auto('{file_path}')

GROUP BY OCCUPATION_TYPE
ORDER BY payment_difficulty_rate DESC
""").fetchdf()

print("\nPAYMENT DIFFICULTY RATE BY OCCUPATION")
print(occupation_risk)

# STEP 30: Organization Type Distribution

organization_summary = con.execute(f"""
SELECT
    ORGANIZATION_TYPE,
    COUNT(*) AS applicant_count

FROM read_csv_auto('{file_path}')

GROUP BY ORGANIZATION_TYPE
ORDER BY applicant_count DESC
""").fetchdf()

print("\nORGANIZATION TYPE DISTRIBUTION")
print(organization_summary)

# STEP 31: Payment Difficulty Rate by Organization Type

organization_risk = con.execute(f"""
SELECT
    ORGANIZATION_TYPE AS organization_type,

    COUNT(*) AS total_applicants,

    SUM(CASE WHEN TARGET = 1 THEN 1 ELSE 0 END)
    AS applicants_with_payment_difficulty,

    ROUND(
        100.0 * SUM(CASE WHEN TARGET = 1 THEN 1 ELSE 0 END)
        / COUNT(*),
        2
    ) AS payment_difficulty_rate

FROM read_csv_auto('{file_path}')

GROUP BY ORGANIZATION_TYPE
ORDER BY payment_difficulty_rate DESC
""").fetchdf()

print("\nPAYMENT DIFFICULTY RATE BY ORGANIZATION TYPE")
print(organization_risk)

# STEP 32: Employment Duration Distribution

employment_distribution = con.execute(f"""
SELECT
    CASE
        WHEN DAYS_EMPLOYED = 365243 THEN 'Special value (365243)'
        WHEN DAYS_EMPLOYED IS NULL THEN 'NULL'
        WHEN DAYS_EMPLOYED < 0 THEN 'Negative values'
        ELSE 'Other values'
    END AS employment_category,

    COUNT(*) AS applicant_count

FROM read_csv_auto('{file_path}')

GROUP BY employment_category
ORDER BY applicant_count DESC
""").fetchdf()

print("\nEMPLOYMENT DURATION DISTRIBUTION")
print(employment_distribution)

# STEP 33: Inspect Other Employment Duration Values

other_values = con.execute(f"""
SELECT
    SK_ID_CURR,
    TARGET,
    DAYS_EMPLOYED
FROM read_csv_auto('{file_path}')
WHERE
    DAYS_EMPLOYED <> 365243
    AND DAYS_EMPLOYED >= 0
""").fetchdf()

print("\nOTHER EMPLOYMENT DURATION VALUES")
print(other_values)

# STEP 34: Employment Duration Groups

employment_groups = con.execute(f"""
SELECT
    CASE
        WHEN DAYS_EMPLOYED = 365243
            THEN 'Special value'

        WHEN DAYS_EMPLOYED >= -365
            THEN 'Less than 1 year'

        WHEN DAYS_EMPLOYED >= -1095
            THEN '1-3 years'

        WHEN DAYS_EMPLOYED >= -1825
            THEN '3-5 years'

        ELSE 'More than 5 years'
    END AS employment_group,

    COUNT(*) AS applicant_count

FROM read_csv_auto('{file_path}')

GROUP BY employment_group
ORDER BY applicant_count DESC
""").fetchdf()

print("\nEMPLOYMENT DURATION GROUPS")
print(employment_groups)

# STEP 35: Payment Difficulty Rate by Employment Duration

employment_risk = con.execute(f"""
SELECT
    CASE
        WHEN DAYS_EMPLOYED = 365243
            THEN 'Special value'
        WHEN DAYS_EMPLOYED >= -365
            THEN 'Less than 1 year'
        WHEN DAYS_EMPLOYED >= -1095
            THEN '1-3 years'
        WHEN DAYS_EMPLOYED >= -1825
            THEN '3-5 years'
        ELSE 'More than 5 years'
    END AS employment_group,

    COUNT(*) AS total_applicants,

    SUM(CASE WHEN TARGET = 1 THEN 1 ELSE 0 END)
        AS applicants_with_payment_difficulty,

    ROUND(
        100.0 * SUM(CASE WHEN TARGET = 1 THEN 1 ELSE 0 END)
        / COUNT(*),
        2
    ) AS payment_difficulty_rate

FROM read_csv_auto('{file_path}')

GROUP BY employment_group
ORDER BY payment_difficulty_rate DESC
""").fetchdf()

print("\nPAYMENT DIFFICULTY RATE BY EMPLOYMENT DURATION")
print(employment_risk)

# STEP 36: Family Size Distribution

family_distribution = con.execute(f"""
SELECT
    CNT_FAM_MEMBERS,
    COUNT(*) AS applicant_count
FROM read_csv_auto('{file_path}')
GROUP BY CNT_FAM_MEMBERS
ORDER BY CNT_FAM_MEMBERS
""").fetchdf()

print("\nFAMILY SIZE DISTRIBUTION")
print(family_distribution)

# STEP 37: Payment Difficulty Rate by Family Size

family_risk = con.execute(f"""
SELECT
    CNT_FAM_MEMBERS AS family_size,

    COUNT(*) AS total_applicants,

    SUM(CASE WHEN TARGET = 1 THEN 1 ELSE 0 END)
        AS applicants_with_payment_difficulty,

    ROUND(
        100.0 * SUM(CASE WHEN TARGET = 1 THEN 1 ELSE 0 END)
        / COUNT(*),
        2
    ) AS payment_difficulty_rate

FROM read_csv_auto('{file_path}')

WHERE CNT_FAM_MEMBERS IS NOT NULL

GROUP BY family_size
ORDER BY family_size
""").fetchdf()

print("\nPAYMENT DIFFICULTY RATE BY FAMILY SIZE")
print(family_risk)

# STEP 38: Payment Difficulty by Family Size Groups

family_group_risk = con.execute(f"""
SELECT
    CASE
        WHEN CNT_FAM_MEMBERS BETWEEN 1 AND 2
            THEN '1-2 members'
        WHEN CNT_FAM_MEMBERS BETWEEN 3 AND 4
            THEN '3-4 members'
        WHEN CNT_FAM_MEMBERS >= 5
            THEN '5 or more members'
    END AS family_group,

    COUNT(*) AS total_applicants,

    SUM(CASE WHEN TARGET = 1 THEN 1 ELSE 0 END)
        AS applicants_with_payment_difficulty,

    ROUND(
        100.0 * SUM(CASE WHEN TARGET = 1 THEN 1 ELSE 0 END)
        / COUNT(*),
        2
    ) AS payment_difficulty_rate

FROM read_csv_auto('{file_path}')

WHERE CNT_FAM_MEMBERS IS NOT NULL

GROUP BY family_group
ORDER BY payment_difficulty_rate DESC
""").fetchdf()

print("\nPAYMENT DIFFICULTY BY FAMILY SIZE GROUPS")
print(family_group_risk)


# STEP 39: Family Size Group Distribution

family_group_distribution = con.execute(f"""
SELECT
    CASE
        WHEN CNT_FAM_MEMBERS BETWEEN 1 AND 2
            THEN '1-2 members'
        WHEN CNT_FAM_MEMBERS BETWEEN 3 AND 4
            THEN '3-4 members'
        WHEN CNT_FAM_MEMBERS >= 5
            THEN '5 or more members'
    END AS family_group,

    COUNT(*) AS applicant_count

FROM read_csv_auto('{file_path}')

WHERE CNT_FAM_MEMBERS IS NOT NULL

GROUP BY family_group
ORDER BY applicant_count DESC
""").fetchdf()

print("\nFAMILY SIZE GROUP DISTRIBUTION")
print(family_group_distribution)

# STEP 40: Payment Difficulty by Family Status

family_status_risk = con.execute(f"""
SELECT
    NAME_FAMILY_STATUS AS family_status,

    COUNT(*) AS total_applicants,

    SUM(CASE WHEN TARGET = 1 THEN 1 ELSE 0 END)
        AS applicants_with_payment_difficulty,

    ROUND(
        100.0 * SUM(CASE WHEN TARGET = 1 THEN 1 ELSE 0 END)
        / COUNT(*),
        2
    ) AS payment_difficulty_rate

FROM read_csv_auto('{file_path}')

GROUP BY NAME_FAMILY_STATUS
ORDER BY payment_difficulty_rate DESC
""").fetchdf()

print("\nPAYMENT DIFFICULTY BY FAMILY STATUS")
print(family_status_risk)

# STEP 41: Family Status Distribution

family_status_distribution = con.execute(f"""
SELECT
    NAME_FAMILY_STATUS AS family_status,
    COUNT(*) AS applicant_count

FROM read_csv_auto('{file_path}')

GROUP BY NAME_FAMILY_STATUS
ORDER BY applicant_count DESC
""").fetchdf()

print("\nFAMILY STATUS DISTRIBUTION")
print(family_status_distribution)

# STEP 42: Payment Difficulty by Housing Type

housing_risk = con.execute(f"""
SELECT
    NAME_HOUSING_TYPE AS housing_type,

    COUNT(*) AS total_applicants,

    SUM(CASE WHEN TARGET = 1 THEN 1 ELSE 0 END)
        AS applicants_with_payment_difficulty,

    ROUND(
        100.0 * SUM(CASE WHEN TARGET = 1 THEN 1 ELSE 0 END)
        / COUNT(*),
        2
    ) AS payment_difficulty_rate

FROM read_csv_auto('{file_path}')

GROUP BY NAME_HOUSING_TYPE
ORDER BY payment_difficulty_rate DESC
""").fetchdf()

print("\nPAYMENT DIFFICULTY BY HOUSING TYPE")
print(housing_risk)

# STEP 43: Housing Type Distribution

housing_distribution = con.execute(f"""
SELECT
    NAME_HOUSING_TYPE AS housing_type,
    COUNT(*) AS applicant_count

FROM read_csv_auto('{file_path}')

GROUP BY NAME_HOUSING_TYPE
ORDER BY applicant_count DESC
""").fetchdf()

print("\nHOUSING TYPE DISTRIBUTION")
print(housing_distribution)

# STEP 44: Age Group Distribution

age_distribution = con.execute(f"""
SELECT
    CASE
        WHEN ABS(DAYS_BIRTH) / 365.25 < 25
            THEN 'Below 25'
        WHEN ABS(DAYS_BIRTH) / 365.25 < 35
            THEN '25-34'
        WHEN ABS(DAYS_BIRTH) / 365.25 < 45
            THEN '35-44'
        WHEN ABS(DAYS_BIRTH) / 365.25 < 55
            THEN '45-54'
        ELSE '55 and above'
    END AS age_group,

    COUNT(*) AS applicant_count

FROM read_csv_auto('{file_path}')

GROUP BY age_group
ORDER BY applicant_count DESC
""").fetchdf()

print("\nAGE GROUP DISTRIBUTION")
print(age_distribution)

# STEP 45: Payment Difficulty by Age Group

age_risk = con.execute(f"""
SELECT
    CASE
        WHEN ABS(DAYS_BIRTH) / 365.25 < 25
            THEN 'Below 25'
        WHEN ABS(DAYS_BIRTH) / 365.25 < 35
            THEN '25-34'
        WHEN ABS(DAYS_BIRTH) / 365.25 < 45
            THEN '35-44'
        WHEN ABS(DAYS_BIRTH) / 365.25 < 55
            THEN '45-54'
        ELSE '55 and above'
    END AS age_group,

    COUNT(*) AS total_applicants,

    SUM(CASE WHEN TARGET = 1 THEN 1 ELSE 0 END)
        AS applicants_with_payment_difficulty,

    ROUND(
        100.0 * SUM(CASE WHEN TARGET = 1 THEN 1 ELSE 0 END)
        / COUNT(*),
        2
    ) AS payment_difficulty_rate

FROM read_csv_auto('{file_path}')

GROUP BY age_group
ORDER BY payment_difficulty_rate DESC
""").fetchdf()

print("\nPAYMENT DIFFICULTY BY AGE GROUP")
print(age_risk)

# STEP 46: Average Age by Payment Difficulty

average_age = con.execute(f"""
SELECT
    TARGET,

    COUNT(*) AS applicant_count,

    ROUND(AVG(ABS(DAYS_BIRTH) / 365.25), 2)
        AS average_age,

    ROUND(MEDIAN(ABS(DAYS_BIRTH) / 365.25), 2)
        AS median_age

FROM read_csv_auto('{file_path}')

GROUP BY TARGET
ORDER BY TARGET
""").fetchdf()

print("\nAVERAGE AGE BY TARGET")
print(average_age)

# STEP 47: Payment Difficulty by Gender

gender_risk = con.execute(f"""
SELECT
    CODE_GENDER AS gender,

    COUNT(*) AS total_applicants,

    SUM(CASE WHEN TARGET = 1 THEN 1 ELSE 0 END)
        AS applicants_with_payment_difficulty,

    ROUND(
        100.0 * SUM(CASE WHEN TARGET = 1 THEN 1 ELSE 0 END)
        / COUNT(*),
        2
    ) AS payment_difficulty_rate

FROM read_csv_auto('{file_path}')

GROUP BY CODE_GENDER
ORDER BY payment_difficulty_rate DESC
""").fetchdf()

print("\nPAYMENT DIFFICULTY BY GENDER")
print(gender_risk)


# STEP 48: Gender Distribution

gender_distribution = con.execute(f"""
SELECT
    CODE_GENDER AS gender,
    COUNT(*) AS applicant_count

FROM read_csv_auto('{file_path}')

GROUP BY CODE_GENDER
ORDER BY applicant_count DESC
""").fetchdf()

print("\nGENDER DISTRIBUTION")
print(gender_distribution)

# STEP 49: Payment Difficulty by Car Ownership

car_ownership_risk = con.execute(f"""
SELECT
    FLAG_OWN_CAR AS car_ownership,

    COUNT(*) AS total_applicants,

    SUM(CASE WHEN TARGET = 1 THEN 1 ELSE 0 END)
        AS applicants_with_payment_difficulty,

    ROUND(
        100.0 * SUM(CASE WHEN TARGET = 1 THEN 1 ELSE 0 END)
        / COUNT(*),
        2
    ) AS payment_difficulty_rate

FROM read_csv_auto('{file_path}')

GROUP BY FLAG_OWN_CAR
ORDER BY payment_difficulty_rate DESC
""").fetchdf()

print("\nPAYMENT DIFFICULTY BY CAR OWNERSHIP")
print(car_ownership_risk)


# STEP 50: Car Ownership Distribution

car_distribution = con.execute(f"""
SELECT
    FLAG_OWN_CAR AS car_ownership,
    COUNT(*) AS applicant_count

FROM read_csv_auto('{file_path}')

GROUP BY FLAG_OWN_CAR
ORDER BY applicant_count DESC
""").fetchdf()

print("\nCAR OWNERSHIP DISTRIBUTION")
print(car_distribution)

# STEP 51: Payment Difficulty by Property Ownership

property_risk = con.execute(f"""
SELECT
    FLAG_OWN_REALTY AS property_ownership,

    COUNT(*) AS total_applicants,

    SUM(CASE WHEN TARGET = 1 THEN 1 ELSE 0 END)
        AS applicants_with_payment_difficulty,

    ROUND(
        100.0 * SUM(CASE WHEN TARGET = 1 THEN 1 ELSE 0 END)
        / COUNT(*),
        2
    ) AS payment_difficulty_rate

FROM read_csv_auto('{file_path}')

GROUP BY FLAG_OWN_REALTY
ORDER BY payment_difficulty_rate DESC
""").fetchdf()

print("\\nPAYMENT DIFFICULTY BY PROPERTY OWNERSHIP")
print(property_risk)

# STEP 52: Property Ownership Distribution

property_distribution = con.execute(f"""
SELECT
    FLAG_OWN_REALTY AS property_ownership,
    COUNT(*) AS applicant_count

FROM read_csv_auto('{file_path}')

GROUP BY FLAG_OWN_REALTY
ORDER BY applicant_count DESC
""").fetchdf()

print("\nPROPERTY OWNERSHIP DISTRIBUTION")
print(property_distribution)

# STEP 53: Payment Difficulty by Number of Children

children_risk = con.execute(f"""
SELECT
    CNT_CHILDREN AS number_of_children,

    COUNT(*) AS total_applicants,

    SUM(CASE WHEN TARGET = 1 THEN 1 ELSE 0 END)
        AS applicants_with_payment_difficulty,

    ROUND(
        100.0 * SUM(CASE WHEN TARGET = 1 THEN 1 ELSE 0 END)
        / COUNT(*),
        2
    ) AS payment_difficulty_rate

FROM read_csv_auto('{file_path}')

GROUP BY CNT_CHILDREN
ORDER BY number_of_children
""").fetchdf()

print("\nPAYMENT DIFFICULTY BY NUMBER OF CHILDREN")
print(children_risk)

# STEP 54: Distribution of Number of Children

children_distribution = con.execute(f"""
SELECT
    CNT_CHILDREN AS number_of_children,

    COUNT(*) AS applicant_count,

    ROUND(
        100.0 * COUNT(*) / SUM(COUNT(*)) OVER (),
        2
    ) AS applicant_percentage

FROM read_csv_auto('{file_path}')

GROUP BY CNT_CHILDREN
ORDER BY number_of_children
""").fetchdf()

print("\nDISTRIBUTION OF NUMBER OF CHILDREN")
print(children_distribution)

# STEP 55: Payment Difficulty by Contract Type

contract_risk = con.execute(f"""
SELECT
    NAME_CONTRACT_TYPE AS contract_type,

    COUNT(*) AS total_applicants,

    SUM(CASE WHEN TARGET = 1 THEN 1 ELSE 0 END)
        AS applicants_with_payment_difficulty,

    ROUND(
        100.0 * SUM(CASE WHEN TARGET = 1 THEN 1 ELSE 0 END)
        / COUNT(*),
        2
    ) AS payment_difficulty_rate

FROM read_csv_auto('{file_path}')

GROUP BY NAME_CONTRACT_TYPE
ORDER BY payment_difficulty_rate DESC
""").fetchdf()

print("\nPAYMENT DIFFICULTY BY CONTRACT TYPE")
print(contract_risk)

# STEP 56: Distribution of Contract Types

contract_distribution = con.execute(f"""
SELECT
    NAME_CONTRACT_TYPE AS contract_type,

    COUNT(*) AS applicant_count,

    ROUND(
        100.0 * COUNT(*) / SUM(COUNT(*)) OVER (),
        2
    ) AS applicant_percentage

FROM read_csv_auto('{file_path}')

GROUP BY NAME_CONTRACT_TYPE
ORDER BY applicant_count DESC
""").fetchdf()

print("\nDISTRIBUTION OF CONTRACT TYPES")
print(contract_distribution)

# STEP 57: Payment Difficulty by Gender and Contract Type

gender_contract_risk = con.execute(f"""
SELECT
    CODE_GENDER AS gender,

    NAME_CONTRACT_TYPE AS contract_type,

    COUNT(*) AS total_applicants,

    SUM(CASE WHEN TARGET = 1 THEN 1 ELSE 0 END)
        AS applicants_with_payment_difficulty,

    ROUND(
        100.0 * SUM(CASE WHEN TARGET = 1 THEN 1 ELSE 0 END)
        / COUNT(*),
        2
    ) AS payment_difficulty_rate

FROM read_csv_auto('{file_path}')

GROUP BY CODE_GENDER, NAME_CONTRACT_TYPE
ORDER BY gender, contract_type
""").fetchdf()

print("\nPAYMENT DIFFICULTY BY GENDER AND CONTRACT TYPE")
print(gender_contract_risk)

# STEP 58: Payment Difficulty by Contract Type and Income Group

contract_income_risk = con.execute(f"""
SELECT
    NAME_CONTRACT_TYPE AS contract_type,

    CASE
        WHEN AMT_INCOME_TOTAL < 100000 THEN 'Below 100K'
        WHEN AMT_INCOME_TOTAL < 200000 THEN '100K-200K'
        WHEN AMT_INCOME_TOTAL < 300000 THEN '200K-300K'
        ELSE '300K and Above'
    END AS income_group,

    COUNT(*) AS total_applicants,

    SUM(CASE WHEN TARGET = 1 THEN 1 ELSE 0 END)
        AS applicants_with_payment_difficulty,

    ROUND(
        100.0 * SUM(CASE WHEN TARGET = 1 THEN 1 ELSE 0 END)
        / COUNT(*),
        2
    ) AS payment_difficulty_rate

FROM read_csv_auto('{file_path}')

GROUP BY
    NAME_CONTRACT_TYPE,
    income_group

ORDER BY
    contract_type,
    income_group
""").fetchdf()

print("\nPAYMENT DIFFICULTY BY CONTRACT TYPE AND INCOME GROUP")
print(contract_income_risk.to_string(index=False))


# STEP 59: Payment Difficulty Rate Gap by Income Group

contract_risk_comparison = con.execute(f"""
SELECT
    CASE
        WHEN AMT_INCOME_TOTAL < 100000 THEN 'Below 100K'
        WHEN AMT_INCOME_TOTAL < 200000 THEN '100K-200K'
        WHEN AMT_INCOME_TOTAL < 300000 THEN '200K-300K'
        ELSE '300K and Above'
    END AS income_group,

    ROUND(
        100.0 * SUM(
            CASE
                WHEN NAME_CONTRACT_TYPE = 'Cash loans'
                AND TARGET = 1 THEN 1 ELSE 0
            END
        )
        /
        SUM(
            CASE
                WHEN NAME_CONTRACT_TYPE = 'Cash loans' THEN 1 ELSE 0
            END
        ), 2
    ) AS cash_loan_rate,

    ROUND(
        100.0 * SUM(
            CASE
                WHEN NAME_CONTRACT_TYPE = 'Revolving loans'
                AND TARGET = 1 THEN 1 ELSE 0
            END
        )
        /
        SUM(
            CASE
                WHEN NAME_CONTRACT_TYPE = 'Revolving loans' THEN 1 ELSE 0
            END
        ), 2
    ) AS revolving_loan_rate

FROM read_csv_auto('{file_path}')

GROUP BY income_group

ORDER BY
    CASE income_group
        WHEN 'Below 100K' THEN 1
        WHEN '100K-200K' THEN 2
        WHEN '200K-300K' THEN 3
        ELSE 4
    END
""").fetchdf()

contract_risk_comparison["rate_gap"] = (
    contract_risk_comparison["cash_loan_rate"]
    - contract_risk_comparison["revolving_loan_rate"]
)

print("\nPAYMENT DIFFICULTY RATE GAP BY INCOME GROUP")
print(contract_risk_comparison.to_string(index=False))


# STEP 60: Payment Difficulty by Income Group and Education Level

income_education_risk = con.execute(f"""
SELECT
    CASE
        WHEN AMT_INCOME_TOTAL < 100000 THEN 'Below 100K'
        WHEN AMT_INCOME_TOTAL < 200000 THEN '100K-200K'
        WHEN AMT_INCOME_TOTAL < 300000 THEN '200K-300K'
        ELSE '300K and Above'
    END AS income_group,

    NAME_EDUCATION_TYPE AS education_level,

    COUNT(*) AS total_applicants,

    SUM(CASE WHEN TARGET = 1 THEN 1 ELSE 0 END)
        AS applicants_with_payment_difficulty,

    ROUND(
        100.0 * SUM(CASE WHEN TARGET = 1 THEN 1 ELSE 0 END)
        / COUNT(*),
        2
    ) AS payment_difficulty_rate

FROM read_csv_auto('{file_path}')

GROUP BY
    income_group,
    education_level

ORDER BY
    income_group,
    payment_difficulty_rate DESC
""").fetchdf()

print("\nPAYMENT DIFFICULTY BY INCOME GROUP AND EDUCATION LEVEL")
print(income_education_risk.to_string(index=False))


# STEP 61: Payment Difficulty by Age Group and Education Level

age_education_risk = con.execute(f"""
SELECT
    CASE
        WHEN ABS(DAYS_BIRTH) / 365.25 < 25 THEN 'Below 25'
        WHEN ABS(DAYS_BIRTH) / 365.25 < 35 THEN '25-34'
        WHEN ABS(DAYS_BIRTH) / 365.25 < 45 THEN '35-44'
        WHEN ABS(DAYS_BIRTH) / 365.25 < 55 THEN '45-54'
        ELSE '55 and Above'
    END AS age_group,

    NAME_EDUCATION_TYPE AS education_level,

    COUNT(*) AS total_applicants,

    SUM(CASE WHEN TARGET = 1 THEN 1 ELSE 0 END)
        AS applicants_with_payment_difficulty,

    ROUND(
        100.0 * SUM(CASE WHEN TARGET = 1 THEN 1 ELSE 0 END)
        / COUNT(*),
        2
    ) AS payment_difficulty_rate

FROM read_csv_auto('{file_path}')

GROUP BY
    age_group,
    education_level

ORDER BY
    age_group,
    payment_difficulty_rate DESC
""").fetchdf()

print("\nPAYMENT DIFFICULTY BY AGE GROUP AND EDUCATION LEVEL")
print(age_education_risk.to_string(index=False))


# STEP 62: Payment Difficulty by Age Group and Contract Type

age_contract_risk = con.execute(f"""
SELECT
    CASE
        WHEN ABS(DAYS_BIRTH) / 365.25 < 25 THEN 'Below 25'
        WHEN ABS(DAYS_BIRTH) / 365.25 < 35 THEN '25-34'
        WHEN ABS(DAYS_BIRTH) / 365.25 < 45 THEN '35-44'
        WHEN ABS(DAYS_BIRTH) / 365.25 < 55 THEN '45-54'
        ELSE '55 and Above'
    END AS age_group,

    NAME_CONTRACT_TYPE AS contract_type,

    COUNT(*) AS total_applicants,

    SUM(CASE WHEN TARGET = 1 THEN 1 ELSE 0 END)
        AS applicants_with_payment_difficulty,

    ROUND(
        100.0 * SUM(CASE WHEN TARGET = 1 THEN 1 ELSE 0 END)
        / COUNT(*),
        2
    ) AS payment_difficulty_rate

FROM read_csv_auto('{file_path}')

GROUP BY
    age_group,
    contract_type

ORDER BY
    age_group,
    contract_type
""").fetchdf()

print("\nPAYMENT DIFFICULTY BY AGE GROUP AND CONTRACT TYPE")
print(age_contract_risk.to_string(index=False))

# STEP 63: Payment Difficulty Rate Gap by Age Group

age_contract_comparison = con.execute(f"""
SELECT
    CASE
        WHEN ABS(DAYS_BIRTH) / 365.25 < 25 THEN 'Below 25'
        WHEN ABS(DAYS_BIRTH) / 365.25 < 35 THEN '25-34'
        WHEN ABS(DAYS_BIRTH) / 365.25 < 45 THEN '35-44'
        WHEN ABS(DAYS_BIRTH) / 365.25 < 55 THEN '45-54'
        ELSE '55 and Above'
    END AS age_group,

    ROUND(
        100.0 * SUM(
            CASE WHEN NAME_CONTRACT_TYPE = 'Cash loans'
            AND TARGET = 1 THEN 1 ELSE 0 END
        )
        /
        SUM(
            CASE WHEN NAME_CONTRACT_TYPE = 'Cash loans'
            THEN 1 ELSE 0 END
        ), 2
    ) AS cash_loan_rate,

    ROUND(
        100.0 * SUM(
            CASE WHEN NAME_CONTRACT_TYPE = 'Revolving loans'
            AND TARGET = 1 THEN 1 ELSE 0 END
        )
        /
        SUM(
            CASE WHEN NAME_CONTRACT_TYPE = 'Revolving loans'
            THEN 1 ELSE 0 END
        ), 2
    ) AS revolving_loan_rate

FROM read_csv_auto('{file_path}')

GROUP BY age_group

""").fetchdf()

age_contract_comparison["rate_gap"] = (
    age_contract_comparison["cash_loan_rate"]
    - age_contract_comparison["revolving_loan_rate"]
)

print("\nPAYMENT DIFFICULTY RATE GAP BY AGE GROUP")
print(age_contract_comparison.to_string(index=False))

# STEP 64: Payment Difficulty by Employment Duration and Age Group

employment_age_risk = con.execute(f"""
SELECT
    CASE
        WHEN ABS(DAYS_BIRTH) / 365.25 < 25 THEN 'Below 25'
        WHEN ABS(DAYS_BIRTH) / 365.25 < 35 THEN '25-34'
        WHEN ABS(DAYS_BIRTH) / 365.25 < 45 THEN '35-44'
        WHEN ABS(DAYS_BIRTH) / 365.25 < 55 THEN '45-54'
        ELSE '55 and Above'
    END AS age_group,

    CASE
        WHEN DAYS_EMPLOYED = 365243 THEN 'Special value'
        WHEN DAYS_EMPLOYED >= -365 THEN 'Less than 1 year'
        WHEN DAYS_EMPLOYED >= -1095 THEN '1-3 years'
        WHEN DAYS_EMPLOYED >= -1825 THEN '3-5 years'
        ELSE 'More than 5 years'
    END AS employment_group,

    COUNT(*) AS total_applicants,

    SUM(CASE WHEN TARGET = 1 THEN 1 ELSE 0 END)
        AS applicants_with_payment_difficulty,

    ROUND(
        100.0 * SUM(CASE WHEN TARGET = 1 THEN 1 ELSE 0 END)
        / COUNT(*),
        2
    ) AS payment_difficulty_rate

FROM read_csv_auto('{file_path}')

GROUP BY
    age_group,
    employment_group

ORDER BY
    age_group,
    employment_group
""").fetchdf()

print("\nPAYMENT DIFFICULTY BY EMPLOYMENT DURATION AND AGE GROUP")
print(employment_age_risk.to_string(index=False))

# STEP 65: Payment Difficulty by Income Group and Employment Duration

income_employment_risk = con.execute(f"""
SELECT
    CASE
        WHEN AMT_INCOME_TOTAL < 100000 THEN 'Below 100K'
        WHEN AMT_INCOME_TOTAL < 200000 THEN '100K-200K'
        WHEN AMT_INCOME_TOTAL < 300000 THEN '200K-300K'
        ELSE '300K and Above'
    END AS income_group,

    CASE
        WHEN DAYS_EMPLOYED = 365243 THEN 'Special value'
        WHEN DAYS_EMPLOYED >= -365 THEN 'Less than 1 year'
        WHEN DAYS_EMPLOYED >= -1095 THEN '1-3 years'
        WHEN DAYS_EMPLOYED >= -1825 THEN '3-5 years'
        ELSE 'More than 5 years'
    END AS employment_group,

    COUNT(*) AS total_applicants,

    SUM(CASE WHEN TARGET = 1 THEN 1 ELSE 0 END)
        AS applicants_with_payment_difficulty,

    ROUND(
        100.0 * SUM(CASE WHEN TARGET = 1 THEN 1 ELSE 0 END)
        / COUNT(*),
        2
    ) AS payment_difficulty_rate

FROM read_csv_auto('{file_path}')

GROUP BY
    income_group,
    employment_group

ORDER BY
    income_group,
    employment_group
""").fetchdf()

print("\nPAYMENT DIFFICULTY BY INCOME GROUP AND EMPLOYMENT DURATION")
print(income_employment_risk.to_string(index=False))

# STEP 66: Payment Difficulty by Income, Employment and Contract Type

income_employment_contract = con.execute(f"""
SELECT
    CASE
        WHEN AMT_INCOME_TOTAL < 100000 THEN 'Below 100K'
        WHEN AMT_INCOME_TOTAL < 200000 THEN '100K-200K'
        WHEN AMT_INCOME_TOTAL < 300000 THEN '200K-300K'
        ELSE '300K and Above'
    END AS income_group,

    CASE
        WHEN DAYS_EMPLOYED = 365243 THEN 'Special value'
        WHEN DAYS_EMPLOYED >= -365 THEN 'Less than 1 year'
        WHEN DAYS_EMPLOYED >= -1095 THEN '1-3 years'
        WHEN DAYS_EMPLOYED >= -1825 THEN '3-5 years'
        ELSE 'More than 5 years'
    END AS employment_group,

    NAME_CONTRACT_TYPE AS contract_type,

    COUNT(*) AS total_applicants,

    SUM(CASE WHEN TARGET = 1 THEN 1 ELSE 0 END)
        AS applicants_with_payment_difficulty,

    ROUND(
        100.0 * SUM(CASE WHEN TARGET = 1 THEN 1 ELSE 0 END)
        / COUNT(*),
        2
    ) AS payment_difficulty_rate

FROM read_csv_auto('{file_path}')

GROUP BY
    income_group,
    employment_group,
    contract_type

ORDER BY
    income_group,
    employment_group,
    contract_type
""").fetchdf()

print("\nPAYMENT DIFFICULTY BY INCOME, EMPLOYMENT AND CONTRACT TYPE")
print(income_employment_contract.to_string(index=False))


# STEP 67: Applicant Count by Income, Employment and Contract Type

group_size_analysis = con.execute(f"""
SELECT
    CASE
        WHEN AMT_INCOME_TOTAL < 100000 THEN 'Below 100K'
        WHEN AMT_INCOME_TOTAL < 200000 THEN '100K-200K'
        WHEN AMT_INCOME_TOTAL < 300000 THEN '200K-300K'
        ELSE '300K and Above'
    END AS income_group,

    CASE
        WHEN DAYS_EMPLOYED = 365243 THEN 'Special value'
        WHEN DAYS_EMPLOYED >= -365 THEN 'Less than 1 year'
        WHEN DAYS_EMPLOYED >= -1095 THEN '1-3 years'
        WHEN DAYS_EMPLOYED >= -1825 THEN '3-5 years'
        ELSE 'More than 5 years'
    END AS employment_group,

    NAME_CONTRACT_TYPE AS contract_type,

    COUNT(*) AS total_applicants

FROM read_csv_auto('{file_path}')

GROUP BY
    income_group,
    employment_group,
    contract_type

ORDER BY
    total_applicants ASC
""").fetchdf()

print("\nAPPLICANT COUNT BY INCOME, EMPLOYMENT AND CONTRACT TYPE")
print(group_size_analysis.to_string(index=False))

# STEP 68: Overall Analysis by Income Group

income_group_summary = con.execute(f"""
    SELECT
        CASE
            WHEN AMT_INCOME_TOTAL < 100000 THEN 'Below 100K'
            WHEN AMT_INCOME_TOTAL < 200000 THEN '100K-200K'
            WHEN AMT_INCOME_TOTAL < 300000 THEN '200K-300K'
            ELSE '300K and Above'
        END AS income_group,

        COUNT(*) AS total_applicants,

        SUM(CASE WHEN TARGET = 1 THEN 1 ELSE 0 END)
            AS applicants_with_payment_difficulty,

        ROUND(
            100.0 * SUM(CASE WHEN TARGET = 1 THEN 1 ELSE 0 END)
            / COUNT(*), 2
        ) AS payment_difficulty_rate

    FROM read_csv_auto('{file_path}')

    GROUP BY income_group
    ORDER BY total_applicants DESC
""").fetchdf()

print("\nOVERALL ANALYSIS BY INCOME GROUP")
print(income_group_summary.to_string(index=False))

# STEP 69: Average vs Median Income by TARGET

income_comparison = con.execute(f"""
    SELECT
        TARGET,
        COUNT(*) AS total_applicants,

        ROUND(AVG(AMT_INCOME_TOTAL), 2)
            AS average_income,

        ROUND(MEDIAN(AMT_INCOME_TOTAL), 2)
            AS median_income

    FROM read_csv_auto('{file_path}')

    GROUP BY TARGET
    ORDER BY TARGET
""").fetchdf()

print("\nAVERAGE VS MEDIAN INCOME BY PAYMENT DIFFICULTY")
print(income_comparison.to_string(index=False))

# STEP 70: Payment Difficulty by Credit-to-Income Ratio Groups

credit_ratio_analysis = con.execute(f"""
    SELECT
        CASE
            WHEN AMT_CREDIT / NULLIF(AMT_INCOME_TOTAL, 0) <= 2
                THEN '0-2'
            WHEN AMT_CREDIT / NULLIF(AMT_INCOME_TOTAL, 0) <= 4
                THEN '2-4'
            WHEN AMT_CREDIT / NULLIF(AMT_INCOME_TOTAL, 0) <= 6
                THEN '4-6'
            ELSE 'Above 6'
        END AS credit_income_group,

        COUNT(*) AS total_applicants,

        SUM(CASE WHEN TARGET = 1 THEN 1 ELSE 0 END)
            AS applicants_with_payment_difficulty,

        ROUND(
            100.0 * SUM(CASE WHEN TARGET = 1 THEN 1 ELSE 0 END)
            / COUNT(*), 2
        ) AS payment_difficulty_rate

    FROM read_csv_auto('{file_path}')

    WHERE AMT_INCOME_TOTAL > 0

    GROUP BY credit_income_group
    ORDER BY
        CASE credit_income_group
            WHEN '0-2' THEN 1
            WHEN '2-4' THEN 2
            WHEN '4-6' THEN 3
            ELSE 4
        END
""").fetchdf()

print("\nPAYMENT DIFFICULTY BY CREDIT-TO-INCOME RATIO GROUP")
print(credit_ratio_analysis.to_string(index=False))

# STEP 71: Average and Median Credit Amount by TARGET

credit_amount_analysis = con.execute(f"""
    SELECT
        TARGET,
        COUNT(*) AS total_applicants,

        ROUND(AVG(AMT_CREDIT), 2)
            AS average_credit_amount,

        ROUND(MEDIAN(AMT_CREDIT), 2)
            AS median_credit_amount

    FROM read_csv_auto('{file_path}')

    GROUP BY TARGET
    ORDER BY TARGET
""").fetchdf()

print("\nAVERAGE AND MEDIAN CREDIT AMOUNT BY TARGET")
print(credit_amount_analysis.to_string(index=False))



# STEP 72: Average and Median Loan Annuity by TARGET

annuity_analysis = con.execute(f"""
    SELECT
        TARGET,
        COUNT(*) AS total_applicants,

        COUNT(AMT_ANNUITY) AS applicants_with_annuity_value,

        ROUND(AVG(AMT_ANNUITY), 2)
            AS average_annuity,

        ROUND(MEDIAN(AMT_ANNUITY), 2)
            AS median_annuity

    FROM read_csv_auto('{file_path}')

    GROUP BY TARGET
    ORDER BY TARGET
""").fetchdf()

print("\nAVERAGE AND MEDIAN LOAN ANNUITY BY TARGET")
print(annuity_analysis.to_string(index=False))

# ============================================================
# HOME CREDIT DEFAULT RISK PROJECT
# APPLICATION TRAIN ANALYSIS
# STEPS 73, 74 AND 75
# ============================================================


# STEP 73: Loan Amount vs Goods Price by TARGET

loan_goods_analysis = con.execute(f"""
    SELECT
        TARGET,

        COUNT(*) AS applicants_in_analysis,

        ROUND(AVG(AMT_CREDIT), 2)
            AS average_credit_amount,

        ROUND(AVG(AMT_GOODS_PRICE), 2)
            AS average_goods_price,

        ROUND(AVG(AMT_CREDIT - AMT_GOODS_PRICE), 2)
            AS average_credit_goods_difference,

        ROUND(
            AVG(AMT_CREDIT / NULLIF(AMT_GOODS_PRICE, 0)), 3
        ) AS average_credit_to_goods_ratio

    FROM read_csv_auto('{file_path}')

    WHERE AMT_CREDIT IS NOT NULL
      AND AMT_GOODS_PRICE IS NOT NULL
      AND AMT_GOODS_PRICE > 0

    GROUP BY TARGET
    ORDER BY TARGET
""").fetchdf()

print("\nSTEP 73: LOAN AMOUNT VS GOODS PRICE BY TARGET")
print(loan_goods_analysis.to_string(index=False))


# STEP 74: Payment Difficulty by Annuity-to-Income Ratio

annuity_income_analysis = con.execute(f"""
    WITH applicant_ratios AS (
        SELECT
            TARGET,

            100.0 * AMT_ANNUITY
            / NULLIF(AMT_INCOME_TOTAL, 0)
                AS annuity_income_ratio

        FROM read_csv_auto('{file_path}')

        WHERE AMT_ANNUITY IS NOT NULL
          AND AMT_INCOME_TOTAL > 0
    ),

    ratio_groups AS (
        SELECT
            TARGET,

            CASE
                WHEN annuity_income_ratio <= 10
                    THEN 'Up to 10%'
                WHEN annuity_income_ratio <= 20
                    THEN '10-20%'
                WHEN annuity_income_ratio <= 30
                    THEN '20-30%'
                ELSE 'Above 30%'
            END AS annuity_income_group

        FROM applicant_ratios
    )

    SELECT
        annuity_income_group,

        COUNT(*) AS total_applicants,

        SUM(CASE WHEN TARGET = 1 THEN 1 ELSE 0 END)
            AS applicants_with_payment_difficulty,

        ROUND(
            100.0 * SUM(CASE WHEN TARGET = 1 THEN 1 ELSE 0 END)
            / COUNT(*), 2
        ) AS payment_difficulty_rate

    FROM ratio_groups

    GROUP BY annuity_income_group

    ORDER BY
        CASE annuity_income_group
            WHEN 'Up to 10%' THEN 1
            WHEN '10-20%' THEN 2
            WHEN '20-30%' THEN 3
            ELSE 4
        END
""").fetchdf()

print("\nSTEP 74: PAYMENT DIFFICULTY BY ANNUITY-TO-INCOME RATIO")
print(annuity_income_analysis.to_string(index=False))


# STEP 75: Final Applicant-Level Summary by TARGET

final_application_summary = con.execute(f"""
    WITH target_summary AS (
        SELECT
            TARGET,

            COUNT(*) AS total_applicants,

            ROUND(AVG(AMT_INCOME_TOTAL), 2)
                AS average_income,

            ROUND(MEDIAN(AMT_INCOME_TOTAL), 2)
                AS median_income,

            ROUND(AVG(AMT_CREDIT), 2)
                AS average_credit_amount,

            ROUND(MEDIAN(AMT_CREDIT), 2)
                AS median_credit_amount,

            ROUND(AVG(AMT_ANNUITY), 2)
                AS average_annuity,

            ROUND(MEDIAN(AMT_ANNUITY), 2)
                AS median_annuity,

            ROUND(
                AVG(AMT_CREDIT / NULLIF(AMT_INCOME_TOTAL, 0)), 3
            ) AS average_credit_to_income_ratio,

            ROUND(
                100.0 * AVG(
                    AMT_ANNUITY / NULLIF(AMT_INCOME_TOTAL, 0)
                ), 2
            ) AS average_annuity_to_income_index_pct

        FROM read_csv_auto('{file_path}')

        GROUP BY TARGET
    )

    SELECT
        TARGET,

        total_applicants,

        ROUND(
            100.0 * total_applicants
            / SUM(total_applicants) OVER (), 2
        ) AS applicant_share_pct,

        average_income,
        median_income,

        average_credit_amount,
        median_credit_amount,

        average_annuity,
        median_annuity,

        average_credit_to_income_ratio,

        average_annuity_to_income_index_pct

    FROM target_summary

    ORDER BY TARGET
""").fetchdf()

print("\nSTEP 75: FINAL APPLICANT-LEVEL SUMMARY BY TARGET")
print(final_application_summary.to_string(index=False))


print("\nAPPLICATION TRAIN ANALYSIS STEPS 73-75 COMPLETED!")


# ============================================================
# DATASET 2: BUREAU
# STEP 1: DATASET OVERVIEW
# ============================================================

bureau_file_path =str(BASE_DIR / "bureau_verified2.csv")

# 1. Dataset Structure

bureau_schema = con.execute(f"""
    DESCRIBE
    SELECT *
    FROM read_csv_auto('{bureau_file_path}')
""").fetchdf()

print("\nBUREAU DATASET - COLUMN STRUCTURE")
print(bureau_schema.to_string(index=False))


# 2. Total Records

bureau_count = con.execute(f"""
    SELECT COUNT(*) AS total_records
    FROM read_csv_auto('{bureau_file_path}')
""").fetchdf()

print("\nBUREAU DATASET - TOTAL RECORDS")
print(bureau_count.to_string(index=False))


# 3. Total Columns

print("\nBUREAU DATASET - TOTAL COLUMNS")
print(len(bureau_schema))


# 4. Sample Records

bureau_sample = con.execute(f"""
    SELECT *
    FROM read_csv_auto('{bureau_file_path}')
    LIMIT 5
""").fetchdf()

print("\nBUREAU DATASET - SAMPLE RECORDS")
print(bureau_sample.to_string(index=False))


print("\nBUREAU STEP 1 COMPLETED!")

# ============================================================
# BUREAU - STEP 2
# APPLICANT AND CREDIT RECORD RELATIONSHIP ANALYSIS
# ============================================================


# 1. Overall Key Analysis

bureau_key_analysis = con.execute(f"""
    SELECT
        COUNT(*) AS total_bureau_records,

        COUNT(DISTINCT SK_ID_CURR)
            AS unique_applicants,

        COUNT(DISTINCT SK_ID_BUREAU)
            AS unique_bureau_credit_ids,

        SUM(CASE WHEN SK_ID_CURR IS NULL THEN 1 ELSE 0 END)
            AS missing_applicant_ids,

        SUM(CASE WHEN SK_ID_BUREAU IS NULL THEN 1 ELSE 0 END)
            AS missing_bureau_ids

    FROM read_csv_auto('{bureau_file_path}')
""").fetchdf()

print("\nBUREAU STEP 2 - KEY ANALYSIS")
print(bureau_key_analysis.to_string(index=False))


# 2. Duplicate Bureau Credit ID Check

bureau_duplicate_check = con.execute(f"""
    SELECT
        COUNT(*) AS duplicate_bureau_id_groups

    FROM (
        SELECT
            SK_ID_BUREAU

        FROM read_csv_auto('{bureau_file_path}')

        WHERE SK_ID_BUREAU IS NOT NULL

        GROUP BY SK_ID_BUREAU

        HAVING COUNT(*) > 1
    )
""").fetchdf()

print("\nDUPLICATE BUREAU CREDIT ID CHECK")
print(bureau_duplicate_check.to_string(index=False))


# 3. Credit Records Per Applicant

bureau_applicant_distribution = con.execute(f"""
    WITH applicant_credit_counts AS (

        SELECT
            SK_ID_CURR,
            COUNT(*) AS number_of_credit_records

        FROM read_csv_auto('{bureau_file_path}')

        WHERE SK_ID_CURR IS NOT NULL

        GROUP BY SK_ID_CURR
    )

    SELECT
        COUNT(*) AS total_applicants,

        ROUND(AVG(number_of_credit_records), 2)
            AS average_credit_records,

        MEDIAN(number_of_credit_records)
            AS median_credit_records,

        MIN(number_of_credit_records)
            AS minimum_credit_records,

        MAX(number_of_credit_records)
            AS maximum_credit_records

    FROM applicant_credit_counts
""").fetchdf()

print("\nCREDIT RECORDS PER APPLICANT")
print(bureau_applicant_distribution.to_string(index=False))


print("\nBUREAU STEP 2 COMPLETED!")


# ============================================================
# DATASET 2: BUREAU
# STEP 3: DATA QUALITY AND CREDIT PORTFOLIO ANALYSIS
# ============================================================


# Create a reusable Bureau dataset view

con.execute(f"""
    CREATE OR REPLACE TEMP VIEW bureau_data AS
    SELECT *
    FROM read_csv_auto('{bureau_file_path}')
""")


# ------------------------------------------------------------
# 1. MISSING VALUE ANALYSIS
# ------------------------------------------------------------

bureau_profile_schema = con.execute("""
    DESCRIBE SELECT * FROM bureau_data
""").fetchdf()

null_queries = []

for column in bureau_profile_schema["column_name"]:

    safe_column = column.replace('"', '""')
    safe_label = column.replace("'", "''")

    null_queries.append(f"""
        SELECT
            '{safe_label}' AS column_name,

            COUNT(*) FILTER (
                WHERE "{safe_column}" IS NULL
            ) AS missing_count,

            ROUND(
                100.0 * COUNT(*) FILTER (
                    WHERE "{safe_column}" IS NULL
                ) / COUNT(*), 2
            ) AS missing_percentage

        FROM bureau_data
    """)

bureau_null_analysis = con.execute(
    " UNION ALL ".join(null_queries) +
    " ORDER BY missing_percentage DESC"
).fetchdf()

print("\nSTEP 3A: BUREAU MISSING VALUE ANALYSIS")
print(bureau_null_analysis.to_string(index=False))


# ------------------------------------------------------------
# 2. CREDIT ACTIVE STATUS DISTRIBUTION
# ------------------------------------------------------------

credit_status_analysis = con.execute("""
    SELECT
        CREDIT_ACTIVE,

        COUNT(*) AS total_credit_records,

        ROUND(
            100.0 * COUNT(*) /
            SUM(COUNT(*)) OVER (), 2
        ) AS record_percentage

    FROM bureau_data

    GROUP BY CREDIT_ACTIVE

    ORDER BY total_credit_records DESC
""").fetchdf()

print("\nSTEP 3B: CREDIT ACTIVE STATUS DISTRIBUTION")
print(credit_status_analysis.to_string(index=False))


# ------------------------------------------------------------
# 3. CREDIT TYPE DISTRIBUTION
# ------------------------------------------------------------

credit_type_analysis = con.execute("""
    SELECT
        CREDIT_TYPE,

        COUNT(*) AS total_credit_records,

        COUNT(DISTINCT SK_ID_CURR)
            AS unique_applicants

    FROM bureau_data

    GROUP BY CREDIT_TYPE

    ORDER BY total_credit_records DESC
""").fetchdf()

print("\nSTEP 3C: CREDIT TYPE DISTRIBUTION")
print(credit_type_analysis.to_string(index=False))


# ------------------------------------------------------------
# 4. CREDIT CURRENCY DISTRIBUTION
# ------------------------------------------------------------

currency_analysis = con.execute("""
    SELECT
        CREDIT_CURRENCY,

        COUNT(*) AS total_credit_records,

        COUNT(DISTINCT SK_ID_CURR)
            AS unique_applicants

    FROM bureau_data

    GROUP BY CREDIT_CURRENCY

    ORDER BY total_credit_records DESC
""").fetchdf()

print("\nSTEP 3D: CREDIT CURRENCY DISTRIBUTION")
print(currency_analysis.to_string(index=False))


# ------------------------------------------------------------
# 5. FINANCIAL DATA PROFILING
# ------------------------------------------------------------

financial_columns = [
    "AMT_CREDIT_SUM",
    "AMT_CREDIT_SUM_DEBT",
    "AMT_CREDIT_SUM_LIMIT",
    "AMT_CREDIT_SUM_OVERDUE",
    "AMT_CREDIT_MAX_OVERDUE",
    "AMT_ANNUITY"
]

financial_queries = []

for column in financial_columns:

    financial_queries.append(f"""
        SELECT
            '{column}' AS metric,

            COUNT("{column}") AS non_null_records,

            COUNT(*) - COUNT("{column}") AS missing_records,

            ROUND(MIN("{column}"::DOUBLE), 2)
                AS minimum_value,

            ROUND(MAX("{column}"::DOUBLE), 2)
                AS maximum_value,

            ROUND(AVG("{column}"::DOUBLE), 2)
                AS average_value,

            ROUND(MEDIAN("{column}"::DOUBLE), 2)
                AS median_value

        FROM bureau_data
    """)

financial_summary = con.execute(
    " UNION ALL ".join(financial_queries)
).fetchdf()

print("\nSTEP 3E: FINANCIAL DATA PROFILING")
print(financial_summary.to_string(index=False))


# ------------------------------------------------------------
# 6. OVERDUE DAYS AND CREDIT PROLONGATION ANALYSIS
# ------------------------------------------------------------

overdue_analysis = con.execute("""
    SELECT
        COUNT(*) AS total_credit_records,

        COUNT(CREDIT_DAY_OVERDUE)
            AS records_with_overdue_days,

        SUM(
            CASE
                WHEN CREDIT_DAY_OVERDUE > 0 THEN 1
                ELSE 0
            END
        ) AS records_with_positive_overdue_days,

        SUM(
            CASE
                WHEN AMT_CREDIT_SUM_OVERDUE > 0 THEN 1
                ELSE 0
            END
        ) AS records_with_overdue_amount,

        SUM(
            CASE
                WHEN CNT_CREDIT_PROLONG > 0 THEN 1
                ELSE 0
            END
        ) AS records_with_credit_prolongation,

        ROUND(
            AVG(CREDIT_DAY_OVERDUE), 2
        ) AS average_overdue_days,

        ROUND(
            AVG(AMT_CREDIT_SUM_OVERDUE), 2
        ) AS average_overdue_amount

    FROM bureau_data
""").fetchdf()

print("\nSTEP 3F: OVERDUE AND CREDIT PROLONGATION ANALYSIS")
print(overdue_analysis.to_string(index=False))


print("\nBUREAU STEP 3 COMPLETED SUCCESSFULLY!")

# ============================================================
# BUREAU: APPLICANT ID MATCHING VALIDATION
# APPLICATION TRAIN vs APPLICATION TEST vs BUREAU
# ============================================================
application_train_path = str(BASE_DIR / "application_train.csv")

application_test_path = str(BASE_DIR / "application_test.csv")

# Create applicant ID views

con.execute(f"""
    CREATE OR REPLACE TEMP VIEW train_ids AS
    SELECT DISTINCT SK_ID_CURR
    FROM read_csv_auto('{application_train_path}')
""")

con.execute(f"""
    CREATE OR REPLACE TEMP VIEW test_ids AS
    SELECT DISTINCT SK_ID_CURR
    FROM read_csv_auto('{application_test_path}')
""")

con.execute("""
    CREATE OR REPLACE TEMP VIEW bureau_ids AS
    SELECT DISTINCT SK_ID_CURR
    FROM bureau_data
""")


# 1. Application Train vs Bureau

train_bureau_check = con.execute("""
    SELECT
        COUNT(*) AS total_train_applicants,

        COUNT(b.SK_ID_CURR) AS applicants_with_bureau_records,

        COUNT(*) - COUNT(b.SK_ID_CURR)
            AS applicants_without_bureau_records

    FROM train_ids t

    LEFT JOIN bureau_ids b
        ON t.SK_ID_CURR = b.SK_ID_CURR
""").fetchdf()

print("\nAPPLICATION TRAIN VS BUREAU")
print(train_bureau_check.to_string(index=False))


# 2. Application Test vs Bureau

test_bureau_check = con.execute("""
    SELECT
        COUNT(*) AS total_test_applicants,

        COUNT(b.SK_ID_CURR) AS applicants_with_bureau_records,

        COUNT(*) - COUNT(b.SK_ID_CURR)
            AS applicants_without_bureau_records

    FROM test_ids t

    LEFT JOIN bureau_ids b
        ON t.SK_ID_CURR = b.SK_ID_CURR
""").fetchdf()

print("\nAPPLICATION TEST VS BUREAU")
print(test_bureau_check.to_string(index=False))


# 3. Identify where Bureau applicants belong

bureau_match_check = con.execute("""
    SELECT
        COUNT(*) AS total_bureau_applicants,

        COUNT(*) FILTER (
            WHERE t.SK_ID_CURR IS NOT NULL
        ) AS matched_with_train,

        COUNT(*) FILTER (
            WHERE te.SK_ID_CURR IS NOT NULL
        ) AS matched_with_test,

        COUNT(*) FILTER (
            WHERE t.SK_ID_CURR IS NULL
              AND te.SK_ID_CURR IS NULL
        ) AS matched_with_neither,

        COUNT(*) FILTER (
            WHERE t.SK_ID_CURR IS NOT NULL
              AND te.SK_ID_CURR IS NOT NULL
        ) AS matched_with_both

    FROM bureau_ids b

    LEFT JOIN train_ids t
        ON b.SK_ID_CURR = t.SK_ID_CURR

    LEFT JOIN test_ids te
        ON b.SK_ID_CURR = te.SK_ID_CURR
""").fetchdf()

print("\nBUREAU APPLICANT ID MATCH STATUS")
print(bureau_match_check.to_string(index=False))


print("\nAPPLICANT ID VALIDATION COMPLETED!")


# ============================================================
# BUREAU STEP 4
# CREDIT STATUS, CREDIT TYPE AND OVERDUE ANALYSIS
# ============================================================


# 1. CREDIT STATUS DEEP ANALYSIS

credit_status_deep_analysis = con.execute("""

    SELECT
        CREDIT_ACTIVE,
        COUNT(*) AS total_credit_records,

        COUNT(DISTINCT SK_ID_CURR)
            AS unique_applicants,

        SUM(CASE WHEN CREDIT_DAY_OVERDUE > 0
            THEN 1 ELSE 0 END)
            AS records_with_overdue_days,

        SUM(CASE WHEN AMT_CREDIT_SUM_OVERDUE > 0
            THEN 1 ELSE 0 END)
            AS records_with_overdue_amount,

        SUM(CASE WHEN CNT_CREDIT_PROLONG > 0
            THEN 1 ELSE 0 END)
            AS records_with_prolongation

    FROM bureau_data

    GROUP BY CREDIT_ACTIVE
    ORDER BY total_credit_records DESC

""").fetchdf()

print("\nSTEP 4A: CREDIT STATUS DEEP ANALYSIS")
print(credit_status_deep_analysis.to_string(index=False))


# 2. CREDIT TYPE AND STATUS COMPARISON

credit_type_status = con.execute("""

    SELECT
        CREDIT_TYPE,
        CREDIT_ACTIVE,

        COUNT(*) AS total_credit_records,

        COUNT(DISTINCT SK_ID_CURR)
            AS unique_applicants,

        SUM(CASE WHEN AMT_CREDIT_SUM_OVERDUE > 0
            THEN 1 ELSE 0 END)
            AS overdue_records

    FROM bureau_data

    GROUP BY CREDIT_TYPE, CREDIT_ACTIVE

    ORDER BY CREDIT_TYPE, total_credit_records DESC

""").fetchdf()

print("\nSTEP 4B: CREDIT TYPE AND STATUS COMPARISON")
print(credit_type_status.to_string(index=False))


# 3. OVERDUE ANALYSIS BY CREDIT TYPE

overdue_by_credit_type = con.execute("""

    SELECT
        CREDIT_TYPE,

        COUNT(*) AS total_credit_records,

        SUM(CASE WHEN CREDIT_DAY_OVERDUE > 0
            THEN 1 ELSE 0 END)
            AS records_with_overdue_days,

        SUM(CASE WHEN AMT_CREDIT_SUM_OVERDUE > 0
            THEN 1 ELSE 0 END)
            AS records_with_overdue_amount,

        ROUND(
            100.0 * SUM(
                CASE WHEN AMT_CREDIT_SUM_OVERDUE > 0
                THEN 1 ELSE 0 END
            ) / COUNT(*), 2
        ) AS overdue_record_percentage,

        SUM(CASE WHEN CNT_CREDIT_PROLONG > 0
            THEN 1 ELSE 0 END)
            AS records_with_prolongation

    FROM bureau_data

    GROUP BY CREDIT_TYPE

    ORDER BY overdue_record_percentage DESC

""").fetchdf()

print("\nSTEP 4C: OVERDUE ANALYSIS BY CREDIT TYPE")
print(overdue_by_credit_type.to_string(index=False))


# 4. CREDIT PORTFOLIO SIZE DISTRIBUTION

portfolio_size_analysis = con.execute("""

    WITH applicant_credit_counts AS (

        SELECT
            SK_ID_CURR,
            COUNT(*) AS credit_record_count

        FROM bureau_data

        GROUP BY SK_ID_CURR

    ),

    applicant_groups AS (

        SELECT
            CASE
                WHEN credit_record_count = 1
                    THEN '1 record'
                WHEN credit_record_count BETWEEN 2 AND 3
                    THEN '2-3 records'
                WHEN credit_record_count BETWEEN 4 AND 5
                    THEN '4-5 records'
                WHEN credit_record_count BETWEEN 6 AND 10
                    THEN '6-10 records'
                WHEN credit_record_count BETWEEN 11 AND 20
                    THEN '11-20 records'
                ELSE 'Above 20 records'
            END AS portfolio_group

        FROM applicant_credit_counts

    )

    SELECT
        portfolio_group,
        COUNT(*) AS total_applicants,

        ROUND(
            100.0 * COUNT(*) /
            SUM(COUNT(*)) OVER (), 2
        ) AS applicant_percentage

    FROM applicant_groups

    GROUP BY portfolio_group

    ORDER BY
        CASE portfolio_group
            WHEN '1 record' THEN 1
            WHEN '2-3 records' THEN 2
            WHEN '4-5 records' THEN 3
            WHEN '6-10 records' THEN 4
            WHEN '11-20 records' THEN 5
            ELSE 6
        END

""").fetchdf()

print("\nSTEP 4D: CREDIT PORTFOLIO SIZE DISTRIBUTION")
print(portfolio_size_analysis.to_string(index=False))


# 5. INVESTIGATION OF NEGATIVE FINANCIAL VALUES

negative_value_analysis = con.execute("""

    SELECT
        'AMT_CREDIT_SUM_DEBT' AS financial_column,

        COUNT(*) FILTER (
            WHERE AMT_CREDIT_SUM_DEBT < 0
        ) AS negative_records,

        COUNT(*) FILTER (
            WHERE AMT_CREDIT_SUM_DEBT = 0
        ) AS zero_records,

        COUNT(*) FILTER (
            WHERE AMT_CREDIT_SUM_DEBT > 0
        ) AS positive_records

    FROM bureau_data

    UNION ALL

    SELECT
        'AMT_CREDIT_SUM_LIMIT',

        COUNT(*) FILTER (
            WHERE AMT_CREDIT_SUM_LIMIT < 0
        ),

        COUNT(*) FILTER (
            WHERE AMT_CREDIT_SUM_LIMIT = 0
        ),

        COUNT(*) FILTER (
            WHERE AMT_CREDIT_SUM_LIMIT > 0
        )

    FROM bureau_data

""").fetchdf()

print("\nSTEP 4E: NEGATIVE FINANCIAL VALUE INVESTIGATION")
print(negative_value_analysis.to_string(index=False))


print("\nBUREAU STEP 4 COMPLETED SUCCESSFULLY!")

# ============================================================
# BUREAU STEP 5
# PREVIOUS CREDIT TIMELINE AND PROLONGATION ANALYSIS
# ============================================================


# ------------------------------------------------------------
# 1. PREVIOUS CREDIT APPLICATION TIMELINE
# ------------------------------------------------------------

credit_timeline = con.execute("""

    WITH timeline_groups AS (

        SELECT
            SK_ID_BUREAU,
            SK_ID_CURR,
            ABS(DAYS_CREDIT) AS days_before_application,

            CASE
                WHEN DAYS_CREDIT IS NULL
                    THEN 'Missing'

                WHEN DAYS_CREDIT > 0
                    THEN 'Positive / Unusual'

                WHEN DAYS_CREDIT >= -365
                    THEN 'Within 1 year'

                WHEN DAYS_CREDIT >= -1095
                    THEN '1-3 years'

                WHEN DAYS_CREDIT >= -1825
                    THEN '3-5 years'

                ELSE 'More than 5 years'
            END AS credit_age_group

        FROM bureau_data

    )

    SELECT
        credit_age_group,

        COUNT(*) AS total_credit_records,

        COUNT(DISTINCT SK_ID_CURR)
            AS unique_applicants,

        ROUND(AVG(days_before_application), 2)
            AS average_days_before_application

    FROM timeline_groups

    GROUP BY credit_age_group

    ORDER BY
        CASE credit_age_group
            WHEN 'Within 1 year' THEN 1
            WHEN '1-3 years' THEN 2
            WHEN '3-5 years' THEN 3
            WHEN 'More than 5 years' THEN 4
            WHEN 'Positive / Unusual' THEN 5
            ELSE 6
        END

""").fetchdf()

print("\nSTEP 5A: PREVIOUS CREDIT TIMELINE")
print(credit_timeline.to_string(index=False))


# ------------------------------------------------------------
# 2. EXPECTED CREDIT END DATE ANALYSIS
# ------------------------------------------------------------

credit_enddate_analysis = con.execute("""

    SELECT
        CREDIT_ACTIVE,

        COUNT(*) AS total_credit_records,

        COUNT(DAYS_CREDIT_ENDDATE)
            AS records_with_enddate_information,

        SUM(
            CASE WHEN DAYS_CREDIT_ENDDATE < 0
            THEN 1 ELSE 0 END
        ) AS expected_enddate_passed,

        SUM(
            CASE WHEN DAYS_CREDIT_ENDDATE = 0
            THEN 1 ELSE 0 END
        ) AS expected_enddate_today,

        SUM(
            CASE WHEN DAYS_CREDIT_ENDDATE > 0
            THEN 1 ELSE 0 END
        ) AS remaining_duration_positive,

        ROUND(
            AVG(DAYS_CREDIT_ENDDATE), 2
        ) AS average_remaining_duration

    FROM bureau_data

    GROUP BY CREDIT_ACTIVE

    ORDER BY total_credit_records DESC

""").fetchdf()

print("\nSTEP 5B: EXPECTED CREDIT END DATE ANALYSIS")
print(credit_enddate_analysis.to_string(index=False))


# ------------------------------------------------------------
# 3. ACTUAL CREDIT CLOSURE ANALYSIS
# ------------------------------------------------------------

credit_closure_analysis = con.execute("""

    SELECT
        CREDIT_ACTIVE,

        COUNT(*) AS records_with_actual_enddate,

        ROUND(
            AVG(ABS(DAYS_ENDDATE_FACT)), 2
        ) AS average_days_since_closure,

        MEDIAN(ABS(DAYS_ENDDATE_FACT))
            AS median_days_since_closure,

        MIN(ABS(DAYS_ENDDATE_FACT))
            AS minimum_days_since_closure,

        MAX(ABS(DAYS_ENDDATE_FACT))
            AS maximum_days_since_closure

    FROM bureau_data

    WHERE DAYS_ENDDATE_FACT IS NOT NULL

    GROUP BY CREDIT_ACTIVE

    ORDER BY records_with_actual_enddate DESC

""").fetchdf()

print("\nSTEP 5C: ACTUAL CREDIT CLOSURE ANALYSIS")
print(credit_closure_analysis.to_string(index=False))


# ------------------------------------------------------------
# 4. LAST CREDIT INFORMATION UPDATE ANALYSIS
# ------------------------------------------------------------

credit_update_analysis = con.execute("""

    WITH update_groups AS (

        SELECT
            CASE
                WHEN DAYS_CREDIT_UPDATE BETWEEN -30 AND 0
                    THEN 'Within 30 days'

                WHEN DAYS_CREDIT_UPDATE BETWEEN -90 AND -31
                    THEN '31-90 days'

                WHEN DAYS_CREDIT_UPDATE BETWEEN -365 AND -91
                    THEN '91-365 days'

                WHEN DAYS_CREDIT_UPDATE < -365
                    THEN 'More than 1 year'

                ELSE 'Positive / Unusual'
            END AS update_group

        FROM bureau_data

    )

    SELECT
        update_group,

        COUNT(*) AS total_credit_records,

        ROUND(
            100.0 * COUNT(*) /
            SUM(COUNT(*)) OVER (), 2
        ) AS record_percentage

    FROM update_groups

    GROUP BY update_group

    ORDER BY
        CASE update_group
            WHEN 'Within 30 days' THEN 1
            WHEN '31-90 days' THEN 2
            WHEN '91-365 days' THEN 3
            WHEN 'More than 1 year' THEN 4
            ELSE 5
        END

""").fetchdf()

print("\nSTEP 5D: CREDIT INFORMATION UPDATE ANALYSIS")
print(credit_update_analysis.to_string(index=False))


# ------------------------------------------------------------
# 5. CREDIT PROLONGATION DISTRIBUTION
# ------------------------------------------------------------

credit_prolongation_analysis = con.execute("""

    SELECT
        CASE
            WHEN CNT_CREDIT_PROLONG = 0
                THEN 'No prolongation'

            WHEN CNT_CREDIT_PROLONG = 1
                THEN 'Prolonged once'

            WHEN CNT_CREDIT_PROLONG BETWEEN 2 AND 3
                THEN 'Prolonged 2-3 times'

            ELSE 'Prolonged more than 3 times'
        END AS prolongation_group,

        COUNT(*) AS total_credit_records,

        SUM(CNT_CREDIT_PROLONG)
            AS total_prolongation_count,

        COUNT(DISTINCT SK_ID_CURR)
            AS unique_applicants

    FROM bureau_data

    GROUP BY prolongation_group

    ORDER BY total_credit_records DESC

""").fetchdf()

print("\nSTEP 5E: CREDIT PROLONGATION DISTRIBUTION")
print(credit_prolongation_analysis.to_string(index=False))


# ------------------------------------------------------------
# 6. CREDIT PROLONGATION BY ACCOUNT STATUS
# ------------------------------------------------------------

prolongation_by_status = con.execute("""

    SELECT
        CREDIT_ACTIVE,

        COUNT(*) AS total_credit_records,

        SUM(
            CASE WHEN CNT_CREDIT_PROLONG > 0
            THEN 1 ELSE 0 END
        ) AS prolonged_credit_records,

        SUM(CNT_CREDIT_PROLONG)
            AS total_prolongation_events,

        ROUND(
            100.0 * SUM(
                CASE WHEN CNT_CREDIT_PROLONG > 0
                THEN 1 ELSE 0 END
            ) / COUNT(*), 2
        ) AS prolongation_record_percentage

    FROM bureau_data

    GROUP BY CREDIT_ACTIVE

    ORDER BY total_credit_records DESC

""").fetchdf()

print("\nSTEP 5F: CREDIT PROLONGATION BY ACCOUNT STATUS")
print(prolongation_by_status.to_string(index=False))


print("\nBUREAU STEP 5 COMPLETED SUCCESSFULLY!")

# ============================================================
# BUREAU STEP 6
# PREVIOUS CREDIT HISTORY VS PAYMENT DIFFICULTY
# ============================================================


# CREATE APPLICATION TRAIN VIEW

con.execute(f"""
    CREATE OR REPLACE TEMP VIEW application_train_data AS
    SELECT *
    FROM read_csv_auto('{file_path}')
""")


# ------------------------------------------------------------
# APPLICANT-LEVEL BUREAU SUMMARY
# ------------------------------------------------------------

con.execute("""

    CREATE OR REPLACE TEMP VIEW bureau_applicant_summary AS

    SELECT
        SK_ID_CURR,

        COUNT(*) AS total_previous_credit_records,

        SUM(
            CASE WHEN CREDIT_ACTIVE = 'Active'
            THEN 1 ELSE 0 END
        ) AS active_credit_records,

        SUM(
            CASE WHEN CREDIT_ACTIVE = 'Closed'
            THEN 1 ELSE 0 END
        ) AS closed_credit_records,

        SUM(
            CASE WHEN CREDIT_DAY_OVERDUE > 0
            THEN 1 ELSE 0 END
        ) AS overdue_day_records,

        SUM(
            CASE WHEN AMT_CREDIT_SUM_OVERDUE > 0
            THEN 1 ELSE 0 END
        ) AS overdue_amount_records,

        SUM(
            CASE WHEN AMT_CREDIT_SUM_OVERDUE > 0
            THEN AMT_CREDIT_SUM_OVERDUE
            ELSE 0 END
        ) AS total_positive_overdue_amount,

        SUM(
            CASE WHEN AMT_CREDIT_SUM_DEBT > 0
            THEN AMT_CREDIT_SUM_DEBT
            ELSE 0 END
        ) AS total_positive_debt_amount,

        SUM(
            CASE WHEN CNT_CREDIT_PROLONG > 0
            THEN 1 ELSE 0 END
        ) AS prolonged_credit_records,

        SUM(CNT_CREDIT_PROLONG)
            AS total_prolongation_events

    FROM bureau_data

    GROUP BY SK_ID_CURR

""")


# ------------------------------------------------------------
# 6A. BUREAU AVAILABILITY VS PAYMENT DIFFICULTY
# ------------------------------------------------------------

bureau_availability_analysis = con.execute("""

    SELECT
        a.TARGET,

        CASE
            WHEN b.SK_ID_CURR IS NULL
                THEN 'No Bureau record'
            ELSE 'Has Bureau record'
        END AS bureau_history_status,

        COUNT(*) AS total_applicants,

        SUM(
            CASE WHEN a.TARGET = 1
            THEN 1 ELSE 0 END
        ) AS applicants_with_payment_difficulty,

        ROUND(
            100.0 * SUM(
                CASE WHEN a.TARGET = 1
                THEN 1 ELSE 0 END
            ) / COUNT(*), 2
        ) AS payment_difficulty_rate

    FROM application_train_data a

    LEFT JOIN bureau_applicant_summary b

        ON a.SK_ID_CURR = b.SK_ID_CURR

    GROUP BY
        a.TARGET,
        bureau_history_status

    ORDER BY
        a.TARGET,
        bureau_history_status

""").fetchdf()

print("\nSTEP 6A: BUREAU HISTORY AVAILABILITY VS PAYMENT DIFFICULTY")
print(bureau_availability_analysis.to_string(index=False))


# ------------------------------------------------------------
# 6B. PREVIOUS CREDIT INDICATORS BY TARGET
# ------------------------------------------------------------

previous_credit_comparison = con.execute("""

    SELECT
        a.TARGET,

        COUNT(*) AS total_applicants,

        ROUND(
            AVG(b.total_previous_credit_records), 2
        ) AS average_previous_credit_records,

        MEDIAN(b.total_previous_credit_records)
            AS median_previous_credit_records,

        ROUND(
            AVG(b.active_credit_records), 2
        ) AS average_active_credit_records,

        SUM(
            CASE WHEN b.overdue_amount_records > 0
            THEN 1 ELSE 0 END
        ) AS applicants_with_previous_overdue_amount,

        ROUND(
            100.0 * SUM(
                CASE WHEN b.overdue_amount_records > 0
                THEN 1 ELSE 0 END
            ) / COUNT(*), 2
        ) AS applicants_with_overdue_percentage,

        ROUND(
            AVG(b.total_positive_overdue_amount), 2
        ) AS average_positive_overdue_amount,

        ROUND(
            AVG(b.total_positive_debt_amount), 2
        ) AS average_positive_debt_amount,

        ROUND(
            AVG(b.prolonged_credit_records), 2
        ) AS average_prolonged_credit_records

    FROM application_train_data a

    INNER JOIN bureau_applicant_summary b

        ON a.SK_ID_CURR = b.SK_ID_CURR

    GROUP BY a.TARGET

    ORDER BY a.TARGET

""").fetchdf()

print("\nSTEP 6B: PREVIOUS CREDIT INDICATORS BY TARGET")
print(previous_credit_comparison.to_string(index=False))


# ------------------------------------------------------------
# 6C. PAYMENT DIFFICULTY BY PREVIOUS OVERDUE HISTORY
# ------------------------------------------------------------

previous_overdue_comparison = con.execute("""

    WITH applicant_overdue_status AS (

        SELECT
            a.SK_ID_CURR,
            a.TARGET,

            CASE
                WHEN b.overdue_amount_records > 0
                    THEN 'Previous overdue recorded'
                ELSE 'No positive overdue recorded'
            END AS previous_overdue_status

        FROM application_train_data a

        INNER JOIN bureau_applicant_summary b

            ON a.SK_ID_CURR = b.SK_ID_CURR

    )

    SELECT
        previous_overdue_status,

        COUNT(*) AS total_applicants,

        SUM(
            CASE WHEN TARGET = 1
            THEN 1 ELSE 0 END
        ) AS applicants_with_payment_difficulty,

        ROUND(
            100.0 * SUM(
                CASE WHEN TARGET = 1
                THEN 1 ELSE 0 END
            ) / COUNT(*), 2
        ) AS payment_difficulty_rate

    FROM applicant_overdue_status

    GROUP BY previous_overdue_status

    ORDER BY payment_difficulty_rate DESC

""").fetchdf()

print("\nSTEP 6C: PAYMENT DIFFICULTY BY PREVIOUS OVERDUE HISTORY")
print(previous_overdue_comparison.to_string(index=False))


# ------------------------------------------------------------
# 6D. PAYMENT DIFFICULTY BY PREVIOUS CREDIT PORTFOLIO SIZE
# ------------------------------------------------------------

portfolio_risk_analysis = con.execute("""

    WITH applicant_portfolios AS (

        SELECT
            a.SK_ID_CURR,
            a.TARGET,

            CASE
                WHEN b.total_previous_credit_records BETWEEN 1 AND 3
                    THEN '1-3 records'

                WHEN b.total_previous_credit_records BETWEEN 4 AND 5
                    THEN '4-5 records'

                WHEN b.total_previous_credit_records BETWEEN 6 AND 10
                    THEN '6-10 records'

                WHEN b.total_previous_credit_records BETWEEN 11 AND 20
                    THEN '11-20 records'

                ELSE 'Above 20 records'

            END AS portfolio_group

        FROM application_train_data a

        INNER JOIN bureau_applicant_summary b

            ON a.SK_ID_CURR = b.SK_ID_CURR

    )

    SELECT
        portfolio_group,

        COUNT(*) AS total_applicants,

        SUM(
            CASE WHEN TARGET = 1
            THEN 1 ELSE 0 END
        ) AS applicants_with_payment_difficulty,

        ROUND(
            100.0 * SUM(
                CASE WHEN TARGET = 1
                THEN 1 ELSE 0 END
            ) / COUNT(*), 2
        ) AS payment_difficulty_rate

    FROM applicant_portfolios

    GROUP BY portfolio_group

    ORDER BY
        CASE portfolio_group
            WHEN '1-3 records' THEN 1
            WHEN '4-5 records' THEN 2
            WHEN '6-10 records' THEN 3
            WHEN '11-20 records' THEN 4
            ELSE 5
        END

""").fetchdf()

print("\nSTEP 6D: PAYMENT DIFFICULTY BY PREVIOUS CREDIT PORTFOLIO SIZE")
print(portfolio_risk_analysis.to_string(index=False))


# ------------------------------------------------------------
# 6E. PREVIOUS CREDIT ACCOUNT STATUS BY TARGET
# ------------------------------------------------------------

credit_status_target = con.execute("""

    SELECT
        a.TARGET,

        b.CREDIT_ACTIVE,

        COUNT(*) AS total_credit_records,

        COUNT(DISTINCT b.SK_ID_CURR)
            AS unique_applicants,

        SUM(
            CASE WHEN b.AMT_CREDIT_SUM_OVERDUE > 0
            THEN 1 ELSE 0 END
        ) AS records_with_previous_overdue_amount

    FROM application_train_data a

    INNER JOIN bureau_data b

        ON a.SK_ID_CURR = b.SK_ID_CURR

    GROUP BY
        a.TARGET,
        b.CREDIT_ACTIVE

    ORDER BY
        a.TARGET,
        total_credit_records DESC

""").fetchdf()

print("\nSTEP 6E: PREVIOUS CREDIT ACCOUNT STATUS BY TARGET")
print(credit_status_target.to_string(index=False))


print("\nBUREAU STEP 6 COMPLETED SUCCESSFULLY!")

# CORRECTED STEP 6A: BUREAU AVAILABILITY VS PAYMENT DIFFICULTY

bureau_availability_analysis = con.execute("""

    SELECT
        CASE
            WHEN b.SK_ID_CURR IS NULL
                THEN 'No Bureau record'
            ELSE 'Has Bureau record'
        END AS bureau_history_status,

        COUNT(*) AS total_applicants,

        SUM(
            CASE WHEN a.TARGET = 1
            THEN 1 ELSE 0 END
        ) AS applicants_with_payment_difficulty,

        ROUND(
            100.0 * SUM(
                CASE WHEN a.TARGET = 1
                THEN 1 ELSE 0 END
            ) / COUNT(*), 2
        ) AS payment_difficulty_rate

    FROM application_train_data a

    LEFT JOIN bureau_applicant_summary b
        ON a.SK_ID_CURR = b.SK_ID_CURR

    GROUP BY bureau_history_status

    ORDER BY bureau_history_status

""").fetchdf()

print("\nCORRECTED STEP 6A: BUREAU AVAILABILITY VS PAYMENT DIFFICULTY")
print(bureau_availability_analysis.to_string(index=False))


# ============================================================
# DATASET 3: PREVIOUS APPLICATION
# STEP 1: DATASET PROFILING AND RELATIONSHIP ANALYSIS
# ============================================================

previous_application_path = str(BASE_DIR / "previous_application.csv")


# CREATE DATASET VIEW

con.execute(f"""
    CREATE OR REPLACE TEMP VIEW previous_application_data AS
    SELECT *
    FROM read_csv_auto('{previous_application_path}')
""")


# ------------------------------------------------------------
# 1. DATASET STRUCTURE
# ------------------------------------------------------------

previous_schema = con.execute("""
    DESCRIBE SELECT * FROM previous_application_data
""").fetchdf()

print("\nPREVIOUS APPLICATION - COLUMN STRUCTURE")
print(previous_schema.to_string(index=False))


# ------------------------------------------------------------
# 2. DATASET SIZE AND UNIQUE IDENTIFIERS
# ------------------------------------------------------------

previous_overview = con.execute("""

    SELECT
        COUNT(*) AS total_records,

        COUNT(DISTINCT SK_ID_CURR)
            AS unique_applicants,

        COUNT(DISTINCT SK_ID_PREV)
            AS unique_previous_applications,

        COUNT(*) FILTER (
            WHERE SK_ID_CURR IS NULL
        ) AS missing_applicant_ids,

        COUNT(*) FILTER (
            WHERE SK_ID_PREV IS NULL
        ) AS missing_previous_application_ids

    FROM previous_application_data

""").fetchdf()

print("\nPREVIOUS APPLICATION - DATASET OVERVIEW")
print(previous_overview.to_string(index=False))


# ------------------------------------------------------------
# 3. DUPLICATE PREVIOUS APPLICATION ID CHECK
# ------------------------------------------------------------

previous_duplicate_check = con.execute("""

    SELECT
        COUNT(*) AS duplicate_application_id_groups

    FROM (

        SELECT SK_ID_PREV

        FROM previous_application_data

        WHERE SK_ID_PREV IS NOT NULL

        GROUP BY SK_ID_PREV

        HAVING COUNT(*) > 1

    )

""").fetchdf()

print("\nPREVIOUS APPLICATION - DUPLICATE ID CHECK")
print(previous_duplicate_check.to_string(index=False))


# ------------------------------------------------------------
# 4. MISSING VALUE ANALYSIS
# ------------------------------------------------------------

null_queries = []

for column in previous_schema["column_name"]:

    safe_column = column.replace('"', '""')
    safe_label = column.replace("'", "''")

    null_queries.append(f"""
        SELECT
            '{safe_label}' AS column_name,

            COUNT(*) FILTER (
                WHERE "{safe_column}" IS NULL
            ) AS missing_count,

            ROUND(
                100.0 * COUNT(*) FILTER (
                    WHERE "{safe_column}" IS NULL
                ) / COUNT(*), 2
            ) AS missing_percentage

        FROM previous_application_data
    """)

previous_null_analysis = con.execute(
    " UNION ALL ".join(null_queries) +
    " ORDER BY missing_percentage DESC"
).fetchdf()

print("\nPREVIOUS APPLICATION - MISSING VALUE ANALYSIS")
print(previous_null_analysis.to_string(index=False))


# ------------------------------------------------------------
# 5. PREVIOUS APPLICATIONS PER APPLICANT
# ------------------------------------------------------------

previous_app_distribution = con.execute("""

    WITH applicant_applications AS (

        SELECT
            SK_ID_CURR,

            COUNT(*) AS previous_application_count

        FROM previous_application_data

        WHERE SK_ID_CURR IS NOT NULL

        GROUP BY SK_ID_CURR

    )

    SELECT
        COUNT(*) AS total_applicants,

        ROUND(AVG(previous_application_count), 2)
            AS average_previous_applications,

        MEDIAN(previous_application_count)
            AS median_previous_applications,

        MIN(previous_application_count)
            AS minimum_previous_applications,

        MAX(previous_application_count)
            AS maximum_previous_applications

    FROM applicant_applications

""").fetchdf()

print("\nPREVIOUS APPLICATIONS PER APPLICANT")
print(previous_app_distribution.to_string(index=False))


# ------------------------------------------------------------
# 6. SAMPLE RECORDS
# ------------------------------------------------------------

previous_sample = con.execute("""

    SELECT *

    FROM previous_application_data

    LIMIT 5

""").fetchdf()

print("\nPREVIOUS APPLICATION - SAMPLE RECORDS")
print(previous_sample.to_string(index=False))


# ------------------------------------------------------------
# 7. APPLICATION TRAIN AND TEST ID MATCHING
# ------------------------------------------------------------

application_test_path = str(BASE_DIR / "application_test.csv")

con.execute(f"""
    CREATE OR REPLACE TEMP VIEW train_ids AS

    SELECT DISTINCT SK_ID_CURR

    FROM read_csv_auto('{file_path}')
""")


con.execute(f"""
    CREATE OR REPLACE TEMP VIEW test_ids AS

    SELECT DISTINCT SK_ID_CURR

    FROM read_csv_auto('{application_test_path}')
""")


previous_applicant_matching = con.execute("""

    SELECT
        COUNT(*) AS total_previous_application_applicants,

        COUNT(*) FILTER (
            WHERE t.SK_ID_CURR IS NOT NULL
        ) AS matched_with_train,

        COUNT(*) FILTER (
            WHERE te.SK_ID_CURR IS NOT NULL
        ) AS matched_with_test,

        COUNT(*) FILTER (
            WHERE t.SK_ID_CURR IS NULL
              AND te.SK_ID_CURR IS NULL
        ) AS matched_with_neither

    FROM (

        SELECT DISTINCT SK_ID_CURR

        FROM previous_application_data

        WHERE SK_ID_CURR IS NOT NULL

    ) p

    LEFT JOIN train_ids t
        ON p.SK_ID_CURR = t.SK_ID_CURR

    LEFT JOIN test_ids te
        ON p.SK_ID_CURR = te.SK_ID_CURR

""").fetchdf()

print("\nPREVIOUS APPLICATION - APPLICANT ID MATCHING")
print(previous_applicant_matching.to_string(index=False))


print("\nPREVIOUS APPLICATION STEP 1 COMPLETED!")

# ============================================================
# DATASET 3: PREVIOUS APPLICATION
# STEP 2: APPLICATION DECISION & APPROVAL ANALYSIS
# ============================================================


# ------------------------------------------------------------
# 2A. APPLICATION STATUS DISTRIBUTION
# ------------------------------------------------------------

application_status_analysis = con.execute("""

    SELECT
        NAME_CONTRACT_STATUS,

        COUNT(*) AS total_applications,

        COUNT(DISTINCT SK_ID_CURR)
            AS unique_applicants,

        ROUND(
            100.0 * COUNT(*) /
            SUM(COUNT(*)) OVER (), 2
        ) AS application_percentage

    FROM previous_application_data

    GROUP BY NAME_CONTRACT_STATUS

    ORDER BY total_applications DESC

""").fetchdf()

print("\nSTEP 2A: APPLICATION STATUS DISTRIBUTION")
print(application_status_analysis.to_string(index=False))


# ------------------------------------------------------------
# 2B. CONTRACT TYPE AND APPLICATION STATUS
# ------------------------------------------------------------

contract_status_analysis = con.execute("""

    SELECT
        NAME_CONTRACT_TYPE,
        NAME_CONTRACT_STATUS,

        COUNT(*) AS total_applications,

        COUNT(DISTINCT SK_ID_CURR)
            AS unique_applicants

    FROM previous_application_data

    GROUP BY
        NAME_CONTRACT_TYPE,
        NAME_CONTRACT_STATUS

    ORDER BY
        NAME_CONTRACT_TYPE,
        total_applications DESC

""").fetchdf()

print("\nSTEP 2B: CONTRACT TYPE AND APPLICATION STATUS")
print(contract_status_analysis.to_string(index=False))


# ------------------------------------------------------------
# 2C. APPLICATION REJECTION REASONS
# ------------------------------------------------------------

rejection_reason_analysis = con.execute("""

    SELECT
        CODE_REJECT_REASON,

        COUNT(*) AS rejected_applications,

        COUNT(DISTINCT SK_ID_CURR)
            AS unique_applicants,

        ROUND(
            100.0 * COUNT(*) /
            SUM(COUNT(*)) OVER (), 2
        ) AS rejection_percentage

    FROM previous_application_data

    WHERE NAME_CONTRACT_STATUS = 'Refused'

    GROUP BY CODE_REJECT_REASON

    ORDER BY rejected_applications DESC

""").fetchdf()

print("\nSTEP 2C: APPLICATION REJECTION REASONS")
print(rejection_reason_analysis.to_string(index=False))


# ------------------------------------------------------------
# 2D. CLIENT TYPE AND APPLICATION STATUS
# ------------------------------------------------------------

client_type_analysis = con.execute("""

    SELECT
        NAME_CLIENT_TYPE,
        NAME_CONTRACT_STATUS,

        COUNT(*) AS total_applications,

        COUNT(DISTINCT SK_ID_CURR)
            AS unique_applicants

    FROM previous_application_data

    GROUP BY
        NAME_CLIENT_TYPE,
        NAME_CONTRACT_STATUS

    ORDER BY
        NAME_CLIENT_TYPE,
        total_applications DESC

""").fetchdf()

print("\nSTEP 2D: CLIENT TYPE AND APPLICATION STATUS")
print(client_type_analysis.to_string(index=False))


# ------------------------------------------------------------
# 2E. APPLICATION AMOUNT VS CREDIT AMOUNT
# ------------------------------------------------------------

loan_amount_analysis = con.execute("""

    SELECT
        NAME_CONTRACT_STATUS,

        COUNT(*) AS total_applications,

        COUNT(AMT_APPLICATION)
            AS records_with_application_amount,

        COUNT(AMT_CREDIT)
            AS records_with_credit_amount,

        ROUND(AVG(AMT_APPLICATION), 2)
            AS average_application_amount,

        ROUND(AVG(AMT_CREDIT), 2)
            AS average_credit_amount,

        ROUND(
            AVG(AMT_CREDIT - AMT_APPLICATION), 2
        ) AS average_amount_difference,

        ROUND(
            AVG(
                AMT_CREDIT / NULLIF(AMT_APPLICATION, 0)
            ), 3
        ) AS average_credit_application_ratio

    FROM previous_application_data

    GROUP BY NAME_CONTRACT_STATUS

    ORDER BY total_applications DESC

""").fetchdf()

print("\nSTEP 2E: APPLICATION AMOUNT VS CREDIT AMOUNT")
print(loan_amount_analysis.to_string(index=False))


# ------------------------------------------------------------
# 2F. PREVIOUS APPLICATION HISTORY VS CURRENT TARGET
# ------------------------------------------------------------

con.execute(f"""

    CREATE OR REPLACE TEMP VIEW application_train_data AS

    SELECT *
    FROM read_csv_auto('{file_path}')

""")

con.execute("""

    CREATE OR REPLACE TEMP VIEW previous_applicant_summary AS

    SELECT
        SK_ID_CURR,

        COUNT(*) AS previous_application_count,

        SUM(
            CASE
                WHEN NAME_CONTRACT_STATUS = 'Approved'
                THEN 1 ELSE 0
            END
        ) AS approved_applications,

        SUM(
            CASE
                WHEN NAME_CONTRACT_STATUS = 'Refused'
                THEN 1 ELSE 0
            END
        ) AS refused_applications

    FROM previous_application_data

    GROUP BY SK_ID_CURR

""")

previous_target_analysis = con.execute("""

    WITH applicant_groups AS (

        SELECT
            a.SK_ID_CURR,
            a.TARGET,

            CASE
                WHEN p.SK_ID_CURR IS NULL
                    THEN 'No previous application'

                WHEN p.previous_application_count = 1
                    THEN '1 application'

                WHEN p.previous_application_count BETWEEN 2 AND 3
                    THEN '2-3 applications'

                WHEN p.previous_application_count BETWEEN 4 AND 5
                    THEN '4-5 applications'

                WHEN p.previous_application_count BETWEEN 6 AND 10
                    THEN '6-10 applications'

                ELSE 'Above 10 applications'
            END AS previous_application_group

        FROM application_train_data a

        LEFT JOIN previous_applicant_summary p

            ON a.SK_ID_CURR = p.SK_ID_CURR

    )

    SELECT
        previous_application_group,

        COUNT(*) AS total_applicants,

        SUM(
            CASE WHEN TARGET = 1
            THEN 1 ELSE 0 END
        ) AS applicants_with_payment_difficulty,

        ROUND(
            100.0 * SUM(
                CASE WHEN TARGET = 1
                THEN 1 ELSE 0 END
            ) / COUNT(*), 2
        ) AS payment_difficulty_rate

    FROM applicant_groups

    GROUP BY previous_application_group

    ORDER BY
        CASE previous_application_group

            WHEN 'No previous application' THEN 1
            WHEN '1 application' THEN 2
            WHEN '2-3 applications' THEN 3
            WHEN '4-5 applications' THEN 4
            WHEN '6-10 applications' THEN 5
            ELSE 6

        END

""").fetchdf()

print("\nSTEP 2F: PREVIOUS APPLICATION HISTORY VS CURRENT TARGET")
print(previous_target_analysis.to_string(index=False))


print("\nPREVIOUS APPLICATION STEP 2 COMPLETED!")


# ============================================================
# PREVIOUS APPLICATION
# STEP 3: PURPOSE, PRODUCT AND CHANNEL ANALYSIS
# ============================================================


# 3A. CASH LOAN PURPOSE ANALYSIS

purpose_analysis = con.execute("""

    SELECT
        NAME_CASH_LOAN_PURPOSE,

        COUNT(*) AS total_applications,

        SUM(
            CASE WHEN NAME_CONTRACT_STATUS = 'Approved'
            THEN 1 ELSE 0 END
        ) AS approved_applications,

        SUM(
            CASE WHEN NAME_CONTRACT_STATUS = 'Refused'
            THEN 1 ELSE 0 END
        ) AS refused_applications,

        ROUND(
            100.0 * SUM(
                CASE WHEN NAME_CONTRACT_STATUS = 'Approved'
                THEN 1 ELSE 0 END
            ) / COUNT(*), 2
        ) AS approval_rate

    FROM previous_application_data

    GROUP BY NAME_CASH_LOAN_PURPOSE

    ORDER BY total_applications DESC

""").fetchdf()

print("\nSTEP 3A: CASH LOAN PURPOSE ANALYSIS")
print(purpose_analysis.to_string(index=False))


# ------------------------------------------------------------
# 3B. GOODS CATEGORY ANALYSIS
# ------------------------------------------------------------

goods_category_analysis = con.execute("""

    SELECT
        NAME_GOODS_CATEGORY,

        COUNT(*) AS total_applications,

        SUM(
            CASE WHEN NAME_CONTRACT_STATUS = 'Approved'
            THEN 1 ELSE 0 END
        ) AS approved_applications,

        SUM(
            CASE WHEN NAME_CONTRACT_STATUS = 'Refused'
            THEN 1 ELSE 0 END
        ) AS refused_applications,

        ROUND(
            100.0 * SUM(
                CASE WHEN NAME_CONTRACT_STATUS = 'Approved'
                THEN 1 ELSE 0 END
            ) / COUNT(*), 2
        ) AS approval_rate

    FROM previous_application_data

    GROUP BY NAME_GOODS_CATEGORY

    ORDER BY total_applications DESC

""").fetchdf()

print("\nSTEP 3B: GOODS CATEGORY ANALYSIS")
print(goods_category_analysis.to_string(index=False))


# ------------------------------------------------------------
# 3C. PORTFOLIO AND PRODUCT TYPE ANALYSIS
# ------------------------------------------------------------

portfolio_product_analysis = con.execute("""

    SELECT
        NAME_PORTFOLIO,
        NAME_PRODUCT_TYPE,

        COUNT(*) AS total_applications,

        SUM(
            CASE WHEN NAME_CONTRACT_STATUS = 'Approved'
            THEN 1 ELSE 0 END
        ) AS approved_applications,

        SUM(
            CASE WHEN NAME_CONTRACT_STATUS = 'Refused'
            THEN 1 ELSE 0 END
        ) AS refused_applications,

        ROUND(
            100.0 * SUM(
                CASE WHEN NAME_CONTRACT_STATUS = 'Approved'
                THEN 1 ELSE 0 END
            ) / COUNT(*), 2
        ) AS approval_rate

    FROM previous_application_data

    GROUP BY
        NAME_PORTFOLIO,
        NAME_PRODUCT_TYPE

    ORDER BY total_applications DESC

""").fetchdf()

print("\nSTEP 3C: PORTFOLIO AND PRODUCT TYPE ANALYSIS")
print(portfolio_product_analysis.to_string(index=False))


# ------------------------------------------------------------
# 3D. CHANNEL TYPE ANALYSIS
# ------------------------------------------------------------

channel_analysis = con.execute("""

    SELECT
        CHANNEL_TYPE,

        COUNT(*) AS total_applications,

        SUM(
            CASE WHEN NAME_CONTRACT_STATUS = 'Approved'
            THEN 1 ELSE 0 END
        ) AS approved_applications,

        SUM(
            CASE WHEN NAME_CONTRACT_STATUS = 'Refused'
            THEN 1 ELSE 0 END
        ) AS refused_applications,

        ROUND(
            100.0 * SUM(
                CASE WHEN NAME_CONTRACT_STATUS = 'Approved'
                THEN 1 ELSE 0 END
            ) / COUNT(*), 2
        ) AS approval_rate

    FROM previous_application_data

    GROUP BY CHANNEL_TYPE

    ORDER BY total_applications DESC

""").fetchdf()

print("\nSTEP 3D: CHANNEL TYPE ANALYSIS")
print(channel_analysis.to_string(index=False))


# ------------------------------------------------------------
# 3E. SELLER INDUSTRY ANALYSIS
# ------------------------------------------------------------

seller_industry_analysis = con.execute("""

    SELECT
        NAME_SELLER_INDUSTRY,

        COUNT(*) AS total_applications,

        SUM(
            CASE WHEN NAME_CONTRACT_STATUS = 'Approved'
            THEN 1 ELSE 0 END
        ) AS approved_applications,

        SUM(
            CASE WHEN NAME_CONTRACT_STATUS = 'Refused'
            THEN 1 ELSE 0 END
        ) AS refused_applications,

        ROUND(
            100.0 * SUM(
                CASE WHEN NAME_CONTRACT_STATUS = 'Approved'
                THEN 1 ELSE 0 END
            ) / COUNT(*), 2
        ) AS approval_rate

    FROM previous_application_data

    GROUP BY NAME_SELLER_INDUSTRY

    ORDER BY total_applications DESC

""").fetchdf()

print("\nSTEP 3E: SELLER INDUSTRY ANALYSIS")
print(seller_industry_analysis.to_string(index=False))


# ------------------------------------------------------------
# 3F. PAYMENT TYPE AND YIELD GROUP ANALYSIS
# ------------------------------------------------------------

payment_yield_analysis = con.execute("""

    SELECT
        NAME_PAYMENT_TYPE,
        NAME_YIELD_GROUP,

        COUNT(*) AS total_applications,

        SUM(
            CASE WHEN NAME_CONTRACT_STATUS = 'Approved'
            THEN 1 ELSE 0 END
        ) AS approved_applications,

        SUM(
            CASE WHEN NAME_CONTRACT_STATUS = 'Refused'
            THEN 1 ELSE 0 END
        ) AS refused_applications,

        ROUND(
            100.0 * SUM(
                CASE WHEN NAME_CONTRACT_STATUS = 'Approved'
                THEN 1 ELSE 0 END
            ) / COUNT(*), 2
        ) AS approval_rate

    FROM previous_application_data

    GROUP BY
        NAME_PAYMENT_TYPE,
        NAME_YIELD_GROUP

    ORDER BY total_applications DESC

""").fetchdf()

print("\nSTEP 3F: PAYMENT TYPE AND YIELD GROUP ANALYSIS")
print(payment_yield_analysis.to_string(index=False))


print("\nPREVIOUS APPLICATION STEP 3 COMPLETED!")

# ============================================================
# PREVIOUS APPLICATION
# STEP 4: LOAN AMOUNT AND FINANCIAL ANALYSIS
# ============================================================


# ------------------------------------------------------------
# 4A. REQUESTED AMOUNT VS CREDIT AMOUNT
# ------------------------------------------------------------

loan_financial_analysis = con.execute("""

    SELECT
        NAME_CONTRACT_TYPE,
        NAME_CONTRACT_STATUS,

        COUNT(*) AS total_applications,

        COUNT(AMT_APPLICATION)
            AS applications_with_requested_amount,

        COUNT(AMT_CREDIT)
            AS applications_with_credit_amount,

        ROUND(AVG(AMT_APPLICATION), 2)
            AS average_requested_amount,

        ROUND(MEDIAN(AMT_APPLICATION), 2)
            AS median_requested_amount,

        ROUND(AVG(AMT_CREDIT), 2)
            AS average_credit_amount,

        ROUND(MEDIAN(AMT_CREDIT), 2)
            AS median_credit_amount,

        ROUND(
            AVG(AMT_CREDIT - AMT_APPLICATION), 2
        ) AS average_amount_difference

    FROM previous_application_data

    GROUP BY
        NAME_CONTRACT_TYPE,
        NAME_CONTRACT_STATUS

    ORDER BY
        NAME_CONTRACT_TYPE,
        total_applications DESC

""").fetchdf()

print("\nSTEP 4A: REQUESTED AMOUNT VS CREDIT AMOUNT")
print(loan_financial_analysis.to_string(index=False))


# ------------------------------------------------------------
# 4B. DOWN PAYMENT ANALYSIS
# ------------------------------------------------------------

down_payment_analysis = con.execute("""

    SELECT
        NAME_CONTRACT_TYPE,
        NAME_CONTRACT_STATUS,

        COUNT(*) AS total_applications,

        COUNT(AMT_DOWN_PAYMENT)
            AS applications_with_down_payment,

        ROUND(AVG(AMT_DOWN_PAYMENT), 2)
            AS average_down_payment,

        ROUND(MEDIAN(AMT_DOWN_PAYMENT), 2)
            AS median_down_payment,

        ROUND(
            AVG(RATE_DOWN_PAYMENT) * 100, 2
        ) AS average_down_payment_rate_pct,

        ROUND(
            MIN(RATE_DOWN_PAYMENT), 4
        ) AS minimum_recorded_rate,

        ROUND(
            MAX(RATE_DOWN_PAYMENT), 4
        ) AS maximum_recorded_rate

    FROM previous_application_data

    GROUP BY
        NAME_CONTRACT_TYPE,
        NAME_CONTRACT_STATUS

    ORDER BY total_applications DESC

""").fetchdf()

print("\nSTEP 4B: DOWN PAYMENT ANALYSIS")
print(down_payment_analysis.to_string(index=False))


# ------------------------------------------------------------
# 4C. ANNUITY AND INSTALMENT ANALYSIS
# ------------------------------------------------------------

annuity_installment_analysis = con.execute("""

    SELECT
        NAME_CONTRACT_TYPE,
        NAME_CONTRACT_STATUS,

        COUNT(*) AS total_applications,

        COUNT(AMT_ANNUITY)
            AS applications_with_annuity,

        COUNT(CNT_PAYMENT)
            AS applications_with_payment_terms,

        ROUND(AVG(AMT_ANNUITY), 2)
            AS average_annuity,

        ROUND(MEDIAN(AMT_ANNUITY), 2)
            AS median_annuity,

        ROUND(AVG(CNT_PAYMENT), 2)
            AS average_number_of_payments,

        MEDIAN(CNT_PAYMENT)
            AS median_number_of_payments,

        ROUND(
            AVG(AMT_ANNUITY * CNT_PAYMENT), 2
        ) AS average_estimated_scheduled_total

    FROM previous_application_data

    WHERE AMT_ANNUITY IS NOT NULL
      AND CNT_PAYMENT IS NOT NULL
      AND CNT_PAYMENT > 0

    GROUP BY
        NAME_CONTRACT_TYPE,
        NAME_CONTRACT_STATUS

    ORDER BY total_applications DESC

""").fetchdf()

print("\nSTEP 4C: ANNUITY AND INSTALMENT ANALYSIS")
print(annuity_installment_analysis.to_string(index=False))


# ------------------------------------------------------------
# 4D. INTEREST RATE ANALYSIS
# ------------------------------------------------------------

interest_rate_analysis = con.execute("""

    SELECT
        NAME_CONTRACT_TYPE,
        NAME_CONTRACT_STATUS,

        COUNT(*) AS total_applications,

        COUNT(RATE_INTEREST_PRIMARY)
            AS records_with_primary_interest,

        COUNT(RATE_INTEREST_PRIVILEGED)
            AS records_with_privileged_interest,

        ROUND(
            AVG(RATE_INTEREST_PRIMARY), 4
        ) AS average_primary_interest_rate,

        ROUND(
            MEDIAN(RATE_INTEREST_PRIMARY), 4
        ) AS median_primary_interest_rate,

        ROUND(
            AVG(RATE_INTEREST_PRIVILEGED), 4
        ) AS average_privileged_interest_rate,

        ROUND(
            MEDIAN(RATE_INTEREST_PRIVILEGED), 4
        ) AS median_privileged_interest_rate

    FROM previous_application_data

    GROUP BY
        NAME_CONTRACT_TYPE,
        NAME_CONTRACT_STATUS

    ORDER BY total_applications DESC

""").fetchdf()

print("\nSTEP 4D: INTEREST RATE ANALYSIS")
print(interest_rate_analysis.to_string(index=False))


# ------------------------------------------------------------
# 4E. CREDIT AMOUNT VS REQUESTED AMOUNT COMPARISON
# ------------------------------------------------------------

amount_comparison_analysis = con.execute("""

    WITH amount_comparison AS (

        SELECT
            NAME_CONTRACT_STATUS,

            CASE
                WHEN AMT_CREDIT > AMT_APPLICATION
                    THEN 'Credit greater than requested'

                WHEN AMT_CREDIT < AMT_APPLICATION
                    THEN 'Credit lower than requested'

                WHEN AMT_CREDIT = AMT_APPLICATION
                    THEN 'Credit equal to requested'

                ELSE 'Amount unavailable'

            END AS amount_comparison

        FROM previous_application_data

        WHERE AMT_APPLICATION IS NOT NULL
          AND AMT_CREDIT IS NOT NULL

    )

    SELECT
        NAME_CONTRACT_STATUS,
        amount_comparison,

        COUNT(*) AS total_applications,

        ROUND(
            100.0 * COUNT(*) /
            SUM(COUNT(*)) OVER (
                PARTITION BY NAME_CONTRACT_STATUS
            ), 2
        ) AS percentage_within_status

    FROM amount_comparison

    GROUP BY
        NAME_CONTRACT_STATUS,
        amount_comparison

    ORDER BY
        NAME_CONTRACT_STATUS,
        total_applications DESC

""").fetchdf()

print("\nSTEP 4E: CREDIT VS REQUESTED AMOUNT COMPARISON")
print(amount_comparison_analysis.to_string(index=False))


# ------------------------------------------------------------
# 4F. FINANCIAL PROFILE BY CONTRACT TYPE
# ------------------------------------------------------------

contract_financial_summary = con.execute("""

    SELECT
        NAME_CONTRACT_TYPE,

        COUNT(*) AS total_applications,

        ROUND(AVG(AMT_APPLICATION), 2)
            AS average_requested_amount,

        ROUND(AVG(AMT_CREDIT), 2)
            AS average_credit_amount,

        ROUND(AVG(AMT_DOWN_PAYMENT), 2)
            AS average_down_payment,

        ROUND(AVG(AMT_ANNUITY), 2)
            AS average_annuity,

        ROUND(AVG(CNT_PAYMENT), 2)
            AS average_payment_periods,

        COUNT(RATE_INTEREST_PRIMARY)
            AS records_with_interest_information

    FROM previous_application_data

    GROUP BY NAME_CONTRACT_TYPE

    ORDER BY total_applications DESC

""").fetchdf()

print("\nSTEP 4F: FINANCIAL PROFILE BY CONTRACT TYPE")
print(contract_financial_summary.to_string(index=False))


print("\nPREVIOUS APPLICATION STEP 4 COMPLETED SUCCESSFULLY!")


# ============================================================
# PREVIOUS APPLICATION
# STEP 5: APPLICATION TIMING AND PROCESSING ANALYSIS
# ============================================================


# 5A. DECISION TIMING BY APPLICATION STATUS

decision_timing = con.execute("""

    SELECT
        NAME_CONTRACT_STATUS,

        COUNT(*) AS total_applications,

        ROUND(AVG(ABS(DAYS_DECISION)), 2)
            AS average_days_before_current_application,

        MEDIAN(ABS(DAYS_DECISION))
            AS median_days_before_current_application,

        MIN(ABS(DAYS_DECISION))
            AS minimum_days,

        MAX(ABS(DAYS_DECISION))
            AS maximum_days

    FROM previous_application_data

    GROUP BY NAME_CONTRACT_STATUS

    ORDER BY total_applications DESC

""").fetchdf()

print("\nSTEP 5A: DECISION TIMING BY APPLICATION STATUS")
print(decision_timing.to_string(index=False))


# ------------------------------------------------------------
# 5B. WEEKDAY-WISE APPLICATION ANALYSIS
# ------------------------------------------------------------

weekday_analysis = con.execute("""

    SELECT
        WEEKDAY_APPR_PROCESS_START,

        COUNT(*) AS total_applications,

        SUM(
            CASE WHEN NAME_CONTRACT_STATUS = 'Approved'
            THEN 1 ELSE 0 END
        ) AS approved_applications,

        SUM(
            CASE WHEN NAME_CONTRACT_STATUS = 'Refused'
            THEN 1 ELSE 0 END
        ) AS refused_applications,

        ROUND(
            100.0 * SUM(
                CASE WHEN NAME_CONTRACT_STATUS = 'Approved'
                THEN 1 ELSE 0 END
            ) /
            NULLIF(
                SUM(
                    CASE WHEN NAME_CONTRACT_STATUS
                    IN ('Approved', 'Refused')
                    THEN 1 ELSE 0 END
                ), 0
            ), 2
        ) AS approval_rate_among_decided

    FROM previous_application_data

    GROUP BY WEEKDAY_APPR_PROCESS_START

    ORDER BY total_applications DESC

""").fetchdf()

print("\nSTEP 5B: WEEKDAY-WISE APPLICATION ANALYSIS")
print(weekday_analysis.to_string(index=False))


# ------------------------------------------------------------
# 5C. HOUR-WISE APPLICATION ANALYSIS
# ------------------------------------------------------------

hour_analysis = con.execute("""

    SELECT
        HOUR_APPR_PROCESS_START,

        COUNT(*) AS total_applications,

        SUM(
            CASE WHEN NAME_CONTRACT_STATUS = 'Approved'
            THEN 1 ELSE 0 END
        ) AS approved_applications,

        SUM(
            CASE WHEN NAME_CONTRACT_STATUS = 'Refused'
            THEN 1 ELSE 0 END
        ) AS refused_applications,

        ROUND(
            100.0 * SUM(
                CASE WHEN NAME_CONTRACT_STATUS = 'Approved'
                THEN 1 ELSE 0 END
            ) /
            NULLIF(
                SUM(
                    CASE WHEN NAME_CONTRACT_STATUS
                    IN ('Approved', 'Refused')
                    THEN 1 ELSE 0 END
                ), 0
            ), 2
        ) AS approval_rate_among_decided

    FROM previous_application_data

    GROUP BY HOUR_APPR_PROCESS_START

    ORDER BY HOUR_APPR_PROCESS_START

""").fetchdf()

print("\nSTEP 5C: HOUR-WISE APPLICATION ANALYSIS")
print(hour_analysis.to_string(index=False))


# ------------------------------------------------------------
# 5D. LAST APPLICATION PER CONTRACT ANALYSIS
# ------------------------------------------------------------

last_application_analysis = con.execute("""

    SELECT
        FLAG_LAST_APPL_PER_CONTRACT,

        NAME_CONTRACT_STATUS,

        COUNT(*) AS total_applications,

        COUNT(DISTINCT SK_ID_CURR)
            AS unique_applicants

    FROM previous_application_data

    GROUP BY
        FLAG_LAST_APPL_PER_CONTRACT,
        NAME_CONTRACT_STATUS

    ORDER BY
        FLAG_LAST_APPL_PER_CONTRACT,
        total_applications DESC

""").fetchdf()

print("\nSTEP 5D: LAST APPLICATION PER CONTRACT")
print(last_application_analysis.to_string(index=False))


# ------------------------------------------------------------
# 5E. LAST APPLICATION IN A DAY ANALYSIS
# ------------------------------------------------------------

last_application_day_analysis = con.execute("""

    SELECT
        NFLAG_LAST_APPL_IN_DAY,

        NAME_CONTRACT_STATUS,

        COUNT(*) AS total_applications,

        COUNT(DISTINCT SK_ID_CURR)
            AS unique_applicants

    FROM previous_application_data

    GROUP BY
        NFLAG_LAST_APPL_IN_DAY,
        NAME_CONTRACT_STATUS

    ORDER BY
        NFLAG_LAST_APPL_IN_DAY,
        total_applications DESC

""").fetchdf()

print("\nSTEP 5E: LAST APPLICATION IN A DAY")
print(last_application_day_analysis.to_string(index=False))


# ------------------------------------------------------------
# 5F. PREVIOUS DECISION RECENCY ANALYSIS
# ------------------------------------------------------------

decision_recency_analysis = con.execute("""

    WITH decision_groups AS (

        SELECT
            NAME_CONTRACT_STATUS,

            CASE
                WHEN ABS(DAYS_DECISION) <= 30
                    THEN 'Within 30 days'

                WHEN ABS(DAYS_DECISION) <= 90
                    THEN '31-90 days'

                WHEN ABS(DAYS_DECISION) <= 365
                    THEN '91-365 days'

                WHEN ABS(DAYS_DECISION) <= 1095
                    THEN '1-3 years'

                ELSE 'More than 3 years'
            END AS decision_recency_group

        FROM previous_application_data

    )

    SELECT
        decision_recency_group,

        NAME_CONTRACT_STATUS,

        COUNT(*) AS total_applications

    FROM decision_groups

    GROUP BY
        decision_recency_group,
        NAME_CONTRACT_STATUS

    ORDER BY
        CASE decision_recency_group
            WHEN 'Within 30 days' THEN 1
            WHEN '31-90 days' THEN 2
            WHEN '91-365 days' THEN 3
            WHEN '1-3 years' THEN 4
            ELSE 5
        END,
        total_applications DESC

""").fetchdf()

print("\nSTEP 5F: PREVIOUS DECISION RECENCY ANALYSIS")
print(decision_recency_analysis.to_string(index=False))


print("\nPREVIOUS APPLICATION STEP 5 COMPLETED!")


# ============================================================
# PREVIOUS APPLICATION
# STEP 6: PREVIOUS HISTORY VS CURRENT PAYMENT DIFFICULTY
# ============================================================


# 1. CREATE APPLICANT-LEVEL PREVIOUS APPLICATION SUMMARY

con.execute("""

    CREATE OR REPLACE TEMP VIEW previous_applicant_summary AS

    SELECT
        SK_ID_CURR,

        COUNT(*) AS previous_application_count,

        SUM(CASE WHEN NAME_CONTRACT_STATUS = 'Approved'
            THEN 1 ELSE 0 END) AS approved_count,

        SUM(CASE WHEN NAME_CONTRACT_STATUS = 'Refused'
            THEN 1 ELSE 0 END) AS refused_count,

        SUM(CASE WHEN NAME_CONTRACT_STATUS = 'Canceled'
            THEN 1 ELSE 0 END) AS canceled_count,

        SUM(CASE WHEN NAME_CONTRACT_STATUS = 'Unused offer'
            THEN 1 ELSE 0 END) AS unused_offer_count,

        SUM(CASE WHEN NAME_CONTRACT_TYPE = 'Cash loans'
            THEN 1 ELSE 0 END) AS cash_application_count,

        SUM(CASE WHEN NAME_CONTRACT_TYPE = 'Consumer loans'
            THEN 1 ELSE 0 END) AS consumer_application_count,

        SUM(CASE WHEN NAME_CONTRACT_TYPE = 'Revolving loans'
            THEN 1 ELSE 0 END) AS revolving_application_count,

        AVG(AMT_APPLICATION)
            AS average_requested_amount_per_applicant,

        AVG(AMT_CREDIT)
            AS average_recorded_credit_per_applicant

    FROM previous_application_data

    GROUP BY SK_ID_CURR

""")


# ------------------------------------------------------------
# 6A. PREVIOUS APPLICATION OUTCOME PROFILE VS TARGET
# ------------------------------------------------------------

outcome_profile_analysis = con.execute("""

    WITH applicant_profile AS (

        SELECT
            a.SK_ID_CURR,
            a.TARGET,

            CASE
                WHEN p.SK_ID_CURR IS NULL
                    THEN 'No previous application'

                WHEN p.approved_count > 0
                 AND p.refused_count > 0
                    THEN 'Both approved and refused'

                WHEN p.approved_count > 0
                    THEN 'Approved only'

                WHEN p.refused_count > 0
                    THEN 'Refused only'

                ELSE 'Only cancelled or unused offers'
            END AS previous_outcome_profile

        FROM application_train_data a

        LEFT JOIN previous_applicant_summary p
            ON a.SK_ID_CURR = p.SK_ID_CURR

    )

    SELECT
        previous_outcome_profile,

        COUNT(*) AS total_applicants,

        SUM(CASE WHEN TARGET = 1
            THEN 1 ELSE 0 END)
            AS applicants_with_payment_difficulty,

        ROUND(
            100.0 * SUM(CASE WHEN TARGET = 1
                THEN 1 ELSE 0 END) / COUNT(*), 2
        ) AS payment_difficulty_rate

    FROM applicant_profile

    GROUP BY previous_outcome_profile

    ORDER BY total_applicants DESC

""").fetchdf()

print("\nSTEP 6A: PREVIOUS OUTCOME PROFILE VS TARGET")
print(outcome_profile_analysis.to_string(index=False))


# ------------------------------------------------------------
# 6B. PREVIOUS REFUSAL SHARE VS CURRENT TARGET
# ------------------------------------------------------------

refusal_history_analysis = con.execute("""

    WITH applicant_refusal AS (

        SELECT
            a.SK_ID_CURR,
            a.TARGET,

            CASE
                WHEN p.SK_ID_CURR IS NULL
                    THEN 'No previous application'

                WHEN p.approved_count + p.refused_count = 0
                    THEN 'No approved/refused decision'

                WHEN p.refused_count = 0
                    THEN '0% refused'

                WHEN 1.0 * p.refused_count /
                     (p.approved_count + p.refused_count) <= 0.25
                    THEN 'Up to 25% refused'

                WHEN 1.0 * p.refused_count /
                     (p.approved_count + p.refused_count) <= 0.50
                    THEN '25-50% refused'

                ELSE 'Above 50% refused'

            END AS refusal_group

        FROM application_train_data a

        LEFT JOIN previous_applicant_summary p
            ON a.SK_ID_CURR = p.SK_ID_CURR

    )

    SELECT
        refusal_group,

        COUNT(*) AS total_applicants,

        SUM(CASE WHEN TARGET = 1
            THEN 1 ELSE 0 END)
            AS applicants_with_payment_difficulty,

        ROUND(
            100.0 * SUM(CASE WHEN TARGET = 1
                THEN 1 ELSE 0 END) / COUNT(*), 2
        ) AS payment_difficulty_rate

    FROM applicant_refusal

    GROUP BY refusal_group

    ORDER BY total_applicants DESC

""").fetchdf()

print("\nSTEP 6B: PREVIOUS REFUSAL SHARE VS CURRENT TARGET")
print(refusal_history_analysis.to_string(index=False))


# ------------------------------------------------------------
# 6C. MOST RECENT PREVIOUS APPLICATION STATUS VS TARGET
# ------------------------------------------------------------

latest_application_analysis = con.execute("""

    WITH ranked_applications AS (

        SELECT
            SK_ID_CURR,
            NAME_CONTRACT_STATUS,
            DAYS_DECISION,

            ROW_NUMBER() OVER (
                PARTITION BY SK_ID_CURR
                ORDER BY DAYS_DECISION DESC, SK_ID_PREV DESC
            ) AS application_rank

        FROM previous_application_data

    ),

    latest_application AS (

        SELECT
            SK_ID_CURR,
            NAME_CONTRACT_STATUS AS latest_previous_status

        FROM ranked_applications

        WHERE application_rank = 1

    )

    SELECT
        COALESCE(
            l.latest_previous_status,
            'No previous application'
        ) AS latest_previous_status,

        COUNT(*) AS total_applicants,

        SUM(CASE WHEN a.TARGET = 1
            THEN 1 ELSE 0 END)
            AS applicants_with_payment_difficulty,

        ROUND(
            100.0 * SUM(CASE WHEN a.TARGET = 1
                THEN 1 ELSE 0 END) / COUNT(*), 2
        ) AS payment_difficulty_rate

    FROM application_train_data a

    LEFT JOIN latest_application l
        ON a.SK_ID_CURR = l.SK_ID_CURR

    GROUP BY latest_previous_status

    ORDER BY total_applicants DESC

""").fetchdf()

print("\nSTEP 6C: MOST RECENT PREVIOUS STATUS VS TARGET")
print(latest_application_analysis.to_string(index=False))


# ------------------------------------------------------------
# 6D. PREVIOUS CONTRACT TYPE HISTORY VS TARGET
# ------------------------------------------------------------

contract_history_analysis = con.execute("""

    SELECT
        a.TARGET,

        COUNT(*) AS total_applicants,

        ROUND(
            AVG(COALESCE(p.cash_application_count, 0)), 2
        ) AS average_cash_applications,

        ROUND(
            AVG(COALESCE(p.consumer_application_count, 0)), 2
        ) AS average_consumer_applications,

        ROUND(
            AVG(COALESCE(p.revolving_application_count, 0)), 2
        ) AS average_revolving_applications,

        SUM(CASE WHEN p.cash_application_count > 0
            THEN 1 ELSE 0 END)
            AS applicants_with_cash_history,

        SUM(CASE WHEN p.consumer_application_count > 0
            THEN 1 ELSE 0 END)
            AS applicants_with_consumer_history,

        SUM(CASE WHEN p.revolving_application_count > 0
            THEN 1 ELSE 0 END)
            AS applicants_with_revolving_history

    FROM application_train_data a

    LEFT JOIN previous_applicant_summary p
        ON a.SK_ID_CURR = p.SK_ID_CURR

    GROUP BY a.TARGET

    ORDER BY a.TARGET

""").fetchdf()

print("\nSTEP 6D: PREVIOUS CONTRACT TYPE HISTORY VS TARGET")
print(contract_history_analysis.to_string(index=False))


# ------------------------------------------------------------
# 6E. PREVIOUS APPLICATION FINANCIAL PROFILE VS TARGET
# ------------------------------------------------------------

financial_history_analysis = con.execute("""

    SELECT
        a.TARGET,

        COUNT(*) AS total_applicants,

        COUNT(p.SK_ID_CURR)
            AS applicants_with_previous_application,

        ROUND(
            AVG(p.previous_application_count), 2
        ) AS average_previous_applications,

        ROUND(
            AVG(p.average_requested_amount_per_applicant), 2
        ) AS average_applicant_requested_amount,

        ROUND(
            MEDIAN(p.average_requested_amount_per_applicant), 2
        ) AS median_applicant_requested_amount,

        ROUND(
            AVG(p.average_recorded_credit_per_applicant), 2
        ) AS average_applicant_recorded_credit

    FROM application_train_data a

    LEFT JOIN previous_applicant_summary p
        ON a.SK_ID_CURR = p.SK_ID_CURR

    GROUP BY a.TARGET

    ORDER BY a.TARGET

""").fetchdf()

print("\nSTEP 6E: PREVIOUS FINANCIAL PROFILE VS TARGET")
print(financial_history_analysis.to_string(index=False))


print("\nPREVIOUS APPLICATION STEP 6 COMPLETED SUCCESSFULLY!")

# ============================================================
# DATASET 4: BUREAU BALANCE
# STEP 1: DATASET PROFILING AND RELATIONSHIP ANALYSIS
# ============================================================

import os

bureau_balance_path = str(BASE_DIR / "bureau_balance.csv")

if not os.path.isfile(bureau_balance_path):
    raise FileNotFoundError(
        "bureau_balance.csv not found. "
        "Please check the project folder."
    )


# CREATE DATASET VIEW

con.execute(f"""
    CREATE OR REPLACE TEMP VIEW bureau_balance_data AS

    SELECT *

    FROM read_csv_auto('{bureau_balance_path}')
""")


# ------------------------------------------------------------
# 1A. DATASET STRUCTURE AND SIZE
# ------------------------------------------------------------

balance_schema = con.execute("""

    DESCRIBE

    SELECT *
    FROM bureau_balance_data

""").fetchdf()

print("\nSTEP 1A: BUREAU BALANCE COLUMN STRUCTURE")
print(balance_schema.to_string(index=False))


balance_overview = con.execute("""

    SELECT
        COUNT(*) AS total_monthly_records,

        COUNT(DISTINCT SK_ID_BUREAU)
            AS unique_credit_accounts,

        COUNT(DISTINCT MONTHS_BALANCE)
            AS unique_month_periods,

        COUNT(DISTINCT STATUS)
            AS unique_status_categories,

        MIN(MONTHS_BALANCE)
            AS earliest_month_value,

        MAX(MONTHS_BALANCE)
            AS latest_month_value

    FROM bureau_balance_data

""").fetchdf()

print("\nSTEP 1A: BUREAU BALANCE DATASET OVERVIEW")
print(balance_overview.to_string(index=False))


# ------------------------------------------------------------
# 1B. KEY AND MISSING VALUE ANALYSIS
# ------------------------------------------------------------

balance_quality = con.execute("""

    SELECT
        COUNT(*) AS total_records,

        COUNT(*) FILTER (
            WHERE SK_ID_BUREAU IS NULL
        ) AS missing_bureau_ids,

        COUNT(*) FILTER (
            WHERE MONTHS_BALANCE IS NULL
        ) AS missing_month_values,

        COUNT(*) FILTER (
            WHERE STATUS IS NULL
        ) AS missing_status_values,

        COUNT(DISTINCT SK_ID_BUREAU)
            AS unique_credit_accounts

    FROM bureau_balance_data

""").fetchdf()

print("\nSTEP 1B: KEY AND MISSING VALUE ANALYSIS")
print(balance_quality.to_string(index=False))


# ------------------------------------------------------------
# 1C. MONTHLY RECORDS PER CREDIT ACCOUNT
# ------------------------------------------------------------

account_month_distribution = con.execute("""

    WITH account_counts AS (

        SELECT
            SK_ID_BUREAU,

            COUNT(*) AS monthly_record_count

        FROM bureau_balance_data

        WHERE SK_ID_BUREAU IS NOT NULL

        GROUP BY SK_ID_BUREAU

    )

    SELECT
        COUNT(*) AS total_credit_accounts,

        ROUND(AVG(monthly_record_count), 2)
            AS average_monthly_records,

        MEDIAN(monthly_record_count)
            AS median_monthly_records,

        MIN(monthly_record_count)
            AS minimum_monthly_records,

        MAX(monthly_record_count)
            AS maximum_monthly_records

    FROM account_counts

""").fetchdf()

print("\nSTEP 1C: MONTHLY RECORDS PER CREDIT ACCOUNT")
print(account_month_distribution.to_string(index=False))


# ------------------------------------------------------------
# 1D. MONTHLY BALANCE DISTRIBUTION
# ------------------------------------------------------------

month_distribution = con.execute("""

    SELECT
        MONTHS_BALANCE,

        COUNT(*) AS total_records,

        COUNT(DISTINCT SK_ID_BUREAU)
            AS unique_credit_accounts

    FROM bureau_balance_data

    GROUP BY MONTHS_BALANCE

    ORDER BY MONTHS_BALANCE DESC

""").fetchdf()

print("\nSTEP 1D: MONTHLY BALANCE DISTRIBUTION")
print(month_distribution.to_string(index=False))


# ------------------------------------------------------------
# 1E. CREDIT ACCOUNT STATUS DISTRIBUTION
# ------------------------------------------------------------

balance_status_analysis = con.execute("""

    SELECT
        STATUS,

        COUNT(*) AS total_monthly_records,

        COUNT(DISTINCT SK_ID_BUREAU)
            AS unique_credit_accounts,

        ROUND(
            100.0 * COUNT(*) /
            SUM(COUNT(*)) OVER (), 2
        ) AS record_percentage

    FROM bureau_balance_data

    GROUP BY STATUS

    ORDER BY total_monthly_records DESC

""").fetchdf()

print("\nSTEP 1E: CREDIT ACCOUNT STATUS DISTRIBUTION")
print(balance_status_analysis.to_string(index=False))


# ------------------------------------------------------------
# 1F. MATCHING WITH BUREAU DATASET
# ------------------------------------------------------------

balance_bureau_matching = con.execute("""

    WITH balance_ids AS (

        SELECT DISTINCT SK_ID_BUREAU

        FROM bureau_balance_data

        WHERE SK_ID_BUREAU IS NOT NULL

    ),

    bureau_ids AS (

        SELECT DISTINCT SK_ID_BUREAU

        FROM bureau_data

        WHERE SK_ID_BUREAU IS NOT NULL

    )

    SELECT
        COUNT(*) AS total_balance_credit_accounts,

        COUNT(b.SK_ID_BUREAU)
            AS matched_with_bureau,

        COUNT(*) - COUNT(b.SK_ID_BUREAU)
            AS unmatched_credit_accounts

    FROM balance_ids bb

    LEFT JOIN bureau_ids b

        ON bb.SK_ID_BUREAU = b.SK_ID_BUREAU

""").fetchdf()

print("\nSTEP 1F: BUREAU BALANCE VS BUREAU ID MATCHING")
print(balance_bureau_matching.to_string(index=False))


# ------------------------------------------------------------
# 1G. SAMPLE RECORDS
# ------------------------------------------------------------

balance_sample = con.execute("""

    SELECT *

    FROM bureau_balance_data

    LIMIT 10

""").fetchdf()

print("\nSTEP 1G: BUREAU BALANCE SAMPLE RECORDS")
print(balance_sample.to_string(index=False))


print("\nBUREAU BALANCE STEP 1 COMPLETED SUCCESSFULLY!")

# ============================================================
# BUREAU BALANCE - ID MATCHING INVESTIGATION
# ============================================================


# 1. Compare ID ranges and record counts

id_range_analysis = con.execute("""

    SELECT
        'BUREAU' AS dataset,

        COUNT(*) AS total_records,

        COUNT(DISTINCT SK_ID_BUREAU)
            AS unique_credit_ids,

        MIN(SK_ID_BUREAU)
            AS minimum_credit_id,

        MAX(SK_ID_BUREAU)
            AS maximum_credit_id

    FROM bureau_data

    UNION ALL

    SELECT
        'BUREAU BALANCE',

        COUNT(*),

        COUNT(DISTINCT SK_ID_BUREAU),

        MIN(SK_ID_BUREAU),

        MAX(SK_ID_BUREAU)

    FROM bureau_balance_data

""").fetchdf()

print("\nID RANGE COMPARISON")
print(id_range_analysis.to_string(index=False))


# 2. Count unmatched monthly records and credit IDs

unmatched_summary = con.execute("""

    SELECT
        COUNT(*) AS unmatched_monthly_records,

        COUNT(DISTINCT bb.SK_ID_BUREAU)
            AS unmatched_credit_accounts

    FROM bureau_balance_data bb

    LEFT JOIN bureau_data b

        ON bb.SK_ID_BUREAU = b.SK_ID_BUREAU

    WHERE b.SK_ID_BUREAU IS NULL

""").fetchdf()

print("\nUNMATCHED RECORD SUMMARY")
print(unmatched_summary.to_string(index=False))


# 3. Display 20 unmatched credit IDs

unmatched_samples = con.execute("""

    SELECT
        bb.SK_ID_BUREAU,

        COUNT(*) AS monthly_records,

        MIN(bb.MONTHS_BALANCE)
            AS oldest_month,

        MAX(bb.MONTHS_BALANCE)
            AS latest_month

    FROM bureau_balance_data bb

    LEFT JOIN bureau_data b

        ON bb.SK_ID_BUREAU = b.SK_ID_BUREAU

    WHERE b.SK_ID_BUREAU IS NULL

    GROUP BY bb.SK_ID_BUREAU

    ORDER BY monthly_records DESC

    LIMIT 20

""").fetchdf()

print("\nSAMPLE OF UNMATCHED CREDIT IDS")
print(unmatched_samples.to_string(index=False))


print("\nID MATCHING INVESTIGATION COMPLETED!")

# ==========================================================
# STEP 2: DEEP INVESTIGATION OF UNMATCHED BUREAU ACCOUNTS
# ==========================================================

print("\n" + "=" * 70)
print("DEEP INVESTIGATION OF UNMATCHED BUREAU ACCOUNTS")
print("=" * 70)

# 1. MATCHED VS UNMATCHED ACCOUNT SUMMARY

query = """
WITH account_match AS (
    SELECT
        bb.SK_ID_BUREAU,
        COUNT(*) AS monthly_records,
        CASE
            WHEN b.SK_ID_BUREAU IS NOT NULL THEN 'MATCHED'
            ELSE 'UNMATCHED'
        END AS match_status
    FROM bureau_balance_data bb
    LEFT JOIN (
        SELECT DISTINCT SK_ID_BUREAU
        FROM bureau_data
    ) b
    ON bb.SK_ID_BUREAU = b.SK_ID_BUREAU
    GROUP BY bb.SK_ID_BUREAU, match_status
)
SELECT
    match_status,
    COUNT(*) AS credit_accounts,
    SUM(monthly_records) AS total_monthly_records,
    ROUND(AVG(monthly_records), 2) AS avg_monthly_records,
    MIN(monthly_records) AS minimum_records,
    MAX(monthly_records) AS maximum_records
FROM account_match
GROUP BY match_status
ORDER BY match_status;
"""

print("\n1. MATCHED VS UNMATCHED ACCOUNT PROFILE")
print(con.execute(query).df().to_string(index=False))


# 2. STATUS DISTRIBUTION OF UNMATCHED ACCOUNTS

query = """
WITH unmatched_ids AS (
    SELECT DISTINCT bb.SK_ID_BUREAU
    FROM bureau_balance_data bb
    LEFT JOIN (
        SELECT DISTINCT SK_ID_BUREAU
        FROM bureau_data
    ) b
    ON bb.SK_ID_BUREAU = b.SK_ID_BUREAU
    WHERE b.SK_ID_BUREAU IS NULL
)
SELECT
    bb.STATUS,
    COUNT(*) AS monthly_records,
    COUNT(DISTINCT bb.SK_ID_BUREAU) AS credit_accounts,
    ROUND(
        COUNT(*) * 100.0 /
        SUM(COUNT(*)) OVER (), 2
    ) AS record_percentage
FROM bureau_balance_data bb
INNER JOIN unmatched_ids u
    ON bb.SK_ID_BUREAU = u.SK_ID_BUREAU
GROUP BY bb.STATUS
ORDER BY monthly_records DESC;
"""

print("\n2. STATUS DISTRIBUTION OF UNMATCHED ACCOUNTS")
print(con.execute(query).df().to_string(index=False))


# 3. MONTHLY DISTRIBUTION OF UNMATCHED RECORDS

query = """
WITH unmatched_ids AS (
    SELECT DISTINCT bb.SK_ID_BUREAU
    FROM bureau_balance_data bb
    LEFT JOIN (
        SELECT DISTINCT SK_ID_BUREAU
        FROM bureau_data
    ) b
    ON bb.SK_ID_BUREAU = b.SK_ID_BUREAU
    WHERE b.SK_ID_BUREAU IS NULL
)
SELECT
    bb.MONTHS_BALANCE,
    COUNT(*) AS monthly_records,
    COUNT(DISTINCT bb.SK_ID_BUREAU) AS credit_accounts
FROM bureau_balance_data bb
INNER JOIN unmatched_ids u
    ON bb.SK_ID_BUREAU = u.SK_ID_BUREAU
GROUP BY bb.MONTHS_BALANCE
ORDER BY bb.MONTHS_BALANCE DESC;
"""

print("\n3. MONTHLY DISTRIBUTION OF UNMATCHED RECORDS")
print(con.execute(query).df().to_string(index=False))


# 4. UNMATCHED ACCOUNT ID RANGE

query = """
WITH unmatched_ids AS (
    SELECT DISTINCT bb.SK_ID_BUREAU
    FROM bureau_balance_data bb
    LEFT JOIN (
        SELECT DISTINCT SK_ID_BUREAU
        FROM bureau_data
    ) b
    ON bb.SK_ID_BUREAU = b.SK_ID_BUREAU
    WHERE b.SK_ID_BUREAU IS NULL
)
SELECT
    COUNT(*) AS unmatched_accounts,
    MIN(SK_ID_BUREAU) AS minimum_unmatched_id,
    MAX(SK_ID_BUREAU) AS maximum_unmatched_id,
    AVG(SK_ID_BUREAU) AS average_unmatched_id
FROM unmatched_ids;
"""

print("\n4. UNMATCHED ACCOUNT ID RANGE")
print(con.execute(query).df().to_string(index=False))

print("\nDEEP UNMATCHED ACCOUNT INVESTIGATION COMPLETED!")

# ==========================================================
# FINAL BUREAU ID VALIDATION
# ==========================================================

print("\n" + "=" * 70)
print("FINAL BUREAU ID VALIDATION")
print("=" * 70)

# 1. CHECK ID DATA TYPES

print("\n1. ID DATA TYPES")

bureau_type = con.execute("""
    SELECT typeof(SK_ID_BUREAU)
    FROM bureau_data
    LIMIT 1
""").fetchone()[0]

balance_type = con.execute("""
    SELECT typeof(SK_ID_BUREAU)
    FROM bureau_balance_data
    LIMIT 1
""").fetchone()[0]

print("BUREAU:", bureau_type)
print("BUREAU_BALANCE:", balance_type)


# 2. INSPECT SAMPLE UNMATCHED IDS

query = """
WITH unmatched_ids AS (
    SELECT DISTINCT bb.SK_ID_BUREAU
    FROM bureau_balance_data bb
    LEFT JOIN (
        SELECT DISTINCT SK_ID_BUREAU
        FROM bureau_data
    ) b
    ON bb.SK_ID_BUREAU = b.SK_ID_BUREAU
    WHERE b.SK_ID_BUREAU IS NULL
)
SELECT
    u.SK_ID_BUREAU,
    MIN(bb.MONTHS_BALANCE) AS oldest_month,
    MAX(bb.MONTHS_BALANCE) AS latest_month,
    COUNT(*) AS monthly_records,
    COUNT(DISTINCT bb.STATUS) AS different_statuses
FROM unmatched_ids u
JOIN bureau_balance_data bb
    ON u.SK_ID_BUREAU = bb.SK_ID_BUREAU
GROUP BY u.SK_ID_BUREAU
ORDER BY u.SK_ID_BUREAU
LIMIT 20;
"""

print("\n2. SAMPLE UNMATCHED ACCOUNT DETAILS")
print(con.execute(query).df().to_string(index=False))

print("\nFINAL ID VALIDATION COMPLETED!")

# ==========================================================
# BUREAU BALANCE - COMPREHENSIVE BUSINESS ANALYSIS
# ==========================================================

print("\n" + "=" * 75)
print("BUREAU BALANCE - COMPREHENSIVE BUSINESS ANALYSIS")
print("=" * 75)


# ----------------------------------------------------------
# 1. OVERALL ACCOUNT STATUS DISTRIBUTION
# ----------------------------------------------------------

query = """
SELECT
    STATUS,
    COUNT(*) AS monthly_records,
    COUNT(DISTINCT SK_ID_BUREAU) AS unique_accounts,
    ROUND(
        COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2
    ) AS record_percentage
FROM bureau_balance_data
GROUP BY STATUS
ORDER BY monthly_records DESC;
"""

print("\n1. OVERALL ACCOUNT STATUS DISTRIBUTION")
print(con.execute(query).df().to_string(index=False))


# ----------------------------------------------------------
# 2. MONTHLY STATUS TRENDS
# ----------------------------------------------------------

query = """
SELECT
    MONTHS_BALANCE,
    COUNT(*) AS monthly_records,
    COUNT(DISTINCT SK_ID_BUREAU) AS active_accounts,
    COUNT(*) FILTER (WHERE STATUS = '0') AS no_dpd_records,
    COUNT(*) FILTER (WHERE STATUS IN ('1','2','3','4','5'))
        AS delinquent_records,
    ROUND(
        COUNT(*) FILTER (WHERE STATUS IN ('1','2','3','4','5'))
        * 100.0 / COUNT(*), 2
    ) AS delinquency_percentage
FROM bureau_balance_data
GROUP BY MONTHS_BALANCE
ORDER BY MONTHS_BALANCE DESC;
"""

print("\n2. MONTHLY STATUS TRENDS")
print(con.execute(query).df().to_string(index=False))


# ----------------------------------------------------------
# 3. DELINQUENCY DISTRIBUTION
# ----------------------------------------------------------

query = """
SELECT
    STATUS,
    COUNT(*) AS delinquent_records,
    COUNT(DISTINCT SK_ID_BUREAU) AS affected_accounts,
    ROUND(
        COUNT(*) * 100.0 /
        SUM(COUNT(*)) OVER (), 2
    ) AS percentage
FROM bureau_balance_data
WHERE STATUS IN ('1','2','3','4','5')
GROUP BY STATUS
ORDER BY STATUS;
"""

print("\n3. DELINQUENCY DISTRIBUTION")
print(con.execute(query).df().to_string(index=False))


# ----------------------------------------------------------
# 4. ACCOUNT-LEVEL REPAYMENT BEHAVIOUR
# ----------------------------------------------------------

query = """
WITH account_summary AS (
    SELECT
        SK_ID_BUREAU,
        COUNT(*) AS total_months,
        COUNT(*) FILTER (WHERE STATUS = '0') AS normal_months,
        COUNT(*) FILTER (
            WHERE STATUS IN ('1','2','3','4','5')
        ) AS delinquent_months,
        COUNT(*) FILTER (WHERE STATUS = 'C') AS closed_months,
        COUNT(*) FILTER (WHERE STATUS = 'X') AS unknown_months,
        MAX(
            CASE
                WHEN STATUS IN ('1','2','3','4','5')
                THEN TRY_CAST(STATUS AS INTEGER)
                ELSE NULL
            END
        ) AS highest_delinquency_status
    FROM bureau_balance_data
    GROUP BY SK_ID_BUREAU
)
SELECT
    COUNT(*) AS total_accounts,
    ROUND(AVG(total_months), 2) AS avg_history_months,
    ROUND(AVG(normal_months), 2) AS avg_normal_months,
    ROUND(AVG(delinquent_months), 2) AS avg_delinquent_months,
    COUNT(*) FILTER (WHERE delinquent_months > 0)
        AS accounts_with_delinquency,
    COUNT(*) FILTER (WHERE delinquent_months = 0)
        AS accounts_without_delinquency,
    COUNT(*) FILTER (WHERE highest_delinquency_status = 5)
        AS accounts_with_status_5
FROM account_summary;
"""

print("\n4. ACCOUNT-LEVEL REPAYMENT BEHAVIOUR")
print(con.execute(query).df().to_string(index=False))


# ----------------------------------------------------------
# 5. ACCOUNT HISTORY AND DURATION
# ----------------------------------------------------------

query = """
WITH account_history AS (
    SELECT
        SK_ID_BUREAU,
        COUNT(*) AS history_months
    FROM bureau_balance_data
    GROUP BY SK_ID_BUREAU
)
SELECT
    CASE
        WHEN history_months <= 12 THEN 'Up to 1 year'
        WHEN history_months <= 36 THEN '1-3 years'
        WHEN history_months <= 60 THEN '3-5 years'
        WHEN history_months <= 84 THEN '5-7 years'
        ELSE 'Above 7 years'
    END AS history_group,
    COUNT(*) AS credit_accounts,
    ROUND(
        COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2
    ) AS account_percentage,
    ROUND(AVG(history_months), 2) AS avg_history_months
FROM account_history
GROUP BY history_group
ORDER BY MIN(history_months);
"""

print("\n5. ACCOUNT HISTORY AND DURATION")
print(con.execute(query).df().to_string(index=False))


# ----------------------------------------------------------
# 6. CREDIT ACCOUNT RISK PATTERNS
# ----------------------------------------------------------

query = """
WITH account_summary AS (
    SELECT
        SK_ID_BUREAU,
        COUNT(*) AS history_months,
        COUNT(*) FILTER (
            WHERE STATUS IN ('1','2','3','4','5')
        ) AS delinquent_months,
        MAX(
            CASE
                WHEN STATUS IN ('1','2','3','4','5')
                THEN TRY_CAST(STATUS AS INTEGER)
                ELSE NULL
            END
        ) AS highest_status
    FROM bureau_balance_data
    GROUP BY SK_ID_BUREAU
)
SELECT
    CASE
        WHEN delinquent_months = 0 THEN 'No recorded delinquency'
        WHEN delinquent_months <= 2 THEN '1-2 delinquent months'
        WHEN delinquent_months <= 5 THEN '3-5 delinquent months'
        ELSE 'Above 5 delinquent months'
    END AS delinquency_group,
    COUNT(*) AS credit_accounts,
    ROUND(AVG(history_months), 2) AS avg_history_months,
    ROUND(AVG(delinquent_months), 2) AS avg_delinquent_months,
    COUNT(*) FILTER (WHERE highest_status = 5)
        AS accounts_with_status_5
FROM account_summary
GROUP BY delinquency_group
ORDER BY MIN(delinquent_months);
"""

print("\n6. CREDIT ACCOUNT RISK PATTERNS")
print(con.execute(query).df().to_string(index=False))


# ----------------------------------------------------------
# 7. APPLICANT-LEVEL REPAYMENT PROFILE
# ----------------------------------------------------------

query = """
WITH account_summary AS (
    SELECT
        SK_ID_BUREAU,
        COUNT(*) FILTER (
            WHERE STATUS IN ('1','2','3','4','5')
        ) AS delinquent_months,
        COUNT(*) AS history_months
    FROM bureau_balance_data
    GROUP BY SK_ID_BUREAU
),
applicant_summary AS (
    SELECT
        b.SK_ID_CURR,
        COUNT(*) AS credit_accounts,
        SUM(a.history_months) AS total_history_months,
        COUNT(*) FILTER (WHERE a.delinquent_months > 0)
            AS delinquent_accounts,
        SUM(a.delinquent_months) AS total_delinquent_months
    FROM account_summary a
    INNER JOIN bureau_data b
        ON a.SK_ID_BUREAU = b.SK_ID_BUREAU
    GROUP BY b.SK_ID_CURR
)
SELECT
    COUNT(*) AS applicants_with_matched_history,
    ROUND(AVG(credit_accounts), 2) AS avg_credit_accounts,
    ROUND(AVG(total_history_months), 2) AS avg_history_months,
    ROUND(AVG(delinquent_accounts), 2) AS avg_delinquent_accounts,
    ROUND(AVG(total_delinquent_months), 2)
        AS avg_delinquent_months,
    COUNT(*) FILTER (WHERE delinquent_accounts > 0)
        AS applicants_with_delinquent_accounts
FROM applicant_summary;
"""

print("\n7. APPLICANT-LEVEL REPAYMENT PROFILE")
print(con.execute(query).df().to_string(index=False))


# ----------------------------------------------------------
# 8. BUREAU BALANCE BEHAVIOUR VS CURRENT LOAN DIFFICULTY
# ----------------------------------------------------------

target_tables = con.execute("""
    SELECT table_name
    FROM information_schema.columns
    WHERE column_name = 'TARGET'
    INTERSECT
    SELECT table_name
    FROM information_schema.columns
    WHERE column_name = 'SK_ID_CURR'
""").fetchall()

if target_tables:

    target_table = target_tables[0][0]

    query = f"""
    WITH account_summary AS (
        SELECT
            SK_ID_BUREAU,
            COUNT(*) FILTER (
                WHERE STATUS IN ('1','2','3','4','5')
            ) AS delinquent_months
        FROM bureau_balance_data
        GROUP BY SK_ID_BUREAU
    ),
    applicant_summary AS (
        SELECT
            b.SK_ID_CURR,
            COUNT(*) AS credit_accounts,
            COUNT(*) FILTER (
                WHERE a.delinquent_months > 0
            ) AS delinquent_accounts
        FROM account_summary a
        INNER JOIN bureau_data b
            ON a.SK_ID_BUREAU = b.SK_ID_BUREAU
        GROUP BY b.SK_ID_CURR
    )
    SELECT
        CASE
            WHEN s.SK_ID_CURR IS NULL
                THEN 'No matched Bureau Balance history'
            WHEN s.delinquent_accounts = 0
                THEN 'No recorded delinquent accounts'
            ELSE 'Has recorded delinquent accounts'
        END AS repayment_group,
        COUNT(*) AS applicants,
        SUM(t.TARGET) AS applicants_with_payment_difficulty,
        ROUND(AVG(t.TARGET) * 100, 2)
            AS current_payment_difficulty_rate
    FROM "{target_table}" t
    LEFT JOIN applicant_summary s
        ON t.SK_ID_CURR = s.SK_ID_CURR
    GROUP BY repayment_group
    ORDER BY applicants DESC;
    """

    print("\n8. BUREAU BALANCE VS CURRENT LOAN DIFFICULTY")
    print(con.execute(query).df().to_string(index=False))

else:
    print("\n8. TARGET ANALYSIS SKIPPED")
    print("No table containing both TARGET and SK_ID_CURR was found.")


print("\n" + "=" * 75)
print("BUREAU BALANCE COMPREHENSIVE ANALYSIS COMPLETED")
print("=" * 75)


# ============================================================
# BUREAU BALANCE: APPLICANT-LEVEL COVERAGE VALIDATION
# ============================================================

# 1. Create a list of applicants with matched Bureau Balance history

con.execute("""
CREATE OR REPLACE TEMP VIEW matched_bb_applicants AS
SELECT DISTINCT b.SK_ID_CURR
FROM bureau_data b
INNER JOIN bureau_balance_data bb
    ON b.SK_ID_BUREAU = bb.SK_ID_BUREAU
""")


# 2. Check which tables contain both SK_ID_CURR and TARGET

target_table_check = con.execute("""
SELECT
    table_name,
    COUNT(DISTINCT column_name) AS matching_columns
FROM information_schema.columns
WHERE column_name IN ('SK_ID_CURR', 'TARGET')
GROUP BY table_name
HAVING COUNT(DISTINCT column_name) = 2
ORDER BY table_name
""").fetchdf()

print("\n1. TABLES CONTAINING SK_ID_CURR AND TARGET")
print(target_table_check.to_string(index=False))


# 3. Validate matched and unmatched applicants in application_train

train_coverage = con.execute("""
SELECT
    COUNT(DISTINCT t.SK_ID_CURR) AS total_train_applicants,

    COUNT(DISTINCT CASE
        WHEN m.SK_ID_CURR IS NOT NULL
        THEN t.SK_ID_CURR
    END) AS matched_applicants,

    COUNT(DISTINCT CASE
        WHEN m.SK_ID_CURR IS NULL
        THEN t.SK_ID_CURR
    END) AS unmatched_applicants,

    COUNT(DISTINCT CASE
        WHEN m.SK_ID_CURR IS NOT NULL AND t.TARGET = 1
        THEN t.SK_ID_CURR
    END) AS matched_target_1

FROM application_train_data t
LEFT JOIN matched_bb_applicants m
    ON t.SK_ID_CURR = m.SK_ID_CURR
""").fetchdf()

print("\n2. APPLICATION TRAIN COVERAGE")
print(train_coverage.to_string(index=False))

# ============================================================
# POS CASH BALANCE - DATASET PROFILING
# ============================================================

pos_cash_file_path = str(BASE_DIR / "POS_CASH_balance.csv")

con.execute(f"""
CREATE OR REPLACE TEMP VIEW pos_cash_data AS
SELECT *
FROM read_csv_auto('{pos_cash_file_path}')
""")

# 1. Dataset size
print("\n" + "=" * 70)
print("POS CASH BALANCE - DATASET OVERVIEW")
print("=" * 70)

overview = con.execute("""
SELECT
    COUNT(*) AS total_records,
    COUNT(DISTINCT SK_ID_CURR) AS unique_applicants,
    COUNT(DISTINCT SK_ID_PREV) AS unique_previous_accounts,
    MIN(MONTHS_BALANCE) AS oldest_month,
    MAX(MONTHS_BALANCE) AS latest_month
FROM pos_cash_data
""").fetchdf()

print(overview.to_string(index=False))


# 2. Column names and data types
print("\n1. COLUMN STRUCTURE")

structure = con.execute("""
DESCRIBE pos_cash_data
""").fetchdf()

print(structure.to_string(index=False))


# 3. Missing values
print("\n2. MISSING VALUE ANALYSIS")

missing = con.execute("""
SELECT
    COUNT(*) AS total_records,
    COUNT(*) - COUNT(SK_ID_PREV) AS missing_previous_id,
    COUNT(*) - COUNT(SK_ID_CURR) AS missing_applicant_id,
    COUNT(*) - COUNT(MONTHS_BALANCE) AS missing_month,
    COUNT(*) - COUNT(NAME_CONTRACT_STATUS) AS missing_contract_status,
    COUNT(*) - COUNT(CNT_INSTALMENT) AS missing_installment_count,
    COUNT(*) - COUNT(CNT_INSTALMENT_FUTURE) AS missing_future_installments,
    COUNT(*) - COUNT(SK_DPD) AS missing_dpd,
    COUNT(*) - COUNT(SK_DPD_DEF) AS missing_dpd_def
FROM pos_cash_data
""").fetchdf()

print(missing.to_string(index=False))


# 4. Duplicate record check
print("\n3. DUPLICATE RECORD VALIDATION")

duplicates = con.execute("""
SELECT
    COUNT(*) AS total_records,
    COUNT(DISTINCT
        (SK_ID_PREV, MONTHS_BALANCE)
    ) AS unique_account_months,
    COUNT(*) - COUNT(DISTINCT
        (SK_ID_PREV, MONTHS_BALANCE)
    ) AS duplicate_account_months
FROM pos_cash_data
""").fetchdf()

print(duplicates.to_string(index=False))


# 5. Contract status distribution
print("\n4. CONTRACT STATUS DISTRIBUTION")

status = con.execute("""
SELECT
    NAME_CONTRACT_STATUS,
    COUNT(*) AS monthly_records,
    COUNT(DISTINCT SK_ID_PREV) AS unique_accounts,
    ROUND(
        COUNT(*) * 100.0 /
        SUM(COUNT(*)) OVER (), 2
    ) AS percentage
FROM pos_cash_data
GROUP BY NAME_CONTRACT_STATUS
ORDER BY monthly_records DESC
""").fetchdf()

print(status.to_string(index=False))


# 6. Monthly record distribution
print("\n5. MONTHLY RECORD DISTRIBUTION")

monthly = con.execute("""
SELECT
    MONTHS_BALANCE,
    COUNT(*) AS monthly_records,
    COUNT(DISTINCT SK_ID_PREV) AS unique_accounts
FROM pos_cash_data
GROUP BY MONTHS_BALANCE
ORDER BY MONTHS_BALANCE DESC
""").fetchdf()

print(monthly.to_string(index=False))

print("\nPOS CASH BALANCE INITIAL PROFILING COMPLETED")

# ============================================================
# POS CASH BALANCE - STEP 1
# ADVANCED DATA QUALITY & VALIDATION
# ============================================================

print("\n" + "=" * 70)
print("POS CASH BALANCE - ADVANCED DATA VALIDATION")
print("=" * 70)


# 1. ID UNIQUENESS AND RELATIONSHIPS

print("\n1. ID UNIQUENESS")

id_check = con.execute("""
SELECT
    COUNT(*) AS total_records,
    COUNT(DISTINCT SK_ID_PREV) AS unique_previous_accounts,
    COUNT(DISTINCT SK_ID_CURR) AS unique_applicants,
    COUNT(DISTINCT (SK_ID_PREV, MONTHS_BALANCE))
        AS unique_account_months
FROM pos_cash_data
""").fetchdf()

print(id_check.to_string(index=False))


# 2. CHECK WHETHER ONE PREVIOUS ACCOUNT MAPS TO MULTIPLE APPLICANTS

print("\n2. ACCOUNT-TO-APPLICANT CONSISTENCY")

account_mapping = con.execute("""
SELECT
    COUNT(*) AS affected_accounts
FROM (
    SELECT SK_ID_PREV
    FROM pos_cash_data
    GROUP BY SK_ID_PREV
    HAVING COUNT(DISTINCT SK_ID_CURR) > 1
)
""").fetchdf()

print(account_mapping.to_string(index=False))


# 3. NEGATIVE AND UNUSUAL NUMERIC VALUES

print("\n3. NUMERIC VALUE VALIDATION")

numeric_check = con.execute("""
SELECT
    COUNT(CASE WHEN CNT_INSTALMENT < 0 THEN 1 END)
        AS negative_installment_counts,

    COUNT(CASE WHEN CNT_INSTALMENT_FUTURE < 0 THEN 1 END)
        AS negative_future_installments,

    COUNT(CASE WHEN SK_DPD < 0 THEN 1 END)
        AS negative_dpd_records,

    COUNT(CASE WHEN SK_DPD_DEF < 0 THEN 1 END)
        AS negative_dpd_def_records,

    COUNT(CASE WHEN CNT_INSTALMENT_FUTURE > CNT_INSTALMENT
        THEN 1 END) AS future_installments_above_total

FROM pos_cash_data
""").fetchdf()

print(numeric_check.to_string(index=False))


# 4. DPD VALUE DISTRIBUTION

print("\n4. DPD VALUE DISTRIBUTION")

dpd_distribution = con.execute("""
SELECT
    SK_DPD,
    COUNT(*) AS monthly_records,
    COUNT(DISTINCT SK_ID_PREV) AS unique_accounts
FROM pos_cash_data
GROUP BY SK_DPD
ORDER BY SK_DPD DESC
LIMIT 15
""").fetchdf()

print(dpd_distribution.to_string(index=False))


# 5. CONTRACT STATUS VALIDATION

print("\n5. DISTINCT CONTRACT STATUSES")

contract_status = con.execute("""
SELECT
    NAME_CONTRACT_STATUS,
    COUNT(*) AS records,
    COUNT(DISTINCT SK_ID_PREV) AS accounts
FROM pos_cash_data
GROUP BY NAME_CONTRACT_STATUS
ORDER BY records DESC
""").fetchdf()

print(contract_status.to_string(index=False))


# 6. ACCOUNT HISTORY VALIDATION

print("\n6. ACCOUNT HISTORY DISTRIBUTION")

history_check = con.execute("""
WITH account_history AS (
    SELECT
        SK_ID_PREV,
        COUNT(*) AS history_months,
        MIN(MONTHS_BALANCE) AS oldest_month,
        MAX(MONTHS_BALANCE) AS latest_month
    FROM pos_cash_data
    GROUP BY SK_ID_PREV
)

SELECT
    COUNT(*) AS total_accounts,
    ROUND(AVG(history_months), 2) AS average_history,
    MIN(history_months) AS minimum_history,
    MAX(history_months) AS maximum_history,
    COUNT(CASE WHEN history_months = 1 THEN 1 END)
        AS one_month_accounts,
    COUNT(CASE WHEN history_months > 60 THEN 1 END)
        AS accounts_over_60_months
FROM account_history
""").fetchdf()

print(history_check.to_string(index=False))


print("\nPOS CASH BALANCE STEP 1 VALIDATION COMPLETED")

# ============================================================
# POS CASH BALANCE - STEP 2
# ACCOUNT & CONTRACT ANALYSIS
# ============================================================

print("\n" + "=" * 70)
print("POS CASH BALANCE - ACCOUNT & CONTRACT ANALYSIS")
print("=" * 70)


# 1. ACCOUNT HISTORY GROUPS

print("\n1. ACCOUNT HISTORY DISTRIBUTION")

history_groups = con.execute("""
WITH account_history AS (
    SELECT
        SK_ID_PREV,
        COUNT(*) AS history_months
    FROM pos_cash_data
    GROUP BY SK_ID_PREV
)

SELECT
    CASE
        WHEN history_months <= 3 THEN 'Up to 3 months'
        WHEN history_months <= 6 THEN '4-6 months'
        WHEN history_months <= 12 THEN '7-12 months'
        WHEN history_months <= 24 THEN '13-24 months'
        WHEN history_months <= 60 THEN '25-60 months'
        ELSE 'Above 60 months'
    END AS history_group,

    COUNT(*) AS accounts,

    ROUND(
        COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2
    ) AS percentage,

    ROUND(AVG(history_months), 2) AS average_history

FROM account_history
GROUP BY history_group
ORDER BY
    CASE history_group
        WHEN 'Up to 3 months' THEN 1
        WHEN '4-6 months' THEN 2
        WHEN '7-12 months' THEN 3
        WHEN '13-24 months' THEN 4
        WHEN '25-60 months' THEN 5
        ELSE 6
    END
""").fetchdf()

print(history_groups.to_string(index=False))


# 2. LATEST CONTRACT STATUS OF EACH ACCOUNT

print("\n2. LATEST CONTRACT STATUS")

latest_status = con.execute("""
WITH ranked AS (
    SELECT
        SK_ID_PREV,
        SK_ID_CURR,
        NAME_CONTRACT_STATUS,
        MONTHS_BALANCE,

        ROW_NUMBER() OVER (
            PARTITION BY SK_ID_PREV
            ORDER BY MONTHS_BALANCE DESC
        ) AS rn

    FROM pos_cash_data
)

SELECT
    NAME_CONTRACT_STATUS,
    COUNT(*) AS accounts,

    ROUND(
        COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2
    ) AS percentage

FROM ranked
WHERE rn = 1
GROUP BY NAME_CONTRACT_STATUS
ORDER BY accounts DESC
""").fetchdf()

print(latest_status.to_string(index=False))


# 3. NUMBER OF DIFFERENT STATUSES PER ACCOUNT

print("\n3. STATUS VARIATION PER ACCOUNT")

status_variation = con.execute("""
WITH account_status AS (
    SELECT
        SK_ID_PREV,
        COUNT(DISTINCT NAME_CONTRACT_STATUS)
            AS different_statuses
    FROM pos_cash_data
    GROUP BY SK_ID_PREV
)

SELECT
    different_statuses,
    COUNT(*) AS accounts

FROM account_status
GROUP BY different_statuses
ORDER BY different_statuses
""").fetchdf()

print(status_variation.to_string(index=False))


# 4. ACCOUNT STATUS CHANGES OVER TIME

print("\n4. CONTRACT STATUS TRANSITIONS")

transitions = con.execute("""
WITH status_history AS (
    SELECT
        SK_ID_PREV,
        MONTHS_BALANCE,
        NAME_CONTRACT_STATUS,

        LAG(NAME_CONTRACT_STATUS) OVER (
            PARTITION BY SK_ID_PREV
            ORDER BY MONTHS_BALANCE
        ) AS previous_status

    FROM pos_cash_data
)

SELECT
    previous_status,
    NAME_CONTRACT_STATUS AS current_status,
    COUNT(*) AS transition_records

FROM status_history
WHERE previous_status IS NOT NULL
  AND previous_status <> NAME_CONTRACT_STATUS

GROUP BY previous_status, current_status
ORDER BY transition_records DESC
LIMIT 20
""").fetchdf()

print(transitions.to_string(index=False))


# 5. HISTORY LENGTH BY LATEST CONTRACT STATUS

print("\n5. ACCOUNT HISTORY BY LATEST STATUS")

history_by_status = con.execute("""
WITH ranked AS (
    SELECT
        SK_ID_PREV,
        NAME_CONTRACT_STATUS,

        ROW_NUMBER() OVER (
            PARTITION BY SK_ID_PREV
            ORDER BY MONTHS_BALANCE DESC
        ) AS rn

    FROM pos_cash_data
),

account_history AS (
    SELECT
        SK_ID_PREV,
        COUNT(*) AS history_months
    FROM pos_cash_data
    GROUP BY SK_ID_PREV
)

SELECT
    r.NAME_CONTRACT_STATUS,

    COUNT(*) AS accounts,

    ROUND(AVG(h.history_months), 2)
        AS average_history_months,

    MIN(h.history_months) AS minimum_history,

    MAX(h.history_months) AS maximum_history

FROM ranked r

JOIN account_history h
    ON r.SK_ID_PREV = h.SK_ID_PREV

WHERE r.rn = 1

GROUP BY r.NAME_CONTRACT_STATUS
ORDER BY accounts DESC
""").fetchdf()

print(history_by_status.to_string(index=False))


# 6. ACCOUNT STATUS CONSISTENCY

print("\n6. ACCOUNT STATUS CONSISTENCY")

consistency = con.execute("""
WITH account_status AS (
    SELECT
        SK_ID_PREV,
        COUNT(DISTINCT NAME_CONTRACT_STATUS)
            AS different_statuses
    FROM pos_cash_data
    GROUP BY SK_ID_PREV
)

SELECT
    COUNT(*) AS total_accounts,

    COUNT(CASE WHEN different_statuses = 1 THEN 1 END)
        AS accounts_with_one_status,

    COUNT(CASE WHEN different_statuses > 1 THEN 1 END)
        AS accounts_with_multiple_statuses,

    ROUND(AVG(different_statuses), 2)
        AS average_different_statuses

FROM account_status
""").fetchdf()

print(consistency.to_string(index=False))


print("\nPOS CASH BALANCE STEP 2 COMPLETED")

# ============================================================
# POS CASH BALANCE - STEP 3
# REPAYMENT & DELINQUENCY ANALYSIS
# ============================================================

print("\n" + "=" * 70)
print("POS CASH BALANCE - REPAYMENT & DELINQUENCY ANALYSIS")
print("=" * 70)


# 1. OVERALL DPD PROFILE

print("\n1. OVERALL DPD PROFILE")

dpd_overall = con.execute("""
SELECT
    COUNT(*) AS total_records,

    COUNT(CASE WHEN SK_DPD = 0 THEN 1 END)
        AS records_without_dpd,

    COUNT(CASE WHEN SK_DPD > 0 THEN 1 END)
        AS records_with_dpd,

    ROUND(AVG(SK_DPD), 2) AS average_dpd,

    MEDIAN(SK_DPD) AS median_dpd,

    MAX(SK_DPD) AS maximum_dpd,

    ROUND(AVG(SK_DPD_DEF), 2) AS average_dpd_def,

    MAX(SK_DPD_DEF) AS maximum_dpd_def

FROM pos_cash_data
""").fetchdf()

print(dpd_overall.to_string(index=False))


# 2. DPD SEVERITY DISTRIBUTION

print("\n2. DPD SEVERITY DISTRIBUTION")

dpd_severity = con.execute("""
SELECT
    CASE
        WHEN SK_DPD = 0 THEN 'No recorded delay'
        WHEN SK_DPD BETWEEN 1 AND 30 THEN '1-30 days'
        WHEN SK_DPD BETWEEN 31 AND 60 THEN '31-60 days'
        WHEN SK_DPD BETWEEN 61 AND 90 THEN '61-90 days'
        WHEN SK_DPD BETWEEN 91 AND 120 THEN '91-120 days'
        ELSE 'Above 120 days'
    END AS dpd_group,

    COUNT(*) AS monthly_records,

    COUNT(DISTINCT SK_ID_PREV) AS unique_accounts,

    ROUND(
        COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2
    ) AS percentage

FROM pos_cash_data

GROUP BY dpd_group

ORDER BY
    CASE dpd_group
        WHEN 'No recorded delay' THEN 1
        WHEN '1-30 days' THEN 2
        WHEN '31-60 days' THEN 3
        WHEN '61-90 days' THEN 4
        WHEN '91-120 days' THEN 5
        ELSE 6
    END
""").fetchdf()

print(dpd_severity.to_string(index=False))


# 3. ACCOUNT-LEVEL DELINQUENCY PROFILE

print("\n3. ACCOUNT-LEVEL DELINQUENCY PROFILE")

con.execute("""
CREATE OR REPLACE TEMP VIEW pos_dpd_account_profile AS

SELECT
    SK_ID_PREV,
    SK_ID_CURR,

    COUNT(*) AS history_months,

    MAX(SK_DPD) AS maximum_dpd,

    MAX(SK_DPD_DEF) AS maximum_dpd_def,

    SUM(CASE WHEN SK_DPD > 0 THEN 1 ELSE 0 END)
        AS delinquent_months,

    SUM(CASE WHEN SK_DPD_DEF > 0 THEN 1 ELSE 0 END)
        AS delinquent_months_def,

    AVG(SK_DPD) AS average_dpd,

    AVG(SK_DPD_DEF) AS average_dpd_def

FROM pos_cash_data

GROUP BY SK_ID_PREV, SK_ID_CURR
""")

account_dpd = con.execute("""
SELECT
    COUNT(*) AS total_accounts,

    COUNT(CASE WHEN delinquent_months > 0 THEN 1 END)
        AS accounts_with_dpd,

    COUNT(CASE WHEN delinquent_months = 0 THEN 1 END)
        AS accounts_without_dpd,

    COUNT(CASE WHEN delinquent_months_def > 0 THEN 1 END)
        AS accounts_with_dpd_def,

    ROUND(AVG(delinquent_months), 2)
        AS average_delinquent_months,

    ROUND(AVG(maximum_dpd), 2)
        AS average_maximum_dpd,

    MAX(maximum_dpd) AS highest_account_dpd

FROM pos_dpd_account_profile
""").fetchdf()

print(account_dpd.to_string(index=False))


# 4. DELINQUENCY FREQUENCY GROUPS

print("\n4. DELINQUENCY FREQUENCY GROUPS")

frequency_groups = con.execute("""
SELECT
    CASE
        WHEN delinquent_months = 0 THEN 'No delinquency'
        WHEN delinquent_months BETWEEN 1 AND 2 THEN '1-2 months'
        WHEN delinquent_months BETWEEN 3 AND 5 THEN '3-5 months'
        WHEN delinquent_months BETWEEN 6 AND 12 THEN '6-12 months'
        ELSE 'Above 12 months'
    END AS delinquency_group,

    COUNT(*) AS accounts,

    ROUND(AVG(maximum_dpd), 2) AS average_maximum_dpd,

    ROUND(AVG(history_months), 2) AS average_history_months

FROM pos_dpd_account_profile

GROUP BY delinquency_group

ORDER BY
    CASE delinquency_group
        WHEN 'No delinquency' THEN 1
        WHEN '1-2 months' THEN 2
        WHEN '3-5 months' THEN 3
        WHEN '6-12 months' THEN 4
        ELSE 5
    END
""").fetchdf()

print(frequency_groups.to_string(index=False))


# 5. COMPARISON OF DPD AND DPD_DEF

print("\n5. DPD VS DPD_DEF COMPARISON")

dpd_comparison = con.execute("""
SELECT
    CASE
        WHEN SK_DPD > 0 AND SK_DPD_DEF > 0
            THEN 'Both positive'

        WHEN SK_DPD > 0 AND SK_DPD_DEF = 0
            THEN 'Only DPD positive'

        WHEN SK_DPD = 0 AND SK_DPD_DEF > 0
            THEN 'Only DPD_DEF positive'

        ELSE 'Both zero'
    END AS comparison_group,

    COUNT(*) AS monthly_records,

    COUNT(DISTINCT SK_ID_PREV) AS unique_accounts

FROM pos_cash_data

GROUP BY comparison_group

ORDER BY monthly_records DESC
""").fetchdf()

print(dpd_comparison.to_string(index=False))


# 6. HIGH DPD INVESTIGATION

print("\n6. HIGH DPD INVESTIGATION")

high_dpd = con.execute("""
SELECT
    SK_ID_PREV,
    SK_ID_CURR,

    COUNT(*) AS history_months,

    MAX(SK_DPD) AS maximum_dpd,

    MAX(SK_DPD_DEF) AS maximum_dpd_def,

    SUM(CASE WHEN SK_DPD > 120 THEN 1 ELSE 0 END)
        AS months_above_120_dpd

FROM pos_cash_data

GROUP BY SK_ID_PREV, SK_ID_CURR

HAVING MAX(SK_DPD) > 120

ORDER BY maximum_dpd DESC

LIMIT 20
""").fetchdf()

print(high_dpd.to_string(index=False))


# 7. DELINQUENCY BY LATEST CONTRACT STATUS

print("\n7. DELINQUENCY BY LATEST CONTRACT STATUS")

status_dpd = con.execute("""
WITH latest_status AS (
    SELECT
        SK_ID_PREV,
        NAME_CONTRACT_STATUS,

        ROW_NUMBER() OVER (
            PARTITION BY SK_ID_PREV
            ORDER BY MONTHS_BALANCE DESC
        ) AS rn

    FROM pos_cash_data
)

SELECT
    l.NAME_CONTRACT_STATUS,

    COUNT(*) AS accounts,

    COUNT(CASE WHEN p.delinquent_months > 0 THEN 1 END)
        AS accounts_with_dpd,

    ROUND(
        COUNT(CASE WHEN p.delinquent_months > 0 THEN 1 END)
        * 100.0 / COUNT(*), 2
    ) AS delinquency_percentage,

    ROUND(AVG(p.maximum_dpd), 2)
        AS average_maximum_dpd

FROM latest_status l

JOIN pos_dpd_account_profile p
    ON l.SK_ID_PREV = p.SK_ID_PREV

WHERE l.rn = 1

GROUP BY l.NAME_CONTRACT_STATUS

ORDER BY accounts DESC
""").fetchdf()

print(status_dpd.to_string(index=False))


print("\nPOS CASH BALANCE STEP 3 COMPLETED")


# ============================================================
# POS CASH BALANCE - STEP 4
# APPLICANT-LEVEL REPAYMENT BEHAVIOUR
# ============================================================

# 1. CREATE ACCOUNT-LEVEL PROFILE

con.execute("""
CREATE OR REPLACE TEMP VIEW pos_account_profile AS
SELECT
    SK_ID_CURR,
    SK_ID_PREV,

    COUNT(*) AS history_months,

    COUNT(*) FILTER (WHERE SK_DPD > 0)
        AS delinquent_months,

    COUNT(*) FILTER (WHERE SK_DPD_DEF > 0)
        AS delinquent_months_def,

    MAX(SK_DPD) AS maximum_dpd,

    MAX(SK_DPD_DEF) AS maximum_dpd_def,

    AVG(SK_DPD) AS average_dpd,

    MAX(CASE
        WHEN NAME_CONTRACT_STATUS = 'Active' THEN 1
        ELSE 0
    END) AS has_active_status

FROM pos_cash_data

GROUP BY SK_ID_CURR, SK_ID_PREV
""")


# 2. CREATE APPLICANT-LEVEL SUMMARY

con.execute("""
CREATE OR REPLACE TEMP VIEW applicant_summary AS
SELECT
    SK_ID_CURR,

    COUNT(*) AS total_previous_accounts,

    SUM(history_months) AS total_history_months,

    SUM(delinquent_months) AS total_delinquent_months,

    COUNT(*) FILTER (
        WHERE delinquent_months > 0
    ) AS delinquent_accounts,

    COUNT(*) FILTER (
        WHERE delinquent_months_def > 0
    ) AS delinquent_accounts_def,

    MAX(maximum_dpd) AS highest_dpd,

    MAX(maximum_dpd_def) AS highest_dpd_def,

    AVG(maximum_dpd) AS average_account_max_dpd,

    AVG(history_months) AS average_account_history,

    SUM(has_active_status) AS accounts_with_active_status

FROM pos_account_profile

GROUP BY SK_ID_CURR
""")


# 3. APPLICANT-LEVEL DATA COVERAGE

print("=" * 70)
print("1. APPLICANT-LEVEL DATA COVERAGE")
print("=" * 70)

print(con.execute("""
SELECT
    COUNT(*) AS applicants,
    SUM(total_previous_accounts) AS total_accounts,
    AVG(total_previous_accounts) AS avg_accounts_per_applicant,
    AVG(total_history_months) AS avg_monthly_records,
    MAX(total_previous_accounts) AS maximum_accounts
FROM applicant_summary
""").fetchdf().to_string(index=False))


# 4. APPLICANT DELINQUENCY DISTRIBUTION

print("\n" + "=" * 70)
print("2. APPLICANT DELINQUENCY DISTRIBUTION")
print("=" * 70)

print(con.execute("""
SELECT
    CASE
        WHEN delinquent_accounts = 0
            THEN 'No delinquent accounts'
        WHEN delinquent_accounts = 1
            THEN '1 delinquent account'
        WHEN delinquent_accounts BETWEEN 2 AND 3
            THEN '2-3 delinquent accounts'
        WHEN delinquent_accounts BETWEEN 4 AND 5
            THEN '4-5 delinquent accounts'
        ELSE 'Above 5 delinquent accounts'
    END AS delinquency_group,

    COUNT(*) AS applicants,

    ROUND(
        AVG(delinquent_accounts), 2
    ) AS avg_delinquent_accounts,

    ROUND(
        AVG(highest_dpd), 2
    ) AS average_highest_dpd,

    ROUND(
        AVG(total_history_months), 2
    ) AS average_history_months

FROM applicant_summary

GROUP BY 1

ORDER BY
    CASE delinquency_group
        WHEN 'No delinquent accounts' THEN 1
        WHEN '1 delinquent account' THEN 2
        WHEN '2-3 delinquent accounts' THEN 3
        WHEN '4-5 delinquent accounts' THEN 4
        ELSE 5
    END
""").fetchdf().to_string(index=False))


# 5. CONNECT WITH APPLICATION TRAIN DATA

print("\n" + "=" * 70)
print("3. APPLICANT DELINQUENCY VS TARGET")
print("=" * 70)

print(con.execute("""
SELECT
    CASE
        WHEN p.SK_ID_CURR IS NULL
            THEN 'No POS/CASH history'

        WHEN p.delinquent_accounts > 0
            THEN 'Has delinquent accounts'

        ELSE 'No recorded delinquent accounts'
    END AS repayment_group,

    COUNT(*) AS applicants,

    SUM(t.TARGET) AS applicants_with_payment_difficulty,

    ROUND(
        AVG(t.TARGET) * 100, 2
    ) AS payment_difficulty_percentage,

    ROUND(
        AVG(p.total_previous_accounts), 2
    ) AS avg_previous_accounts,

    ROUND(
        AVG(p.highest_dpd), 2
    ) AS average_highest_dpd

FROM application_train_data t

LEFT JOIN applicant_summary p
    ON t.SK_ID_CURR = p.SK_ID_CURR

GROUP BY 1

ORDER BY applicants DESC
""").fetchdf().to_string(index=False))


# 6. TARGET VS DELINQUENCY SEVERITY

print("\n" + "=" * 70)
print("4. TARGET VS DELINQUENCY SEVERITY")
print("=" * 70)

print(con.execute("""
SELECT
    t.TARGET,

    COUNT(*) AS applicants,

    ROUND(
        AVG(p.delinquent_accounts), 2
    ) AS avg_delinquent_accounts,

    ROUND(
        AVG(p.total_delinquent_months), 2
    ) AS avg_delinquent_months,

    ROUND(
        AVG(p.highest_dpd), 2
    ) AS average_highest_dpd,

    ROUND(
        AVG(p.highest_dpd_def), 2
    ) AS average_highest_dpd_def

FROM application_train_data t

INNER JOIN applicant_summary p
    ON t.SK_ID_CURR = p.SK_ID_CURR

GROUP BY t.TARGET

ORDER BY t.TARGET
""").fetchdf().to_string(index=False))


# 7. IDENTIFY HIGH-RISK APPLICANTS

print("\n" + "=" * 70)
print("5. HIGH-RISK APPLICANTS")
print("=" * 70)

print(con.execute("""
SELECT
    SK_ID_CURR,
    total_previous_accounts,
    delinquent_accounts,
    total_delinquent_months,
    highest_dpd,
    highest_dpd_def,
    total_history_months

FROM applicant_summary

WHERE delinquent_accounts >= 3

ORDER BY
    highest_dpd DESC,
    delinquent_accounts DESC

LIMIT 20
""").fetchdf().to_string(index=False))


print("\n" + "=" * 70)
print("POS CASH BALANCE STEP 4 COMPLETED")
print("=" * 70)

# ============================================================
# POS CASH BALANCE - STEP 5
# INSTALLMENT & CONTRACT PROGRESS ANALYSIS
# ============================================================


# 1. CONTRACT STATUS DISTRIBUTION

print("=" * 75)
print("1. CONTRACT STATUS DISTRIBUTION")
print("=" * 75)

print(con.execute("""
SELECT
    NAME_CONTRACT_STATUS,
    COUNT(*) AS monthly_records,
    COUNT(DISTINCT SK_ID_PREV) AS unique_accounts,
    COUNT(DISTINCT SK_ID_CURR) AS unique_applicants,
    ROUND(
        COUNT(*) * 100.0 /
        (SELECT COUNT(*) FROM pos_cash_data), 2
    ) AS record_percentage
FROM pos_cash_data
GROUP BY NAME_CONTRACT_STATUS
ORDER BY monthly_records DESC
""").fetchdf().to_string(index=False))


# 2. CONTRACT DURATION ANALYSIS

print("\n" + "=" * 75)
print("2. CONTRACT DURATION ANALYSIS")
print("=" * 75)

print(con.execute("""
WITH contract_duration AS (
    SELECT
        SK_ID_PREV,
        SK_ID_CURR,
        COUNT(*) AS history_months,
        MIN(MONTHS_BALANCE) AS oldest_month,
        MAX(MONTHS_BALANCE) AS latest_month
    FROM pos_cash_data
    GROUP BY SK_ID_PREV, SK_ID_CURR
)
SELECT
    CASE
        WHEN history_months <= 6 THEN 'Up to 6 months'
        WHEN history_months <= 12 THEN '7-12 months'
        WHEN history_months <= 24 THEN '13-24 months'
        WHEN history_months <= 48 THEN '25-48 months'
        ELSE 'Above 48 months'
    END AS duration_group,

    COUNT(*) AS contracts,
    ROUND(AVG(history_months), 2) AS avg_duration,
    ROUND(AVG(oldest_month), 2) AS avg_oldest_month

FROM contract_duration
GROUP BY 1
ORDER BY
    CASE duration_group
        WHEN 'Up to 6 months' THEN 1
        WHEN '7-12 months' THEN 2
        WHEN '13-24 months' THEN 3
        WHEN '25-48 months' THEN 4
        ELSE 5
    END
""").fetchdf().to_string(index=False))


# 3. CONTRACT STATUS PROGRESSION

print("\n" + "=" * 75)
print("3. CONTRACT STATUS PROGRESSION")
print("=" * 75)

print(con.execute("""
WITH contract_status AS (
    SELECT
        SK_ID_PREV,
        SK_ID_CURR,
        COUNT(*) AS history_months,

        COUNT(DISTINCT NAME_CONTRACT_STATUS)
            AS different_statuses,

        FIRST(NAME_CONTRACT_STATUS
            ORDER BY MONTHS_BALANCE DESC)
            AS latest_status,

        FIRST(NAME_CONTRACT_STATUS
            ORDER BY MONTHS_BALANCE ASC)
            AS earliest_status

    FROM pos_cash_data
    GROUP BY SK_ID_PREV, SK_ID_CURR
)
SELECT
    latest_status,
    COUNT(*) AS contracts,
    ROUND(AVG(history_months), 2)
        AS avg_history_months,

    ROUND(AVG(different_statuses), 2)
        AS avg_different_statuses,

    COUNT(*) FILTER (
        WHERE earliest_status <> latest_status
    ) AS contracts_with_status_change

FROM contract_status
GROUP BY latest_status
ORDER BY contracts DESC
""").fetchdf().to_string(index=False))


# 4. MONTHLY STATUS PATTERN

print("\n" + "=" * 75)
print("4. MONTHLY STATUS PATTERN")
print("=" * 75)

print(con.execute("""
SELECT
    NAME_CONTRACT_STATUS,
    COUNT(DISTINCT MONTHS_BALANCE)
        AS months_with_status,

    COUNT(*) AS total_records,

    ROUND(
        AVG(monthly_count), 2
    ) AS avg_records_per_month,

    MIN(MONTHS_BALANCE) AS oldest_month,
    MAX(MONTHS_BALANCE) AS latest_month

FROM (
    SELECT
        MONTHS_BALANCE,
        NAME_CONTRACT_STATUS,
        COUNT(*) AS monthly_count
    FROM pos_cash_data
    GROUP BY MONTHS_BALANCE, NAME_CONTRACT_STATUS
)
GROUP BY NAME_CONTRACT_STATUS
ORDER BY total_records DESC
""").fetchdf().to_string(index=False))


# 5. LONG-DURATION CONTRACT INVESTIGATION

print("\n" + "=" * 75)
print("5. LONG-DURATION CONTRACT INVESTIGATION")
print("=" * 75)

print(con.execute("""
SELECT
    SK_ID_PREV,
    SK_ID_CURR,
    COUNT(*) AS history_months,

    MIN(MONTHS_BALANCE) AS oldest_month,
    MAX(MONTHS_BALANCE) AS latest_month,

    COUNT(DISTINCT NAME_CONTRACT_STATUS)
        AS different_statuses,

    FIRST(NAME_CONTRACT_STATUS
        ORDER BY MONTHS_BALANCE DESC)
        AS latest_status

FROM pos_cash_data

GROUP BY SK_ID_PREV, SK_ID_CURR

ORDER BY history_months DESC

LIMIT 20
""").fetchdf().to_string(index=False))


# 6. STATUS CONSISTENCY ANALYSIS

print("\n" + "=" * 75)
print("6. STATUS CONSISTENCY ANALYSIS")
print("=" * 75)

print(con.execute("""
WITH status_profile AS (
    SELECT
        SK_ID_PREV,
        SK_ID_CURR,
        COUNT(*) AS history_months,

        COUNT(DISTINCT NAME_CONTRACT_STATUS)
            AS different_statuses

    FROM pos_cash_data
    GROUP BY SK_ID_PREV, SK_ID_CURR
)
SELECT
    CASE
        WHEN different_statuses = 1
            THEN 'One consistent status'

        WHEN different_statuses = 2
            THEN 'Two different statuses'

        WHEN different_statuses = 3
            THEN 'Three different statuses'

        ELSE 'Four or more statuses'
    END AS status_pattern,

    COUNT(*) AS contracts,

    ROUND(AVG(history_months), 2)
        AS avg_history_months

FROM status_profile
GROUP BY 1
ORDER BY contracts DESC
""").fetchdf().to_string(index=False))


print("\n" + "=" * 75)
print("POS CASH BALANCE STEP 5 COMPLETED")
print("=" * 75)


# ============================================================
# INSTALLMENTS PAYMENTS - DATASET PROFILING
# ============================================================

installments_file_path =str(BASE_DIR / "installments_payments.csv")

# Load dataset
con.execute(f"""
    CREATE OR REPLACE VIEW installments_data AS
    SELECT *
    FROM read_csv_auto('{installments_file_path}', header=True)
""")

# 1. DATASET STRUCTURE
print("\n" + "=" * 70)
print("1. DATASET STRUCTURE")
print("=" * 70)

print(con.execute("""
    DESCRIBE installments_data
""").df())

# 2. TOTAL RECORDS AND COLUMNS
print("\n" + "=" * 70)
print("2. DATASET SIZE")
print("=" * 70)

print(con.execute("""
    SELECT
        COUNT(*) AS total_records
    FROM installments_data
""").df())

print("Total columns:",
      len(con.execute("DESCRIBE installments_data").df()))

# 3. SAMPLE RECORDS
print("\n" + "=" * 70)
print("3. SAMPLE RECORDS")
print("=" * 70)

print(con.execute("""
    SELECT *
    FROM installments_data
    LIMIT 10
""").df())

# 4. MISSING VALUE ANALYSIS
print("\n" + "=" * 70)
print("4. MISSING VALUE ANALYSIS")
print("=" * 70)

columns = con.execute(
    "DESCRIBE installments_data"
).df()["column_name"].tolist()

for column in columns:
    result = con.execute(f"""
        SELECT
            COUNT(*) AS total_records,
            COUNT(*) FILTER (
                WHERE "{column}" IS NULL
            ) AS missing_values
        FROM installments_data
    """).fetchone()

    total, missing = result

    print(f"{column}: {missing:,} missing ({missing / total * 100:.2f}%)")

# 5. DUPLICATE ANALYSIS
print("\n" + "=" * 70)
print("5. DUPLICATE ANALYSIS")
print("=" * 70)

duplicate_result = con.execute("""
    SELECT
        COUNT(*) AS total_records,
        COUNT(*) - (
            SELECT COUNT(*)
            FROM (SELECT DISTINCT * FROM installments_data)
        ) AS duplicate_records
    FROM installments_data
""").df()

print(duplicate_result)

print("\nINSTALLMENTS PAYMENTS DATASET PROFILING COMPLETED")

# ============================================================
# INSTALLMENTS PAYMENTS - BATCH 2
# PAYMENT BEHAVIOUR ANALYSIS
# ============================================================

print("\n" + "=" * 75)
print("INSTALLMENTS PAYMENTS - PAYMENT BEHAVIOUR ANALYSIS")
print("=" * 75)


# 1. PAYMENT STATUS DISTRIBUTION

print("\n1. PAYMENT STATUS DISTRIBUTION")

print(con.execute("""
    SELECT
        CASE
            WHEN DAYS_ENTRY_PAYMENT IS NULL
                THEN 'Missing Payment Information'
            WHEN DAYS_ENTRY_PAYMENT > DAYS_INSTALMENT
                THEN 'Late Payment'
            WHEN DAYS_ENTRY_PAYMENT < DAYS_INSTALMENT
                THEN 'Early Payment'
            ELSE 'On-Time Payment'
        END AS payment_status,

        COUNT(*) AS total_records,

        ROUND(
            COUNT(*) * 100.0 / SUM(COUNT(*)) OVER(),
            2
        ) AS percentage

    FROM installments_data
    GROUP BY payment_status
    ORDER BY total_records DESC
""").df())


# 2. PAYMENT DELAY ANALYSIS

print("\n2. PAYMENT DELAY ANALYSIS")

print(con.execute("""
    SELECT
        COUNT(*) AS total_payment_records,

        COUNT(DAYS_ENTRY_PAYMENT) AS records_with_payment_date,

        ROUND(
            AVG(
                DAYS_ENTRY_PAYMENT - DAYS_INSTALMENT
            ) FILTER (
                WHERE DAYS_ENTRY_PAYMENT IS NOT NULL
            ), 2
        ) AS average_payment_delay_days,

        MAX(
            DAYS_ENTRY_PAYMENT - DAYS_INSTALMENT
        ) AS maximum_payment_delay_days,

        MIN(
            DAYS_ENTRY_PAYMENT - DAYS_INSTALMENT
        ) AS maximum_early_payment_days

    FROM installments_data
""").df())


# 3. PAYMENT AMOUNT COMPARISON

print("\n3. EXPECTED VS ACTUAL PAYMENT ANALYSIS")

print(con.execute("""
    SELECT
        COUNT(*) AS total_records,

        ROUND(SUM(AMT_INSTALMENT), 2)
            AS total_expected_amount,

        ROUND(SUM(AMT_PAYMENT), 2)
            AS total_actual_payment,

        ROUND(
            SUM(AMT_INSTALMENT) - SUM(AMT_PAYMENT),
            2
        ) AS overall_payment_difference,

        ROUND(
            AVG(AMT_INSTALMENT),
            2
        ) AS average_expected_payment,

        ROUND(
            AVG(AMT_PAYMENT),
            2
        ) AS average_actual_payment

    FROM installments_data
""").df())


# 4. UNDERPAYMENT AND OVERPAYMENT ANALYSIS

print("\n4. UNDERPAYMENT AND OVERPAYMENT ANALYSIS")

print(con.execute("""
    SELECT
        CASE
            WHEN AMT_PAYMENT IS NULL
                THEN 'Missing Payment Amount'

            WHEN AMT_PAYMENT < AMT_INSTALMENT
                THEN 'Underpayment'

            WHEN AMT_PAYMENT > AMT_INSTALMENT
                THEN 'Overpayment'

            ELSE 'Exact Payment'
        END AS payment_category,

        COUNT(*) AS total_records,

        ROUND(
            COUNT(*) * 100.0 / SUM(COUNT(*)) OVER(),
            2
        ) AS percentage

    FROM installments_data
    GROUP BY payment_category
    ORDER BY total_records DESC
""").df())


# 5. PAYMENT DELAY GROUP ANALYSIS

print("\n5. PAYMENT DELAY GROUP ANALYSIS")

print(con.execute("""
    SELECT
        CASE
            WHEN DAYS_ENTRY_PAYMENT IS NULL
                THEN 'Missing Payment Date'

            WHEN DAYS_ENTRY_PAYMENT - DAYS_INSTALMENT < 0
                THEN 'Early Payment'

            WHEN DAYS_ENTRY_PAYMENT - DAYS_INSTALMENT = 0
                THEN 'On Time'

            WHEN DAYS_ENTRY_PAYMENT - DAYS_INSTALMENT BETWEEN 1 AND 7
                THEN '1-7 Days Late'

            WHEN DAYS_ENTRY_PAYMENT - DAYS_INSTALMENT BETWEEN 8 AND 30
                THEN '8-30 Days Late'

            ELSE 'More Than 30 Days Late'
        END AS delay_category,

        COUNT(*) AS total_records,

        ROUND(
            COUNT(*) * 100.0 / SUM(COUNT(*)) OVER(),
            2
        ) AS percentage

    FROM installments_data
    GROUP BY delay_category
    ORDER BY total_records DESC
""").df())


print("\n" + "=" * 75)
print("INSTALLMENTS PAYMENTS BATCH 2 COMPLETED")
print("=" * 75)

# ============================================================
# INSTALLMENTS PAYMENTS - BATCH 3
# CUSTOMER REPAYMENT RISK ANALYSIS
# ============================================================

print("\n" + "=" * 75)
print("INSTALLMENTS PAYMENTS - CUSTOMER REPAYMENT RISK ANALYSIS")
print("=" * 75)


# 1. CREATE INSTALMENT-LEVEL DATA

con.execute("""
    CREATE OR REPLACE TEMP VIEW installment_level_data AS

    SELECT
        SK_ID_CURR,
        SK_ID_PREV,
        NUM_INSTALMENT_VERSION,
        NUM_INSTALMENT_NUMBER,

        MAX(AMT_INSTALMENT) AS expected_amount,

        SUM(AMT_PAYMENT) AS actual_amount,

        MAX(DAYS_INSTALMENT) AS scheduled_date,

        MAX(DAYS_ENTRY_PAYMENT) AS actual_payment_date

    FROM installments_data

    GROUP BY
        SK_ID_CURR,
        SK_ID_PREV,
        NUM_INSTALMENT_VERSION,
        NUM_INSTALMENT_NUMBER
""")


# 2. CUSTOMER REPAYMENT SUMMARY

print("\n1. CUSTOMER REPAYMENT SUMMARY")

con.execute("""
    CREATE OR REPLACE TEMP VIEW customer_repayment_summary AS

    SELECT
        SK_ID_CURR,

        COUNT(*) AS total_installments,

        COUNT(*) FILTER (
            WHERE actual_payment_date > scheduled_date
        ) AS late_installments,

        COUNT(*) FILTER (
            WHERE actual_payment_date < scheduled_date
        ) AS early_installments,

        COUNT(*) FILTER (
            WHERE actual_payment_date = scheduled_date
        ) AS ontime_installments,

        COUNT(*) FILTER (
            WHERE actual_amount < expected_amount
        ) AS underpaid_installments,

        COUNT(*) FILTER (
            WHERE actual_amount > expected_amount
        ) AS overpaid_installments,

        ROUND(
            AVG(actual_payment_date - scheduled_date)
            FILTER (WHERE actual_payment_date IS NOT NULL),
            2
        ) AS average_payment_delay,

        ROUND(SUM(expected_amount), 2)
            AS total_expected_amount,

        ROUND(SUM(actual_amount), 2)
            AS total_actual_amount,

        ROUND(
            SUM(GREATEST(expected_amount - actual_amount, 0)),
            2
        ) AS total_payment_shortfall

    FROM installment_level_data

    GROUP BY SK_ID_CURR
""")

print(con.execute("""
    SELECT *
    FROM customer_repayment_summary
    LIMIT 10
""").df())


# 3. CUSTOMER LATE PAYMENT DISTRIBUTION

print("\n2. CUSTOMER LATE PAYMENT DISTRIBUTION")

print(con.execute("""
    SELECT
        CASE
            WHEN late_installments = 0
                THEN 'No Late Payments'

            WHEN late_installments BETWEEN 1 AND 5
                THEN '1-5 Late Payments'

            WHEN late_installments BETWEEN 6 AND 10
                THEN '6-10 Late Payments'

            ELSE 'More Than 10 Late Payments'
        END AS late_payment_category,

        COUNT(*) AS total_customers

    FROM customer_repayment_summary

    GROUP BY late_payment_category

    ORDER BY total_customers DESC
""").df())


# 4. CUSTOMERS WITH HIGHEST LATE PAYMENT FREQUENCY

print("\n3. TOP CUSTOMERS BY LATE PAYMENT FREQUENCY")

print(con.execute("""
    SELECT
        SK_ID_CURR,
        total_installments,
        late_installments,

        ROUND(
            late_installments * 100.0 /
            NULLIF(total_installments, 0),
            2
        ) AS late_payment_percentage,

        average_payment_delay

    FROM customer_repayment_summary

    WHERE total_installments >= 10

    ORDER BY late_payment_percentage DESC,
             late_installments DESC

    LIMIT 20
""").df())


# 5. CUSTOMERS WITH REPEATED UNDERPAYMENTS

print("\n4. CUSTOMERS WITH REPEATED UNDERPAYMENTS")

print(con.execute("""
    SELECT
        SK_ID_CURR,
        total_installments,
        underpaid_installments,

        ROUND(
            underpaid_installments * 100.0 /
            NULLIF(total_installments, 0),
            2
        ) AS underpayment_percentage,

        total_payment_shortfall

    FROM customer_repayment_summary

    WHERE underpaid_installments > 0

    ORDER BY underpaid_installments DESC,
             total_payment_shortfall DESC

    LIMIT 20
""").df())


# 6. OVERALL CUSTOMER REPAYMENT RISK PROFILE

print("\n5. OVERALL CUSTOMER REPAYMENT RISK PROFILE")

print(con.execute("""
    SELECT
        COUNT(*) AS total_customers,

        COUNT(*) FILTER (
            WHERE late_installments > 0
        ) AS customers_with_late_payments,

        COUNT(*) FILTER (
            WHERE underpaid_installments > 0
        ) AS customers_with_underpayments,

        COUNT(*) FILTER (
            WHERE late_installments > 5
        ) AS customers_with_repeated_late_payments,

        ROUND(
            AVG(late_installments * 100.0 /
                NULLIF(total_installments, 0)),
            2
        ) AS average_customer_late_payment_percentage,

        ROUND(SUM(total_payment_shortfall), 2)
            AS total_payment_shortfall

    FROM customer_repayment_summary
""").df())


print("\n" + "=" * 75)
print("INSTALLMENTS PAYMENTS BATCH 3 COMPLETED")
print("=" * 75)

print("\n" + "=" * 75)
print("UNDERPAYMENT VALIDATION")
print("=" * 75)

print(con.execute("""
    SELECT
        COUNT(*) AS total_installments,

        COUNT(*) FILTER (
            WHERE actual_amount < expected_amount
        ) AS underpaid_installments,

        COUNT(*) FILTER (
            WHERE actual_amount IS NULL
        ) AS missing_actual_amount,

        ROUND(
            SUM(
                CASE
                    WHEN actual_amount < expected_amount
                    THEN expected_amount - actual_amount
                    ELSE 0
                END
            ), 2
        ) AS calculated_payment_shortfall,

        ROUND(
            MAX(expected_amount - actual_amount)
                FILTER (WHERE actual_amount < expected_amount),
            2
        ) AS maximum_single_installment_shortfall

    FROM installment_level_data
""").df())

print("\nTOP 10 CUSTOMERS WITH HIGHEST PAYMENT SHORTFALL")

print(con.execute("""
    SELECT
        SK_ID_CURR,
        total_installments,
        underpaid_installments,
        total_payment_shortfall

    FROM customer_repayment_summary

    WHERE total_payment_shortfall > 0

    ORDER BY total_payment_shortfall DESC

    LIMIT 10
""").df())
print(con.execute("""
    SELECT
        COUNT(*) AS total_customers,

        COUNT(*) FILTER (
            WHERE underpaid_installments > 0
        ) AS customers_with_underpayments,

        COUNT(*) FILTER (
            WHERE total_payment_shortfall > 0
        ) AS customers_with_positive_shortfall,

        ROUND(
            SUM(total_payment_shortfall), 2
        ) AS total_customer_shortfall

    FROM customer_repayment_summary
""").df())

print("\nTOP 10 BY PAYMENT SHORTFALL")

print(con.execute("""
    SELECT
        SK_ID_CURR,
        underpaid_installments,
        total_payment_shortfall

    FROM customer_repayment_summary

    WHERE total_payment_shortfall > 0

    ORDER BY total_payment_shortfall DESC

    LIMIT 10
""").df())


# ============================================================
# INSTALLMENTS PAYMENTS - BATCH 4
# REPAYMENT BEHAVIOUR VS LOAN DEFAULT
# ============================================================

print("\n" + "=" * 75)
print("REPAYMENT BEHAVIOUR VS LOAN DEFAULT ANALYSIS")
print("=" * 75)

# LOAD APPLICATION TARGET DATA

application_train_path = str(BASE_DIR / "application_train.csv")

con.execute(f"""
    CREATE OR REPLACE TEMP VIEW application_target_data AS

    SELECT
        SK_ID_CURR,
        TARGET

    FROM read_csv_auto('{application_train_path}', header=True)
""")


# 1. CUSTOMER MATCHING VALIDATION

print("\n1. CUSTOMER MATCHING VALIDATION")

print(con.execute("""
    SELECT
        COUNT(*) AS repayment_customers,

        COUNT(a.SK_ID_CURR) AS matched_train_customers,

        COUNT(*) - COUNT(a.SK_ID_CURR)
            AS unmatched_customers

    FROM customer_repayment_summary r

    LEFT JOIN application_target_data a
        ON r.SK_ID_CURR = a.SK_ID_CURR
""").df())


# 2. DEFAULT RATE BY LATE PAYMENT FREQUENCY

print("\n2. DEFAULT RATE BY LATE PAYMENT FREQUENCY")

print(con.execute("""
    SELECT

        CASE
            WHEN r.late_installments = 0
                THEN 'No Late Payments'

            WHEN r.late_installments BETWEEN 1 AND 5
                THEN '1-5 Late Payments'

            WHEN r.late_installments BETWEEN 6 AND 10
                THEN '6-10 Late Payments'

            ELSE 'More Than 10 Late Payments'
        END AS repayment_category,

        COUNT(*) AS total_customers,

        SUM(a.TARGET) AS customers_with_payment_difficulties,

        ROUND(
            AVG(a.TARGET) * 100,
            2
        ) AS default_rate_percentage

    FROM customer_repayment_summary r

    INNER JOIN application_target_data a
        ON r.SK_ID_CURR = a.SK_ID_CURR

    GROUP BY repayment_category

    ORDER BY
        CASE repayment_category
            WHEN 'No Late Payments' THEN 1
            WHEN '1-5 Late Payments' THEN 2
            WHEN '6-10 Late Payments' THEN 3
            ELSE 4
        END
""").df())


# 3. DEFAULT RATE BY UNDERPAYMENT BEHAVIOUR

print("\n3. DEFAULT RATE BY UNDERPAYMENT BEHAVIOUR")

print(con.execute("""
    SELECT

        CASE
            WHEN r.underpaid_installments = 0
                THEN 'No Underpayments'

            WHEN r.underpaid_installments BETWEEN 1 AND 5
                THEN '1-5 Underpayments'

            WHEN r.underpaid_installments BETWEEN 6 AND 10
                THEN '6-10 Underpayments'

            ELSE 'More Than 10 Underpayments'
        END AS underpayment_category,

        COUNT(*) AS total_customers,

        SUM(a.TARGET) AS customers_with_payment_difficulties,

        ROUND(
            AVG(a.TARGET) * 100,
            2
        ) AS default_rate_percentage

    FROM customer_repayment_summary r

    INNER JOIN application_target_data a
        ON r.SK_ID_CURR = a.SK_ID_CURR

    GROUP BY underpayment_category

    ORDER BY default_rate_percentage DESC
""").df())


# 4. DEFAULT RATE BY PAYMENT SHORTFALL

print("\n4. DEFAULT RATE BY PAYMENT SHORTFALL")

print(con.execute("""
    SELECT

        CASE
            WHEN r.total_payment_shortfall = 0
                THEN 'No Payment Shortfall'

            WHEN r.total_payment_shortfall <= 10000
                THEN 'Up to 10,000'

            WHEN r.total_payment_shortfall <= 50000
                THEN '10,001 - 50,000'

            ELSE 'Above 50,000'
        END AS shortfall_category,

        COUNT(*) AS total_customers,

        SUM(a.TARGET) AS customers_with_payment_difficulties,

        ROUND(
            AVG(a.TARGET) * 100,
            2
        ) AS default_rate_percentage

    FROM customer_repayment_summary r

    INNER JOIN application_target_data a
        ON r.SK_ID_CURR = a.SK_ID_CURR

    GROUP BY shortfall_category

    ORDER BY default_rate_percentage DESC
""").df())


print("\n" + "=" * 75)
print("INSTALLMENTS PAYMENTS BATCH 4 COMPLETED")
print("=" * 75)


# ============================================================
# INSTALLMENTS PAYMENTS - BATCH 5
# FINAL DATA QUALITY AND REPAYMENT VALIDATION
# ============================================================

print("\n" + "=" * 75)
print("INSTALLMENTS PAYMENTS - FINAL VALIDATION")
print("=" * 75)


# 1. PAYMENT DELAY EXTREME VALUE INVESTIGATION

print("\n1. PAYMENT DELAY EXTREME VALUE INVESTIGATION")

con.execute("""
CREATE OR REPLACE TEMP VIEW installment_payment_timing AS
SELECT
    *,
    DAYS_ENTRY_PAYMENT - DAYS_INSTALMENT AS payment_delay
FROM installments_data
WHERE DAYS_ENTRY_PAYMENT IS NOT NULL
""")

print(con.execute("""
SELECT
    MIN(payment_delay) AS maximum_early_payment_days,
    MAX(payment_delay) AS maximum_late_payment_days,
    AVG(payment_delay) AS average_payment_delay,
    MEDIAN(payment_delay) AS median_payment_delay
FROM installment_payment_timing
""").df())


print("\n2. PAYMENT DELAY DISTRIBUTION")

print(con.execute("""
SELECT
    CASE
        WHEN payment_delay < -365 THEN 'More than 1 year early'
        WHEN payment_delay BETWEEN -365 AND -31 THEN '31-365 days early'
        WHEN payment_delay BETWEEN -30 AND -1 THEN '1-30 days early'
        WHEN payment_delay = 0 THEN 'On time'
        WHEN payment_delay BETWEEN 1 AND 7 THEN '1-7 days late'
        WHEN payment_delay BETWEEN 8 AND 30 THEN '8-30 days late'
        WHEN payment_delay > 30 THEN 'More than 30 days late'
    END AS payment_timing_group,
    COUNT(*) AS payment_records
FROM installment_payment_timing
GROUP BY 1
ORDER BY MIN(payment_delay)
""").df())


# 3. MULTIPLE PAYMENT RECORDS PER INSTALMENT

print("\n3. MULTIPLE PAYMENT RECORDS PER INSTALMENT")

print(con.execute("""
SELECT
    COUNT(*) AS total_instalment_groups,
    SUM(CASE WHEN payment_records = 1 THEN 1 ELSE 0 END)
        AS single_payment_groups,
    SUM(CASE WHEN payment_records > 1 THEN 1 ELSE 0 END)
        AS multiple_payment_groups,
    MAX(payment_records) AS maximum_payment_records
FROM (
    SELECT
        SK_ID_CURR,
        SK_ID_PREV,
        NUM_INSTALMENT_VERSION,
        NUM_INSTALMENT_NUMBER,
        COUNT(*) AS payment_records
    FROM installments_data
    GROUP BY 1, 2, 3, 4
)
""").df())


# 4. INSTALMENT-LEVEL PAYMENT VALIDATION

print("\n4. INSTALMENT-LEVEL PAYMENT VALIDATION")

print(con.execute("""
SELECT
    COUNT(*) AS total_instalment_groups,
    SUM(expected_amount) AS total_expected_amount,
    SUM(actual_amount) AS total_actual_amount,
    SUM(GREATEST(expected_amount - actual_amount, 0))
        AS total_payment_shortfall,
    SUM(CASE WHEN actual_amount < expected_amount THEN 1 ELSE 0 END)
        AS underpaid_instalment_groups,
    SUM(CASE WHEN actual_amount = expected_amount THEN 1 ELSE 0 END)
        AS exact_payment_groups,
    SUM(CASE WHEN actual_amount > expected_amount THEN 1 ELSE 0 END)
        AS overpaid_instalment_groups
FROM installment_level_data
""").df())


# 5. CUSTOMER REPAYMENT BEHAVIOUR SUMMARY

print("\n5. CUSTOMER REPAYMENT BEHAVIOUR SUMMARY")

print(con.execute("""
SELECT
    COUNT(*) AS total_customers,
    AVG(total_installments) AS average_installments_per_customer,
    AVG(late_installments) AS average_late_installments,
    AVG(average_payment_delay) AS average_customer_payment_delay,
    SUM(total_payment_shortfall) AS total_payment_shortfall
FROM customer_repayment_summary
""").df())


# 6. FINAL DATASET COVERAGE VALIDATION

print("\n6. DATASET COVERAGE VALIDATION")

print(con.execute("""
SELECT
    COUNT(DISTINCT SK_ID_CURR) AS unique_applicants,
    COUNT(DISTINCT SK_ID_PREV) AS unique_previous_loans,
    COUNT(*) AS total_payment_records
FROM installments_data
""").df())


print("\n" + "=" * 75)
print("INSTALLMENTS PAYMENTS ANALYSIS COMPLETED")
print("=" * 75)

# ============================================================
# CREDIT CARD BALANCE - BATCH 1
# DATASET PROFILING AND DATA QUALITY
# ============================================================

import os

file_path = str(BASE_DIR / "credit_card_balance.csv")

print("\n" + "=" * 75)
print("CREDIT CARD BALANCE - DATASET PROFILING")
print("=" * 75)

# 1. DATASET STRUCTURE
print("\n1. DATASET STRUCTURE")

con.execute(f"""
CREATE OR REPLACE VIEW credit_card_data AS
SELECT *
FROM read_csv_auto('{file_path}', header=True)
""")

print(con.execute("""
DESCRIBE credit_card_data
""").df())

# 2. TOTAL RECORDS AND COLUMNS
print("\n2. TOTAL RECORDS AND COLUMNS")

print(con.execute("""
SELECT
    COUNT(*) AS total_records
FROM credit_card_data
""").df())

# 3. SAMPLE RECORDS
print("\n3. SAMPLE RECORDS")

print(con.execute("""
SELECT *
FROM credit_card_data
LIMIT 10
""").df())

# 4. UNIQUE APPLICANTS AND CREDIT CARD ACCOUNTS
print("\n4. UNIQUE APPLICANTS AND CREDIT CARD ACCOUNTS")

print(con.execute("""
SELECT
    COUNT(DISTINCT SK_ID_CURR) AS unique_applicants,
    COUNT(DISTINCT SK_ID_PREV) AS unique_credit_card_accounts
FROM credit_card_data
""").df())

# 5. MISSING VALUE ANALYSIS
print("\n5. MISSING VALUE ANALYSIS")

columns = con.execute("""
DESCRIBE credit_card_data
""").df()["column_name"].tolist()

for column in columns:
    result = con.execute(f"""
        SELECT COUNT(*) - COUNT("{column}")
        FROM credit_card_data
    """).fetchone()[0]

    print(f"{column}: {result}")

# 6. DUPLICATE RECORD ANALYSIS

print("\n6. DUPLICATE RECORD ANALYSIS")

print(con.execute("""
SELECT
    COUNT(*) AS total_records,
    COUNT(*) - COUNT(DISTINCT (
        SK_ID_PREV,
        MONTHS_BALANCE
    )) AS duplicate_account_month_records
FROM credit_card_data
""").df())

# ============================================================
# CREDIT CARD BALANCE - BATCH 2
# CREDIT CARD USAGE AND FINANCIAL BEHAVIOUR
# ============================================================

print("\n" + "=" * 75)
print("CREDIT CARD BALANCE - USAGE AND FINANCIAL ANALYSIS")
print("=" * 75)


# 1. CONTRACT STATUS DISTRIBUTION

print("\n1. CONTRACT STATUS DISTRIBUTION")

print(con.execute("""
SELECT
    NAME_CONTRACT_STATUS,
    COUNT(*) AS monthly_records,
    COUNT(DISTINCT SK_ID_PREV) AS unique_accounts,
    ROUND(
        COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (),
        2
    ) AS record_percentage
FROM credit_card_data
GROUP BY NAME_CONTRACT_STATUS
ORDER BY monthly_records DESC
""").df())


# 2. MONTHLY OUTSTANDING BALANCE ANALYSIS

print("\n2. OUTSTANDING BALANCE ANALYSIS")

print(con.execute("""
SELECT
    ROUND(AVG(AMT_BALANCE), 2) AS average_balance,
    ROUND(MEDIAN(AMT_BALANCE), 2) AS median_balance,
    ROUND(MIN(AMT_BALANCE), 2) AS minimum_balance,
    ROUND(MAX(AMT_BALANCE), 2) AS maximum_balance,
    ROUND(AVG(AMT_TOTAL_RECEIVABLE), 2) AS average_total_receivable,
    ROUND(AVG(AMT_RECEIVABLE_PRINCIPAL), 2) AS average_principal
FROM credit_card_data
""").df())


# 3. CREDIT LIMIT ANALYSIS

print("\n3. CREDIT LIMIT ANALYSIS")

print(con.execute("""
SELECT
    ROUND(AVG(AMT_CREDIT_LIMIT_ACTUAL), 2) AS average_credit_limit,
    ROUND(MEDIAN(AMT_CREDIT_LIMIT_ACTUAL), 2) AS median_credit_limit,
    MIN(AMT_CREDIT_LIMIT_ACTUAL) AS minimum_credit_limit,
    MAX(AMT_CREDIT_LIMIT_ACTUAL) AS maximum_credit_limit
FROM credit_card_data
""").df())


# 4. CREDIT UTILISATION ANALYSIS

print("\n4. CREDIT UTILISATION ANALYSIS")

print(con.execute("""
WITH utilisation AS (
    SELECT
        SK_ID_CURR,
        SK_ID_PREV,
        MONTHS_BALANCE,
        AMT_BALANCE,
        AMT_CREDIT_LIMIT_ACTUAL,
        CASE
            WHEN AMT_CREDIT_LIMIT_ACTUAL > 0
            THEN AMT_BALANCE * 100.0 / AMT_CREDIT_LIMIT_ACTUAL
        END AS utilisation_percentage
    FROM credit_card_data
)
SELECT
    CASE
        WHEN utilisation_percentage < 30 THEN 'Below 30%'
        WHEN utilisation_percentage < 50 THEN '30-49%'
        WHEN utilisation_percentage < 75 THEN '50-74%'
        WHEN utilisation_percentage < 100 THEN '75-99%'
        ELSE '100% or above'
    END AS utilisation_group,
    COUNT(*) AS monthly_records,
    ROUND(AVG(utilisation_percentage), 2) AS average_utilisation
FROM utilisation
WHERE utilisation_percentage IS NOT NULL
GROUP BY 1
ORDER BY
    CASE utilisation_group
        WHEN 'Below 30%' THEN 1
        WHEN '30-49%' THEN 2
        WHEN '50-74%' THEN 3
        WHEN '75-99%' THEN 4
        ELSE 5
    END
""").df())


# 5. CREDIT CARD DRAWING ANALYSIS

print("\n5. CREDIT CARD DRAWING ANALYSIS")

print(con.execute("""
SELECT
    ROUND(AVG(AMT_DRAWINGS_CURRENT), 2) AS average_total_drawings,
    ROUND(AVG(AMT_DRAWINGS_ATM_CURRENT), 2) AS average_atm_drawings,
    ROUND(AVG(AMT_DRAWINGS_POS_CURRENT), 2) AS average_pos_drawings,
    ROUND(AVG(AMT_DRAWINGS_OTHER_CURRENT), 2) AS average_other_drawings,
    ROUND(AVG(CNT_DRAWINGS_CURRENT), 2) AS average_drawing_count,
    ROUND(AVG(CNT_DRAWINGS_ATM_CURRENT), 2) AS average_atm_count,
    ROUND(AVG(CNT_DRAWINGS_POS_CURRENT), 2) AS average_pos_count
FROM credit_card_data
""").df())


# 6. CUSTOMER PAYMENT BEHAVIOUR

print("\n6. CUSTOMER PAYMENT BEHAVIOUR")

print(con.execute("""
SELECT
    ROUND(AVG(AMT_PAYMENT_TOTAL_CURRENT), 2)
        AS average_total_payment,
    ROUND(MEDIAN(AMT_PAYMENT_TOTAL_CURRENT), 2)
        AS median_total_payment,
    ROUND(MAX(AMT_PAYMENT_TOTAL_CURRENT), 2)
        AS maximum_total_payment,
    ROUND(AVG(AMT_PAYMENT_CURRENT), 2)
        AS average_current_payment,
    ROUND(AVG(AMT_INST_MIN_REGULARITY), 2)
        AS average_minimum_instalment
FROM credit_card_data
""").df())


print("\n" + "=" * 75)
print("CREDIT CARD BALANCE - BATCH 2 COMPLETED")
print("=" * 75)

# ============================================================
# CREDIT CARD BALANCE - BATCH 3
# DELINQUENCY AND CUSTOMER RISK ANALYSIS
# ============================================================

print("\n" + "=" * 75)
print("CREDIT CARD BALANCE - DELINQUENCY AND RISK ANALYSIS")
print("=" * 75)


# 1. CREDIT CARD DELINQUENCY DISTRIBUTION

print("\n1. CREDIT CARD DELINQUENCY DISTRIBUTION")

print(con.execute("""
SELECT
    CASE
        WHEN SK_DPD = 0 THEN 'No Recorded Delay'
        WHEN SK_DPD BETWEEN 1 AND 30 THEN '1-30 Days'
        WHEN SK_DPD BETWEEN 31 AND 60 THEN '31-60 Days'
        WHEN SK_DPD BETWEEN 61 AND 90 THEN '61-90 Days'
        ELSE 'Above 90 Days'
    END AS delinquency_group,
    COUNT(*) AS monthly_records,
    ROUND(
        COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (),
        2
    ) AS record_percentage
FROM credit_card_data
GROUP BY 1
ORDER BY
    CASE delinquency_group
        WHEN 'No Recorded Delay' THEN 1
        WHEN '1-30 Days' THEN 2
        WHEN '31-60 Days' THEN 3
        WHEN '61-90 Days' THEN 4
        ELSE 5
    END
""").df())


# 2. SK_DPD VS SK_DPD_DEF COMPARISON

print("\n2. SK_DPD VS SK_DPD_DEF COMPARISON")

print(con.execute("""
SELECT
    COUNT(*) AS total_records,
    SUM(CASE WHEN SK_DPD > 0 THEN 1 ELSE 0 END)
        AS records_with_dpd,
    SUM(CASE WHEN SK_DPD_DEF > 0 THEN 1 ELSE 0 END)
        AS records_with_dpd_def,
    SUM(CASE WHEN SK_DPD > SK_DPD_DEF THEN 1 ELSE 0 END)
        AS records_where_dpd_is_higher,
    MAX(SK_DPD) AS maximum_dpd,
    MAX(SK_DPD_DEF) AS maximum_dpd_def
FROM credit_card_data
""").df())


# 3. CUSTOMER-LEVEL DELINQUENCY ANALYSIS

print("\n3. CUSTOMER-LEVEL DELINQUENCY ANALYSIS")

con.execute("""
CREATE OR REPLACE TEMP VIEW credit_card_customer_risk AS
SELECT
    SK_ID_CURR,

    COUNT(*) AS monthly_records,

    COUNT(DISTINCT SK_ID_PREV) AS credit_card_accounts,

    SUM(CASE WHEN SK_DPD > 0 THEN 1 ELSE 0 END)
        AS delinquent_months,

    MAX(SK_DPD) AS maximum_dpd,

    AVG(SK_DPD) AS average_dpd,

    SUM(CASE WHEN SK_DPD_DEF > 0 THEN 1 ELSE 0 END)
        AS delinquent_months_def,

    AVG(AMT_BALANCE) AS average_balance,

    AVG(AMT_CREDIT_LIMIT_ACTUAL) AS average_credit_limit,

    AVG(
        CASE
            WHEN AMT_CREDIT_LIMIT_ACTUAL > 0
            THEN AMT_BALANCE * 100.0 /
                 AMT_CREDIT_LIMIT_ACTUAL
        END
    ) AS average_utilisation,

    AVG(AMT_PAYMENT_TOTAL_CURRENT) AS average_payment

FROM credit_card_data
GROUP BY SK_ID_CURR
""")

print(con.execute("""
SELECT
    COUNT(*) AS total_customers,
    ROUND(AVG(credit_card_accounts), 2)
        AS average_credit_card_accounts,
    ROUND(AVG(delinquent_months), 2)
        AS average_delinquent_months,
    ROUND(AVG(maximum_dpd), 2)
        AS average_maximum_dpd,
    ROUND(AVG(average_utilisation), 2)
        AS average_customer_utilisation
FROM credit_card_customer_risk
""").df())


# 4. CUSTOMER DELINQUENCY GROUPS

print("\n4. CUSTOMER DELINQUENCY GROUPS")

print(con.execute("""
SELECT
    CASE
        WHEN delinquent_months = 0
            THEN 'No Delinquent Months'
        WHEN delinquent_months BETWEEN 1 AND 3
            THEN '1-3 Delinquent Months'
        WHEN delinquent_months BETWEEN 4 AND 6
            THEN '4-6 Delinquent Months'
        ELSE 'More Than 6 Delinquent Months'
    END AS customer_risk_group,

    COUNT(*) AS customers,

    ROUND(AVG(maximum_dpd), 2) AS average_maximum_dpd

FROM credit_card_customer_risk
GROUP BY 1
ORDER BY
    CASE customer_risk_group
        WHEN 'No Delinquent Months' THEN 1
        WHEN '1-3 Delinquent Months' THEN 2
        WHEN '4-6 Delinquent Months' THEN 3
        ELSE 4
    END
""").df())


# 5. CREDIT UTILISATION VS DELINQUENCY

print("\n5. CREDIT UTILISATION VS DELINQUENCY")

print(con.execute("""
SELECT
    CASE
        WHEN average_utilisation < 30 THEN 'Below 30%'
        WHEN average_utilisation < 50 THEN '30-49%'
        WHEN average_utilisation < 75 THEN '50-74%'
        WHEN average_utilisation < 100 THEN '75-99%'
        ELSE '100% or Above'
    END AS utilisation_group,

    COUNT(*) AS customers,

    ROUND(AVG(delinquent_months), 2)
        AS average_delinquent_months,

    ROUND(AVG(maximum_dpd), 2)
        AS average_maximum_dpd

FROM credit_card_customer_risk
WHERE average_utilisation IS NOT NULL

GROUP BY 1

ORDER BY
    CASE utilisation_group
        WHEN 'Below 30%' THEN 1
        WHEN '30-49%' THEN 2
        WHEN '50-74%' THEN 3
        WHEN '75-99%' THEN 4
        ELSE 5
    END
""").df())


# 6. CREDIT CARD DELINQUENCY VS TARGET

print("\n6. CREDIT CARD DELINQUENCY VS TARGET")

print(con.execute("""
SELECT
    CASE
        WHEN r.delinquent_months = 0
            THEN 'No Delinquent Months'
        ELSE 'Has Delinquent Months'
    END AS delinquency_status,

    COUNT(*) AS applicants,

    SUM(a.TARGET) AS applicants_with_payment_difficulties,

    ROUND(
        AVG(a.TARGET) * 100,
        2
    ) AS payment_difficulty_rate

FROM credit_card_customer_risk r

INNER JOIN application_target_data a
    ON r.SK_ID_CURR = a.SK_ID_CURR

GROUP BY 1
ORDER BY 1
""").df())

print("\n" + "=" * 75)
print("CREDIT CARD BALANCE - BATCH 3 COMPLETED")
print("=" * 75)

# ============================================================
# CREDIT CARD BALANCE - BATCH 4
# ADVANCED CUSTOMER-LEVEL ANALYSIS
# ============================================================

print("\n" + "=" * 75)
print("CREDIT CARD BALANCE - ADVANCED CUSTOMER ANALYSIS")
print("=" * 75)


# 1. MONTHLY OUTSTANDING BALANCE TREND

print("\n1. MONTHLY OUTSTANDING BALANCE TREND")

print(con.execute("""
SELECT
    MONTHS_BALANCE,
    COUNT(*) AS monthly_records,
    ROUND(AVG(AMT_BALANCE), 2) AS average_balance,
    ROUND(AVG(AMT_CREDIT_LIMIT_ACTUAL), 2) AS average_credit_limit,
    ROUND(AVG(AMT_PAYMENT_TOTAL_CURRENT), 2) AS average_payment,
    ROUND(AVG(SK_DPD), 2) AS average_dpd
FROM credit_card_data
GROUP BY MONTHS_BALANCE
ORDER BY MONTHS_BALANCE
""").df())


# 2. CREDIT CARD ACCOUNT-LEVEL FINANCIAL ANALYSIS

print("\n2. CREDIT CARD ACCOUNT-LEVEL FINANCIAL ANALYSIS")

con.execute("""
CREATE OR REPLACE TEMP VIEW credit_card_account_summary AS
SELECT
    SK_ID_PREV,
    SK_ID_CURR,

    COUNT(*) AS observed_months,

    AVG(AMT_BALANCE) AS average_balance,

    MAX(AMT_BALANCE) AS maximum_balance,

    AVG(AMT_CREDIT_LIMIT_ACTUAL) AS average_credit_limit,

    AVG(
        CASE
            WHEN AMT_CREDIT_LIMIT_ACTUAL > 0
            THEN AMT_BALANCE * 100.0 /
                 AMT_CREDIT_LIMIT_ACTUAL
        END
    ) AS average_utilisation,

    SUM(AMT_DRAWINGS_CURRENT) AS total_recorded_drawings,

    SUM(AMT_PAYMENT_TOTAL_CURRENT) AS total_recorded_payments,

    MAX(SK_DPD) AS maximum_dpd,

    SUM(CASE WHEN SK_DPD > 0 THEN 1 ELSE 0 END)
        AS delinquent_months

FROM credit_card_data
GROUP BY SK_ID_PREV, SK_ID_CURR
""")

print(con.execute("""
SELECT
    COUNT(*) AS total_credit_card_accounts,

    ROUND(AVG(observed_months), 2)
        AS average_observed_months,

    ROUND(AVG(average_balance), 2)
        AS average_account_balance,

    ROUND(AVG(average_credit_limit), 2)
        AS average_account_credit_limit,

    ROUND(AVG(average_utilisation), 2)
        AS average_account_utilisation,

    ROUND(AVG(delinquent_months), 2)
        AS average_delinquent_months

FROM credit_card_account_summary
""").df())


# 3. CUSTOMER PAYMENT-TO-BALANCE RELATIONSHIP

print("\n3. CUSTOMER PAYMENT-TO-BALANCE RELATIONSHIP")

print(con.execute("""
SELECT
    CASE
        WHEN AMT_BALANCE = 0 THEN 'Zero Balance'
        WHEN AMT_PAYMENT_TOTAL_CURRENT = 0
            THEN 'No Recorded Payment'
        WHEN AMT_PAYMENT_TOTAL_CURRENT < AMT_BALANCE
            THEN 'Payment Below Balance'
        WHEN AMT_PAYMENT_TOTAL_CURRENT >= AMT_BALANCE
            THEN 'Payment Equal to or Above Balance'
    END AS payment_balance_group,

    COUNT(*) AS monthly_records,

    ROUND(AVG(AMT_BALANCE), 2) AS average_balance,

    ROUND(AVG(AMT_PAYMENT_TOTAL_CURRENT), 2)
        AS average_payment

FROM credit_card_data
GROUP BY 1
ORDER BY monthly_records DESC
""").df())


# 4. EXTREME DELINQUENCY INVESTIGATION

print("\n4. EXTREME DELINQUENCY INVESTIGATION")

print(con.execute("""
SELECT
    CASE
        WHEN SK_DPD = 0 THEN 'No Delay'
        WHEN SK_DPD BETWEEN 1 AND 30 THEN '1-30 Days'
        WHEN SK_DPD BETWEEN 31 AND 90 THEN '31-90 Days'
        WHEN SK_DPD BETWEEN 91 AND 365 THEN '91-365 Days'
        WHEN SK_DPD BETWEEN 366 AND 1000 THEN '366-1000 Days'
        ELSE 'Above 1000 Days'
    END AS dpd_group,

    COUNT(*) AS monthly_records,

    COUNT(DISTINCT SK_ID_PREV) AS credit_card_accounts,

    COUNT(DISTINCT SK_ID_CURR) AS applicants,

    MAX(SK_DPD) AS maximum_dpd

FROM credit_card_data
GROUP BY 1
ORDER BY
    CASE dpd_group
        WHEN 'No Delay' THEN 1
        WHEN '1-30 Days' THEN 2
        WHEN '31-90 Days' THEN 3
        WHEN '91-365 Days' THEN 4
        WHEN '366-1000 Days' THEN 5
        ELSE 6
    END
""").df())


# 5. CREDIT CARD CUSTOMER RISK SEGMENTATION

print("\n5. CREDIT CARD CUSTOMER RISK SEGMENTATION")

print(con.execute("""
SELECT
    CASE
        WHEN maximum_dpd = 0
            THEN 'No Recorded Delinquency'

        WHEN maximum_dpd BETWEEN 1 AND 30
            THEN 'Low Delinquency'

        WHEN maximum_dpd BETWEEN 31 AND 90
            THEN 'Moderate Delinquency'

        ELSE 'High Delinquency'
    END AS risk_segment,

    COUNT(*) AS credit_card_accounts,

    ROUND(AVG(average_balance), 2)
        AS average_balance,

    ROUND(AVG(average_utilisation), 2)
        AS average_utilisation,

    ROUND(AVG(delinquent_months), 2)
        AS average_delinquent_months

FROM credit_card_account_summary

GROUP BY 1

ORDER BY
    CASE risk_segment
        WHEN 'No Recorded Delinquency' THEN 1
        WHEN 'Low Delinquency' THEN 2
        WHEN 'Moderate Delinquency' THEN 3
        ELSE 4
    END
""").df())


print("\n" + "=" * 75)
print("CREDIT CARD BALANCE - BATCH 4 COMPLETED")
print("=" * 75)

# ================================================================
# CREDIT CARD BALANCE - BATCH 5
# FINAL VALIDATION AND BUSINESS INSIGHTS
# ================================================================

print("\n" + "=" * 75)
print("CREDIT CARD BALANCE - FINAL VALIDATION AND BUSINESS INSIGHTS")
print("=" * 75)


# 1. CUSTOMER AND ACCOUNT VALIDATION

print("\n1. CUSTOMER AND ACCOUNT VALIDATION")

validation = con.execute("""
SELECT
    (SELECT COUNT(*) FROM credit_card_data) AS monthly_records,

    (SELECT COUNT(DISTINCT SK_ID_CURR)
     FROM credit_card_data) AS unique_customers,

    (SELECT COUNT(DISTINCT SK_ID_PREV)
     FROM credit_card_data) AS unique_accounts,

    (SELECT COUNT(*) FROM credit_card_customer_risk)
        AS customer_summary_rows,

    (SELECT COUNT(*) FROM credit_card_account_summary)
        AS account_summary_rows
""").df()

print(validation.to_string(index=False))


# 2. INVESTIGATION OF EXTREME DPD VALUES

print("\n" + "=" * 75)
print("2. EXTREME DELINQUENCY INVESTIGATION")
print("=" * 75)

extreme_dpd = con.execute("""
SELECT
    SK_DPD,
    SK_DPD_DEF,
    COUNT(*) AS monthly_records,
    COUNT(DISTINCT SK_ID_PREV) AS credit_card_accounts,
    COUNT(DISTINCT SK_ID_CURR) AS customers
FROM credit_card_data
WHERE SK_DPD >= 1000
GROUP BY SK_DPD, SK_DPD_DEF
ORDER BY SK_DPD DESC
LIMIT 15
""").df()

print(extreme_dpd.to_string(index=False))


print("\nEXTREME DPD RECORDS BY CONTRACT STATUS")

extreme_status = con.execute("""
SELECT
    NAME_CONTRACT_STATUS,
    COUNT(*) AS extreme_records,
    COUNT(DISTINCT SK_ID_CURR) AS customers
FROM credit_card_data
WHERE SK_DPD >= 1000
GROUP BY NAME_CONTRACT_STATUS
ORDER BY extreme_records DESC
""").df()

print(extreme_status.to_string(index=False))


# 3. CREDIT CARD RISK SEGMENT VS LOAN PAYMENT DIFFICULTY

print("\n" + "=" * 75)
print("3. CREDIT CARD RISK VS LOAN PAYMENT DIFFICULTY")
print("=" * 75)

risk_target = con.execute("""
WITH customer_risk AS (
    SELECT
        SK_ID_CURR,
        maximum_dpd,
        CASE
            WHEN maximum_dpd = 0
                THEN 'No Recorded Delinquency'
            WHEN maximum_dpd BETWEEN 1 AND 30
                THEN 'Low Delinquency (1-30 DPD)'
            WHEN maximum_dpd BETWEEN 31 AND 90
                THEN 'Moderate Delinquency (31-90 DPD)'
            ELSE 'High DPD (>90 - Validate)'
        END AS risk_segment
    FROM credit_card_customer_risk
)

SELECT
    r.risk_segment,
    COUNT(*) AS customers,
    SUM(a.TARGET) AS customers_with_payment_difficulty,
    ROUND(AVG(a.TARGET) * 100, 2)
        AS payment_difficulty_rate_percentage
FROM customer_risk r
INNER JOIN application_target_data a
    ON r.SK_ID_CURR = a.SK_ID_CURR
GROUP BY r.risk_segment
ORDER BY
    CASE r.risk_segment
        WHEN 'No Recorded Delinquency' THEN 1
        WHEN 'Low Delinquency (1-30 DPD)' THEN 2
        WHEN 'Moderate Delinquency (31-90 DPD)' THEN 3
        ELSE 4
    END
""").df()

print(risk_target.to_string(index=False))


# 4. CREDIT CARD DATASET COVERAGE

print("\n" + "=" * 75)
print("4. CREDIT CARD DATASET COVERAGE")
print("=" * 75)

coverage = con.execute("""
SELECT
    COUNT(DISTINCT r.SK_ID_CURR) AS credit_card_customers,

    COUNT(DISTINCT a.SK_ID_CURR) AS matched_application_customers,

    COUNT(DISTINCT r.SK_ID_CURR)
        - COUNT(DISTINCT a.SK_ID_CURR) AS unmatched_customers,

    ROUND(
        COUNT(DISTINCT a.SK_ID_CURR) * 100.0
        / COUNT(DISTINCT r.SK_ID_CURR), 2
    ) AS matching_percentage

FROM credit_card_customer_risk r
LEFT JOIN application_target_data a
    ON r.SK_ID_CURR = a.SK_ID_CURR
""").df()

print(coverage.to_string(index=False))


# 5. CUSTOMER CREDIT CARD RISK PROFILE

print("\n" + "=" * 75)
print("5. FINAL CUSTOMER RISK PROFILE")
print("=" * 75)

final_profile = con.execute("""
SELECT
    COUNT(*) AS total_customers,

    ROUND(AVG(credit_card_accounts), 2)
        AS average_accounts_per_customer,

    ROUND(AVG(average_utilisation), 2)
        AS average_credit_utilisation_percentage,

    ROUND(AVG(average_balance), 2)
        AS average_balance,

    ROUND(AVG(maximum_dpd), 2)
        AS average_customer_maximum_dpd,

    SUM(
        CASE WHEN delinquent_months > 0
             THEN 1 ELSE 0 END
    ) AS customers_with_delinquency,

    SUM(
        CASE WHEN delinquent_months = 0
             THEN 1 ELSE 0 END
    ) AS customers_without_delinquency

FROM credit_card_customer_risk
""").df()

print(final_profile.to_string(index=False))


print("\n" + "=" * 75)
print("CREDIT CARD BALANCE ANALYSIS COMPLETED")
print("=" * 75)
# ================================================================
# CROSS-DATASET ANALYSIS - BATCH 1
# DATABASE STRUCTURE AND JOIN VALIDATION
# ================================================================

print("\n" + "=" * 75)
print("CROSS-DATASET ANALYSIS - BATCH 1")
print("DATABASE STRUCTURE AND JOIN READINESS")
print("=" * 75)


# 1. AVAILABLE TABLES AND VIEWS

print("\n1. AVAILABLE TABLES AND VIEWS")

tables = con.execute("""
SELECT table_name, table_type
FROM information_schema.tables
WHERE table_schema = 'main'
ORDER BY table_name
""").df()

print(tables.to_string(index=False))


# 2. CUSTOMER AND LOAN IDENTIFIER AVAILABILITY

print("\n" + "=" * 75)
print("2. CUSTOMER AND LOAN IDENTIFIER AVAILABILITY")
print("=" * 75)

columns = con.execute("""
SELECT table_name, column_name, data_type
FROM information_schema.columns
WHERE table_schema = 'main'
AND column_name IN (
    'SK_ID_CURR',
    'SK_ID_PREV',
    'TARGET',
    'MONTHS_BALANCE'
)
ORDER BY table_name, column_name
""").df()

print(columns.to_string(index=False))


# 3. CUSTOMER COVERAGE

print("\n" + "=" * 75)
print("3. CUSTOMER COVERAGE")
print("=" * 75)

customer_coverage = con.execute("""

SELECT 'Application Target' AS dataset,
       COUNT(DISTINCT SK_ID_CURR) AS unique_customers
FROM application_target_data

UNION ALL

SELECT 'Credit Card Balance',
       COUNT(DISTINCT SK_ID_CURR)
FROM credit_card_data

UNION ALL

SELECT 'Credit Card Customer Risk',
       COUNT(DISTINCT SK_ID_CURR)
FROM credit_card_customer_risk

UNION ALL

SELECT 'Installments',
       COUNT(DISTINCT SK_ID_CURR)
FROM installments_data

UNION ALL

SELECT 'Customer Repayment Summary',
       COUNT(DISTINCT SK_ID_CURR)
FROM customer_repayment_summary

ORDER BY dataset

""").df()

print(customer_coverage.to_string(index=False))


# 4. PREVIOUS LOAN IDENTIFIER COVERAGE

print("\n" + "=" * 75)
print("4. PREVIOUS LOAN IDENTIFIER COVERAGE")
print("=" * 75)

previous_loan_coverage = con.execute("""

SELECT 'Credit Card Balance' AS dataset,
       COUNT(DISTINCT SK_ID_PREV) AS unique_previous_loans
FROM credit_card_data

UNION ALL

SELECT 'Installments',
       COUNT(DISTINCT SK_ID_PREV)
FROM installments_data

UNION ALL

SELECT 'Installment Level',
       COUNT(DISTINCT SK_ID_PREV)
FROM installment_level_data

ORDER BY dataset

""").df()

print(previous_loan_coverage.to_string(index=False))


# 5. CUSTOMER MATCHING WITH APPLICATION TARGET

print("\n" + "=" * 75)
print("5. CUSTOMER MATCHING WITH APPLICATION TARGET")
print("=" * 75)

matching = con.execute("""

WITH dataset_customers AS (

    SELECT
        'Credit Card' AS dataset,
        SK_ID_CURR
    FROM credit_card_customer_risk

    UNION ALL

    SELECT
        'Installments',
        SK_ID_CURR
    FROM customer_repayment_summary

)

SELECT
    d.dataset,

    COUNT(DISTINCT d.SK_ID_CURR) AS total_customers,

    COUNT(DISTINCT a.SK_ID_CURR) AS matched_customers,

    COUNT(DISTINCT d.SK_ID_CURR)
        - COUNT(DISTINCT a.SK_ID_CURR) AS unmatched_customers,

    ROUND(
        COUNT(DISTINCT a.SK_ID_CURR) * 100.0
        / NULLIF(COUNT(DISTINCT d.SK_ID_CURR), 0),
        2
    ) AS matching_percentage

FROM dataset_customers d

LEFT JOIN application_target_data a
    ON d.SK_ID_CURR = a.SK_ID_CURR

GROUP BY d.dataset
ORDER BY d.dataset

""").df()

print(matching.to_string(index=False))


print("\n" + "=" * 75)
print("CROSS-DATASET BATCH 1 COMPLETED SUCCESSFULLY")
print("=" * 75)

# ================================================================
# CROSS-DATASET ANALYSIS - BATCH 2
# INTEGRATED CUSTOMER RISK AND REPAYMENT ANALYSIS
# ================================================================

print("\n" + "=" * 75)
print("CROSS-DATASET ANALYSIS - BATCH 2")
print("INTEGRATED CUSTOMER RISK AND REPAYMENT ANALYSIS")
print("=" * 75)


# 1. CREATE INTEGRATED CUSTOMER-LEVEL DATASET

print("\n1. CREATING INTEGRATED CUSTOMER PROFILE")

con.execute("""

CREATE OR REPLACE TEMP VIEW cross_dataset_customer_profile AS

SELECT

    COALESCE(c.SK_ID_CURR, r.SK_ID_CURR) AS SK_ID_CURR,

    c.credit_card_accounts,

    c.delinquent_months,

    c.maximum_dpd,

    c.average_utilisation,

    c.average_balance,

    r.total_installments,

    r.late_installments,

    r.early_installments,

    r.ontime_installments,

    r.underpaid_installments,

    r.overpaid_installments,

    r.average_payment_delay,

    r.total_payment_shortfall,

    a.TARGET

FROM credit_card_customer_risk c

FULL OUTER JOIN customer_repayment_summary r

    ON c.SK_ID_CURR = r.SK_ID_CURR

LEFT JOIN application_target_data a

    ON COALESCE(c.SK_ID_CURR, r.SK_ID_CURR) = a.SK_ID_CURR

""")


profile_validation = con.execute("""

SELECT

    COUNT(*) AS total_customers,

    COUNT(DISTINCT SK_ID_CURR) AS unique_customers,

    COUNT(TARGET) AS customers_with_target,

    SUM(CASE WHEN TARGET = 1 THEN 1 ELSE 0 END)
        AS customers_with_payment_difficulties,

    SUM(CASE WHEN TARGET = 0 THEN 1 ELSE 0 END)
        AS customers_without_payment_difficulties

FROM cross_dataset_customer_profile

""").df()

print(profile_validation.to_string(index=False))


# 2. CUSTOMER OVERLAP BETWEEN CREDIT CARD AND INSTALLMENTS

print("\n" + "=" * 75)
print("2. CUSTOMER OVERLAP BETWEEN DATASETS")
print("=" * 75)

overlap = con.execute("""

SELECT

    COUNT(*) AS total_customers,

    SUM(
        CASE
            WHEN credit_card_accounts IS NOT NULL
             AND total_installments IS NOT NULL
            THEN 1 ELSE 0
        END
    ) AS customers_in_both_datasets,

    SUM(
        CASE
            WHEN credit_card_accounts IS NOT NULL
             AND total_installments IS NULL
            THEN 1 ELSE 0
        END
    ) AS credit_card_only_customers,

    SUM(
        CASE
            WHEN credit_card_accounts IS NULL
             AND total_installments IS NOT NULL
            THEN 1 ELSE 0
        END
    ) AS installment_only_customers

FROM cross_dataset_customer_profile

""").df()

print(overlap.to_string(index=False))


# ================================================================
# 3. PAYMENT DIFFICULTY RATE BY COMBINED CUSTOMER BEHAVIOUR
# ONLY CUSTOMERS WITH BOTH DATASETS AVAILABLE
# ================================================================

print("\n" + "=" * 75)
print("3. PAYMENT DIFFICULTY BY COMBINED CUSTOMER BEHAVIOUR")
print("=" * 75)

combined_risk = con.execute("""

SELECT

    CASE
        WHEN delinquent_months > 0
            THEN 'Credit Card Delinquency'
        ELSE 'No Recorded Credit Card Delinquency'
    END AS credit_card_status,

    CASE
        WHEN late_installments > 0
            THEN 'Late Installment Payments'
        ELSE 'No Late Installment Payments'
    END AS repayment_status,

    COUNT(*) AS total_customers,

    SUM(TARGET) AS customers_with_payment_difficulties,

    ROUND(AVG(TARGET) * 100, 2)
        AS payment_difficulty_rate

FROM cross_dataset_customer_profile

WHERE

    TARGET IS NOT NULL

    AND delinquent_months IS NOT NULL

    AND late_installments IS NOT NULL

GROUP BY 1, 2

ORDER BY payment_difficulty_rate DESC

""").df()

print(combined_risk.to_string(index=False))


# ================================================================
# 4. HISTORICAL PAYMENT SHORTFALL VS PAYMENT DIFFICULTY
# CUSTOMERS WITH INSTALLMENT RECORDS ONLY
# ================================================================

print("\n" + "=" * 75)
print("4. HISTORICAL PAYMENT SHORTFALL VS PAYMENT DIFFICULTY")
print("=" * 75)

shortfall_analysis = con.execute("""

SELECT

    CASE

        WHEN total_payment_shortfall = 0
            THEN 'No Historical Shortfall'

        WHEN total_payment_shortfall <= 10000
            THEN 'Up to 10,000'

        WHEN total_payment_shortfall <= 50000
            THEN '10,001 to 50,000'

        ELSE 'Above 50,000'

    END AS shortfall_group,

    COUNT(*) AS total_customers,

    SUM(TARGET) AS customers_with_payment_difficulties,

    ROUND(AVG(TARGET) * 100, 2)
        AS payment_difficulty_rate

FROM cross_dataset_customer_profile

WHERE

    TARGET IS NOT NULL

    AND total_payment_shortfall IS NOT NULL

GROUP BY 1

ORDER BY

    CASE shortfall_group

        WHEN 'No Historical Shortfall' THEN 1
        WHEN 'Up to 10,000' THEN 2
        WHEN '10,001 to 50,000' THEN 3
        ELSE 4

    END

""").df()

print(shortfall_analysis.to_string(index=False))


print("\n" + "=" * 75)
print("CROSS-DATASET BATCH 2 VALIDATION COMPLETED")
print("=" * 75)

# ================================================================
# CROSS-DATASET BATCH 3
# INTEGRATED CUSTOMER RISK ANALYSIS
# ================================================================

print("\n" + "=" * 75)
print("CROSS-DATASET BATCH 3 - INTEGRATED CUSTOMER RISK ANALYSIS")
print("=" * 75)


# ================================================================
# 1. CREATE CUSTOMER RISK INDICATORS
# ================================================================

print("\n1. CUSTOMER RISK INDICATOR SUMMARY")

integrated_risk = con.execute("""

WITH risk_indicators AS (

    SELECT

        SK_ID_CURR,
        TARGET,

        late_installments,
        total_payment_shortfall,
        delinquent_months,
        average_utilisation,

        CASE
            WHEN late_installments > 0 THEN 1
            ELSE 0
        END AS late_payment_flag,

        CASE
            WHEN total_payment_shortfall > 0 THEN 1
            ELSE 0
        END AS shortfall_flag,

        CASE
            WHEN delinquent_months > 0 THEN 1
            ELSE 0
        END AS credit_card_delinquency_flag,

        CASE
            WHEN average_utilisation >= 75 THEN 1
            ELSE 0
        END AS high_utilisation_flag,

        (
            CASE WHEN late_installments IS NOT NULL THEN 1 ELSE 0 END
            +
            CASE WHEN total_payment_shortfall IS NOT NULL THEN 1 ELSE 0 END
            +
            CASE WHEN delinquent_months IS NOT NULL THEN 1 ELSE 0 END
            +
            CASE WHEN average_utilisation IS NOT NULL THEN 1 ELSE 0 END
        ) AS available_indicators

    FROM cross_dataset_customer_profile

    WHERE TARGET IS NOT NULL

),

customer_risk AS (

    SELECT

        *,

        late_payment_flag
        + shortfall_flag
        + credit_card_delinquency_flag
        + high_utilisation_flag AS total_risk_factors

    FROM risk_indicators

)

SELECT

    total_risk_factors,

    available_indicators,

    COUNT(*) AS total_customers,

    SUM(TARGET) AS customers_with_payment_difficulties,

    ROUND(AVG(TARGET) * 100, 2)
        AS payment_difficulty_rate

FROM customer_risk

WHERE available_indicators > 0

GROUP BY
    total_risk_factors,
    available_indicators

ORDER BY
    total_risk_factors,
    available_indicators

""").df()

print(integrated_risk.to_string(index=False))


# ================================================================
# 2. CUSTOMER RISK PROFILE - INDIVIDUAL INDICATORS
# ================================================================

print("\n" + "=" * 75)
print("2. PAYMENT DIFFICULTY RATE BY INDIVIDUAL RISK INDICATOR")
print("=" * 75)

individual_risk = con.execute("""

SELECT

    'Late Instalment Payments' AS risk_indicator,

    COUNT(*) AS total_customers,

    SUM(TARGET) AS customers_with_payment_difficulties,

    ROUND(AVG(TARGET) * 100, 2)
        AS payment_difficulty_rate

FROM cross_dataset_customer_profile

WHERE TARGET IS NOT NULL
  AND late_installments IS NOT NULL
  AND late_installments > 0

UNION ALL

SELECT

    'Historical Payment Shortfall',

    COUNT(*),

    SUM(TARGET),

    ROUND(AVG(TARGET) * 100, 2)

FROM cross_dataset_customer_profile

WHERE TARGET IS NOT NULL
  AND total_payment_shortfall IS NOT NULL
  AND total_payment_shortfall > 0

UNION ALL

SELECT

    'Credit Card Delinquency',

    COUNT(*),

    SUM(TARGET),

    ROUND(AVG(TARGET) * 100, 2)

FROM cross_dataset_customer_profile

WHERE TARGET IS NOT NULL
  AND delinquent_months IS NOT NULL
  AND delinquent_months > 0

UNION ALL

SELECT

    'High Credit Utilisation (75%+)',

    COUNT(*),

    SUM(TARGET),

    ROUND(AVG(TARGET) * 100, 2)

FROM cross_dataset_customer_profile

WHERE TARGET IS NOT NULL
  AND average_utilisation IS NOT NULL
  AND average_utilisation >= 75

""").df()

print(individual_risk.to_string(index=False))


# ================================================================
# 3. FINAL VALIDATION
# ================================================================

print("\n" + "=" * 75)
print("3. INTEGRATED RISK ANALYSIS VALIDATION")
print("=" * 75)

validation = con.execute("""

SELECT

    COUNT(*) AS total_customer_records,

    COUNT(DISTINCT SK_ID_CURR) AS unique_customers,

    COUNT(TARGET) AS customers_with_target,

    SUM(CASE WHEN late_installments IS NOT NULL THEN 1 ELSE 0 END)
        AS customers_with_installment_data,

    SUM(CASE WHEN delinquent_months IS NOT NULL THEN 1 ELSE 0 END)
        AS customers_with_credit_card_data,

    SUM(CASE WHEN average_utilisation IS NOT NULL THEN 1 ELSE 0 END)
        AS customers_with_utilisation_data

FROM cross_dataset_customer_profile

""").df()

print(validation.to_string(index=False))


print("\n" + "=" * 75)
print("CROSS-DATASET BATCH 3 COMPLETED")
print("=" * 75)

# ================================================================
# FINAL BUSINESS INSIGHTS - EXECUTIVE RISK SUMMARY
# ================================================================

print("\n" + "=" * 75)
print("FINAL BUSINESS INSIGHTS - EXECUTIVE RISK SUMMARY")
print("=" * 75)


# ================================================================
# 1. CREATE A COMPLETE CUSTOMER RISK POPULATION
# ================================================================

print("\n1. COMPLETE CUSTOMER RISK POPULATION")

con.execute("""

CREATE OR REPLACE TEMP VIEW final_customer_risk AS

SELECT

    SK_ID_CURR,
    TARGET,

    CASE WHEN late_installments > 0
         THEN 1 ELSE 0 END AS late_payment_flag,

    CASE WHEN total_payment_shortfall > 0
         THEN 1 ELSE 0 END AS shortfall_flag,

    CASE WHEN delinquent_months > 0
         THEN 1 ELSE 0 END AS credit_card_delinquency_flag,

    CASE WHEN average_utilisation >= 75
         THEN 1 ELSE 0 END AS high_utilisation_flag

FROM cross_dataset_customer_profile

WHERE

    TARGET IS NOT NULL
    AND late_installments IS NOT NULL
    AND total_payment_shortfall IS NOT NULL
    AND delinquent_months IS NOT NULL
    AND average_utilisation IS NOT NULL

""")

population = con.execute("""

SELECT

    COUNT(*) AS total_customers,

    COUNT(DISTINCT SK_ID_CURR) AS unique_customers,

    SUM(TARGET) AS customers_with_payment_difficulties,

    ROUND(AVG(TARGET) * 100, 2)
        AS overall_payment_difficulty_rate

FROM final_customer_risk

""").df()

print(population.to_string(index=False))


# ================================================================
# 2. FINAL RISK SEGMENT COMPARISON
# ================================================================

print("\n" + "=" * 75)
print("2. PAYMENT DIFFICULTY RATE BY NUMBER OF RISK FACTORS")
print("=" * 75)

risk_segments = con.execute("""

WITH customer_scores AS (

    SELECT

        *,

        late_payment_flag
        + shortfall_flag
        + credit_card_delinquency_flag
        + high_utilisation_flag AS total_risk_factors

    FROM final_customer_risk

),

risk_summary AS (

    SELECT

        total_risk_factors,

        COUNT(*) AS total_customers,

        SUM(TARGET) AS customers_with_payment_difficulties,

        ROUND(AVG(TARGET) * 100, 2)
            AS payment_difficulty_rate

    FROM customer_scores

    GROUP BY total_risk_factors

)

SELECT

    total_risk_factors,

    total_customers,

    customers_with_payment_difficulties,

    payment_difficulty_rate,

    ROUND(

        payment_difficulty_rate
        /
        NULLIF(
            MAX(
                CASE
                    WHEN total_risk_factors = 0
                    THEN payment_difficulty_rate
                END
            ) OVER (),
            0
        ),

        2

    ) AS risk_ratio_vs_zero_factor_group

FROM risk_summary

ORDER BY total_risk_factors

""").df()

print(risk_segments.to_string(index=False))


# ================================================================
# 3. FINAL HIGH-RISK CUSTOMER SEGMENT
# ================================================================

print("\n" + "=" * 75)
print("3. CUSTOMERS WITH THREE OR FOUR RISK FACTORS")
print("=" * 75)

high_risk_summary = con.execute("""

SELECT

    CASE

        WHEN late_payment_flag = 1
         AND shortfall_flag = 1
         AND credit_card_delinquency_flag = 1
         AND high_utilisation_flag = 1

        THEN 'All Four Risk Factors'

        ELSE 'Three Risk Factors'

    END AS risk_segment,

    COUNT(*) AS total_customers,

    SUM(TARGET) AS customers_with_payment_difficulties,

    ROUND(AVG(TARGET) * 100, 2)
        AS payment_difficulty_rate

FROM final_customer_risk

WHERE

    late_payment_flag
    + shortfall_flag
    + credit_card_delinquency_flag
    + high_utilisation_flag >= 3

GROUP BY 1

ORDER BY payment_difficulty_rate DESC

""").df()

print(high_risk_summary.to_string(index=False))


# ================================================================
# 4. FINAL DATA VALIDATION
# ================================================================

print("\n" + "=" * 75)
print("4. FINAL BUSINESS ANALYSIS VALIDATION")
print("=" * 75)

final_validation = con.execute("""

SELECT

    COUNT(*) AS total_records,

    COUNT(DISTINCT SK_ID_CURR) AS unique_customers,

    SUM(
        CASE WHEN TARGET = 1 THEN 1 ELSE 0 END
    ) AS payment_difficulty_customers,

    SUM(
        CASE WHEN TARGET = 0 THEN 1 ELSE 0 END
    ) AS customers_without_payment_difficulties

FROM final_customer_risk

""").df()

print(final_validation.to_string(index=False))


print("\n" + "=" * 75)
print("FINAL BUSINESS INSIGHTS BATCH COMPLETED")
print("=" * 75)

