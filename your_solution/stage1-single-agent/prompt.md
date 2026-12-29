# שלב 1: הסוכן היחיד

## כלי ומודל
Qwen3 1.7B GGUF מקומי ב-llama.cpp (CPU), Python. טמפרטורה 0, JSON mode, תקציב פלט 1900 טוקנים. אין כלי אימות, סוכן מומחה או לולאת תיקון. הפלט המקורי נשמר כפי שהתקבל, גם אם נחתך או אינו JSON תקין.

## הפרומפט המלא
```text
You are one travel-planning AI agent. Based on the supplied scenario and travel catalog, plan a complete five-day trip for the five travelers. Respect their constraints, wishes, dates, and budgets. Choose only catalog IDs. Return a JSON trip_plan with scenario_id, status, destination, traveler_ids, transport [{transport_id,date,traveler_ids}], lodging [{hotel_id,check_in,check_out,rooms:[{room_type,traveler_ids}]}], days [{date,items:[{activity_id,start,end,traveler_ids}]}], documents [{doc_id,traveler_ids}], budget {total}, tradeoffs. If infeasible, explain and give alternatives. No external information.
```

## על אילו תרחישים הרצנו
s2 (סוף שבוע עמוס) ו-s3 (האותיות הקטנות). לכל אחד הועברו קובץ התרחיש, כל חוקי העולם וקטלוגים מלאים בניסוח JSON טבלאי קומפקטי. הקלטים נשמרו ב-input_s2.json וב-input_s3.json; התשובות הגולמיות ב-raw_output_s2.txt וב-raw_output_s3.txt. הרצה חוזרת: baseline.py.
