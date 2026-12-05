# توثيق هندسة البرمجيات — مشروع Smart Campus
**اسم النظام:** Smart Campus – Exam Hall & Seat Allocation System  
**التقنيات المستخدمة:** Python (Flask) • SQLite • HTML/CSS (Jinja2) • OpenPyXL  

---

## 1. نظرة عامة على المشروع (Project Overview)
نظام ويب يهدف إلى تنظيم عملية توزيع طلاب الامتحانات على القاعات والمدرجات وأرقام الجلوس بدلاً من التوزيع اليدوي، مع إتاحة استعلام سريع للطالب عن مكان امتحانه باستخدام الرقم الجامعي فقط.

### الأطراف الفاعلة (Actors)
1. **الطالب (Student):** مستخدم عام (بدون تسجيل دخول) يستعلم عن قاعته ورقم جلوسه.
2. **مسؤول الامتحانات (Exam Officer / Admin):** مستخدم مسجل يدير بيانات الطلاب والقاعات، وينشئ ويعتمد توزيع المقاعد.

---

## 2. المتطلبات الوظيفية (Functional Requirements)
المتطلبات التالية مرتبطة مباشرة بحالات الاستخدام (Use Cases) المطبقة فعلياً في `app.py`:

| الكود | حالة الاستخدام (Use Case) | الوصف الوظيفي | المسار في النظام |
| :--- | :--- | :--- | :--- |
| **FR-01** (`UC-07`) | **تسجيل دخول المسؤول** | التحقق من اسم المستخدم وكلمة المرور وإنشاء جلسة آمنة للمسؤول، مع إمكانية تسجيل الخروج. | `GET/POST /login`, `POST /logout` |
| **FR-02** (`UC-02`) | **إدارة القاعات والمدرجات** | إضافة، تعديل، وحذف القاعات (الاسم، الطابق/الموقع، السعة)، مع دعم استيراد القاعات من ملف `.xlsx`. | `/halls`, `/halls/import` |
| **FR-03** (`UC-03`) | **إدارة بيانات الطلاب** | إضافة، تعديل، وحذف الطلاب (الاسم، الرقم الجامعي)، مع دعم استيراد الطلاب دفعة واحدة من ملف `.xlsx`. | `/students`, `/students/import` |
| **FR-04** (`UC-01`) | **إنشاء مسودة توزيع** | اختيار قاعات محددة وتوليد مسودة توزيع (`DRAFT`) توزع الطلاب آلياً على المقاعد المتاحة دون تكرار. | `POST /allocations/new` |
| **FR-05** (`UC-04`) | **تعديل/نقل مقعد يدوياً** | نقل طالب من مقعده إلى قاعة أو مقعد آخر متاح (في المسودة أو التوزيع المعتمد) وتسجيل العملية في سجل المراجعة. | `POST /assignments/<id>/move` |
| **FR-06** (`UC-05`) | **اعتماد التوزيع** | تحويل المسودة (`DRAFT`) إلى توزيع معتمد (`CONFIRMED`) وأرشفة أي توزيع معتمد سابق (`ARCHIVED`) تلقائياً. | `POST /allocations/<id>/confirm` |
| **FR-07** (`UC-06`) | **استعلام الطالب عن المقعد** | إدخال الرقم الجامعي لعرض اسم القاعة/المدرج، الموقع/الطابق، ورقم الجلوس من التوزيع المعتمد فقط. | `GET/POST /` |
| **FR-08** | **سجل المراجعة (Audit Log)** | عرض سجل زمني بجميع عمليات نقل المقاعد (من عدّل، الطالب، المقعد القديم والجديد، والتوقيت). | `GET /audit` |

---

## 3. المتطلبات غير الوظيفية (Non-Functional Requirements)

