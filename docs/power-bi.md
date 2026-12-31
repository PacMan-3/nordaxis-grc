# Recreate the committee view in Power BI Desktop

Import the Excel working papers from the Export menu. For each worksheet remove the first two banner rows in Power Query, promote the next row to headers and set the field types before loading. Use whole numbers for counts, cost and scores, date for Due and text for reference IDs. Keep Trend[Month] as YYYY-MM text for month ordering.

Create one-to-many relationships from Control library[Id] to Risk register[Control] and Audit[Control], Audit[Id] to Exceptions[Test] and Follow-up[Test], and Suppliers[Id] to Due diligence[Vendor]. Use single-direction filters. A control links to several tests and services. Directly joining every risk to every exception would multiply both.

## Measures

Create each measure separately in Power BI. Only the incident, backup and change populations have month-level evidence.

```dax
High exposure =
COUNTROWS(FILTER('Risk register', 'Risk register'[Residual] >= 12))

Open high reviews =
COUNTROWS(
    FILTER(
        'Risk register',
        'Risk register'[Residual] >= 12 &&
        'Risk register'[Due] < DATE(2026,9,30) &&
        NOT('Risk register'[Status] IN {"Accepted","Verified"})
    )
)

Monthly pass rate =
1 - DIVIDE(
    SUM('Trend'[Unapproved]) + SUM('Trend'[Late]) + SUM('Trend'[Backup gaps]),
    SUM('Trend'[Tested])
)

Follow-up exceptions = SUM('Audit'[Remaining])

Suppliers on hold =
COUNTROWS(FILTER('Suppliers', 'Suppliers'[Decision] = "Hold"))
```

## Page layout and reconciliation

Use cards for exposure, open reviews and suppliers on hold. Plot the weighted pass rate by month. Place Impact on columns and Residual likelihood on rows, with a count of Id in each cell. Add drill-through to the control and test tables. Format Monthly pass rate as a percentage. Validate the baseline cards against 70, 32 and 10 respectively, then select IT-08 and confirm 26 follow-up exceptions.

The browser application includes the working dashboard. These instructions support a separate desktop report if Power BI is installed.
