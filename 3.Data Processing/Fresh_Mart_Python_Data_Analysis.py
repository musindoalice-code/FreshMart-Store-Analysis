# Databricks notebook source
# /// script
# [tool.databricks.environment]
# environment_version = "6"
# dependencies = [
#   "seaborn",
# ]
# ///
# MAGIC %md
# MAGIC ## FreshMart Supermarkets — Why Is Our Basket Getting Smaller?
# MAGIC

# COMMAND ----------

# MAGIC %md
# MAGIC FreshMart is a 42-store South African grocery chain. Leadership noticed something odd: more customers were coming through the door, but sales weren't growing. Their theory was that people were buying less each time they shopped — but nobody could say how much, where, or why. This project investigates that question using a year of transaction, store, and stockout data, and turns the answer into a set of concrete recommendations.

# COMMAND ----------

# MAGIC %md
# MAGIC DATA UNDERSTANDING

# COMMAND ----------

# DBTITLE 1,Install seaborn
# MAGIC %pip install seaborn

# COMMAND ----------

# DBTITLE 1,Import Libraries
import pandas as pd
import numpy as np

import matplotlib.pyplot as plt
import seaborn as sns

from pyspark.sql import functions as F
from pyspark.sql import types as T

from pyspark.sql.functions import (
    col,
    count,
    sum,
    avg,
    when,
    month,
    year,
    quarter,
    to_date,
    date_format,
    dayofweek,
    countDistinct,
    round
)

print("Libraries loaded successfully")

# COMMAND ----------

# MAGIC %md
# MAGIC These Libraries shows
# MAGIC - Pandas: Data manipulation.
# MAGIC - NumPy: Numerical calculations.
# MAGIC - Matplotlib: Creating charts.
# MAGIC - Seaborn: Statistical visualisations.
# MAGIC - PySpark: Analysing larger datasets in Databricks.

# COMMAND ----------

# MAGIC %md
# MAGIC Load the three datasets

# COMMAND ----------

transactions = spark.table(
    "freshmart_analysis.default.fresh_mart_transactiondataset_1"
)

stores = spark.table(
    "freshmart_analysis.default.fresh_mart_storesdataset_1"
)

stockouts = spark.table(
    "freshmart_analysis.default.fresh_mart_stockoutsdataset_1"
)

print("All datasets loaded successfully")

# COMMAND ----------

# DBTITLE 1,Check whether the data loaded correctly
print("TRANSACTIONS")

print("Rows:", transactions.count())

print("Columns:", len(transactions.columns))

display(transactions.limit(5))

# COMMAND ----------

print("STORES")

print("Rows:", stores.count())

print("Columns:", len(stores.columns))

display(stores.limit(5))

# COMMAND ----------

print("STOCKOUTS")

print("Rows:", stockouts.count())

print("Columns:", len(stockouts.columns))

display(stockouts.limit(5))

# COMMAND ----------

# MAGIC %md
# MAGIC Transactions Used to understand: • Transactions • Customers • Basket value • Number of items • Loyalty membership • Payment method • Transaction date
# MAGIC
# MAGIC Stores Used to understand: • Store • Province • Store format • Store size • Competitor presence • Competitor opening date
# MAGIC
# MAGIC Stockouts Used to understand: • Stockout events • Store • Category • Stockout duration • Date

# COMMAND ----------

# MAGIC %md
# MAGIC Inspect the column names and data types

# COMMAND ----------

print("TRANSACTIONS SCHEMA")

transactions.printSchema()

print("STORES SCHEMA")

stores.printSchema()

print("STOCKOUTS SCHEMA")

stockouts.printSchema()

# COMMAND ----------

# MAGIC %md
# MAGIC This is important because we need to know whether dates are recognised as dates, whether amounts are numeric and whether IDs are stored consistently.

# COMMAND ----------

# MAGIC %md
# MAGIC # DATA QUALITY

# COMMAND ----------

# MAGIC %md
# MAGIC Transactions:

# COMMAND ----------

missing_transactions = transactions.select([
    F.sum(
        F.when(F.col(c).isNull(), 1).otherwise(0)
    ).alias(c)
    for c in transactions.columns
])

display(missing_transactions)

# COMMAND ----------

# MAGIC %md
# MAGIC Stores:

# COMMAND ----------

missing_stores = stores.select([
    F.sum(
        F.when(F.col(c).isNull(), 1).otherwise(0)
    ).alias(c)
    for c in stores.columns
])

display(missing_stores)

# COMMAND ----------

# MAGIC %md
# MAGIC Stockouts:

# COMMAND ----------

missing_stockouts = stockouts.select([
    F.sum(
        F.when(F.col(c).isNull(), 1).otherwise(0)
    ).alias(c)
    for c in stockouts.columns
])

display(missing_stockouts)