### أ) الأمان (Security)
- **تشفير كلمات المرور:** تخزين كلمات مرور المسؤولين باستخدام Hashing (`werkzeug.security.generate_password_hash`) وليس كنص صريح.
- **الحماية من CSRF:** التحقق من `_csrf` token في جميع طلبات `POST` قبل تنفيذ أي تعديل.
- **حماية الجلسات (Session Security):** تفعيل `SESSION_COOKIE_HTTPONLY=True` و `SESSION_COOKIE_SAMESITE="Lax"`، وحماية مسارات الإدارة بـ `@login_required`.
- **منع حقن قواعد البيانات (SQL Injection):** استخدام استعلامات SQL معاملة (Parameterized Queries) في جميع التعاملات مع SQLite.
- **رسائل خطأ عامة عند الدخول:** عرض رسالة موحدة (`Invalid username or password.`) لعدم كشف وجود اسم المستخدم من عدمه.

### ب) سلامة البيانات والاعتمادية (Data Integrity & Reliability)
- **قيود قاعدة البيانات:** تفعيل `PRAGMA foreign_keys = ON`، ووضع قيود `UNIQUE` لمنع تكرار الرقم الجامعي أو تكرار نفس المقعد في نفس القاعة ونفس الدفعة.
- **العمليات الذرية (Atomic Transactions):** تنفيذ اعتماد التوزيع (أرشفة القديم + اعتماد الجديد) وتعديل المقعد (تحديث المقعد + التسجيل في `audit_log`) داخل Transaction واحد.
- **حماية البيانات المرتبطة:** منع حذف قاعة مستخدمة في توزيع، ومنع تقليل سعة قاعة أقل من أعلى رقم مقعد مستخدم فيها، ومنع حذف طالب له مقعد في التوزيع المعتمد.

### ج) قابلية الاستخدام والأداء (Usability & Performance)
- **سهولة الاستخدام:** واجهة بسيطة ومباشرة، واستيراد جماعي من Excel مع التحقق من الأخطاء وعرض تقرير بالصفوف المقبولة والمرفوضة.
- **حد أقصى لحجم الملفات:** تحديد `MAX_CONTENT_LENGTH = 5 MB` لحماية السيرفر عند رفع ملفات Excel.

---

## 4. مخططات الـ UML وتصميم النظام (UML Diagrams)

### 4.1 مخطط حالات الاستخدام (Use Case Diagram)

```mermaid
flowchart LR
    Student(["الطالب (Student)"])
    Admin(["مسؤول الامتحانات (Admin)"])

    UC1["UC-01: إنشاء مسودة توزيع"]
    UC2["UC-02: إدارة القاعات واستيرادها"]
    UC3["UC-03: إدارة الطلاب واستيرادهم"]
    UC4["UC-04: نقل مقعد طالب يدوياً"]
    UC5["UC-05: اعتماد التوزيع"]
    UC6["UC-06: الاستعلام عن المقعد بالـ ID"]
    UC7["UC-07: تسجيل الدخول والخروج"]
    UC8["عرض سجل المراجعة (Audit Log)"]

    Student --> UC6
    Admin --> UC7
    Admin --> UC2
    Admin --> UC3
    Admin --> UC1
    Admin --> UC4
    Admin --> UC5
    Admin --> UC8
```

---

### 4.2 مخطط قاعدة البيانات والعلاقات (ER / Class Diagram)

```mermaid
erDiagram
    ADMIN_USER ||--o{ AUDIT_LOG : "records"
    STUDENT ||--o{ SEAT_ASSIGNMENT : "assigned_in"
    EXAM_HALL ||--o{ SEAT_ASSIGNMENT : "hosts"
    ALLOCATION_BATCH ||--o{ SEAT_ASSIGNMENT : "contains"
    SEAT_ASSIGNMENT ||--o{ AUDIT_LOG : "tracked_by"

    ADMIN_USER {
        int admin_id PK
        string username UK
        string password_hash
    }
    STUDENT {
        int student_id PK
        string name
        string university_id UK
    }
    EXAM_HALL {
        int hall_id PK
        string name
        string location
        int capacity
    }
    ALLOCATION_BATCH {
        int allocation_id PK
        string status
        string created_at
        string confirmed_at
    }
    SEAT_ASSIGNMENT {
        int assignment_id PK
        int allocation_id FK
        int student_id FK
        int hall_id FK
        int seat_number
        string assigned_at
    }
    AUDIT_LOG {
        int log_id PK
        int assignment_id FK
        int admin_id FK
        int old_hall_id FK
        int old_seat
        int new_hall_id FK
        int new_seat
        string changed_at
    }
```

