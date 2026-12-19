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

# COMMAND ----------

# DBTITLE 1,Key visuals
# MAGIC %md
# MAGIC ## Key visuals
# MAGIC Charts summarising the monthly trend, the H1 vs H2 shift, and where basket value is falling fastest.

# COMMAND ----------

# DBTITLE 1,Monthly revenue and transaction volume
# MAGIC %sql
# MAGIC
# MAGIC SELECT
# MAGIC     month_name,
# MAGIC     Transactions,
# MAGIC     ROUND(Sample_Revenue, 2) AS Sample_Revenue,
# MAGIC     ROUND(Average_Basket_Value, 2) AS Average_Basket_Value
# MAGIC FROM workspace.default.freshmart_monthly_analysis
# MAGIC ORDER BY month;

# COMMAND ----------

# DBTITLE 1,H1 vs H2 headline metrics
# MAGIC %sql
# MAGIC
# MAGIC SELECT
# MAGIC     half_year,
# MAGIC     Transactions,
# MAGIC     ROUND(Average_Basket_Value, 2) AS Average_Basket_Value,
# MAGIC     ROUND(Average_Items_Per_Basket, 2) AS Average_Items
# MAGIC FROM workspace.default.freshmart_half_year_analysis
# MAGIC ORDER BY half_year;

# COMMAND ----------

# DBTITLE 1,Top 10 stores by basket value decline
# MAGIC %sql
# MAGIC
# MAGIC SELECT
# MAGIC     store_name,
# MAGIC     ROUND(Percentage_Change, 2) AS Percentage_Change
# MAGIC FROM workspace.default.freshmart_store_comparison
# MAGIC ORDER BY Percentage_Change
# MAGIC LIMIT 10;

# COMMAND ----------

# DBTITLE 1,Average basket change by province
# MAGIC %sql
# MAGIC
# MAGIC SELECT
# MAGIC     province,
# MAGIC     COUNT(*) AS Stores,
# MAGIC     ROUND(AVG(Percentage_Change), 2) AS Avg_Percentage_Change
# MAGIC FROM workspace.default.freshmart_store_comparison
# MAGIC GROUP BY province
# MAGIC ORDER BY Avg_Percentage_Change;

# COMMAND ----------

# DBTITLE 1,Average basket change by store format
# MAGIC %sql
# MAGIC
# MAGIC SELECT
# MAGIC     store_format,
# MAGIC     COUNT(*) AS Stores,
# MAGIC     ROUND(AVG(H1), 2) AS Avg_H1_Basket,
# MAGIC     ROUND(AVG(H2), 2) AS Avg_H2_Basket,
# MAGIC     ROUND(AVG(Percentage_Change), 2) AS Avg_Percentage_Change
# MAGIC FROM workspace.default.freshmart_store_comparison
# MAGIC GROUP BY store_format
# MAGIC ORDER BY Avg_Percentage_Change;

# COMMAND ----------

# DBTITLE 1,H1 vs H2 basket value by store format (chart data)
# MAGIC %sql
# MAGIC
# MAGIC SELECT
# MAGIC     store_format,
# MAGIC     'H1' AS half_year,
# MAGIC     ROUND(AVG(H1), 2) AS avg_basket
# MAGIC FROM workspace.default.freshmart_store_comparison
# MAGIC GROUP BY store_format
# MAGIC
# MAGIC UNION ALL
# MAGIC
# MAGIC SELECT
# MAGIC     store_format,
# MAGIC     'H2' AS half_year,
# MAGIC     ROUND(AVG(H2), 2) AS avg_basket
# MAGIC FROM workspace.default.freshmart_store_comparison
# MAGIC GROUP BY store_format
# MAGIC
# MAGIC ORDER BY store_format, half_year;

# COMMAND ----------

# DBTITLE 1,Install plotly for inline charts
# MAGIC %pip install plotly

# COMMAND ----------

# DBTITLE 1,Chart: Monthly revenue vs transactions
import plotly.graph_objects as go
from plotly.subplots import make_subplots

monthly = spark.sql(
    "SELECT month_name, Transactions, Sample_Revenue, Average_Basket_Value "
    "FROM workspace.default.freshmart_monthly_analysis ORDER BY month"
).toPandas()

fig = make_subplots(specs=[[{"secondary_y": True}]])
fig.add_trace(
    go.Bar(x=monthly["month_name"], y=monthly["Transactions"], name="Transactions",
           marker_color="#9ecae1"),
    secondary_y=False,
)
fig.add_trace(
    go.Scatter(x=monthly["month_name"], y=monthly["Sample_Revenue"].astype(float),
               name="Sample revenue (R)", line=dict(color="#e6550d", width=3)),
    secondary_y=True,
)
fig.update_layout(
    title="Monthly transaction volume vs sample revenue (2025)",
    template="plotly_white",
    legend=dict(orientation="h", y=1.15),
)
fig.update_yaxes(title_text="Transactions", secondary_y=False)
fig.update_yaxes(title_text="Sample revenue (R)", secondary_y=True)
fig.show()