# COMMAND ----------

# MAGIC %md
# MAGIC Check duplicate records

# COMMAND ----------

print(
    "Duplicate transaction IDs:",
    transactions.groupBy("transaction_id")
    .count()
    .filter(F.col("count") > 1)
    .count()
)

# COMMAND ----------

# DBTITLE 1,Check duplicate stores:
print(
    "Duplicate store IDs:",
    stores.groupBy("store_id")
    .count()
    .filter(F.col("count") > 1)
    .count()
)

# COMMAND ----------

# DBTITLE 1,Check duplicate stockout IDs:
print(
    "Duplicate stockout IDs:",
    stockouts.groupBy("stockout_id")
    .count()
    .filter(F.col("count") > 1)
    .count()
)

# COMMAND ----------

# DBTITLE 1,Check unusual numerical values
transactions.select(
    F.min("basket_value_zar").alias("Minimum_Basket"),
    F.max("basket_value_zar").alias("Maximum_Basket"),
    F.avg("basket_value_zar").alias("Average_Basket"),
    F.min("num_items").alias("Minimum_Items"),
    F.max("num_items").alias("Maximum_Items"),
    F.avg("num_items").alias("Average_Items")
).display()

# COMMAND ----------

# DBTITLE 1,identify invalid records:
invalid_transactions = transactions.filter(
    (F.col("basket_value_zar").isNull()) |
    (F.col("num_items").isNull()) |
    (F.col("basket_value_zar") <= 0) |
    (F.col("num_items") <= 0) |
    (F.col("transaction_date").isNull()) |
    (F.col("store_id").isNull()) |
    (F.col("transaction_id").isNull())
)

print("Potentially invalid transactions:", invalid_transactions.count())

display(invalid_transactions.limit(20))

# COMMAND ----------

# MAGIC %md
# MAGIC Check date coverage

# COMMAND ----------

transactions.select(
    F.min("transaction_date").alias("First_Date"),
    F.max("transaction_date").alias("Last_Date"),
    F.countDistinct("transaction_date").alias("Number_of_Days")
).display()

# COMMAND ----------

# MAGIC %md
# MAGIC FreshMart covers the 2025 calendar year. We must verify that the actual data agrees.

# COMMAND ----------

# DBTITLE 1,Prepare clean datasets
#First, remove duplicate transaction IDs while keeping the first occurrence. We will also remove records that cannot support the main basket analysis.
transactions_clean = (
    transactions
    .dropDuplicates(["transaction_id"])
    .filter(
        F.col("transaction_id").isNotNull() &
        F.col("store_id").isNotNull() &
        F.col("transaction_date").isNotNull() &
        F.col("basket_value_zar").isNotNull() &
        F.col("num_items").isNotNull() &
        (F.col("basket_value_zar") > 0) &
        (F.col("num_items") > 0)
    )
)

# COMMAND ----------

# DBTITLE 1,Prepare the date fields:
transactions_clean = transactions_clean.withColumn(
    "transaction_date",
    F.to_date("transaction_date")
)

stores_clean = stores.dropDuplicates(["store_id"])

stockouts_clean = (
    stockouts
    .filter(
        F.col("stockout_id").isNotNull() &
        F.col("store_id").isNotNull() &
        F.col("date").isNotNull()
    )
    .dropDuplicates(["stockout_id"])
    .withColumn("date", F.to_date("date"))
)

# COMMAND ----------

# DBTITLE 1,Compare the original and cleaned transaction counts:
print("Original records:", transactions.count())

print("Cleaned records:", transactions_clean.count())

print(
    "Records excluded:",
    transactions.count() - transactions_clean.count()
)

# COMMAND ----------

# MAGIC %md
# MAGIC We are creating new clean datasets instead of overwriting the originals. This allows us to reproduce and explain the data preparation decisions

# COMMAND ----------

# MAGIC %md
# MAGIC # DATA PREPARATION

# COMMAND ----------

# MAGIC %md
# MAGIC Create additional business-analysis columns:
# MAGIC
# MAGIC - Is the basket getting smaller over time?
# MAGIC - Are weekends different from weekdays?
# MAGIC - Are customers buying fewer items?
# MAGIC - Is the second half of the year performing worse?

# COMMAND ----------

