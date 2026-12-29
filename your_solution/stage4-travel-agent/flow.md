# זרימת עבודה

```mermaid
flowchart TD
    S["Scenario"] --> B["1 · Budget limits"]
    B --> L["Logistics: enumerate base proposals"]
    L --> V["Budget + Constraints: independent audits"]
    V --> C{"Any approved base?"}
    C -->|"Yes"| R["2 · Revise: retain approved candidates"]
    R --> Q["Logistics chooses from safe choices"]
    Q --> I["Itinerary: priorities + scheduler"]
    I --> F["Final Budget + Constraints audit"]
    F --> OK{"Both approve?"}
    OK -->|"Yes"| P["feasible + trace"]
    OK -->|"No, round < 3"| RE["3 · Send veto feedback to itinerary"]
    RE --> F
    OK -->|"No, limit reached"| STOP["Audit safe base or stop; disclose omissions"]
    C -->|"No"| E["2 · Explain contradiction"]
    E --> ALT["3 · Construct and audit two conditional alternatives"]
    ALT --> H["infeasible + alternatives + question_for_human"]
```

כל החצים בין סוכנים מנוהלים בפועל דרך travel_agent; התרשים מייצג סדר ולא תקשורת ישירה. כל עוד אין שני אישורים, אין תוכנית המוצהרת כתקינה.