---

### 4.3 مخطط الحالات لدفعة التوزيع (State Diagram — `allocation_batch`)

```mermaid
stateDiagram-v2
    [*] --> DRAFT : إنشاء توزيع جديد (POST /allocations/new)
    DRAFT --> DRAFT : نقل مقعد طالب (POST /assignments/id/move)
    DRAFT --> [*] : حذف المسودة (POST /allocations/id/delete)
    DRAFT --> CONFIRMED : اعتماد التوزيع (POST /allocations/id/confirm)
    CONFIRMED --> CONFIRMED : نقل مقعد طالب مع التسجيل في Audit Log
    CONFIRMED --> ARCHIVED : اعتماد توزيع جديد يحل محله تلقائياً
    ARCHIVED --> [*] : للقراءة فقط (يُمنع التعديل)
```

---

### 4.4 مخطط التسلسل (Sequence Diagram — التوزيع والاستعلام)

```mermaid
sequenceDiagram
    actor Admin as مسؤول الامتحانات
    actor Student as الطالب
    participant App as Flask App (app.py)
    participant DB as SQLite (campus.db)

    Admin->>App: POST /allocations/new (اختيار القاعات)
    App->>DB: جلب الطلاب والقاعات وإنشاء دفعة DRAFT
    DB-->>App: تم حفظ seat_assignment
    App-->>Admin: عرض صفحة المسودة

    Admin->>App: POST /allocations/{id}/confirm
    App->>DB: تحديث CONFIRMED القديم إلى ARCHIVED + اعتماد الجديد
    DB-->>App: تم الاعتماد
    App-->>Admin: رسالة تأكيد

    Student->>App: POST / (إدخال university_id)
    App->>DB: البحث في التوزيع ذو الحالة CONFIRMED
    DB-->>App: اسم القاعة + الطابق + رقم الجلوس
    App-->>Student: عرض نتيجة المقعد
```

---

## 5. معمارية النظام (System Architecture)
يتبع المشروع نمط **Layered / MVC-like Architecture**:
1. **طبقة العرض (Presentation Layer):** ملفات الـ HTML/CSS داخل مجلد `templates/` (تُعرض عبر محرك قوالب Jinja2).
2. **طبقة المنطق والتحكم (Application / Business Logic Layer):** ملف `app.py` المسؤول عن التوجيه (Routing)، التحقق من المدخلات، الحماية (CSRF / Sessions)، وخوارزمية توزيع المقاعد.
3. **طبقة البيانات (Data Layer):** ملف `schema.sql` وقاعدة البيانات `campus.db` (SQLite).

---

## 6. أسئلة الشفوي المتوقعة وإجاباتها (Oral Exam Q&A)

### 1. إيه الفرق بين الـ Functional و الـ Non-Functional Requirements في مشروعكم؟
- **Functional Requirements:** هي الوظائف الأساسية اللي النظام بيعملها للمستخدم، زي: تسجيل دخول الأدمن، استيراد الطلاب والقاعات من Excel، توليد مسودة توزيع المقاعد، نقل مقعد طالب، اعتماد التوزيع، وبحث الطالب بالرقم الجامعي.
- **Non-Functional Requirements:** هي خصائص الجودة والأمان والأداء اللي بتحكم إزاي النظام بيشتغل، زي: تشفير كلمات المرور، الحماية من CSRF و SQL Injection، ضمان عدم تكرار المقعد (Data Integrity)، وتحديد حد أقصى لحجم الملف المرفوع (5 MB).

### 2. إيه نموذج الـ SDLC الأنسب للمشروع ده وليه؟
- **Iterative / Incremental Model** (أو **Agile**): لأننا بنبني النظام على مراحل واضحة (المرحلة الأولى: قاعدة البيانات والبحث والتسجيل، المرحلة الثانية: إدارة الطلاب والقاعات واستيراد Excel، المرحلة الثالثة: التوزيع والـ Audit Log)، وفي كل مرحلة نقدر نجرب ونعدل بناءً على ملاحظات المعيد/المستخدم.