transactions_clean = (
    transactions_clean

    .withColumn(
        "year",
        F.year("transaction_date")
    )

    .withColumn(
        "month",
        F.month("transaction_date")
    )

    .withColumn(
        "month_name",
        F.date_format("transaction_date", "MMMM")
    )

    .withColumn(
        "quarter",
        F.quarter("transaction_date")
    )

    .withColumn(
        "half_year",
        F.when(F.col("month") <= 6, "H1")
         .otherwise("H2")
    )

    .withColumn(
        "day_type",
        F.when(
            F.dayofweek("transaction_date").isin(1, 7),
            "Weekend"
        ).otherwise("Weekday")
    )

    .withColumn(
        "customer_type",
        F.when(
            F.col("customer_id").isNull() |
            (F.trim(F.col("customer_id")) == ""),
            "Non-Loyalty"
        ).otherwise("Loyalty")
    )

    .withColumn(
        "basket_category",
        F.when(F.col("num_items") <= 5, "Small Basket")
         .when(F.col("num_items") <= 15, "Medium Basket")
         .otherwise("Large Basket")
    )
)

# COMMAND ----------

# MAGIC %md
# MAGIC These classifications allow us to compare customer behaviour across different periods, shopping days and basket sizes.

# COMMAND ----------

# MAGIC %md
# MAGIC # Create the main business KPIs

# COMMAND ----------

basket_kpis = transactions_clean.agg(

    F.count("*").alias("Total_Transactions"),

    F.sum("basket_value_zar").alias("Sample_Revenue_ZAR"),

    F.avg("basket_value_zar").alias("Average_Basket_Value"),

    F.avg("num_items").alias("Average_Items_Per_Basket"),

    F.sum("num_items").alias("Total_Items_Sold"),

    F.countDistinct("customer_id").alias("Unique_Loyalty_Customers")

)

display(basket_kpis)

# COMMAND ----------

# MAGIC %md
# MAGIC **Here is how to interpret the metrics:**
# MAGIC   KPI	                        What it tells us
# MAGIC - **Total transactions**	    Number of sampled shopping trips
# MAGIC - **Sample revenue**	        Total value of sampled transactions
# MAGIC - **Average basket value**	    Average rand value per transaction
# MAGIC - **Average items per basket**	Number of items per transaction
# MAGIC - **Total items sold**	        Total items in the sample
# MAGIC - **Unique loyalty customers**	Distinct identified loyalty customers

# COMMAND ----------

# MAGIC %md
# MAGIC **A key distinction**: Basket value and basket size are not the same thing. A customer could buy fewer items but spend more because of higher-priced products. This is why we will analyse both rand value and item count.

# COMMAND ----------

# MAGIC %md
# MAGIC Compare H1 against H2

# COMMAND ----------

half_year_analysis = (
    transactions_clean
    .groupBy("half_year")
    .agg(

        F.count("*").alias("Transactions"),

        F.sum("basket_value_zar").alias("Sample_Revenue"),

        F.avg("basket_value_zar").alias("Average_Basket_Value"),

        F.avg("num_items").alias("Average_Items_Per_Basket")

    )
    .orderBy("half_year")
)

display(half_year_analysis)

# COMMAND ----------

# DBTITLE 1,the percentage change between H1 and H2.
h1_h2 = half_year_analysis.toPandas()

h1 = h1_h2[h1_h2["half_year"] == "H1"].iloc[0]

h2 = h1_h2[h1_h2["half_year"] == "H2"].iloc[0]

basket_value_change = (
    (h2["Average_Basket_Value"] - h1["Average_Basket_Value"])
    / h1["Average_Basket_Value"]
) * 100

items_change = (
    (h2["Average_Items_Per_Basket"] - h1["Average_Items_Per_Basket"])
    / h1["Average_Items_Per_Basket"]
) * 100

print(f"Basket value change: {basket_value_change:.2f} %")

print(f"Items per basket change: {items_change:.2f} %")

# COMMAND ----------

# MAGIC %md
# MAGIC This gives you two important answers:
# MAGIC 1. Did customers spend less per shopping trip?
# MAGIC 2. Did customers purchase fewer items per shopping trip?

# COMMAND ----------

# MAGIC %md
# MAGIC # EXPLORATORY DATA ANALYSIS

# COMMAND ----------

# MAGIC %md
# MAGIC This is where we start answering the business questions: When? Where? Which customers? Why?
# MAGIC - Are transactions increasing?
# MAGIC - Is average basket value declining?
# MAGIC - Are customers purchasing fewer items?
# MAGIC - Are there particular months when performance changes?

# COMMAND ----------

# MAGIC %md
# MAGIC Monthly sales and basket trends

# COMMAND ----------

monthly_analysis = (
    transactions_clean
    .groupBy("year", "month", "month_name")
    .agg(

        F.count("*").alias("Transactions"),

        F.sum("basket_value_zar").alias("Sample_Revenue"),

        F.avg("basket_value_zar").alias("Average_Basket_Value"),

        F.avg("num_items").alias("Average_Items_Per_Basket")

    )
    .orderBy("year", "month")
)

display(monthly_analysis)

# COMMAND ----------

# DBTITLE 1,monthly basket value chart:
monthly_pd = monthly_analysis.toPandas()

plt.figure(figsize=(12, 5))

