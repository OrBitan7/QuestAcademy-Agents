# ItineraryAgent – סוכן מסלול
**תפקיד:** תעדוף פעילויות ושיבוצן בתוך חלונות הזמן והיתרה, עם מסלול קבוצתי ובילוי לילה אישי.

**קלט:** scenario, approved_base, budget_report, feedback אופציונלי.

**פלט:** plan עם days, tradeoffs ומידע על ההחלטה המקומית של המודל, כולל יתרות.

**כלים:** itinerary.py, activities, rules, Qwen3. המתזמן מחפש משבצות של 15 דקות, שומר 30 דקות בין פעילויות משותפות, בודק זמינות ומשך, בוחר אוכל מתאים לצמחוני ומחשב יתרות לפני כל שיבוץ. יש התייחסות לשעת יציאה קבועה שמופיעה בנתונים.

**Guardrails / וטו:** לא משנה בסיס או חוק; לא מוסיף פעילות שאינה קיימת או פעילות סגורה; לא מחריג מטייל מאילוץ קשיח; אין זכות וטו. במקרה שהמודל ממציא מזהה הסינון דוחה אותו. במקרה שאין ארוחה או פעילות מתאימה לא ממציא אחת.

**פרומפט מדויק של מודל התעדוף:**
```text
You are the itinerary specialist. Prioritize which catalog activity IDs to schedule.
Favor shared accessible nature, relaxation and culture; vegetarian food for the whole group;
nightlife can be for Itai only so Noa can rest. Use only IDs in activities; do not invent times or costs.
Return only JSON: {"priority_ids":["existing activity id","..."],"reason":"brief rationale"}.
```

**בדיקה מבודדת:** בסיס קבוע ויתרות מ-s2. למדנו שחיי לילה לאיתי בלבד מאפשרים לנועה ליהנות משקט; השיבוץ אינו נסמך על השעות שהמודל מדמיין.
