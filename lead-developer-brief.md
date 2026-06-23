# Lead Developer Brief — Geospatial Standards Platform

**Project:** Unified Geospatial Information Management System
**Stage:** Pre-MVP, building toward ProtechT #3 accelerator
**For:** Lead Developer / Technical Co-founder
**Prepared by:** Lia Mesika
**Version:** 0.1 · 2026-05-15
**Status:** Working document — kick-off brief

---

## 0 · קרא קודם — מה זה המסמך הזה

זה הבריף הראשון שאתה מקבל כמפתח ראשי של הפרויקט. הוא מסביר את **הרעיון, המטרה, הארכיטקטורה הראשונית, מה אנחנו בונים עכשיו, ומה לעשות בשבוע הראשון**. אחרי שתקרא אותו אתה אמור לדעת:

1. מה אנחנו בונים ולמה.
2. איך זה נראה ארכיטקטונית.
3. מה ה-MVP שאנחנו צריכים להגיע איתו לתאריך X.
4. מה המשימות הטכניות הקונקרטיות לשבוע הראשון.
5. מה ההחלטות הפתוחות שעליך לעזור לסגור.
6. עקרון Clean Room — חוק שלא נשבר.

המסמך הזה חי. כל החלטה שנסגרת מתעדכנת פה. שמור על המבנה.

---

## 1 · הרעיון המרכזי במשפט אחד

> **פלטפורמה אחת שמקבלת כל סוג של מידע גיאו-מרחבי גולמי (אורתופוטו, GDB, Shapefiles, וקטור, רסטר), מזהה ומדגתזת אוטומטית, כופה תקן אחיד עם סיווגי שדות, מתקנת טופולוגיה, ומייצאת קובץ GDB תקני ומסווג — מוכן לטעינה ב-ArcGIS או בכל מערכת תפעולית.**

המתחרים האזרחיים נותנים גיאומטריה. אנחנו נותנים שכבה תקנית, מתויגת מלאה, וטופולוגית-תקינה. הבידול הוא לא ה-AI (זה commodity). הבידול הוא **שכבת התקן** — הידע איך נראית שכבה חוקית בעולם האמיתי.