plt.plot(
    monthly_pd["month_name"],
    monthly_pd["Average_Basket_Value"],
    marker="o"
)

plt.title("FreshMart Monthly Average Basket Value")

plt.xlabel("Month")

plt.ylabel("Average Basket Value (R)")

plt.xticks(rotation=45)

plt.grid(True)

plt.tight_layout()

plt.show()

# COMMAND ----------

# DBTITLE 1,monthly transaction chart:
plt.figure(figsize=(12, 5))

plt.plot(
    monthly_pd["month_name"],
    monthly_pd["Transactions"],
    marker="o"
)

plt.title("Monthly Transaction Volume")

plt.xlabel("Month")

plt.ylabel("Number of Transactions")

plt.xticks(rotation=45)

plt.grid(True)

plt.tight_layout()

plt.show()

# COMMAND ----------

# DBTITLE 1,monthly items-per-basket chart:
plt.figure(figsize=(12, 5))

plt.plot(
    monthly_pd["month_name"],
    monthly_pd["Average_Items_Per_Basket"],
    marker="o"
)

plt.title("Monthly Average Items Per Basket")

plt.xlabel("Month")

plt.ylabel("Average Items")

plt.xticks(rotation=45)

plt.grid(True)

plt.tight_layout()

plt.show()

# COMMAND ----------

# MAGIC %md
# MAGIC Analyse loyalty versus non-loyalty customers

# COMMAND ----------

loyalty_analysis = (
    transactions_clean
    .groupBy("customer_type")
    .agg(

        F.count("*").alias("Transactions"),

        F.avg("basket_value_zar").alias("Average_Basket_Value"),

        F.avg("num_items").alias("Average_Items"),

        F.sum("basket_value_zar").alias("Sample_Revenue")

    )
)

display(loyalty_analysis)

# COMMAND ----------

# DBTITLE 1,compare H1 and H2 for both customer groups
#Business question: Are loyalty customers reducing their basket sizes at the same rate as non-loyalty customers?

loyalty_half_year = (
    transactions_clean
    .groupBy("customer_type", "half_year")
    .agg(

        F.count("*").alias("Transactions"),

        F.avg("basket_value_zar").alias("Average_Basket_Value"),

        F.avg("num_items").alias("Average_Items")

    )
    .orderBy("customer_type", "half_year")
)

display(loyalty_half_year)

# COMMAND ----------

# MAGIC %md
# MAGIC Analyse store performance

# COMMAND ----------

store_analysis = (
    transactions_clean
    .groupBy("store_id")
    .agg(

        F.count("*").alias("Transactions"),

        F.avg("basket_value_zar").alias("Average_Basket_Value"),

        F.avg("num_items").alias("Average_Items"),

        F.sum("basket_value_zar").alias("Sample_Revenue")

    )
    .orderBy("Average_Basket_Value")
)

display(store_analysis)

# COMMAND ----------

# DBTITLE 1,10 lowest-performing stores by average basket value:
display(store_analysis.limit(10))

# COMMAND ----------

# DBTITLE 1,10 highest-performing stores
#Business question: Is the decline happening across all stores, or are certain stores responsible for most of the problem?

display(
    store_analysis
    .orderBy(F.desc("Average_Basket_Value"))
    .limit(10)
)

# COMMAND ----------

# MAGIC %md
# MAGIC Analyse provinces and store formats

# COMMAND ----------

# DBTITLE 1,Joining Tables
#join transactions with the store information

freshmart = transactions_clean.join(
    stores_clean,
    on="store_id",
    how="left"
)

display(freshmart.limit(10))

# COMMAND ----------

#Check whether any transactions failed to match a store:
print(
    "Transactions without matching store:",
    freshmart.filter(F.col("store_name").isNull()).count()
)

# COMMAND ----------

# DBTITLE 1,Analyse provinces:
province_analysis = (
    freshmart
    .groupBy("province")
    .agg(

        F.count("*").alias("Transactions"),

        F.avg("basket_value_zar").alias("Average_Basket_Value"),

        F.avg("num_items").alias("Average_Items"),

        F.sum("basket_value_zar").alias("Sample_Revenue")

    )
    .orderBy("province")
)

display(province_analysis)

# COMMAND ----------

# DBTITLE 1,Analyse store formats:
format_analysis = (
    freshmart
    .groupBy("store_format")
    .agg(

        F.count("*").alias("Transactions"),

        F.avg("basket_value_zar").alias("Average_Basket_Value"),

        F.avg("num_items").alias("Average_Items"),

        F.sum("basket_value_zar").alias("Sample_Revenue")

    )
)

display(format_analysis)

# COMMAND ----------