# COMMAND ----------

# DBTITLE 1,Chart: Basket value and items trend
import plotly.graph_objects as go
from plotly.subplots import make_subplots

trend = spark.sql(
    "SELECT month_name, Average_Basket_Value, Average_Items_Per_Basket AS Average_Items "
    "FROM workspace.default.freshmart_monthly_analysis ORDER BY month"
).toPandas()

fig = make_subplots(specs=[[{"secondary_y": True}]])
fig.add_trace(
    go.Scatter(x=trend["month_name"], y=trend["Average_Basket_Value"].astype(float),
               name="Average basket value (R)", line=dict(color="#3182bd", width=3)),
    secondary_y=False,
)
fig.add_trace(
    go.Scatter(x=trend["month_name"], y=trend["Average_Items"].astype(float),
               name="Average items per basket", line=dict(color="#31a354", width=3, dash="dot")),
    secondary_y=True,
)
fig.update_layout(
    title="Average basket value and items per basket by month",
    template="plotly_white",
)
fig.update_yaxes(title_text="Average basket value (R)", secondary_y=False)
fig.update_yaxes(title_text="Average items", secondary_y=True)
fig.show()

# COMMAND ----------

# DBTITLE 1,Chart: H1 vs H2 headline
import plotly.graph_objects as go
from plotly.subplots import make_subplots

hy = spark.sql(
    "SELECT half_year, Transactions, Average_Basket_Value, Average_Items_Per_Basket AS Average_Items "
    "FROM workspace.default.freshmart_half_year_analysis ORDER BY half_year"
).toPandas()

fig = make_subplots(specs=[[{"secondary_y": True}]])
fig.add_trace(
    go.Bar(x=hy["half_year"], y=hy["Average_Basket_Value"].astype(float),
           name="Average basket value (R)", marker_color="#2171b5",
           text=hy["Average_Basket_Value"], textposition="outside"),
    secondary_y=False,
)
fig.add_trace(
    go.Scatter(x=hy["half_year"], y=hy["Average_Items"].astype(float),
               name="Average items per basket", line=dict(color="#e6550d", width=3)),
    secondary_y=True,
)
fig.update_layout(
    title="H1 vs H2: average basket value and items per basket",
    template="plotly_white",
    bargap=0.5,
)
fig.show()

# COMMAND ----------

# DBTITLE 1,Chart: Top 10 store declines
import plotly.graph_objects as go

top10 = spark.sql(
    "SELECT store_name, Percentage_Change "
    "FROM workspace.default.freshmart_store_comparison ORDER BY Percentage_Change LIMIT 10"
).toPandas()

fig = go.Figure(go.Bar(
    x=top10["Percentage_Change"].astype(float),
    y=top10["store_name"],
    orientation="h",
    marker_color="#de2d26",
    text=top10["Percentage_Change"],
    textposition="outside",
))
fig.update_layout(
    title="Top 10 stores: H1 to H2 basket value change (%)",
    xaxis_title="Change (%)",
    template="plotly_white",
    yaxis=dict(autorange="reversed"),
)
fig.show()

# COMMAND ----------

# DBTITLE 1,Chart: Province and store format
import plotly.graph_objects as go
from plotly.subplots import make_subplots

prov = spark.sql(
    "SELECT province, ROUND(AVG(Percentage_Change), 2) AS Avg_Change "
    "FROM workspace.default.freshmart_store_comparison GROUP BY province ORDER BY Avg_Change"
).toPandas()

fmt = spark.sql(
    "SELECT store_format, ROUND(AVG(Percentage_Change), 2) AS Avg_Change "
    "FROM workspace.default.freshmart_store_comparison GROUP BY store_format ORDER BY Avg_Change"
).toPandas()

fig = make_subplots(rows=1, cols=2, subplot_titles=("By province", "By store format"))
fig.add_trace(go.Bar(x=prov["province"], y=prov["Avg_Change"].astype(float), marker_color="#3182bd"), row=1, col=1)
fig.add_trace(go.Bar(x=fmt["store_format"], y=fmt["Avg_Change"].astype(float), marker_color="#e6550d"), row=1, col=2)
fig.update_layout(
    title="Average basket value change, H1 to H2 (%)",
    template="plotly_white",
    showlegend=False,
)
fig.show()