**Dual-Use:** המוצר נמכר ללקוחות אזרחיים מהיום הראשון (רשויות מקומיות, חברות תשתית, חקלאות, ביטוח), ובמקביל נבנה ביעד אסטרטגי של שוק ביטחוני / HLS. נכנסים לשוק דרך מאיץ DefTech ישראלי (ProtechT #3).

---

## 2 · הבעיה שאנחנו פותרים

כל ארגון שעובד עם מפות — סוכנות מיפוי, רשות מקומית, חברת תשתית, יחידת מודיעין — מתמודד שוב ושוב עם אותם כאבים:

- **פיצול פורמטים.** Shapefile, GDB, KML, GeoJSON, GeoPackage — כל מקור שולח משהו אחר.
- **חוסר אחידות בתקן.** אותו "עמוד תאורה" נקרא בעשר דרכים שונות, עם שדות שונים, סיווגים שונים, וקידוד שונה.
- **שכבות לא תקינות.** Overlapping polygons, broken polylines, גיאומטריה שבורה — דורש תיקון ידני מייגע.
- **אין השוואה טמפורלית.** לראות מה השתנה בין שתי נקודות זמן — תהליך ידני שלוקח שעות.
- **דיגיטיזציה ידנית מאורתופוטו.** מישהו יושב ומדגתז ביד במקום שהמערכת תעשה את זה.

התוצאה: **שעות עבודה אדם אינסופיות** על עבודה טכנית-חוזרת.

---

## 3 · המטרה — איך נראה "סיים" ל-MVP

ב-Demo Day של ProtechT #3 (תאריך ייסגר אחרי אימות מול המאיץ), אנחנו עומדים על במה ומראים תרחיש end-to-end:

1. משתמש מעלה אורתופוטו של אזור עירוני קטן (~1 קמ״ר) דרך הממשק.
2. המערכת מזהה ומדגתזת **שלוש קטגוריות**: מבנים (פוליגון), כבישים (פוליליין), עמודי תאורה (נקודה).
3. השכבות עוברות דרך **Rules Engine** שמשייך לכל ישות attributes לפי התקן.
4. **Topology Repair** מתקן overlapping, חיבור קווים, וגיאומטריה שבורה.
5. המערכת מייצאת **GDB תקני** שאפשר לפתוח ב-ArcGIS ולראות הכל מסודר בשלוש Feature Classes.
6. מסך סטטיסטיקה מראה: כמה ישויות זוהו לכל קטגוריה, כמה תיקונים בוצעו, ציוני דיוק.

**הצלחה = הדגמה שעובדת חלק, על דאטה אזרחי-פתוח, עם פלט שאפשר לגרור ל-ArcGIS ולראות.**

---

## 4 · ארכיטקטורה ראשונית — שלוש שכבות לוגיות

```
┌────────────────────────────────────────────────────────────┐
│  USER INTERFACE (Web)                                       │
│  Upload → Configure → Run → Preview → Export                │
└──────────────────┬─────────────────────────────────────────┘
                   │
       ┌───────────▼─────────────────────────┐
       │  LAYER 1 — AI EXTRACTION             │
       │  (Commodity — uses existing models)  │
       │  • Orthophoto ingest                  │
       │  • Segmentation (SAM / Segment-Geo)   │
       │  • Raw geometry extraction            │
       └───────────┬─────────────────────────┘
                   │  raw features (polygons / lines / points)
       ┌───────────▼─────────────────────────┐
       │  LAYER 2 — RULES ENGINE  ★★★         │
       │  (Our IP — the standards layer)      │
       │  • Feature → Schema mapping           │
       │  • Attribute assignment               │
       │  • Classification (תקין / לא תקין)   │
       │  • Field validation                   │
       └───────────┬─────────────────────────┘
                   │  schema-compliant features
       ┌───────────▼─────────────────────────┐
       │  LAYER 3 — TOPOLOGY & EXPORT         │
       │  • Overlap resolution                 │
       │  • Polyline connectivity              │
       │  • Geometry repair                    │
       │  • GDB packaging                      │
       │  • Classified export                  │
       └─────────────────────────────────────┘
                   │
                   ▼  GDB file (downloadable)
```

**הלב הוא Layer 2.** זה ה-IP שלנו. Layer 1 בנוי על מודלים פתוחים קיימים, Layer 3 הוא עבודת geometry pipelines קלאסית. **שים את רוב המאמץ ההנדסי ב-Layer 2.**

---

## 5 · Tech Stack מוצע

הסטאק לא ננעל סופית עד שניפגש — אבל הנה הצעה ראשונית עם נימוקים. אתה צפוי לאתגר את הבחירות האלה.

| שכבה | טכנולוגיה | למה |
|---|---|---|
| **Frontend** | Next.js 14 (App Router) + TypeScript | SSR, type safety, ecosystem בוגר |
| **UI Components** | Tailwind + shadcn/ui | מהיר לפיתוח, נראה מקצועי |
| **Map preview** | MapLibre GL JS / Leaflet | אופן-סורס, ביצועים טובים |
| **Backend** | Python (FastAPI) | התאמה טבעית לעולם הגיאו |
| **Geo libraries** | GDAL, GeoPandas, Shapely, Fiona, Rasterio | תקן בעולם הגיאו |
| **AI / Segmentation** | SAM (Segment Anything) / Segment-Geospatial | מודלים פתוחים, מאומנים על תמונות אווירות |
| **Spatial DB** | PostGIS על PostgreSQL | סטנדרט תעשייה |
| **Queue / Workers** | Celery + Redis | משימות זיהוי הן ארוכות-טווח, חייב async |
| **Storage** | S3 / R2 לקבצים גדולים (אורתופוטו, GDB) | חוסך אחסון בעלות סבירה |
| **Auth** | Clerk / Auth.js | פשוט, מאובטח, חוסך זמן |
| **Deploy** | Vercel (front) + Fly.io / Railway (back) | קל להתחיל, אפשר לעבור ל-AWS אחר כך |

**הימנע מ:**
- Microservices מוקדם מדי. מונוליט מודולרי עד שניצרך לפצל.
- Kubernetes. לא בשלב הזה.
- מודלים שאנחנו צריכים לאמן מ-0. שימוש במודלים מאומנים והתאמה בלבד.

---

## 6 · מודל הנתונים — מבנה ה-GDB

המבנה מבוסס על מודל **ESRI File Geodatabase Feature Dataset** קלאסי. הסיבה: כשהלקוח פותח את ה-GDB שלנו ב-ArcGIS, הוא רואה את העולם בדיוק כמו שהוא רגיל.

```
MyProject.gdb/
├── Buildings/              ← Feature Dataset
│   ├── Buildings_Polygon   ← Feature Class
│   ├── Buildings_Polyline  ← (perimeter outlines, fences)
│   └── Buildings_Point     ← (centroids, entrances)
│
├── Roads/                  ← Feature Dataset
│   ├── Roads_Polygon       ← (road surface areas)
│   ├── Roads_Polyline      ← (centerlines — primary)
│   └── Roads_Point         ← (intersections, junctions)
│
├── Lighting/               ← Feature Dataset (MVP focus)
│   ├── Lighting_Polygon    ← (lit-area approximation)
│   ├── Lighting_Polyline   ← (light-string lines, rare)
│   └── Lighting_Point      ← (lamp posts — primary)
│
├── Vegetation/
├── Water/
├── WaterChannels/
├── Vehicles/
└── ...
```

**עקרון:** לכל קטגוריה — שלושה Feature Classes (פוליגון/פוליליין/נקודה). אם זה לא רלוונטי לקטגוריה, נשארת FC ריקה אבל קיימת. זה שומר על אחידות הסכמה.

**Attribute Schema** לכל FC:

```sql
-- דוגמה ל-Buildings_Polygon
- OBJECTID (auto)
- SHAPE (geometry)
- BUILDING_TYPE (text)         -- residential / commercial / industrial / public
- HEIGHT_M (float)              -- מחושב או מוערך
- FLOORS_EST (int)
- STATUS (text)                 -- valid / needs_review / invalid
- CONFIDENCE (float)            -- 0..1
- SOURCE_DATE (date)
- DETECTION_MODEL (text)        -- שם המודל שזיהה
- LIA_RULES_VERSION (text)      -- גרסת ה-Rules Engine
- CLASSIFICATION_LEVEL (text)   -- public / internal / restricted
```

הסכמה המלאה לכל הקטגוריות תיכתב בשבוע הראשון. **זו המשימה הראשונה.**

---

## 7 · ה-MVP — מה כן בונים ומה לא

### עקרון העבודה: Wedge Strategy

> **בונים פרוסה אחת end-to-end שעובדת מצוין, ומספרת את כל הסיפור הגדול בלי לחייב אותנו לבנות אותו.**

### רחב היכן? הסכמה.

בונים את **מבנה ה-GDB המלא** לכל הקטגוריות (Buildings, Roads, Lighting, Vegetation, Water, WaterChannels, Vehicles, וכו'). זו עבודת תכן, מהירה. כשמראים את זה במצגת — זה נראה רציני ומלא.

### צר היכן? ה-AI.

מאמנים / מתאימים מודלים באמת רק על **שלוש קטגוריות** שמדגימות את כל שלוש הגיאומטריות:

| קטגוריה | גיאומטריה | מודל מועמד |
|---|---|---|
| **מבנים** | פוליגון | SAM + post-processing |
| **כבישים** | פוליליין | Segment-Geospatial + skeleton extraction |
| **עמודי תאורה** | נקודה | Object detection (YOLO custom) |

**למה לא להרחיב?** אי אפשר לאמן מודל מדויק על שמונה קטגוריות בשישה שבועות. פיזור = כל קטגוריה ב-40% דיוק = הדגמה גרועה. שלוש קטגוריות ב-90% דיוק = הדגמה שמוכרת.

### לא בונים ב-MVP:

- ❌ השוואה טמפורלית (Module 5) — Stretch goal בלבד.
- ❌ סטטיסטיקה ולוחות מחוונים מורכבים (Module 7) — רק dashboard בסיסי.
- ❌ מערכת הרשאות מורכבת — Auth בסיסי, משתמש יחיד או צוות קטן.
- ❌ Multi-tenancy — חברה אחת ב-deployment.
- ❌ אופטימיזציות ביצועים — שיהיה עובד, לא מהיר.

---

## 8 · תוכנית 6 שבועות

| שבוע | מטרה | דליברבל |
|---|---|---|
| **1–2** | Schema + Infrastructure | מודל GDB מלא, ממשק העלאת אורתופוטו, בחירת דאטה-בסיס להדגמה |
| **3–4** | Detection + Rules Engine | חיבור מודל זיהוי לשלוש הקטגוריות, מנוע חוקים שמטרגט את התקן |
| **5–6** | Topology Repair + Export | תיקון overlapping וקווים חצויים, ייצוא GDB תקני, ליטוש demo |
| **Stretch** | Temporal Comparison | מודול השוואה בין תאריכים אם נשאר זמן — מחזק את הפיץ' מאוד |

---

## 9 · שבוע 1 — משימות קונקרטיות שלך

זה מה שאתה עושה בשבוע הראשון, בסדר הזה:

### יום 1–2: הקמת התשתית
- [ ] רפו GitHub פרטי (`geo-platform-mvp`)
- [ ] Monorepo: `apps/web` (Next.js), `apps/api` (FastAPI), `packages/schema` (shared types)
- [ ] CI בסיסי: lint + type-check בלבד, בלי tests עדיין
- [ ] `docker-compose` מקומי: Postgres+PostGIS, Redis, MinIO (S3 local)
- [ ] `.env.example` עם כל המשתנים הצפויים

### יום 3–4: תכן הסכמה
- [ ] מסמך `SCHEMA.md` שמתעד את **כל** ה-Feature Datasets וה-Feature Classes
- [ ] ב-`packages/schema`: TypeScript types + Python pydantic models (משותפים בין front/back)
- [ ] סקריפט שיוצר GDB ריק עם המבנה המלא דרך GeoPandas/Fiona
- [ ] בדיקה שהוא נפתח ב-ArcGIS Pro (או QGIS אם אין רישיון) ונראה תקין

### יום 5: ממשק העלאה
- [ ] דף יחיד: drag-and-drop של GeoTIFF / IMG / JP2
- [ ] Upload ל-S3/MinIO
- [ ] רישום במסד נתונים: `uploads` table עם metadata
- [ ] preview ראשוני על מפה (MapLibre)

### יום 6–7: בחירת דאטה-בסיס + תכן מודולים
- [ ] בחירת מקור אורתופוטו אזרחי-פתוח להדגמה — אפשרויות: **USGS NAIP**, **OpenAerialMap**, **Mapillary**, או אורתופוטו מ-Ramat Hovav / GOV.IL אם פתוח
- [ ] תיעוד החלטה ב-`DECISIONS.md`
- [ ] תכן ראשוני של ה-Rules Engine: schema של ה-rules עצמם (איך כותבים rule בפועל?)
- [ ] סינכרון איתי לסוף השבוע

**End-of-week-1 deliverable:** GDB ריק נוצר אוטומטית מקוד, אורתופוטו עולה ונשמר, מסך mapping אחד עובד. זה הכל. לא יותר.

---

## 10 · החלטות פתוחות שצריך לסגור איתי

### החלטה #1: Web App מול ArcGIS Pro Plugin
**הקשר:** המוצר יכול להיות Web App (קל לדמו, נגיש, no install) או ArcGIS Pro Plugin (פחות חיכוך עם משתמשים שכבר בארקגיס).
**ההמלצה שלי:** Web App ל-MVP. אפשר תמיד להוסיף plugin בעתיד.
**צריך:** שתאשר או תאתגר.

### החלטה #2: מודל הזיהוי הראשי
**אפשרויות:**
- (א) SAM של Meta — מודל זיהוי כללי, צריך הרבה post-processing.
- (ב) Segment-Geospatial — wrapper ייעודי לתמונות אווירות.
- (ג) שילוב — SAM למבנים, מודל ייעודי לכבישים, YOLO לעמודי תאורה.
**ההמלצה שלי:** (ג). פלורליזם.
**צריך:** שתבדוק זמני אינפרנס ודיוק על דאטה דוגמה ותחליט.

### החלטה #3: סכמת ה-Rules Engine
**הקשר:** Rules Engine הוא הלב. צריך להחליט איך כותבים rule בפועל — JSON schema? YAML? DSL? קוד Python?
**אפשרויות:**
- (א) YAML עם תחביר משלנו — נוח לעריכה, צריך parser.
- (ב) Python functions — הכי גמיש, פחות נגיש למומחי דומיין.
- (ג) JSON Schema + טבלת mapping — הכי מבני, פחות גמיש.
**ההמלצה שלי:** (א) להתחיל, עם פתח לעבור ל-(ג) בהמשך.
**צריך:** שתעצב את ה-API.

### החלטה #4: אזור הדגמה
**אפשרויות:** באר שבע מרכז / רמת חובב / שכונה ספציפית בתל-אביב / אזור גנרי בארה״ב (NAIP).
**שיקולים:** דאטה זמין ופתוח, רלוונטיות לקהל ישראלי, מורכבות סבירה.
**צריך:** שנחליט יחד אחרי שתבדוק זמינות דאטה.

---

## 11 · עקרון Clean Room — חוק שלא נשבר

**זה לא בקשה, זה חוק.**

המוצר נבנה מאפס על:
- ✅ תקנים אזרחיים ופתוחים בלבד (OGC, ESRI public specs, OSM).
- ✅ דאטה אזרחי-פתוח בלבד (NAIP, OAM, Mapillary, GOV.IL open data).
- ✅ ספריות open source בלבד (GDAL, GeoPandas, SAM, וכו').

**אסור:**
- ❌ להעתיק קוד או סכמות ממקור קנייני כלשהו.
- ❌ להשתמש בדאטה ביטחוני / מסווג / קנייני כלשהו, גם להדגמה.
- ❌ להעלות לרפו שלנו קבצים שמקורם בעבודה קודמת של שני המייסדים שאינם פומביים.

**למה זה קריטי:**
בסטארטאפ DefTech, סיפור המקור של ה-IP נבחן בזהירות — במיוחד מול מאיץ שמחובר למאפ״ת ולתעשייה הביטחונית. אנחנו רוצים לבוא לשולחן עם סיפור IP נקי לחלוטין. כל שורת קוד וכל הגדרת תקן נבנות מאפס.

**מה כן מותר?** מומחיות. ההבנה שיש לנו איך נראית שכבה תקנית, איך מתקנים טופולוגיה, איזה attributes יש לישות — זה ידע, והוא שלנו. הופכים אותו לקוד כאן, מאפס.

**אם יש לך ספק לגבי קובץ או מקור — תשאל לפני שתשתמש.**

---

## 12 · איך אנחנו עובדים יחד

- **תקשורת יומית:** Slack / WhatsApp / Telegram (נחליט).
- **סטטוס שבועי:** סינכרון של חצי שעה בסוף כל שבוע. אג'נדה: מה נעשה, מה תקוע, מה הבא.
- **תיעוד:** כל החלטה משמעותית נכנסת ל-`DECISIONS.md` בריפו.
- **שאלות פתוחות:** רשימה ב-`OPEN_QUESTIONS.md`. אני עוברת עליה כל יום-יומיים.
- **גיט:** trunk-based עם פיצ'ר-בראנצ'ים קצרים. PR לכל merge ל-main. אני עוברת על כל PR.
- **לא דוחפים לפרודקשן בשישי.** מאיץ או לא מאיץ.

---

## 13 · מילון מונחים קצר

- **GDB / FileGDB** — ESRI File Geodatabase. הפורמט הסטנדרטי בעולם הגיאו המקצועי.
- **Feature Dataset / Feature Class** — מבנה ה-GDB. Dataset = תיקייה, Class = שכבה.
- **Shapefile** — פורמט ישן יותר אבל מאוד נפוץ. תמיכה חובה.
- **Orthophoto** — תצלום אוויר מתוקן (אורתו-רקטיפיקציה) שאפשר למדוד עליו.
- **Topology** — ההתנהגות המרחבית בין פיצ'רים. למשל: שני פוליגונים שכנים לא צריכים לחפוף.
- **Attribute / Field** — עמודה בטבלה של פיצ'ר. דוגמה: BUILDING_TYPE.
- **Vector / Raster** — שני סוגי דאטה גיאו: וקטור (פוליגונים/קווים/נקודות) ורסטר (גריד פיקסלים).
- **CRS / SRS** — Coordinate Reference System. ITM (Israel TM Grid) לישראל, WGS84 לעולם.
- **MAFAT (מאפ״ת)** — מנהל המחקר והפיתוח של משרד הביטחון.

---

## 14 · התחלה — מה לעשות עכשיו

1. **קרא את המסמך הזה במלואו.** אל תתחיל לכתוב קוד עד שקראת.
2. **קרא את `partnership-brief.html` ו-`protecht-application-draft.html`** ברפו הזה — כדי להבין את ההקשר העסקי.
3. **חזור אליי עם:**
   - שאלות על המסמך הזה.
   - תגובות והסתייגויות לסטאק המוצע.
   - הצעות אלטרנטיביות אם משהו נראה לך טעות.
   - האם המשימות של שבוע 1 ריאליות בעיניך.
4. **אחרי הסינכרון:** מתחילים שבוע 1.

---

## הבריף הזה בקצרה — לפרומפט יחיד

אם אתה צריך לתת את הבריף הזה כפרומפט אחד לכלי AI (Claude / GPT / Cursor), זה הקיצור:

> **Project:** Build an MVP for a geospatial standards-and-validation platform. The system ingests orthophotos, auto-digitizes them using existing CV models (SAM/Segment-Geospatial/YOLO), passes the raw features through a Rules Engine that maps them to a standardized GDB schema with classified attributes, repairs topology, and exports a clean File Geodatabase ready to drop into ArcGIS.
>
> **Stack:** Next.js + TypeScript (frontend), FastAPI + Python (backend), PostGIS, Celery+Redis, S3-compatible storage, GDAL/GeoPandas/Shapely for geo ops.
>
> **MVP scope (6 weeks):** Full GDB schema for all categories, but AI training only on 3 categories representing all three geometries — Buildings (polygon), Roads (polyline), Lamp Posts (point). End-to-end demo: upload orthophoto → detect → classify → repair → export GDB.
>
> **Architecture:** Three logical layers — (1) AI Extraction (commodity), (2) Rules Engine (our IP, where domain knowledge becomes code), (3) Topology & Export.
>
> **Hard constraint — Clean Room:** Build from scratch using only open civilian standards and open data. No proprietary or classified material from any prior context. This is non-negotiable.
>
> **Week 1 deliverable:** Monorepo set up, full GDB schema documented and codified, orthophoto upload working, base data source chosen.
>
> Start by reading the full brief, then come back with questions and pushback on the stack before writing any code.

---

*מסמך פנימי · גרסה 0.1 · הוכן ע״י ליה מסיקה · בתאריך 2026-05-15*