# DBTITLE 1,Compare store formats across H1 and H2:
format_half_year = (
    freshmart
    .groupBy("store_format", "half_year")
    .agg(

        F.avg("basket_value_zar").alias("Average_Basket_Value"),

        F.avg("num_items").alias("Average_Items"),

        F.count("*").alias("Transactions")

    )
    .orderBy("store_format", "half_year")
)

display(format_half_year)

# COMMAND ----------

# MAGIC %md
# MAGIC This will help identify whether Large, Medium or Express stores are experiencing different patterns

# COMMAND ----------

# DBTITLE 1,Analyse weekday versus weekend shopping
day_analysis = (
    transactions_clean
    .groupBy("day_type")
    .agg(

        F.count("*").alias("Transactions"),

        F.avg("basket_value_zar").alias("Average_Basket_Value"),

        F.avg("num_items").alias("Average_Items"),

        F.sum("basket_value_zar").alias("Sample_Revenue")

    )
)

display(day_analysis)

# COMMAND ----------

# DBTITLE 1,individual weekdays:
weekday_analysis = (
    transactions_clean
    .groupBy("day_of_week")
    .agg(

        F.count("*").alias("Transactions"),

        F.avg("basket_value_zar").alias("Average_Basket_Value"),

        F.avg("num_items").alias("Average_Items")

    )
    .orderBy("day_of_week")
)

display(weekday_analysis)

# COMMAND ----------

# MAGIC %md
# MAGIC Analyse basket-size distribution

# COMMAND ----------

# MAGIC %md
# MAGIC This is to investigate whether the average is declining because everyone is spending less or because the mix of small and large shopping trips is changing.

# COMMAND ----------

basket_distribution = (
    transactions_clean
    .groupBy("basket_category")
    .agg(

        F.count("*").alias("Transactions"),

        F.avg("basket_value_zar").alias("Average_Basket_Value"),

        F.avg("num_items").alias("Average_Items")

    )
)

display(basket_distribution)

# COMMAND ----------

# DBTITLE 1,Visualise the distribution of basket values
basket_pd = (
    transactions_clean
    .select("basket_value_zar")
    .sample(False, 0.5, seed=42)
    .toPandas()
)

plt.figure(figsize=(10, 5))

plt.hist(
    basket_pd["basket_value_zar"],
    bins=40
)

plt.title("Distribution of FreshMart Basket Values")

plt.xlabel("Basket Value (R)")

plt.ylabel("Number of Transactions")

plt.tight_layout()

plt.show()

# COMMAND ----------

# MAGIC %md
# MAGIC # HYPOTHESIS TESTING

# COMMAND ----------

# MAGIC %md
# MAGIC **Hypothesis	Business question**
# MAGIC
# MAGIC - **H1: Competition**	Are stores facing nearby discounters experiencing weaker baskets?
# MAGIC - **H2: Stockouts**	Are customers spending less when products are unavailable?
# MAGIC - **H3: Customer behaviour**	Are loyalty and non-loyalty customers changing differently?
# MAGIC - **H4: Store format**	Are certain store formats experiencing bigger declines?
# MAGIC - **H5: Shopping patterns**	Are weekday and weekend baskets changing differently?

# COMMAND ----------

# DBTITLE 1,Test the competition hypothesis
#checking competitor information
display(
    stores_clean.select(
        "store_id",
        "store_name",
        "has_nearby_competitor",
        "competitor_open_date"
    )
)

# COMMAND ----------

#Creating a competitor classification based on the actual opening date

competition_data = (
    freshmart
    .withColumn(
        "competitor_period",
        F.when(
            F.col("has_nearby_competitor") == "No",
            "No Competitor"
        )
        .when(
            F.col("competitor_open_date").isNull(),
            "Opening Date Missing"
        )
        .when(
            F.col("transaction_date") <
            F.to_date("competitor_open_date"),
            "Before Competitor"
        )
        .otherwise("After Competitor")
    )
)

# COMMAND ----------

# DBTITLE 1,Compare basket performance:
competition_analysis = (
    competition_data
    .groupBy("competitor_period")
    .agg(

        F.count("*").alias("Transactions"),

        F.avg("basket_value_zar").alias("Average_Basket_Value"),

        F.avg("num_items").alias("Average_Items"),

        F.sum("basket_value_zar").alias("Sample_Revenue")

    )
)

display(competition_analysis)

# COMMAND ----------

# DBTITLE 1,Stores Experiencing Competition
competitor_stores = (
    competition_data
    .filter(
        F.col("competitor_period").isin(
            "Before Competitor",
            "After Competitor"
        )
    )
    .groupBy("store_id", "competitor_period")
    .agg(

        F.avg("basket_value_zar").alias("Average_Basket_Value"),

        F.avg("num_items").alias("Average_Items"),

        F.count("*").alias("Transactions")

    )
    .orderBy("store_id", "competitor_period")
)

display(competitor_stores)

