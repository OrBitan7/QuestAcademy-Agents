# LogisticsAgent – סוכן לוגיסטיקה
**תפקיד:** מציע תחבורה ולינה, מקצה חדרים ומסמכים, ובוחר מתוך מועמדים מאושרים.

**קלט:** scenario, candidates (base plan + budget_report), או תרחיש וקבוצת מטיילים לשלב המנייה.

**פלט:** הצעת בסיס, רשימת מועמדים והחלטה מובנית {candidate_index, reason}; הפלט של המודל נשמר גם ביומן.

**כלים:** logistics.py קורא transport, hotels ו-rules, מונה שילובי הלוך/חזור בימים הנכונים וחלוקות חדרים. Qwen3 בוחר מבין עד 5 מועמדים מאושרים.

**Guardrails / וטו:** אינו מזמין, אינו ממציא מזהים, אינו בוחר הצעות שהתקציב או האילוצים פסלו. בחירה מחוץ לטווח מוחלפת בבחירה חוקית ומסומנת כ-fallback. אין זכות וטו; הוא מקבל משוב מה-Orchestrator.

**פרומפט מדויק של שלב הבחירה:**
```text
You are the logistics specialist. Choose one candidate_index from the supplied candidates.
All entries have already been checked for mandatory constraints. Prefer a quiet hotel for Noa,
reasonable prices and more usable trip time. Never add a candidate or change its fields.
Return ONLY JSON: {"candidate_index": 0, "reason": "short English rationale"}.
```

**בדיקה מבודדת:** שתי הצעות תקינות מ-s2, מלון שקט ומלון רועש. למדנו שאפשר לתת ל-LLM שיקול דעת רק על חלופות שעברו את השערים הקשיחים.
