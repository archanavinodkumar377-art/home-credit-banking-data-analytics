# Home Credit Banking Data Analytics

**SQL-Based Banking Data Analytics and Customer Risk Analysis**

## Project Overview

This project analyses historical banking and credit-related data from the Home Credit dataset to identify customer payment patterns, repayment behaviour, credit usage and indicators associated with payment difficulties.

SQL is the primary analytical language, with DuckDB used as the query engine. Python is used to manage the analytical workflow, while Pandas supports data processing and reporting.

The project focuses on extracting meaningful business insights from multiple datasets and examining customer risk patterns through data-driven analysis.

## Business Objectives

- Analyse customer application and financial information.
- Examine previous credit history and loan application patterns.
- Evaluate instalment repayment behaviour.
- Investigate credit card usage and outstanding balances.
- Identify customer segments associated with higher payment difficulty rates.
- Develop actionable business insights from the analysis.

## Tools and Technologies

- **SQL:** Data querying, aggregation, filtering, joins, conditional logic and analytical calculations.
- **DuckDB:** SQL query execution and large-scale data analysis.
- **Python:** Analytical workflow and script execution.
- **Pandas:** Data processing and reporting.

## Datasets Analysed

The project examines eight datasets:

1. `application_train.csv`
2. `application_test.csv`
3. `bureau_verified2.csv`
4. `previous_application.csv`
5. `bureau_balance.csv`
6. `POS_CASH_balance.csv`
7. `installments_payments.csv`
8. `credit_card_balance.csv`

**Note:** The original datasets are not included in this repository due to their large file sizes. They must be obtained separately from the original data source to run the project.
## Analytical Approach

### 1. Data Profiling and Quality Assessment
- Examined dataset dimensions, columns and data types.
- Checked missing values and duplicate records.
- Reviewed unique customer identifiers.
- Analysed target variable distribution.

### 2. Customer Application Analysis
- Analysed customer financial and demographic information.
- Examined loan types and payment difficulty patterns.
- Compared financial indicators across customer groups.

### 3. Credit History Analysis
- Examined previous credit records.
- Analysed historical credit account information.
- Investigated monthly credit balance patterns.

### 4. Repayment Behaviour Analysis
- Evaluated instalment payment performance.
- Classified repayment records by payment timing.
- Examined late payments and payment shortfalls.

### 5. Credit Card Analysis
- Analysed monthly outstanding balances.
- Examined payment behaviour and delinquency indicators.
- Investigated credit utilisation patterns.

### 6. Integrated Customer Risk Analysis
Combined selected repayment and credit card indicators with customer application outcomes to examine how the number of observed risk factors relates to payment difficulty rates.

## Key Business Findings

### Instalment Payment Analysis

| Repayment Category | Percentage |
|---|---:|
| Early Payments | 68.42% |
| On-Time Payments | 23.13% |
| Late Payments | 8.43% |
| Underpayment Records | 9.52% |

*These are record-level analytical results. The categories are separate measures and should not be interpreted as mutually exclusive customer segments.*

### Credit Card Analysis

- Analysed approximately **3.84 million monthly credit card records**.
- Examined customer credit balances, payment behaviour and delinquency patterns.
- Investigated credit utilisation as a potential customer risk indicator.

### Customer Risk Segmentation

The integrated analysis examined 85,810 customers using four selected risk indicators:

- Late instalment payments.
- Historical payment shortfalls.
- Credit card delinquency.
- High credit utilisation (75% or above).

| Number of Risk Factors | Customers | Payment Difficulty Rate |
|---:|---:|---:|
| 0 | 24,430 | 5.87% |
| 1 | 36,111 | 8.90% |
| 2 | 21,207 | 10.68% |
| 3 | 3,966 | 12.13% |
| 4 | 96 | 29.17% |

The observed payment difficulty rate generally increased as the number of identified risk factors increased.

The group with all four indicators contained only 96 customers, so its rate should be interpreted cautiously.

## Key Insights

- Repayment behaviour provides useful information for understanding customer payment patterns.
- Historical payment shortfalls and late payments are relevant indicators for customer risk analysis.
- Credit card delinquency and high credit utilisation can provide additional context when assessing customer financial behaviour.
- Customers with multiple observed risk indicators showed higher historical payment difficulty rates in the integrated analysis.

## Project Limitations

- The analysis is based on historical observational data.
- Observed relationships do not establish causation.
- Dataset coverage and missing values may affect analytical results.
- The integrated risk analysis uses selected indicators and does not represent a predictive machine learning model.
- The project does not predict individual customer loan defaults.

## Repository Contents

- `banking_sql_project.py` – Main Python script containing the SQL-based analytical workflow.

## Learning Outcomes

Through this project, I gained practical experience in:

- Writing SQL queries for analytical purposes.
- Working with DuckDB to analyse large datasets.
- Performing data profiling and quality checks.
- Analysing customer credit and repayment behaviour.
- Applying aggregation, joins and conditional logic.
- Translating analytical results into business insights.

## Conclusion

This project demonstrates the application of SQL and data analytics techniques to banking and credit-related datasets.

By analysing customer applications, credit history, repayment records and credit card behaviour, the project explores historical payment patterns and identifies customer segments associated with different levels of payment difficulty.

**The primary objective is to demonstrate practical SQL-based data analysis and business insight generation.**