# COMMAND ----------

# MAGIC %md
# MAGIC **What we want to establish**: Did average basket value fall after the competitor opened?
# MAGIC
# MAGIC A before-and-after comparison is useful, but it does not prove that competition caused the decline. We would ideally compare the affected stores with similar stores that did not experience a competitor opening.

# COMMAND ----------

# MAGIC %md
# MAGIC Test the stockout hypothesis

# COMMAND ----------

# DBTITLE 1,stockout events
display(stockouts_clean.limit(20))

# COMMAND ----------

#a store-day summary of stockout events.This is important because a store may have several stockout events on the same day. We must aggregate those events before joining them to transactions, otherwise we could duplicate transaction records

stockout_daily = (
    stockouts_clean
    .groupBy(
        "store_id",
        "date"
    )
    .agg(

        F.count("*").alias("Stockout_Events"),

        F.sum("duration_hours").alias("Total_Stockout_Hours"),

        F.max("duration_hours").alias("Longest_Stockout_Hours")

    )
)

# COMMAND ----------

#Join the stockout information to the transactions:
stockout_analysis_data = (
    transactions_clean.alias("t")
    .join(
        stockout_daily.alias("s"),
        (
            F.col("t.store_id") == F.col("s.store_id")
        ) &
        (
            F.col("t.transaction_date") == F.col("s.date")
        ),
        "left"
    )
    .withColumn(
        "stockout_status",
        F.when(
            F.col("s.Stockout_Events").isNotNull(),
            "Stockout Day"
        ).otherwise("No Stockout Recorded")
    )
)

# COMMAND ----------

# DBTITLE 1,Compare basket performance:
stockout_comparison = (
    stockout_analysis_data
    .groupBy("stockout_status")
    .agg(

        F.count("*").alias("Transactions"),

        F.avg("basket_value_zar").alias("Average_Basket_Value"),

        F.avg("num_items").alias("Average_Items"),

        F.avg("Total_Stockout_Hours").alias("Average_Stockout_Hours")

    )
)

display(stockout_comparison)

# COMMAND ----------

# DBTITLE 1,duration of stockouts:
stockout_duration_analysis = (
    stockout_analysis_data
    .filter(F.col("stockout_status") == "Stockout Day")
    .groupBy("Total_Stockout_Hours")
    .agg(

        F.count("*").alias("Transactions"),

        F.avg("basket_value_zar").alias("Average_Basket_Value"),

        F.avg("num_items").alias("Average_Items")

    )
    .orderBy("Total_Stockout_Hours")
)

display(stockout_duration_analysis)

# COMMAND ----------

# MAGIC %md
# MAGIC **Business question**: Do transactions on days with recorded stockouts have lower basket values or fewer items?
# MAGIC
# MAGIC A stockout event does not necessarily mean the particular customer wanted the unavailable product

# COMMAND ----------

#Compare customer behaviour over time
customer_trends = (
    transactions_clean
    .groupBy(
        "customer_type",
        "half_year"
    )
    .agg(

        F.count("*").alias("Transactions"),

        F.avg("basket_value_zar").alias("Average_Basket_Value"),

        F.avg("num_items").alias("Average_Items"),

        F.sum("basket_value_zar").alias("Sample_Revenue")

    )
    .orderBy("customer_type", "half_year")
)

display(customer_trends)

# COMMAND ----------

# MAGIC %md
# MAGIC This is to investigate how Customers baskets changed from H1 to H2.This helps us establish whether the decline is concentrated among loyalty customers or non-loyalty customers.

# COMMAND ----------

#Compare store performance before and after H1/H2

store_half_year = (
    freshmart
    .groupBy(
        "store_id",
        "store_name",
        "province",
        "store_format",
        "half_year"
    )
    .agg(

        F.count("*").alias("Transactions"),

        F.avg("basket_value_zar").alias("Average_Basket_Value"),

        F.avg("num_items").alias("Average_Items")

    )
)

display(store_half_year)

# COMMAND ----------

#the difference between H1 and H2 for each store
store_comparison = (
    store_half_year
    .groupBy(
        "store_id",
        "store_name",
        "province",
        "store_format"
    )
    .pivot("half_year", ["H1", "H2"])
    .agg(
        F.first("Average_Basket_Value")
    )
    .withColumn(
        "Basket_Value_Change",
        F.col("H2") - F.col("H1")
    )
    .withColumn(
        "Percentage_Change",
        F.round(
            (
                (F.col("H2") - F.col("H1")) /
                F.col("H1")
            ) * 100,
            2
        )
    )
    .orderBy("Percentage_Change")
)

display(store_comparison)

# COMMAND ----------

#the stores with the strongest improvements

display(
    store_comparison
    .orderBy(F.desc("Percentage_Change"))
    .limit(10)
)

