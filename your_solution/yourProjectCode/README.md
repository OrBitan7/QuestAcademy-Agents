# Trip Quest: local Python multi-agent planner

## איך מריצים
1. מתקינים Ollama ללא תשלום, פותחים את האפליקציה ומריצים `ollama pull qwen3:1.7b`.
2. משורש הריפו: `python3 your_solution/yourProjectCode/main.py` (כל ארבעת התרחישים; אפשר `--scenario s2`).
3. `python3 instructions_and_data/selfValidationTool/validate.py` לאימות רשמי. אין צורך ב-pip או ב-API key; Python 3.9+.
4. `python3 your_solution/yourProjectCode/test_agents.py` לבדיקות מבודדות; `python3 your_solution/yourProjectCode/baseline.py` לשחזור ניסוי שלב 1.
5. אם המודל אינו זמין, `--no-model` מפעיל במפורש גיבוי דטרמיניסטי לבדיקות (לא הרצת AI); תוצאות המודל נשמרות ביומן.

## מבנה
- `main.py`: CLI; `orchestrator.py`: נתב, סבבים ו-veto.
- `logistics.py` ו-`itinerary.py`: בחירות מודל מוגבלות לקלט מובנה; כלים לחיפוש ולשיבוץ.
- `budget.py` ו-`validator.py`: סוכני בקרה עצמאיים, דטרמיניסטיים, מחשבים ובודקים מול החבילה.
- `world.py`: טעינת חבילת המקור (לא משנים אותה); `model.py`: מתאם HTTP מקומי.
- `baseline.py`: ניסוי סוכן יחיד ללא תיקון/אימות; `test_agents.py`: fixtures ובדיקות לכל סוכן.

כל המידע עובר דרך ה-Orchestrator. אין תלות באינטרנט בזמן ההרצה, לאחר הורדת המודל. הפעילו את שרת המודל רק ב-localhost. לא נשלחים נתוני תרחיש לשירות חיצוני.

### חלופת מנוע CPU
בזמן הפיתוח Ollama לא הצליח להקצות Metal בסביבה המוגבלת, ולכן הפלטים המצורפים הופקו באמצעות אותו מודל Qwen3 1.7B GGUF, דרך `llama-server` (llama.cpp) מקומי ב-CPU. למי שיש שרת כזה: `MODEL_BACKEND=llama_cpp OLLAMA_URL=http://127.0.0.1:11435 python3 your_solution/yourProjectCode/main.py`. הממשק הרגיל נשאר Ollama; אין צורך בשרת מיוחד בסביבה של המשתמשת.

הערות: החיפוש מניח מלון אחד לקבוצה ותחבורה קבוצתית, וחדרים ללא מגבלת מלאי שלא ניתנה בחבילה. העדפות הן רכות; המערכת מחפשת תוכנית תקינה ושימושית ולא מבטיחה אופטימום גלובלי. ארוחות שלא קיימות בקטלוג אינן מתווספות או מתומחרות בהשערה.
