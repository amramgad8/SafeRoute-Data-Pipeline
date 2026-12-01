<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset=".github/readme/header-dark.svg">
  <img src=".github/readme/header-light.svg" width="100%" alt="Project header">
</picture>

<sub><a href="#overview">Overview</a> · <a href="#architecture">Architecture</a> · <a href="#data-model">Data model</a> · <a href="#engineering-highlights">Engineering</a> · <a href="#dashboards">Dashboards</a> · <a href="#run-locally">Run locally</a></sub>

</div>

## Overview

The United States recorded more than 7.7 million traffic accidents between 2016 and 2023. The raw logs are hard to use as they are: critical fields have gaps, data types conflict, 13 boolean road flags sit in one flat table, and weather, time and location attributes are mixed together with no analytical layer.

SafeRoute turns that raw data into a clean, tested and automated analytics pipeline, so analysts and planners can answer questions about where accidents happen, when, and under which conditions.

**Objectives**

1. **Centralize** the raw accident data in Snowflake (Bronze layer).
2. **Automate** the ELT flow with Airbyte, dbt and Dagster.
3. **Model** the data into a star schema (Gold layer).
4. **Visualize** accident patterns and risk indicators in Power BI.
5. **Monitor** every run and send an email alert on failure.

### Dataset

| | |
| --- | --- |
| Records | 7,700,000+ |
| Coverage | 49 US states |
| Period | 2016–2023 |
| Source | [US Accidents dataset on Kaggle](https://www.kaggle.com/datasets/sobhanmoosavi/us-accidents) |
| Key attributes | Location, time, weather, 13 road-feature flags, severity (1–4) |

## Architecture

The pipeline follows the Medallion architecture (Bronze, Silver, Gold). Dagster triggers the Airbyte sync, runs the dbt models and refreshes the Power BI dataset.

```mermaid
graph LR
    subgraph Source
        S3[(AWS S3\nRaw Files)]
    end

    subgraph "Ingestion (EL)"
        Airbyte[Airbyte\nCloud]
    end

    subgraph "Snowflake DWH (Medallion)"
        Bronze[(Bronze\nRaw)]
        Silver[(Silver\nClean)]
        Gold[(Gold\nStar Schema)]
    end

    subgraph "BI & Consumers"
        PowerBI[Power BI\nDashboards]
        DecisionMakers((Stakeholders))
    end

    subgraph "Orchestration & Control"
        Dagster[Dagster]
        dbtCore[dbt Core]
        Email[(Email Alerts)]
    end

    S3 -->|Sync EL| Airbyte
    Airbyte -->|Load| Bronze
    Bronze -->|Clean & Cast| Silver
    Silver -->|Star Schema| Gold
    Gold -->|Publish Models| PowerBI
    PowerBI -->|Insights| DecisionMakers

    Dagster -->|Trigger EL| Airbyte
    Dagster -->|Run Models| dbtCore
    Dagster -->|Refresh Dashboards| PowerBI
    Dagster -.->|Alert on Failure| Email

    dbtCore -.Transforms.-> Bronze
    dbtCore -.Transforms.-> Silver
    dbtCore -.Transforms.-> Gold

    classDef source fill:#FFE0B2,stroke:#EF6C00,stroke-width:2px,color:#000;
    classDef ingestion fill:#E1F5FE,stroke:#0277BD,stroke-width:2px,color:#000;
    classDef dwh fill:#E8F5E9,stroke:#2E7D32,stroke-width:2px,color:#000;
    classDef bi fill:#FFF3E0,stroke:#FB8C00,stroke-width:2px,color:#000;
    classDef orchestration fill:#EDE7F6,stroke:#5E35B1,stroke-width:2px,color:#000;
    classDef external fill:#F3E5F5,stroke:#6A1B9A,stroke-dasharray:3 3,color:#000;

    class S3 source;
    class Airbyte ingestion;
    class Bronze,Silver,Gold dwh;
    class PowerBI,DecisionMakers bi;
    class Dagster,dbtCore orchestration;
    class Email external;
```

<details>
<summary>Static version of the diagram</summary>

<img src="assets/Data_flow_3.png" width="100%" alt="Architecture diagram">

</details>

### Tech stack

| Layer | Technology | Role |
| --- | --- | --- |
| Storage | AWS S3 | Raw CSV files |
| Ingestion | Airbyte Cloud | Syncs S3 data into Snowflake |
| Warehouse | Snowflake | Bronze, Silver and Gold layers |
| Transformation | dbt Core | Cleaning, modeling and testing |
| Orchestration | Dagster | Automates the ELT workflow and alerts |
| Visualization | Power BI | Dashboards and analytics |
| Alerting | SMTP email | Pipeline failure notifications |

## Data model

<img src="assets/Star_Shcema_model.png" width="100%" alt="Star schema">

| Table | Content |
| --- | --- |
| `FACT_ACCIDENTS` | Duration, severity and distance measures |
| `DIM_LOCATION` | City, county, state and geospatial point |
| `DIM_WEATHER` | Rain, fog, visibility and wind |
| `DIM_TIME` | Hour, minute and part of day |
| `DIM_DATE` | Calendar attributes |
| `DIM_ROAD_CONFIG` | Junk dimension combining the 13 boolean road flags |

## Engineering highlights

**Stable unique key.** Each accident gets an MD5 fingerprint, so reloads never create duplicates, even across runs and years.

```
MD5(Start_Time + Latitude + Longitude + Description)
```

**Snowflake clustering** on `Start_Date`, `State` and `GeoPoint` reduces micro-partition scans and speeds up geospatial and timeline filters in the dashboards.

**dbt tests.** `not_null` on natural keys, `unique` on surrogate keys, `relationships` between the fact and its dimensions, and a custom rule that `End_Time` must be later than `Start_Time`.

<img src="assets/dbt%20Lineage%20Graph.png" width="100%" alt="dbt lineage graph">

### Orchestration and monitoring

Dagster runs the whole pipeline, refreshes the Power BI dataset when the models finish, and emails the team if any step fails.

<table>
<tr>
<td width="62%"><img src="assets/trigger_powerbi_refresh.png" alt="Dagster triggering a Power BI refresh"></td>
<td width="38%"><img src="assets/dagster_alert_email.jpg" alt="Dagster failure alert email"></td>
</tr>
</table>

## Dashboards

**General overview**

<img src="assets/General_Statistics_dashboard.png" width="100%" alt="General statistics dashboard">

<table>
<tr>
<td width="50%"><b>Weather impact</b><br><img src="assets/Weather_Statistics_dashboard.png" alt="Weather dashboard"></td>
<td width="50%"><b>Road infrastructure</b><br><img src="assets/Road_Statistics_dashboard.png" alt="Road statistics dashboard"></td>
</tr>
</table>

## Run locally

Prerequisites: Python 3.9+, a Snowflake account with the raw data loaded by Airbyte, and a dbt profile named `us_accidents_dbt` (keep credentials outside Git).

```bash
git clone https://github.com/amramgad8/SafeRoute-Data-Pipeline.git
cd SafeRoute-Data-Pipeline

# Python dependencies (dbt, Dagster, dagster-dbt)
pip install -r requirements.txt

# dbt models
cd dbt_project
dbt build

# Dagster orchestration
cd ../orchestration/my_pipeline
pip install -e ".[dev]"
dagster dev
```

## Team

| Name | Role |
| --- | --- |
| **Amr Amgad** | Data engineering and cloud |
| **Abdelrahman Khaled** | Data modeling |
| **Mark Ayman** | Analytics and visualization |