# COMMAND ----------

# MAGIC %md
# MAGIC This is useful for identifying stores that may need operational intervention and stores whose practices could be investigated for possible replication.

# COMMAND ----------

# DBTITLE 1,Investigate payment methods
payment_analysis = (
    transactions_clean
    .groupBy("payment_method", "half_year")
    .agg(

        F.count("*").alias("Transactions"),

        F.avg("basket_value_zar").alias("Average_Basket_Value"),

        F.avg("num_items").alias("Average_Items")

    )
    .orderBy("payment_method", "half_year")
)

display(payment_analysis)

# COMMAND ----------

# MAGIC %md
# MAGIC Checking whether customers using Card, Cash or Mobile payments show different basket patterns.A difference in payment method does not automatically mean that payment method caused the basket to change

# COMMAND ----------

# MAGIC %md
# MAGIC hypothesis evaluation table

# COMMAND ----------

def pct_change(new, old):
    """Percentage change from old to new, rounded to 2 decimals."""
    if old is None or pd.isna(old) or old == 0 or pd.isna(new):
        return None
    return round((new - old) / old * 100, 2)


# ---- 1. Competition: average basket before vs after competitor opening ----
comp = competition_analysis.toPandas()

comp_before = comp.loc[
    comp["competitor_period"] == "Before Competitor",
    "Average_Basket_Value"
].iloc[0]

comp_after = comp.loc[
    comp["competitor_period"] == "After Competitor",
    "Average_Basket_Value"
].iloc[0]

competition_change = pct_change(comp_after, comp_before)

# ---- 2. Stockouts: stockout days vs days with no stockout recorded ----
stk = stockout_comparison.toPandas()

stockout_basket = stk.loc[
    stk["stockout_status"] == "Stockout Day",
    "Average_Basket_Value"
].iloc[0]

no_stockout_basket = stk.loc[
    stk["stockout_status"] == "No Stockout Recorded",
    "Average_Basket_Value"
].iloc[0]

stockout_change = pct_change(stockout_basket, no_stockout_basket)

# ---- 3. Customer behaviour: loyalty vs non-loyalty, H1 to H2 ----
ct = customer_trends.toPandas()

ct_pivot = ct.pivot(
    index="customer_type",
    columns="half_year",
    values="Average_Basket_Value"
)

ct_pivot["Pct_Change_H1_H2"] = ct_pivot.apply(
    lambda row: pct_change(row["H2"], row["H1"]),
    axis=1
)

worst_customer_type = ct_pivot["Pct_Change_H1_H2"].idxmin()

# ---- 4. Store format: average basket by Large / Medium / Express ----
sh = store_half_year.toPandas()

format_summary = (
    sh.groupby("store_format")["Average_Basket_Value"]
    .agg(["mean", "count"])
    .sort_values("mean", ascending=False)
)

best_format = format_summary.index[0]
worst_format = format_summary.index[-1]

# ---- 5. Shopping patterns: weekdays vs weekends ----
weekend_analysis = (
    transactions_clean
    .withColumn(
        "day_type",
        F.when(
            F.dayofweek("transaction_date").isin([1, 7]),
            "Weekend"
        ).otherwise("Weekday")
    )
    .groupBy("day_type")
    .agg(
        F.count("*").alias("Transactions"),
        F.avg("basket_value_zar").alias("Average_Basket_Value"),
        F.avg("num_items").alias("Average_Items")
    )
    .toPandas()
)

weekend_basket = weekend_analysis.loc[
    weekend_analysis["day_type"] == "Weekend",
    "Average_Basket_Value"
].iloc[0]

weekday_basket = weekend_analysis.loc[
    weekend_analysis["day_type"] == "Weekday",
    "Average_Basket_Value"
].iloc[0]

weekend_change = pct_change(weekend_basket, weekday_basket)

# ---- Hypothesis evaluation table ----
hypothesis_results = [
    (
        "Competition",
        "Compare baskets before and after competitor opening",
        f"Basket changed {competition_change}% after competitor opened "
        f"(R{comp_before:.2f} before vs R{comp_after:.2f} after)"
    ),
    (
        "Stockouts",
        "Compare affected and unaffected store-days",
        f"Stockout-day baskets are {stockout_change}% vs days with no "
        f"stockout recorded (R{stockout_basket:.2f} vs R{no_stockout_basket:.2f})"
    ),
    (
        "Customer Behaviour",
        "Compare loyalty and non-loyalty customers",
        f"Largest H1-to-H2 decline among {worst_customer_type} customers "
        f"({ct_pivot.loc[worst_customer_type, 'Pct_Change_H1_H2']}%)"
    ),
    (
        "Store Format",
        "Compare Large, Medium and Express stores",
        f"{best_format} stores have the highest average basket "
        f"(R{format_summary.loc[best_format, 'mean']:.2f}); "
        f"{worst_format} stores the lowest "
        f"(R{format_summary.loc[worst_format, 'mean']:.2f})"
    ),
    (
        "Shopping Patterns",
        "Compare weekdays and weekends",
        f"Weekend baskets are {weekend_change}% vs weekdays "
        f"(R{weekend_basket:.2f} vs R{weekday_basket:.2f})"
    )
]