### 3. ليه استخدمتم حالات `DRAFT` و `CONFIRMED` و `ARCHIVED` في `allocation_batch`؟
- عشان نضمن إن الطالب ميظهرلوش أي توزيع غير نهائي أو لسه بيتعدل (`DRAFT`).
- ولما الأدمن يعتمد توزيع جديد (`CONFIRMED`)، القديم بيتحول تلقائياً لـ `ARCHIVED` داخل Transaction واحد عشان يفضل عندنا **نسخة واحدة فقط معتمدة** يبحث فيها الطالب، مع الاحتفاظ بالدفعات القديمة كمرجع بدون إمكانية تعديلها.

### 4. إزاي ضمنتم إن مفيش طالبين ياخدوا نفس المقعد أو قاعة تتجاوز سعتها؟
- **على مستوى الكود (Application Layer):** دالة `new_allocation` بتولد قائمة المقاعد المتاحة من `1` إلى `capacity` لكل قاعة وتستخدم `zip(studs, seats)`، فالتوزيع بيتوقف عند الحد الأقصى للمقاعد، وفي دالة `move` بيتم التحقق إن رقم المقعد بين `1` و `capacity` وإنه غير محجوز.
- **على مستوى قاعدة البيانات (Data Layer):** وجود قيود `UNIQUE(allocation_id, hall_id, seat_number)` و `UNIQUE(allocation_id, student_id)` و `CHECK(seat_number > 0)` في `schema.sql`.

### 5. إزاي النظام بيحمي نفسه من الهجمات الشائعة (Security)؟
- **SQL Injection:** باستخدام Parameterized Queries (`?`) في كل استعلامات SQLite بدل دمج النصوص.
- **CSRF:** باستخدام `_csrf` token في الجلسة والتحقق منه قبل أي طلب `POST` في دالة `check_csrf()`.
- **Broken Authentication:** تشفير كلمات المرور بـ `generate_password_hash`، وحماية صفحات الأدمن بـ `@login_required`، وإعدادات كوكيز `HttpOnly` و `SameSite=Lax`.

### 6. ليه عملتم جدول `audit_log`؟ وإيه علاقته بـ `seat_assignment`؟
- **السبب:** لضمان الشفافية والمحاسبة (Traceability)؛ أي نقل يدوي لمقعد طالب بيتسجل فيه: مين الأدمن اللي عدّل، القاعة والمقعد القديم والجديد، ووقت التعديل.
- **العلاقة:** `audit_log.assignment_id` مرتبط بـ `seat_assignment.assignment_id` بعلاقة `ON DELETE SET NULL` عشان لو اتمسحت مسودة ما يضيعش سجل المراجعة أو يحصل خطأ Foreign Key.

### 7. إيه نوع الـ Testing اللي ممكن يتعمل على المشروع ده؟
- **Unit Testing:** اختبار دوال منفردة زي `valid_uid()` و `check_student()` و `read_hall()`.
- **Integration Testing:** اختبار المسارات (Routes) مع قاعدة البيانات (زي رفع ملف `.xlsx` على `/students/import` أو `/halls/import` والتأكد من حفظ البيانات ورفض الصفوف الغلط).
- **System / Acceptance Testing:** تجربة السيناريو الكامل من دخول الأدمن لحد بحث الطالب بالرقم الجامعي وظهور القاعة ورقم الجلوس.

### 8. إيه المعمارية (Architecture) المستخدمة؟ ولو حابين نوسع المشروع مستقبلاً هنعمل إيه؟
- النظام مبني بـ **Layered / MVC-like Architecture** (عرض في `templates/`، منطق في `app.py`، بيانات في `campus.db`).
- **التطوير المستقبلي:** إضافة جداول للمواد ومواعيد الامتحانات (ربط التوزيع بالمادة والتاريخ)، تصدير كشوفات اللجان بصيغة PDF/Excel، أو فصل الـ Frontend بـ React وتحويل `app.py` (أو Node.js) إلى REST API.

