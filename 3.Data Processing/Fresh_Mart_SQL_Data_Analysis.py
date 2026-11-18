# Databricks notebook source
# /// script
# [tool.databricks.environment]
# environment_version = "6"
# ///
# DBTITLE 1,Verify your four saved tables
# MAGIC %sql
# MAGIC SHOW TABLES IN workspace.default;

# COMMAND ----------

# MAGIC %md
# MAGIC Inspect the saved results

# COMMAND ----------

# DBTITLE 1,Monthly analysis
# MAGIC %sql
# MAGIC SELECT *
# MAGIC FROM workspace.default.freshmart_monthly_analysis
# MAGIC ORDER BY month;

# COMMAND ----------

# DBTITLE 1,H1 versus H2
# MAGIC %sql
# MAGIC SELECT *
# MAGIC FROM workspace.default.freshmart_half_year_analysis;

# COMMAND ----------

# DBTITLE 1,Store comparison
# MAGIC %sql
# MAGIC SELECT *
# MAGIC FROM workspace.default.freshmart_store_comparison
# MAGIC ORDER BY Percentage_Change;

# COMMAND ----------

# DBTITLE 1,Monitoring KPIs
# MAGIC %sql
# MAGIC SELECT *
# MAGIC FROM workspace.default.freshmart_monitoring_kpis
# MAGIC ORDER BY month;

# COMMAND ----------

# DBTITLE 1,Clean H1 vs H2 comparison
# MAGIC %sql
# MAGIC
# MAGIC SELECT
# MAGIC     half_year,
# MAGIC     Transactions,
# MAGIC     ROUND(Sample_Revenue, 2) AS Sample_Revenue_ZAR,
# MAGIC     ROUND(Average_Basket_Value, 2) AS Average_Basket_Value,
# MAGIC     ROUND(Average_Items_Per_Basket, 2) AS Average_Items_Per_Basket
# MAGIC FROM workspace.default.freshmart_half_year_analysis
# MAGIC ORDER BY half_year;

# COMMAND ----------

# DBTITLE 1,Complete monthly performance
# MAGIC %sql
# MAGIC
# MAGIC SELECT
# MAGIC     month,
# MAGIC     month_name,
# MAGIC     Transactions,
# MAGIC     ROUND(Sample_Revenue, 2) AS Sample_Revenue,
# MAGIC     ROUND(Average_Basket_Value, 2) AS Average_Basket_Value,
# MAGIC     ROUND(Average_Items_Per_Basket, 2) AS Average_Items
# MAGIC FROM workspace.default.freshmart_monthly_analysis
# MAGIC ORDER BY month;

# COMMAND ----------

# DBTITLE 1,Top 10 stores with the largest basket declines
# MAGIC %sql
# MAGIC
# MAGIC SELECT
# MAGIC     store_id,
# MAGIC     store_name,
# MAGIC     province,
# MAGIC     store_format,
# MAGIC     ROUND(H1, 2) AS H1_Basket_Value,
# MAGIC     ROUND(H2, 2) AS H2_Basket_Value,
# MAGIC     ROUND(Basket_Value_Change, 2) AS Basket_Change,
# MAGIC     ROUND(Percentage_Change, 2) AS Percentage_Change
# MAGIC FROM workspace.default.freshmart_store_comparison
# MAGIC ORDER BY Percentage_Change ASC
# MAGIC LIMIT 10;

# COMMAND ----------

# DBTITLE 1,Complete monthly trend
# MAGIC %sql
# MAGIC
# MAGIC SELECT
# MAGIC     month_name,
# MAGIC     Transactions,
# MAGIC     ROUND(Average_Basket_Value, 2) AS Average_Basket,
# MAGIC     ROUND(Average_Items_Per_Basket, 2) AS Average_Items
# MAGIC FROM workspace.default.freshmart_monthly_analysis
# MAGIC ORDER BY month;

# COMMAND ----------

# DBTITLE 1,Ten stores with the biggest declines
# MAGIC %sql
# MAGIC
# MAGIC SELECT
# MAGIC     store_name,
# MAGIC     province,
# MAGIC     store_format,
# MAGIC     ROUND(H1, 2) AS H1,
# MAGIC     ROUND(H2, 2) AS H2,
# MAGIC     ROUND(Percentage_Change, 2) AS Change_Percent
# MAGIC FROM workspace.default.freshmart_store_comparison
# MAGIC ORDER BY Percentage_Change
# MAGIC LIMIT 10;