hypothesis_df = pd.DataFrame(
    hypothesis_results,
    columns=["Hypothesis", "Evidence_Required", "Result"]
)

display(hypothesis_df)

# COMMAND ----------

# DBTITLE 1,management KPI summary
management_kpis = transactions_clean.agg(

    F.count("*").alias("Total_Transactions"),

    F.round(
        F.avg("basket_value_zar"), 2
    ).alias("Average_Basket_Value"),

    F.round(
        F.avg("num_items"), 2
    ).alias("Average_Items_Per_Basket"),

    F.round(
        F.sum("basket_value_zar"), 2
    ).alias("Sample_Revenue"),

    F.sum("num_items").alias("Total_Items_Sold"),

    F.countDistinct("store_id").alias("Stores_Represented"),

    F.countDistinct("customer_id").alias("Loyalty_Customers")

)

display(management_kpis)

# COMMAND ----------

# DBTITLE 1,H1 versus H2 KPI comparison chart
comparison_pd = half_year_analysis.toPandas()

fig, axes = plt.subplots(1, 2, figsize=(12, 5))

axes[0].bar(
    comparison_pd["half_year"],
    comparison_pd["Average_Basket_Value"]
)

axes[0].set_title("Average Basket Value: H1 vs H2")

axes[0].set_ylabel("Basket Value (R)")

axes[1].bar(
    comparison_pd["half_year"],
    comparison_pd["Average_Items_Per_Basket"]
)

axes[1].set_title("Average Items Per Basket: H1 vs H2")

axes[1].set_ylabel("Average Items")

plt.tight_layout()

plt.show()

# COMMAND ----------

# DBTITLE 1,overall store performance visual
store_chart = store_comparison.toPandas()

plt.figure(figsize=(12, 6))

plt.barh(
    store_chart["store_name"],
    store_chart["Percentage_Change"]
)

plt.axvline(0)

plt.title("Store-Level Change in Average Basket Value: H1 to H2")

plt.xlabel("Percentage Change (%)")

plt.ylabel("Store")

plt.tight_layout()

plt.show()

# COMMAND ----------

# MAGIC %md
# MAGIC # RECOMMENDATIONS AND MEASUREMENT

# COMMAND ----------

# MAGIC %md
# MAGIC FreshMart's monitoring KPIs

# COMMAND ----------

monitoring_kpis = (
    transactions_clean
    .groupBy("month", "month_name")
    .agg(

        F.count("*").alias("Transaction_Volume"),

        F.round(
            F.avg("basket_value_zar"), 2
        ).alias("Average_Basket_Value"),

        F.round(
            F.avg("num_items"), 2
        ).alias("Average_Items_Per_Basket"),

        F.round(
            F.sum("basket_value_zar"), 2
        ).alias("Sample_Revenue"),

        F.round(
            F.avg("basket_value_zar") /
            F.avg("num_items"), 2
        ).alias("Average_Value_Per_Item")

    )
    .orderBy("month")
)

display(monitoring_kpis)

# COMMAND ----------

# MAGIC %md
# MAGIC **These are the metrics I would recommend monitoring:**
# MAGIC
# MAGIC KPI ** ** Why management needs it
# MAGIC
# MAGIC - Average basket value -Is customer spend per visit recovering?
# MAGIC - Average items per basket -Are customers purchasing more items?
# MAGIC - Transaction volume -Are shopping trips increasing?
# MAGIC - Average value per item -Is the change related to product value or item quantity?
# MAGIC - Stockout events -Is product availability improving?
# MAGIC - Store-level basket change -Which stores need attention?
# MAGIC - Loyalty basket value -Are loyalty customers retaining their spending?

# COMMAND ----------

# MAGIC %md
# MAGIC Saving my analysis tables

# COMMAND ----------

monthly_analysis.write \
    .mode("overwrite") \
    .saveAsTable("workspace.default.freshmart_monthly_analysis")

# COMMAND ----------

half_year_analysis.write \
    .mode("overwrite") \
    .saveAsTable("workspace.default.freshmart_half_year_analysis")

# COMMAND ----------

store_comparison.write \
    .mode("overwrite") \
    .saveAsTable("workspace.default.freshmart_store_comparison")

# COMMAND ----------

monitoring_kpis.write \
    .mode("overwrite") \
    .saveAsTable("workspace.default.freshmart_monitoring_kpis")