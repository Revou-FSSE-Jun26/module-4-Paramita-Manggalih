# RevoTask — Technical System Design

**Versi:** 1.0  
**Berdasarkan:** `specs/requirements.md` v4 (Corrected)  
**Status:** Draft — seluruh Open Questions telah diselesaikan; menunggu audit konsistensi akhir

---

## Konvensi Dokumen

| Label | Arti |
|---|---|
| `[REQUIRED]` | Diwajibkan secara eksplisit oleh assignment brief atau koreksi yang telah ditetapkan. |
| `[DECISION]` | Keputusan implementasi yang diperlukan tetapi tidak ditentukan secara eksplisit oleh brief. |
| `[UNCONFIRMED]` | Detail yang belum didefinisikan; harus diselesaikan sebelum implementasi terkait dimulai. |

---

## 1. Pendahuluan

### 1.1 Deskripsi Proyek

RevoTask adalah aplikasi manajemen tugas berbasis Kanban yang dirancang dengan fungsi serupa Trello. Aplikasi memungkinkan pengguna terautentikasi untuk membuat dan mengelola board, mengatur alur kerja melalui kolom, membuat dan memindahkan card menggunakan drag-and-drop, berkolaborasi melalui komentar, serta memantau tugas yang diberikan kepada mereka.

Proyek ini dikembangkan menggunakan pendekatan AI-driven Software Development Life Cycle (SDLC) dengan Kiro dan Kiro CLI sebagai alat bantu utama. Seluruh output yang dihasilkan oleh AI harus ditinjau dan divalidasi sebelum digunakan.

### 1.2 Tujuan Proyek

1. Menyediakan aplikasi task management berbasis Kanban yang fungsional dan dapat di-deploy.
2. Mendemonstrasikan penerapan AI-driven SDLC secara menyeluruh dari requirements hingga deployment.
3. Memenuhi seluruh rubrik penilaian coursework Module 4.
4. Mengimplementasikan backend Flask dengan delapan Blueprint terstruktur dan frontend Next.js dengan Server dan Client Components.

### 1.3 Ruang Lingkup Sistem

**Dalam ruang lingkup:**
- Autentikasi pengguna (register dan login).
- Manajemen board, kolom, dan card.
- Drag-and-drop reorder kolom dan card dengan Float order strategy.
- Komentar pada card dengan aturan owner-only edit dan delete.
- Notifikasi dengan pagination dan 30-detik polling.
- Board analytics untuk Board Administrator.
- My Tasks — daftar card yang ditugaskan kepada pengguna.
- Pencarian card per-board dengan 300 ms debounce.
- Deployment ke Railway (backend) dan Vercel (frontend).
- Pengujian menggunakan pytest dan Playwright.

**Di luar ruang lingkup:**
- Password reset / forgot-password flow.
- Link-based board invitation.
- Notifikasi real-time (WebSocket/SSE); hanya polling yang digunakan.
- Mobile native application.

### 1.4 Peran Pengguna

| Peran | Tanggung Jawab |
|---|---|
| **Board Member** | Mengelola kolom dan Card pada board tempat menjadi anggota; membuat, memperbarui, dan memindahkan Card; menghapus hanya Card yang dibuat sendiri; membuat, mengedit, dan menghapus komentar sendiri; menghapus Column hanya jika tidak berisi Card; melihat notifikasi dan My Tasks. [DECISION] |
| **Board Administrator** | Semua hak Board Member, termasuk menghapus Card anggota lain dan Column yang berisi Card; mengelola keanggotaan board, memperbarui dan menghapus board, serta mengakses board analytics. Tidak dapat mengedit atau menghapus komentar milik anggota lain. [DECISION] |


### 1.5 Ikhtisar Kebutuhan Fungsional

| FR | Fitur | Klasifikasi |
|---|---|---|
| FR-01 | Authentication (register, login) | `[REQUIRED]` |
| FR-02 | User Profile (view, update name/email) | `[REQUIRED]` |
| FR-03 | Board Management (CRUD, membership) | `[REQUIRED]` |
| FR-04 | Column Management (CRUD, reorder) | `[REQUIRED]` |
| FR-05 | Card Management (CRUD, position, assignment) | `[REQUIRED]` |
| FR-06 | Comments (CRUD, owner-only) | `[REQUIRED]` |
| FR-07 | Notifications (paginated, polling, mark-read) | `[REQUIRED]` |
| FR-08 | Board Analytics | `[REQUIRED]` |
| FR-09 | My Tasks | `[REQUIRED]` |
| FR-10 | Card Search (debounced) | `[REQUIRED]` |
| FR-11 | Health Check | `[REQUIRED]` |

### 1.6 Ikhtisar Kebutuhan Non-Fungsional

| NFR | Kategori | Poin Utama |
|---|---|---|
| NFR-01 | Security | Bcrypt hashing, JWT dengan expiry, tidak ada password di response |
| NFR-02 | Backend Architecture | Tepat 8 Blueprint, pemisahan routes/service/schema |
| NFR-03 | API Response Format | Envelope `{"data": ...}` / `{"error": "..."}` |
| NFR-04 | Frontend Architecture | 6 halaman, Server/Client Components, shared components, hooks |
| NFR-05 | API Client & Authentication | `apiClient.ts`, AuthContext JWT, `NEXT_PUBLIC_API_BASE_URL` for Client Components, `API_BASE_URL` for Server Components, HttpOnly cookie mirror for SSR |
| NFR-06 | Drag and Drop | Native HTML5, optimistic update, rollback |
| NFR-07 | Notifications | 30-detik polling, cleanup on unmount |
| NFR-08 | Testing | pytest + Playwright, HTML report |
| NFR-09 | Deployment | Railway + Vercel, env vars, flask db upgrade |

---

## 2. Arsitektur Sistem

### 2.1 Gambaran Umum

RevoTask menggunakan arsitektur three-tier yang terdiri dari:

1. **Frontend** — Next.js application di-deploy ke Vercel.
2. **Backend** — Flask REST API di-deploy ke Railway.
3. **Database** — PostgreSQL dikelola oleh Railway.

Client Components berkomunikasi dengan Flask melalui typed API client menggunakan NEXT_PUBLIC_API_BASE_URL dan Bearer JWT dari AuthContext. Server Components menggunakan API_BASE_URL privat dan token pada cookie HttpOnly rt_session. Next.js Route Handlers hanya mengelola salinan cookie untuk kebutuhan server-side session; request API Client Components tidak diproxy melalui Next.js.

### 2.2 Diagram Arsitektur

```mermaid
graph TB
    subgraph Vercel["Vercel — Frontend"]
        SC["Server Components\n(/, /boards/[id])"]
        CC["Client Components\n(CardDetailModal, forms, hooks)"]
        AC["serverApiClient.ts\nserver-only API_BASE_URL"]
    end

    subgraph Railway["Railway — Backend"]
        GUN["Gunicorn WSGI Server"]
        subgraph Flask["Flask Application"]
            HLT["GET /api/health\n(app-level route)"]
            subgraph BP["8 Flask Blueprints"]
                B1["auth\n(register, login)"]
                B2["boards\n(CRUD, members)"]
                B3["columns\n(CRUD, reorder)"]
                B4["cards\n(CRUD, position, assignees, search)"]
                B5["comments\n(CRUD)"]
                B6["notifications\n(list, read)"]
                B7["analytics\n(board stats)"]
                B8["users\n(profile)"]
            end
            JWT["Flask-JWT-Extended"]
            ORM["SQLAlchemy ORM"]
            MIG["Flask-Migrate"]
        end
    end

    subgraph DB["Railway — PostgreSQL"]
        PG[("PostgreSQL Database")]
    end

    SC -->|"Server-side request"| AC
    CC -->|"HTTPS + Authorization Bearer dari AuthContext"| GUN
    AC -->|"Server-side Bearer JWT"| GUN
    GUN --> Flask
    Flask --> JWT
    Flask --> ORM
    ORM -->|"SQL"| PG
    MIG -->|"flask db upgrade"| PG
```

### 2.3 Alur Autentikasi Tingkat Tinggi

1. Halaman `/login` mengirim kredensial melalui typed `apiClient.ts` ke Flask `POST /api/auth/login` menggunakan `NEXT_PUBLIC_API_BASE_URL`.
2. Flask memvalidasi kredensial dan mengembalikan JWT access token dengan expiry kepada Client Component.
3. Setelah login berhasil, `AuthContext` menyimpan JWT dan profil pengguna dalam memory state sesuai assignment brief. Token tidak disimpan dalam `localStorage` atau `sessionStorage`.
4. Client Component mengirim token ke Next.js `POST /api/session`. Route Handler memvalidasi token melalui Flask `GET /api/users/me`, lalu menetapkan salinan token ke cookie HttpOnly `rt_session` untuk kebutuhan Server Components.
5. Cookie `rt_session` menggunakan HttpOnly, Secure pada production, SameSite=Lax, Path=/, host-only, dan Max-Age yang sama dengan expiry JWT.
6. Client Components memanggil Flask secara langsung melalui `NEXT_PUBLIC_API_BASE_URL`; `apiClient.ts` melampirkan `Authorization: Bearer <token>` dari AuthContext.
7. Server Components membaca cookie melalui `cookies()` dari `next/headers` dan menggunakan `serverApiClient.ts` dengan `API_BASE_URL` privat serta header Bearer.
8. Setelah refresh, AuthProvider memanggil `GET /api/session`. Route Handler memvalidasi cookie ke Flask dan mengembalikan profil serta access token untuk memulihkan AuthContext.
9. Logout membersihkan AuthContext dan memanggil `POST /api/session/logout` untuk menghapus cookie. Tidak diperlukan endpoint logout pada Flask.
10. Flask mengizinkan CORS hanya dari origin frontend yang dikonfigurasi, termasuk header Authorization dan Content-Type. API Flask tidak menggunakan cookie browser untuk autentikasi; autentikasi API menggunakan Bearer JWT.

---

## 3. Arsitektur Backend

### 3.1 Teknologi Backend

| Teknologi | Peran |
|---|---|
| Python + Flask | Web framework |
| SQLAlchemy | ORM untuk interaksi database |
| Flask-Migrate | Manajemen migrasi skema database |
| Flask-JWT-Extended | Pembuatan dan validasi JWT |
| Marshmallow | Validasi input dan serialisasi response |
| PostgreSQL | Database relasional |
| python-dotenv | Pembacaan environment variables |
| Gunicorn | WSGI server untuk production |

### 3.2 Struktur Direktori Backend `[REQUIRED]`

```text
backend/
├── app/
│   ├── __init__.py              ← Application factory, register Blueprints & health route
│   ├── models.py                ← Semua SQLAlchemy model definitions
│   ├── extensions.py            ← db, migrate, jwt instances
│   └── blueprints/
│       ├── auth/
│       │   ├── routes.py        ← HTTP handlers: register, login
│       │   ├── service.py       ← Hashing, JWT generation, user lookup
│       │   └── schema.py        ← RegisterSchema, LoginSchema
│       ├── boards/
│       │   ├── routes.py        ← HTTP handlers: CRUD board, members
│       │   ├── service.py       ← Board queries, membership logic
│       │   └── schema.py        ← BoardSchema, MemberSchema
│       ├── columns/
│       │   ├── routes.py        ← HTTP handlers: CRUD column, reorder
│       │   ├── service.py       ← Column queries, Float order logic
│       │   └── schema.py        ← ColumnSchema, ReorderSchema
│       ├── cards/
│       │   ├── routes.py        ← HTTP handlers: CRUD card, position, assignees, search, my-tasks
│       │   ├── service.py       ← Card queries, Float order logic, assignment logic
│       │   └── schema.py        ← CardSchema, CardPositionSchema, AssigneeSchema
│       ├── comments/
│       │   ├── routes.py        ← HTTP handlers: CRUD comment
│       │   ├── service.py       ← Comment queries, ownership check
│       │   └── schema.py        ← CommentSchema
│       ├── notifications/
│       │   ├── routes.py        ← HTTP handlers: list, mark-read
│       │   ├── service.py       ← Notification queries, pagination, generation
│       │   └── schema.py        ← NotificationSchema, PaginationSchema
│       ├── analytics/
│       │   ├── routes.py        ← HTTP handler: board analytics
│       │   ├── service.py       ← SQLAlchemy join queries
│       │   └── schema.py        ← AnalyticsSchema
│       └── users/
│           ├── routes.py        ← HTTP handlers: GET/PATCH /api/users/me
│           ├── service.py       ← User profile queries
│           └── schema.py        ← UserSchema, ProfileUpdateSchema
├── migrations/                  ← Flask-Migrate generated files
├── tests/                       ← pytest test suite
├── .env.example
├── requirements.txt
└── Procfile                     ← gunicorn app:create_app()
```

Tepat **delapan** feature Blueprint yang diwajibkan. Endpoint `GET /api/health` didaftarkan langsung pada application factory di `app/__init__.py` tanpa membuat Blueprint kesembilan.

### 3.3 Tanggung Jawab Setiap Layer `[REQUIRED]`

| Layer | File | Tanggung Jawab |
|---|---|---|
| HTTP Layer | `routes.py` | Menerima HTTP request, memanggil service, mengembalikan JSON response menggunakan envelope `{"data": ...}` atau `{"error": "..."}`. Tidak boleh mengandung business logic atau query SQL langsung. |
| Business Logic | `service.py` | Seluruh logika aplikasi dan query SQLAlchemy. Layer ini tidak tahu tentang HTTP; ia hanya menerima parameter Python dan mengembalikan objek model atau nilai. |
| Validation & Serialization | `schema.py` | Marshmallow Schema untuk validasi request body dan serialisasi response. Semua field validation, type coercion, dan custom validators didefinisikan di sini. |

### 3.4 Tanggung Jawab Setiap Blueprint

| Blueprint | Endpoints | Tanggung Jawab Utama |
|---|---|---|
| `auth` | POST /register, POST /login | Registrasi pengguna, verifikasi password dengan bcrypt, pembuatan JWT |
| `boards` | CRUD board, membership endpoints | Manajemen board, BoardMembership, otorisasi berbasis role |
| `columns` | CRUD column, reorder | Manajemen kolom, Float order logic untuk urutan kolom |
| `cards` | CRUD card, position, assignees, search, my-tasks | Manajemen card, Float order logic, CardPositionSchema validation, CardAssignment, soft-delete |
| `comments` | CRUD comment | Manajemen komentar, validasi kepemilikan (owner-only edit/delete) |
| `notifications` | List (paginated), mark-read | Pengambilan notifikasi dengan pagination, update status is_read |
| `analytics` | GET board analytics | SQLAlchemy join query untuk cards per column, completed this week, member activity |
| `users` | GET/PATCH /api/users/me | Profil pengguna; tidak menyertakan password dalam response |

### 3.5 Response Envelope `[REQUIRED]`

Semua endpoint mengikuti format berikut:

```json
// Success — single object
{ "data": { "id": 1, "name": "My Board" } }

// Success — collection
{ "data": [ { "id": 1 }, { "id": 2 } ] }

// Error
{ "error": "Human-readable error message" }
```

| HTTP Status | Kondisi |
|---|---|
| 200 | GET, PATCH, DELETE berhasil |
| 201 | POST berhasil (resource dibuat) |
| 400 | Semantic error (contoh: user bukan board member) |
| 401 | JWT tidak ada, kedaluwarsa, atau tidak valid |
| 403 | Terautentikasi tetapi tidak memiliki otorisasi |
| 404 | Resource tidak ditemukan |
| 409 | Conflict (contoh: duplicate assignment) |
| 422 | Validasi Marshmallow gagal |

---

## 4. Desain Database

### 4.1 Teknologi Database

PostgreSQL digunakan sebagai database relasional. Semua skema dikelola melalui Flask-Migrate (Alembic). Tidak ada perubahan skema secara manual di luar file migrasi.

### 4.2 Aturan Mandatory Database `[REQUIRED]`

1. `Card.id` adalah UUID primary key.
2. `Column.id` adalah UUID primary key — konsekuensi dari `CardPositionSchema.column_id` yang memvalidasi UUID.
3. `Card.order` menggunakan `db.Float`.
4. `Column.order` menggunakan `db.Float`.
5. `Card` memiliki `created_at`, `updated_at`, dan `deleted_at`.
6. `CardPositionSchema.column_id` memvalidasi UUID.
7. `CardPositionSchema.order` memvalidasi positive Float.
8. `CardAssignment` memiliki unique constraint pada `(card_id, user_id)`.
9. `BoardMembership` memiliki unique constraint pada `(board_id, user_id)`.
10. `Card.deleted_at` adalah soft-delete marker.

### 4.3 Definisi Entitas

**Konvensi UUID SQLAlchemy:** Seluruh primary key dan foreign key yang bertipe UUID (`Column.id`, `Card.id`, `Card.column_id`, `CardAssignment.card_id`, `Comment.card_id`, `Notification.card_id`, dan `ActivityLog.card_id`) wajib menggunakan PostgreSQL native UUID dengan `postgresql.UUID(as_uuid=True)`. Jangan menggunakan `db.String(36)` untuk kolom-kolom tersebut.

Contoh implementasi:

```python
from sqlalchemy.dialects import postgresql

id = db.Column(
    postgresql.UUID(as_uuid=True),
    primary_key=True
)
```


#### User `[DECISION — PK type]`

| Field | SQLAlchemy Type | Nullable | Constraint | Klasifikasi |
|---|---|---|---|---|
| `id` | `db.Integer` PK autoincrement | No | PK | `[DECISION]` |
| `name` | `db.String(120)` | No | — | `[REQUIRED]` |
| `email` | `db.String(255)` | No | UNIQUE | `[REQUIRED]` |
| `password_hash` | `db.String(255)` | No | — | `[REQUIRED]` |
| `avatar_url` | `db.String(500)` | Yes | — | `[DECISION]` |
| `created_at` | `db.DateTime` | No | default=now | `[DECISION]` |

Relationships: one-to-many ke `BoardMembership`, `CardAssignment`, `Comment`, `Notification` (recipient), `Notification` (actor), `ActivityLog`.

---

#### Board `[DECISION — PK type]`

| Field | SQLAlchemy Type | Nullable | Constraint | Klasifikasi |
|---|---|---|---|---|
| `id` | `db.Integer` PK autoincrement | No | PK | `[DECISION]` |
| `name` | `db.String(255)` | No | — | `[REQUIRED]` |
| `description` | `db.Text` | Yes | — | `[DECISION]` |
| `created_by` | `db.Integer` FK → `users.id` | Yes | ON DELETE SET NULL | `[DECISION]` |
| `created_at` | `db.DateTime` | No | default=now | `[DECISION]` |

Relationships: one-to-many ke `Column`, `BoardMembership`, `ActivityLog`.

---

#### BoardMembership `[DECISION]`

| Field | SQLAlchemy Type | Nullable | Constraint | Klasifikasi |
|---|---|---|---|---|
| `id` | `db.Integer` PK autoincrement | No | PK | `[DECISION]` |
| `board_id` | `db.Integer` FK → `boards.id` | No | ON DELETE CASCADE | `[DECISION]` |
| `user_id` | `db.Integer` FK → `users.id` | No | ON DELETE CASCADE | `[DECISION]` |
| `role` | `db.Enum('member','administrator')` | No | — | `[DECISION]` |
| `joined_at` | `db.DateTime` | No | default=now | `[DECISION]` |

Unique constraint: `UniqueConstraint('board_id', 'user_id')` `[DECISION]`

---

#### Column `[REQUIRED — UUID PK]`

| Field | SQLAlchemy Type | Nullable | Constraint | Klasifikasi |
|---|---|---|---|---|
| `id` | `postgresql.UUID(as_uuid=True)` PK | No | PK | `[REQUIRED]` |
| `board_id` | `db.Integer` FK → `boards.id` | No | ON DELETE CASCADE | `[REQUIRED]` |
| `name` | `db.String(255)` | No | — | `[REQUIRED]` |
| `order` | `db.Float` | No | — | `[REQUIRED]` |
| `is_done` | `db.Boolean` | No | default=False | `[DECISION]` |
| `created_at` | `db.DateTime` | No | default=now | `[DECISION]` |

> `Column.id` menggunakan UUID agar konsisten dengan `CardPositionSchema.column_id` yang memvalidasi UUID. `[REQUIRED]`
>
> `Column.is_done` menandai kolom sebagai kolom penyelesaian. Card yang masuk ke kolom ini secara otomatis mendapat `completed_at`. `[DECISION]`

Relationships: one-to-many ke `Card`.

---

#### Card `[REQUIRED — UUID PK, timestamps, Float order]`

| Field | SQLAlchemy Type | Nullable | Constraint | Klasifikasi |
|---|---|---|---|---|
| `id` | `postgresql.UUID(as_uuid=True)` PK | No | PK | `[REQUIRED]` |
| `column_id` | `postgresql.UUID(as_uuid=True)` FK → `columns.id` | No | ON DELETE CASCADE | `[REQUIRED]` |
| `title` | `db.String(500)` | No | — | `[REQUIRED]` |
| `description` | `db.Text` | Yes | — | `[DECISION]` |
| `order` | `db.Float` | No | — | `[REQUIRED]` |
| `due_date` | `db.DateTime` | Yes | — | `[DECISION]` |
| `label_color` | `db.String(50)` | Yes | — | `[DECISION]` |
| `created_by` | `db.Integer` FK → `users.id` | Yes | ON DELETE SET NULL | `[DECISION]` |
| `created_at` | `db.DateTime` | No | default=now | `[REQUIRED]` |
| `updated_at` | `db.DateTime` | No | default=now, onupdate=now | `[REQUIRED]` |
| `deleted_at` | `db.DateTime` | Yes | NULL = aktif | `[REQUIRED]` |
| `completed_at` | `db.DateTime(timezone=True)` | Yes | diisi oleh backend | `[DECISION]` |

> Semua query card aktif **harus** memfilter `WHERE deleted_at IS NULL`. `DELETE /api/cards/<id>` menetapkan `deleted_at = now()` (soft delete). Penghapusan board atau column menggunakan cascade hard-delete terhadap card anak. `[DECISION]`
>
> `Card.completed_at` adalah field yang dikelola oleh backend, tidak dapat diubah langsung melalui request client. Nilainya diisi ketika card berpindah ke kolom `is_done=true` dan dipertahankan bila card kembali ke kolom biasa, sebagai catatan waktu penyelesaian terakhir. `[DECISION]`

Relationships: one-to-many ke `CardAssignment`, `Comment`, `Notification`.

---

#### CardAssignment `[DECISION]`

| Field | SQLAlchemy Type | Nullable | Constraint | Klasifikasi |
|---|---|---|---|---|
| `id` | `db.Integer` PK autoincrement | No | PK | `[DECISION]` |
| `card_id` | `postgresql.UUID(as_uuid=True)` FK → `cards.id` | No | ON DELETE CASCADE | `[DECISION]` |
| `user_id` | `db.Integer` FK → `users.id` | No | ON DELETE CASCADE | `[DECISION]` |
| `assigned_at` | `db.DateTime` | No | default=now | `[DECISION]` |

Unique constraint: `UniqueConstraint('card_id', 'user_id')` — mencegah duplikasi assignment, menghasilkan HTTP 409 bila dilanggar. `[DECISION]`

---

#### Comment `[DECISION — PK type]`

| Field | SQLAlchemy Type | Nullable | Constraint | Klasifikasi |
|---|---|---|---|---|
| `id` | `db.Integer` PK autoincrement | No | PK | `[DECISION]` |
| `card_id` | `postgresql.UUID(as_uuid=True)` FK → `cards.id` | No | ON DELETE CASCADE | `[DECISION]` |
| `user_id` | `db.Integer` FK → `users.id` | No | ON DELETE CASCADE | `[DECISION]` |
| `body` | `db.Text` | No | NOT NULL, NOT EMPTY | `[REQUIRED]` |
| `created_at` | `db.DateTime` | No | default=now | `[DECISION]` |
| `updated_at` | `db.DateTime` | No | default=now, onupdate=now | `[DECISION]` |

---

#### Notification `[DECISION]`

| Field | SQLAlchemy Type | Nullable | Constraint | Klasifikasi |
|---|---|---|---|---|
| `id` | `db.Integer` PK autoincrement | No | PK | `[DECISION]` |
| `recipient_id` | `db.Integer` FK → `users.id` | No | ON DELETE CASCADE | `[DECISION]` |
| `actor_id` | `db.Integer` FK → `users.id` | Yes | ON DELETE SET NULL | `[DECISION]` |
| `card_id` | `postgresql.UUID(as_uuid=True)` FK → `cards.id` | Yes | ON DELETE SET NULL | `[DECISION]` |
| `event_type` | `db.String(50)` | No | Nilai MVP hanya `card_assigned` atau `comment_added` | `[DECISION]` |
| `is_read` | `db.Boolean` | No | default=False | `[DECISION]` |
| `created_at` | `db.DateTime` | No | default=now | `[DECISION]` |

Untuk MVP, hanya dua event trigger yang menghasilkan notifikasi: `card_assigned` dan `comment_added`. Keduanya merupakan daftar event yang diizinkan; event lain tidak menghasilkan notifikasi. `[DECISION]`

---

#### ActivityLog `[DECISION — opsional]`

| Field | SQLAlchemy Type | Nullable | Constraint | Klasifikasi |
|---|---|---|---|---|
| `id` | `db.Integer` PK autoincrement | No | PK | `[DECISION]` |
| `board_id` | `db.Integer` FK → `boards.id` | No | ON DELETE CASCADE | `[DECISION]` |
| `user_id` | `db.Integer` FK → `users.id` | No | ON DELETE CASCADE | `[DECISION]` |
| `card_id` | `postgresql.UUID(as_uuid=True)` FK → `cards.id` | Yes | ON DELETE SET NULL | `[DECISION]` |
| `event_type` | `db.String(100)` | No | — | `[DECISION]` |
| `created_at` | `db.DateTime` | No | default=now | `[DECISION]` |

> `ActivityLog` bersifat opsional dan tidak diwajibkan untuk MVP. Tiga metrik `member_activity` (active_assigned_cards, cards_created, comments_created) dapat dihitung langsung dari entitas yang ada tanpa memerlukan tabel ini. `[DECISION]`

---

### 4.4 Entity-Relationship Diagram

```mermaid
erDiagram
    User {
        int id PK
        string name
        string email
        string password_hash
        string avatar_url
        datetime created_at
    }

    Board {
        int id PK
        string name
        text description
        int created_by FK
        datetime created_at
    }

    BoardMembership {
        int id PK
        int board_id FK
        int user_id FK
        enum role
        datetime joined_at
    }

    Column {
        uuid id PK
        int board_id FK
        string name
        float order
        boolean is_done
        datetime created_at
    }

    Card {
        uuid id PK
        uuid column_id FK
        string title
        text description
        float order
        datetime due_date
        string label_color
        int created_by FK
        datetime created_at
        datetime updated_at
        datetime deleted_at
        datetime completed_at
    }

    CardAssignment {
        int id PK
        uuid card_id FK
        int user_id FK
        datetime assigned_at
    }

    Comment {
        int id PK
        uuid card_id FK
        int user_id FK
        text body
        datetime created_at
        datetime updated_at
    }

    Notification {
        int id PK
        int recipient_id FK
        int actor_id FK
        uuid card_id FK
        string event_type
        boolean is_read
        datetime created_at
    }

    ActivityLog {
        int id PK
        int board_id FK
        int user_id FK
        uuid card_id FK
        string event_type
        datetime created_at
    }

    User ||--o{ BoardMembership : "bergabung dengan"
    Board ||--o{ BoardMembership : "memiliki anggota"
    User o|--o{ Board : "membuat (created_by nullable)"
    Board ||--o{ Column : "memiliki"
    Column ||--o{ Card : "berisi"
    User o|--o{ Card : "membuat (created_by nullable)"
    Card ||--o{ CardAssignment : "ditugaskan ke"
    User ||--o{ CardAssignment : "mendapat tugas"
    Card ||--o{ Comment : "memiliki"
    User ||--o{ Comment : "menulis"
    User ||--o{ Notification : "menerima (recipient_id)"
    User o|--o{ Notification : "menjadi aktor (actor_id nullable)"
    Card o|--o{ Notification : "memicu (card_id nullable)"
    Board ||--o{ ActivityLog : "mencatat"
    User ||--o{ ActivityLog : "melakukan"
    Card o|--o{ ActivityLog : "terkait (card_id nullable)"
```

### 4.5 Perilaku Cascade

| Operasi | Perilaku |
|---|---|
| DELETE Board | Hard-delete Board → cascade ke BoardMembership, Column, Card (hard-delete), CardAssignment, Comment, dan ActivityLog melalui FK cascade. Notification tetap disimpan dan card_id menjadi NULL melalui ON DELETE SET NULL. |
| DELETE Column | Hard-delete Column → cascade ke Card (hard-delete), CardAssignment, dan Comment. Notification serta ActivityLog tetap disimpan; card_id menjadi NULL melalui ON DELETE SET NULL. |
| DELETE Card (endpoint) | Soft-delete: `deleted_at = now()`. Record Card tetap ada di database. CardAssignment dan Comment tidak dihapus secara otomatis, tetapi tidak dikembalikan oleh API karena query memfilter `deleted_at IS NULL`. `completed_at` tidak diubah. `[DECISION]` |
| DELETE User | created_by pada Board dan Card di-SET NULL. BoardMembership, CardAssignment, Comment, Notification dengan user sebagai recipient, dan ActivityLog dengan user_id tersebut dihapus melalui FK cascade. Notification yang user-nya hanya sebagai actor tetap disimpan; actor_id menjadi NULL melalui ON DELETE SET NULL. [DECISION] |

> **[DECISION]** Perilaku soft-delete Card ditetapkan. DELETE `/api/cards/<id>` mengisi `deleted_at = now()` tanpa menghapus record Card secara permanen. Card yang dihapus tidak dikembalikan oleh API aktif; CardAssignment dan Comment tetap tersimpan. Penghapusan Board atau Column tetap menggunakan cascade hard-delete sesuai §4.5. `completed_at` tidak diubah ketika Card di-soft-delete.

---

## 5. Float Order Strategy

### 5.1 Latar Belakang

Kolom dan card disimpan dengan field `order` bertipe `Float` di database. Strategi ini memungkinkan operasi reorder menggunakan satu UPDATE tunggal tanpa mengubah seluruh record dalam tabel.

Field database bernama `order`. Kata `position` **tidak digunakan** sebagai nama field database; kata tersebut hanya muncul pada URL endpoint `/position` untuk keperluan keterbacaan.

### 5.2 Operasi Dasar

**Tambah di akhir (append):**
```
item_terakhir.order = 2.0
new_order = 2.0 + 1.0 = 3.0
```

**Tambah di awal (prepend):**
```
item_pertama.order = 1.0
new_order = 1.0 / 2.0 = 0.5
```

**Sisipkan di antara dua item:**
```
predecessor.order = 1.0
successor.order   = 2.0
new_order = (1.0 + 2.0) / 2.0 = 1.5
```

**Pindahkan card ke kolom lain:**
1. Tentukan posisi target di kolom tujuan menggunakan rumus di atas.
2. Update `column_id` dan `order` card dalam satu UPDATE.
3. Query menggunakan `CardPositionSchema`: `column_id` (UUID valid) dan `order` (Float positif).

### 5.3 Contoh Numerik Lengkap

Situasi awal: tiga card di kolom A dengan `order` = 1.0, 2.0, 3.0.

| Operasi | Hasil |
|---|---|
| Pindahkan Card-X ke antara Card-1 dan Card-2 | `new_order = (1.0 + 2.0) / 2.0 = 1.5` |
| Pindahkan Card-X ke awal | `new_order = 1.0 / 2.0 = 0.5` |
| Pindahkan Card-X ke akhir | `new_order = 3.0 + 1.0 = 4.0` |
| Sisipkan lagi antara 1.0 dan 1.5 | `new_order = (1.0 + 1.5) / 2.0 = 1.25` |
| Sisipkan lagi antara 1.0 dan 1.25 | `new_order = (1.0 + 1.25) / 2.0 = 1.125` |

### 5.4 Rebalancing `[DECISION]`

Setelah banyak operasi midpoint, nilai Float dapat menjadi sangat berdekatan sehingga tidak ada representasi floating-point di antara dua nilai. Ketika kondisi ini terdeteksi (misalnya `abs(predecessor.order - successor.order) < threshold`), service layer menjalankan rebalancing:

1. Ambil semua item dalam kolom atau board, urutkan berdasarkan `order` yang ada.
2. Tetapkan ulang nilai `order` dengan interval tetap: `1.0, 2.0, 3.0, ...`
3. Lakukan dalam satu transaksi database.

### 5.5 Column Reorder

Endpoint `PATCH /api/boards/<id>/columns/reorder` menerima payload berupa daftar UUID kolom yang sudah diurutkan:

```json
{ "ordered_ids": ["uuid-1", "uuid-2", "uuid-3"] }
```

T050_DECISION_FULL_LIST
Request wajib memuat seluruh UUID Column yang saat ini berada pada Board terkait, masing-masing tepat satu kali. Daftar parsial, UUID duplikat, UUID tidak valid/tidak ditemukan, atau UUID milik Board lain ditolak dengan HTTP 422 (`Invalid column IDs`). Service membandingkan himpunan `ordered_ids` dengan seluruh ID Column pada Board. Setelah validasi berhasil, Column ke-i diberi Float `order = i + 1.0`. Strategi midpoint tidak digunakan pada kontrak full-list reorder.

### 5.6 Keamanan Transaksi

Semua operasi reorder dilakukan dalam satu database transaction. Jika terjadi kesalahan di tengah proses, seluruh operasi di-rollback. API hanya mengembalikan 200 setelah commit berhasil.

---

## 6. Desain API dan Kontrak

### 6.1 Endpoint Wajib `[REQUIRED]`

#### Autentikasi

**POST /api/auth/register**

| Atribut | Detail |
|---|---|
| Blueprint | `auth` |
| Auth | Tidak diperlukan |
| Request | `{"name": "string", "email": "string", "password": "string"}` |
| Success 201 | `{"data": {"id": 1, "name": "Joy", "email": "joy@example.com"}}` |
| Error 409 | `{"error": "Email already registered"}` |
| Error 422 | `{"error": "Validation failed: ..."}` |

**POST /api/auth/login**

| Atribut | Detail |
|---|---|
| Blueprint | `auth` |
| Caller | Client login form melalui typed `apiClient.ts` menggunakan `NEXT_PUBLIC_API_BASE_URL`; JWT disimpan dalam AuthContext `[REQUIRED]` |
| Auth | Tidak diperlukan |
| Request | `{"email": "string", "password": "string"}` |
| Success 200 | `{"data": {"access_token": "<jwt>"}}` |
| Error 401 | `{"error": "Invalid credentials"}` |

---

#### User Profile

**GET /api/users/me**

| Atribut | Detail |
|---|---|
| Blueprint | `users` |
| Auth | Bearer JWT |
| Success 200 | `{"data": {"id": 1, "name": "Joy", "email": "joy@example.com", "avatar_url": null}}` |
| Error 401 | `{"error": "Missing or invalid token"}` |

**PATCH /api/users/me**

| Atribut | Detail |
|---|---|
| Blueprint | `users` |
| Auth | Bearer JWT |
| Request | `{"name": "New Name"}` atau `{"email": "new@example.com"}` (password field diabaikan/ditolak) |
| Success 200 | `{"data": {"id": 1, "name": "New Name", "email": "joy@example.com"}}` |
| Error 422 | `{"error": "Invalid email format"}` |

---

#### Board Management

**POST /api/boards**

| Atribut | Detail |
|---|---|
| Blueprint | `boards` |
| Auth | Bearer JWT |
| Request | `{"name": "Sprint Board", "description": "optional"}` |
| Success 201 | `{"data": {"id": 1, "name": "Sprint Board", "description": null}}` |

**GET /api/boards**

| Atribut | Detail |
|---|---|
| Blueprint | `boards` |
| Auth | Bearer JWT |
| Success 200 | `{"data": [{"id": 1, "name": "Sprint Board"}]}` |

**GET /api/boards/<id>**

| Atribut | Detail |
|---|---|
| Blueprint | `boards` |
| Auth | Bearer JWT |
| Success 200 | `{"data": {"id": 1, "name": "Sprint Board", "columns": [{"id": "<uuid>", "name": "To Do", "order": 1.0, "cards": [...]}]}}` |
| Error 403 | `{"error": "Forbidden"}` |
| Error 404 | `{"error": "Board not found"}` |

**PATCH /api/boards/<id>**

| Atribut | Detail |
|---|---|
| Blueprint | `boards` |
| Auth | Bearer JWT (Admin only) |
| Request | `{"name": "Updated Name"}` |
| Success 200 | `{"data": {"id": 1, "name": "Updated Name"}}` |
| Error 403 | `{"error": "Forbidden"}` |

**DELETE /api/boards/<id>**

| Atribut | Detail |
|---|---|
| Blueprint | `boards` |
| Auth | Bearer JWT (Admin only) |
| Success 200 | `{"data": {"message": "Board deleted"}}` |
| Error 403 | `{"error": "Forbidden"}` |

---

#### Column Management

**POST /api/boards/<id>/columns**

| Atribut | Detail |
|---|---|
| Blueprint | `columns` |
| Auth | Bearer JWT (Board Member atau Board Administrator; wajib menjadi anggota board) |
| Error 403 | `{"error": "Forbidden"}` (bukan anggota board) [DECISION] |
| Request | `{"name": "To Do", "is_done": false}` |
| Success 201 | `{"data": {"id": "<uuid>", "name": "To Do", "order": 1.0, "board_id": 1, "is_done": false}}` |

**PATCH /api/columns/<id>**

| Atribut | Detail |
|---|---|
| Blueprint | `columns` |
| Auth | Bearer JWT (Board Member atau Board Administrator; wajib menjadi anggota board) |
| Error 403 | `{"error": "Forbidden"}` (bukan anggota board) [DECISION] |
| Request | `{"name": "In Progress", "is_done": true}` |
| Success 200 | `{"data": {"id": "<uuid>", "name": "In Progress", "is_done": true}}` |
| Perilaku | is_done default false. Jika berubah dari false menjadi true, backend mengisi completed_at dengan waktu UTC saat ini pada semua Card aktif di Column. Jika true menjadi false, completed_at dipertahankan. [DECISION] |

**DELETE /api/columns/<id>**

| Atribut | Detail |
|---|---|
| Blueprint | `columns` |
| Auth | Board Administrator; Board Member hanya jika Column kosong; wajib menjadi anggota board |
| Otorisasi | Board Member hanya dapat menghapus Column jika tidak ada record Card terkait, termasuk Card soft-deleted. Board Administrator dapat menghapus Column kosong maupun berisi Card. Penghapusan Column berisi Card menjalankan cascade sesuai §4.5. [DECISION] |
| Error 403 | `{"error": "Forbidden"}` (bukan anggota board) [DECISION] |
| Success 200 | `{"data": {"message": "Column deleted"}}` |

**PATCH /api/boards/<id>/columns/reorder**

| Atribut | Detail |
|---|---|
| Blueprint | `columns` |
| Auth | Bearer JWT (Board Member atau Board Administrator; wajib menjadi anggota board) |
| Error 403 | `{"error": "Forbidden"}` (bukan anggota board) [DECISION] |
| Request | `{"ordered_ids": ["uuid-1", "uuid-2", "uuid-3"]}` |
| Success 200 | `{"data": {"message": "Columns reordered"}}` |
| Error 422 | `{"error": "Invalid column IDs"}` |

---

#### Card Management

**POST /api/columns/<id>/cards**

| Atribut | Detail |
|---|---|
| Blueprint | `cards` |
| Auth | Bearer JWT (Board Member atau Board Administrator; wajib menjadi anggota board) |
| Error 403 | `{"error": "Forbidden"}` (bukan anggota board) [DECISION] |
| Request | `{"title": "Fix login bug", "description": "optional", "due_date": "2026-12-01T00:00:00", "label_color": "#FF5733"}`. completed_at tidak boleh dikirim oleh client. |
| Success 201 | `{"data": {"id": "<uuid>", "title": "Fix login bug", "order": 1.0, "created_at": "...", "updated_at": "...", "deleted_at": null, "completed_at": null}}` |
| Perilaku | Jika Card dibuat pada Column dengan is_done=true, backend mengisi completed_at dengan waktu UTC saat ini. Jika Column biasa, completed_at bernilai NULL. [DECISION] |

**PATCH /api/cards/<id>**

| Atribut | Detail |
|---|---|
| Blueprint | `cards` |
| Auth | Bearer JWT (Board Member atau Board Administrator; wajib menjadi anggota board) |
| Error 403 | `{"error": "Forbidden"}` (bukan anggota board) [DECISION] |
| Request | `{"title": "Updated title", "description": "..."}` |
| Success 200 | `{"data": {<card object dengan updated_at terbaru>}}` |

**DELETE /api/cards/<id>**

| Atribut | Detail |
|---|---|
| Blueprint | `cards` |
| Auth | Bearer JWT (Board Member atau Board Administrator; wajib menjadi anggota board) |
| Otorisasi | Board Member hanya boleh menghapus Card dengan created_by = current_user_id. Board Administrator boleh menghapus Card anggota lain. [DECISION] |
| Error 403 | `{"error": "Forbidden"}` (bukan anggota board atau bukan pemilik Card dan bukan Administrator) [DECISION] |
| Success 200 | `{"data": {"message": "Card deleted"}}` |
| Perilaku | Menetapkan `deleted_at = now()` (soft delete) |

**PATCH /api/cards/<id>/position `[REQUIRED]`**

| Atribut | Detail |
|---|---|
| Blueprint | `cards` |
| Auth | Bearer JWT (Board Member atau Board Administrator; wajib menjadi anggota board) |
| Request | `{"column_id": "<valid-uuid>", "order": 1.5}` |
| Validasi | `column_id`: UUID valid (Marshmallow `fields.UUID`); `order`: Float positif (`validate.Range(min=0, min_inclusive=False)`) |
| Success 200 | `{"data": {<card dengan column_id dan order terbaru>}}` |
| Error 422 | `{"error": "column_id must be a valid UUID"}` |
| Error 422 | `{"error": "order must be a positive number"}` |
| Error 403 | `{"error": "Forbidden — column belongs to different board"}` |
| Perilaku | Jika Card berpindah dari Column is_done=false ke is_done=true, backend memperbarui completed_at dengan waktu UTC saat ini. Jika keluar dari Column selesai, completed_at dipertahankan. Card hanya dihitung selesai jika Column saat ini is_done=true. [DECISION] |

---

#### Comments

**POST /api/cards/<id>/comments**

| Atribut | Detail |
|---|---|
| Blueprint | `comments` |
| Auth | Bearer JWT |
| Request | `{"body": "Looks good!"}` |
| Success 201 | `{"data": {"id": 1, "body": "Looks good!", "user_id": 1, "created_at": "..."}}` |
| Error 400 | `{"error": "Comment body is required"}` (body kosong/tidak ada) |
| Error 401 | `{"error": "Missing or invalid token"}` |
| Error 403 | `{"error": "Forbidden"}` (bukan anggota board) |

**PATCH /api/comments/<id>**

| Atribut | Detail |
|---|---|
| Blueprint | `comments` |
| Auth | Bearer JWT (owner only) |
| Request | `{"body": "Updated comment"}` |
| Success 200 | `{"data": {<comment object>}}` |
| Error 403 | `{"error": "Forbidden"}` |

**DELETE /api/comments/<id>**

| Atribut | Detail |
|---|---|
| Blueprint | `comments` |
| Auth | Bearer JWT (owner only) |
| Success 200 | `{"data": {"message": "Comment deleted"}}` |
| Error 403 | `{"error": "Forbidden"}` |

**GET /api/cards/<id>/comments**

| Atribut | Detail |
|---|---|
| Blueprint | `comments` |
| Auth | Bearer JWT |
| Success 200 | `{"data": [{"id": 1, "body": "...", "user_id": 1, "created_at": "..."}]}` |

---

#### Notifications

**GET /api/notifications?page=1&per_page=20**

| Atribut | Detail |
|---|---|
| Blueprint | `notifications` |
| Auth | Bearer JWT |
| Query Params | `page` (default 1), `per_page` (default 20) `[DECISION]` |
| Success 200 | `{"data": {"items": [...], "page": 1, "per_page": 20, "total": 42}}` |
| Error 422 | `{"error": "Invalid pagination parameters"}` |

**PATCH /api/notifications/<id>/read**

| Atribut | Detail |
|---|---|
| Blueprint | `notifications` |
| Auth | Bearer JWT |
| Success 200 | `{"data": {"id": 1, "is_read": true}}` |
| Error 403 | `{"error": "Forbidden"}` (notifikasi milik pengguna lain) |

---

#### Analytics

**GET /api/boards/<id>/analytics**

| Atribut | Detail |
|---|---|
| Blueprint | `analytics` |
| Auth | Bearer JWT (Board Administrator only) |
| Success 200 | `{"data": {"cards_per_column": [{"column_id": "<uuid>", "column_name": "To Do", "count": 5}], "completed_this_week": 2, "member_activity": [{"user_id": 1, "name": "Alya", "active_assigned_cards": 3, "cards_created": 4, "comments_created": 5}]}}` |
| Catatan | completed_this_week berupa integer; member_activity berupa daftar seluruh anggota board, termasuk anggota dengan nilai aktivitas nol. [DECISION] |
| Error 403 | `{"error": "Forbidden"}` |

---

#### My Tasks

**GET /api/cards?assignee=me**

| Atribut | Detail |
|---|---|
| Blueprint | `cards` |
| Auth | Bearer JWT |
| Success 200 | `{"data": [{"id": "<uuid>", "title": "Fix bug", "board_id": 1, "board_name": "Sprint", "column_id": "<uuid>", "column_name": "To Do", "order": 1.0}]}` |

---

#### Health Check

**GET /api/health**

| Atribut | Detail |
|---|---|
| Blueprint | Application-level (bukan Blueprint ke-9) |
| Auth | Tidak diperlukan |
| Success 200 | `{"data": {"status": "ok"}}` |

---

### 6.2 Endpoint Implementasi Tambahan `[DECISION]`

#### Board Membership

**POST /api/boards/<id>/members**

| Atribut | Detail |
|---|---|
| Auth | Bearer JWT (Board Administrator) |
| Request | `{"email": "user@example.com"}` |
| Success 201 | `{"data": {"user_id": 2, "role": "member", "joined_at": "..."}}` |
| Error 404 | `{"error": "User not found"}` |
| Error 403 | `{"error": "Forbidden"}` |

**PATCH /api/boards/<id>/members/<user_id>**

| Atribut | Detail |
|---|---|
| Auth | Bearer JWT (Board Administrator) |
| Request | `{"role": "administrator"}` |
| Success 200 | `{"data": {"user_id": 2, "role": "administrator"}}` |

**DELETE /api/boards/<id>/members/<user_id>**

| Atribut | Detail |
|---|---|
| Auth | Bearer JWT (Board Administrator) |
| Success 200 | `{"data": {"message": "Member removed"}}` |

---

#### Card Assignment

**POST /api/cards/<id>/assignees**

| Atribut | Detail |
|---|---|
| Auth | Bearer JWT |
| Request | `{"user_id": 2}` |
| Success 201 | `{"data": {"card_id": "<uuid>", "user_id": 2, "assigned_at": "..."}}` |
| Error 400 | `{"error": "User is not a board member"}` |
| Error 409 | `{"error": "User already assigned to this card"}` |

**DELETE /api/cards/<id>/assignees/<user_id>**

| Atribut | Detail |
|---|---|
| Auth | Bearer JWT |
| Success 200 | `{"data": {"message": "Assignment removed"}}` |
| Error 404 | `{"error": "Assignment not found"}` |

---

#### Card Search

**GET /api/boards/<id>/cards/search?q=<query>**

| Atribut | Detail |
|---|---|
| Blueprint | `cards` |
| Auth | Bearer JWT |
| Query | `q` (required, non-empty) |
| Success 200 | `{"data": [{"id": "<uuid>", "title": "Fix bug", "column_id": "<uuid>", "column_name": "To Do"}]}` |
| Error 400 | `{"error": "Query parameter q is required"}` |

---

#### Notifikasi Mark-All-Read `[DECISION — opsional]`

**PATCH /api/notifications/read-all**

| Atribut | Detail |
|---|---|
| Blueprint | `notifications` |
| Auth | Bearer JWT |
| Success 200 | `{"data": {"message": "All notifications marked as read"}}` |

---

## 7. Desain Autentikasi dan Otorisasi

### 7.1 Registrasi Pengguna

1. `POST /api/auth/register` menerima `name`, `email`, `password`.
2. `AuthSchema` (Marshmallow) memvalidasi format email, panjang password, dan kelengkapan field.
3. `auth/service.py` memeriksa apakah email sudah terdaftar (query ke `users.email`).
4. Password di-hash menggunakan `bcrypt.generate_password_hash()`. `[DECISION]`
5. Record User baru dibuat dan di-commit ke database.
6. Response 201 mengembalikan data user tanpa password field.

### 7.2 Login dan JWT

1. `POST /api/auth/login` menerima `email` dan `password` dari Client Component melalui `apiClient.ts`.
2. `auth/service.py` menemukan user berdasarkan email dan memverifikasi password menggunakan bcrypt.
3. Flask-JWT-Extended membuat access token melalui `create_access_token(identity=user.id)`.
4. Masa berlaku token dikonfigurasi melalui `JWT_ACCESS_TOKEN_EXPIRES`. `[DECISION]`
5. Flask mengembalikan response JSON `{"data": {"access_token": "<jwt>"}}` kepada Client Component sesuai assignment brief.
6. Client Component menyimpan access token pada AuthContext. Token hanya berada dalam memory state; tidak menggunakan localStorage atau sessionStorage.
7. Client Component mengirim token ke Next.js `POST /api/session` untuk membuat salinan cookie HttpOnly setelah token diverifikasi server-side melalui `GET /api/users/me`.
8. Server Components menggunakan salinan token pada cookie `rt_session`; Client Components tetap menggunakan token dari AuthContext.
9. Tidak ada refresh token. Jika JWT kedaluwarsa, pengguna harus login kembali. `[DECISION]`
10. Logout dilakukan dengan membersihkan AuthContext dan menghapus cookie melalui Next.js Route Handler. Tidak ada backend logout endpoint.

### 7.3 Proteksi Endpoint

Semua endpoint terlindungi menggunakan decorator `@jwt_required()` dari Flask-JWT-Extended. Request tanpa token yang valid ditolak dengan HTTP 401.

### 7.4 Otorisasi Board

Setiap request ke resource Board diperiksa di service layer menggunakan JWT dan BoardMembership.

Langkah pemeriksaan:
1. Ambil `user_id` dari JWT melalui `get_jwt_identity()`.
2. Cari BoardMembership berdasarkan pasangan `(board_id, user_id)`.
3. Jika membership tidak ditemukan, tolak request dengan HTTP 403.
4. Pastikan Column atau Card yang diakses benar-benar berada pada Board yang diminta untuk mencegah insecure direct object reference (IDOR).
5. Periksa role dan kepemilikan resource sesuai matriks berikut.

| Operasi | Board Member | Board Administrator |
|---|---|---|
| Membuat Column | Diizinkan | Diizinkan |
| Memperbarui Column | Diizinkan | Diizinkan |
| Menghapus Column kosong | Diizinkan | Diizinkan |
| Reorder Column | Diizinkan | Diizinkan |
| Membuat Card | Diizinkan | Diizinkan |
| Memperbarui Card | Diizinkan | Diizinkan |
| Memindahkan Card | Diizinkan | Diizinkan |
| Menghapus Card sendiri | Diizinkan | Diizinkan |
| Menghapus Card anggota lain | 403 | Diizinkan |
| Mengelola CardAssignment | Diizinkan | Diizinkan |
| Mengubah atau menghapus Board | 403 | Diizinkan |
| Menghapus Column berisi Card | 403 | Diizinkan |
| Mengelola membership | 403 | Diizinkan |
| Mengakses Analytics | 403 | Diizinkan |

Keputusan tambahan:
- Board Member hanya boleh menghapus Column apabila tidak ada record Card terkait, termasuk Card soft-deleted. Board Administrator boleh menghapus Column yang memiliki Card; cascade hard-delete berlaku sesuai §4.5. [DECISION]
- Board Member dapat melakukan CRUD dan reorder Column selama merupakan anggota Board.
- Board Member dapat membuat, memperbarui, dan memindahkan Card pada Board tempat ia menjadi anggota.
- Board Member hanya dapat menghapus Card yang `created_by`-nya sama dengan ID pengguna saat ini.
- Board Administrator dapat menghapus Card milik anggota lain dalam Board yang dikelolanya.
- Jika `created_by` bernilai NULL akibat penghapusan User pembuat, Card hanya dapat dihapus oleh Board Administrator.
- Assignment hanya boleh diberikan kepada User yang merupakan anggota Board yang sama. Aturan HTTP 400 untuk non-member dan HTTP 409 untuk duplikasi tetap berlaku.
- Penghapusan atau perubahan Board dan pengelolaan membership hanya untuk Board Administrator.
- Operasi Board harus dilakukan dalam batas Board yang benar. ID resource dari Board lain tidak boleh digunakan untuk melewati pemeriksaan membership.

Semua ketentuan tambahan dalam matriks ini merupakan `[DECISION]`, bukan requirement wajib yang dinyatakan eksplisit oleh assignment.
### 7.5 Otorisasi Komentar

Edit (`PATCH`) dan delete (`DELETE`) komentar hanya diizinkan untuk pemilik komentar (`comment.user_id == current_user_id`). Administrator board tidak mendapatkan hak tambahan untuk operasi ini. Pelanggaran menghasilkan HTTP 403.

### 7.6 Integrasi Autentikasi Frontend `[DECISION — OQ-09]`

OQ-09 diselesaikan dengan pendekatan **JWT AuthContext + HttpOnly session cookie untuk SSR**. Keputusan ini mempertahankan kontrak eksplisit assignment brief: login menghasilkan JWT yang disimpan dalam AuthContext, Client Components menggunakan NEXT_PUBLIC_API_BASE_URL, dan Server Components menggunakan API_BASE_URL. `[REQUIRED]`

**Next.js Route Handlers untuk salinan session server-side:**

| Route Handler | Fungsi |
|---|---|
| `POST /api/session` | Request JSON `{"access_token":"<jwt>"}`. Memvalidasi token melalui Flask `GET /api/users/me`, menetapkan cookie HttpOnly `rt_session`, dan mengembalikan profil aman tanpa password atau access token. Request wajib memeriksa Origin. |
| `GET /api/session` | Membaca cookie `rt_session`, memvalidasi token melalui Flask `GET /api/users/me`, lalu mengembalikan profil dan access token agar AuthProvider dapat memulihkan AuthContext setelah refresh. Response menggunakan Cache-Control no-store. Jika token tidak valid/kedaluwarsa, cookie dihapus dan response 401 diberikan. |
| `POST /api/session/logout` | Memeriksa Origin, menghapus cookie `rt_session`, dan mengembalikan response logout. Tidak memanggil backend logout. |

**Cookie session `rt_session`:**

- `HttpOnly=true` agar JavaScript tidak dapat membaca salinan token yang digunakan Server Components.
- `Secure=true` pada production; dapat false pada development lokal.
- `SameSite=Lax`, `Path=/`, dan tidak menetapkan `Domain` sehingga cookie bersifat host-only.
- `Max-Age` disamakan dengan `JWT_ACCESS_TOKEN_EXPIRES` pada Flask.
- Cookie merupakan salinan token untuk SSR/session bootstrap; token utama untuk Client Components tetap berasal dari AuthContext sesuai brief.
- Karena `GET /api/session` mengembalikan `access_token` kepada AuthProvider untuk memulihkan AuthContext, atribut HttpOnly hanya mencegah pembacaan cookie secara langsung melalui JavaScript; atribut ini tidak mencegah script/XSS pada origin yang sama membaca token dari response session atau AuthContext. Cookie mirror tidak boleh diklaim sebagai proteksi XSS untuk JWT.

**AuthContext dan session bootstrap:**

1. AuthContext menyimpan `accessToken`, `user`, `isAuthenticated`, dan `isLoading`.
2. Setelah login `POST /api/auth/login` berhasil, Client Component menyimpan JWT pada AuthContext.
3. Client Component memanggil `POST /api/session` untuk membuat salinan cookie HttpOnly setelah validasi token server-side.
4. Setelah page refresh, AuthProvider memanggil `GET /api/session` dan memulihkan `accessToken` serta profil ke AuthContext.
5. Token tidak disimpan dalam localStorage atau sessionStorage.
6. Jika token kedaluwarsa, API mengembalikan 401; AuthContext dibersihkan dan cookie sesi dihapus.

**Alur Client Components:**

- Login memanggil Flask `POST /api/auth/login` melalui `apiClient.ts`.
- Registrasi memanggil Flask `POST /api/auth/register` melalui `apiClient.ts` tanpa token.
- Request terautentikasi menggunakan `NEXT_PUBLIC_API_BASE_URL` dan header `Authorization: Bearer <accessToken>` yang berasal dari AuthContext.
- Request browser dikirim langsung ke Flask; tidak menggunakan catch-all proxy Next.js.

**Alur Server Components:**

- Server Components membaca cookie `rt_session` menggunakan `cookies()` dari `next/headers`.
- `serverApiClient.ts` menggunakan `import "server-only"` dan `API_BASE_URL` privat.
- `serverApiClient.ts` menambahkan `Authorization: Bearer <token>` hanya pada request server-to-server.
- Response yang bergantung pada pengguna menggunakan `cache: no-store`.

**CORS dan proteksi session:**

- Flask mengizinkan origin frontend yang ditentukan oleh `FRONTEND_URL`/konfigurasi CORS.
- CORS mengizinkan header `Authorization` dan `Content-Type` serta method API yang diperlukan.
- Request API browser menggunakan Bearer token, bukan cookie untuk autentikasi Flask; `credentials: include` tidak diperlukan.
- Route Handler `POST /api/session` dan `POST /api/session/logout` memeriksa Origin yang sesuai dengan `APP_ORIGIN`.
- Cookie SameSite=Lax menjadi lapisan mitigasi CSRF tambahan untuk route session.
- Endpoint Flask yang dilindungi tetap menggunakan `@jwt_required()` dan menolak token tidak valid dengan HTTP 401.

**Logout:**

`POST /api/session/logout` menghapus cookie dengan atribut Path yang sama dan Max-Age=0. AuthContext juga dibersihkan. Tidak ada backend endpoint logout. `[DECISION]`

**Catatan arsitektur:** Route Handler session hanya mengelola cookie untuk kebutuhan Server Components. Client Components tetap menggunakan typed `apiClient.ts` dan base URL publik yang ditentukan assignment brief. Backend tetap memiliki tepat delapan Blueprint.

## 8. Arsitektur Frontend

### 8.1 Teknologi Frontend

| Teknologi | Peran |
|---|---|
| Next.js (App Router) | Framework React dengan Server dan Client Components |
| React | Library UI |
| TypeScript | Type safety untuk seluruh codebase |
| Tailwind CSS | Utility-first CSS framework |
| react-hot-toast | Notifikasi toast untuk error dan sukses |
| Playwright | End-to-end testing |

### 8.2 Struktur Direktori Frontend

```text
frontend/
└── src/
    ├── app/
    │   ├── page.tsx                    ← / — Server Component (board list)
    │   ├── layout.tsx                  ← Root layout (AuthProvider wrapper)
    │   ├── api/     │   │   └── session/     │   │       ├── route.ts     │   │       └── logout/     │   │           └── route.ts
    │   ├── register/
    │   │   └── page.tsx                ← /register — Client Component
    │   ├── login/
    │   │   └── page.tsx                ← /login — Client Component
    │   ├── boards/
    │   │   └── [id]/
    │   │       └── page.tsx            ← /boards/[id] — Server Component
    │   ├── my-tasks/
    │   │   └── page.tsx                ← /my-tasks
    │   └── profile/
    │       └── page.tsx                ← /profile
    ├── components/
    │   ├── shared/
    │   │   ├── BaseButton.tsx           ← [REQUIRED]
    │   │   ├── BaseBadge.tsx            ← [REQUIRED]
    │   │   └── BaseModal.tsx            ← [REQUIRED] — shell modal, host CommentList
    │   ├── cards/
    │   │   └── CardDetailModal.tsx      ← [REQUIRED] "use client" Client Component
    │   ├── comments/
    │   │   └── CommentList.tsx          ← [REQUIRED] di dalam BaseModal
    │   └── notifications/
    │       └── NotificationBell.tsx     ← [REQUIRED] menampilkan unread count
    ├── hooks/
    │   ├── useDragAndDrop.ts            ← [REQUIRED] HTML5 DnD, optimistic, rollback
    │   ├── useNotifications.ts          ← [REQUIRED] 30-detik polling
    │   └── useErrorHandler.ts           ← [REQUIRED] error → react-hot-toast
    ├── context/
    │   └── AuthContext.tsx              ← accessToken + user/profile auth state in memory
    └── lib/
        ├── apiClient.ts                 ← Client fetch wrapper using NEXT_PUBLIC_API_BASE_URL + AuthContext Bearer token
        └── serverApiClient.ts            ← Server-only fetch helper using private API_BASE_URL
```

### 8.3 Halaman dan Tipe Komponen

| Route | Tipe | Data Fetching | Deskripsi |
|---|---|---|---|
| `/register` | Client Component | `POST /api/auth/register` | Form registrasi, menggunakan typed `apiClient.ts` dan `NEXT_PUBLIC_API_BASE_URL` |
| `/login` | Client Component | `POST /api/auth/login` | Form login, menyimpan JWT ke AuthContext dan menyinkronkan cookie SSR melalui `POST /api/session` |
| `/` | **Server Component** `[REQUIRED]` | `GET /api/boards` | Daftar board pengguna |
| `/boards/[id]` | **Server Component** `[REQUIRED]` | `GET /api/boards/<id>` | Board detail + kolom + card (nested) |
| `/my-tasks` | Server atau Client | `GET /api/cards?assignee=me` | Daftar card yang ditugaskan, dikelompokkan per board |
| `/profile` | Client Component | `GET/PATCH /api/users/me` | Profil pengguna, form update nama dan email melalui typed `apiClient.ts` |

### 8.4 Komponen Wajib

**BaseButton** `[REQUIRED]`
- Props: `variant` (primary, secondary, destructive), `onClick`, `disabled`, `children`.
- Digunakan di seluruh form dan action buttons.

**BaseBadge** `[REQUIRED]`
- Props: `color`, `label`.
- Digunakan untuk menampilkan label card atau status notifikasi.

**BaseModal** `[REQUIRED]`
- Props: `isOpen`, `onClose`, `title`, `children`.
- Reusable modal shell; me-render `CommentList` di dalamnya ketika dipanggil dari `CardDetailModal`.

**CardDetailModal** `[REQUIRED]` — `"use client"`
- Menerima data card dari state komponen parent (dipilih dari nested board response `GET /api/boards/<id>`).
- Memuat komentar secara terpisah via `GET /api/cards/<id>/comments`.
- Me-render `BaseModal` yang di dalamnya terdapat `CommentList`.
- Mengirim `PATCH /api/cards/<id>` untuk update card.
- Memanggil assignment endpoints `[DECISION]`.

**CommentList** `[REQUIRED]`
- Di-render di dalam `BaseModal` via `CardDetailModal`.
- Menampilkan daftar komentar dalam urutan ascending `created_at`.
- Mengelola tambah, edit, dan hapus komentar.

**NotificationBell** `[REQUIRED]`
- Mengonsumsi data dari `useNotifications`.
- Menampilkan badge dengan unread count.
- Memanggil `PATCH /api/notifications/<id>/read` ketika notifikasi diklik.

### 8.5 Custom Hooks

**useDragAndDrop** `[REQUIRED]`
- Menggunakan native HTML5 Drag and Drop API.
- Menyimpan state board sebelum drag dimulai (snapshot).
- Setelah drop: **optimistic update** — perbarui state UI langsung tanpa menunggu API.
- Kirim `PATCH /api/cards/<id>/position` dengan `column_id` dan `order` baru.
- Jika API gagal: **rollback** ke snapshot sebelum drag.

```typescript
// Alur useDragAndDrop
onDragStart: snapshot = [...currentBoardState]
onDrop:
  1. newState = computeNewState(source, destination)
  2. setState(newState)              // optimistic
  3. result = await apiClient.patch('/api/cards/<id>/position', {...})
  4. if (!result.ok) setState(snapshot)  // rollback
```

**useNotifications** `[REQUIRED]`
- Memanggil `GET /api/notifications?page=1&per_page=20` saat mount.
- Mengulangi polling setiap 30 detik menggunakan `setInterval`.
- Cleanup `clearInterval` saat unmount atau logout.
- Mengembalikan `{ notifications, unreadCount, markAsRead }`.

```typescript
// Pola polling
useEffect(() => {
  fetchNotifications()
  const interval = setInterval(fetchNotifications, 30_000)
  return () => clearInterval(interval)  // cleanup
}, [isAuthenticated])
```

**useErrorHandler** `[REQUIRED]`
- Menerima error dari `apiClient.ts` (typed `ApiError`).
- Menampilkan pesan error menggunakan `react-hot-toast`.
- Menangani kasus 401 (redirect ke login), 403 (tampilkan pesan forbidden), dan error lainnya.

### 8.6 API Client dan Server API Client

**Client Components — `apiClient.ts`:**

- Menggunakan `NEXT_PUBLIC_API_BASE_URL` untuk URL Flask dari browser.
- `apiClient.ts` menyediakan shared typed fetch wrapper dan seluruh request API dari komponen menggunakannya; tidak ada raw fetch tersebar dengan inline types.
- Fungsi request menerima access token dari AuthContext dan menambahkan `Authorization: Bearer <token>` jika tersedia.
- Request register dan login tidak memerlukan Bearer token.
- Browser mengirim request langsung ke Flask; tidak menggunakan Next.js backend proxy.
- URL publik hanya berisi base URL backend, bukan secret atau kredensial.

Contoh pola konseptual:

```typescript
const CLIENT_API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL!;

async function apiFetch<T>(path: string, accessToken?: string, options?: RequestInit): Promise<T> {
  const headers = new Headers(options?.headers);
  headers.set("Content-Type", "application/json");
  if (accessToken) headers.set("Authorization", `Bearer ${accessToken}`);
  const response = await fetch(`${CLIENT_API_BASE}${path}`, { ...options, headers });
  const body = await response.json();
  if (!response.ok) throw new ApiError(response.status, body.error);
  return body.data as T;
}
```

**Server Components — `serverApiClient.ts`:**

- `serverApiClient.ts` adalah adapter server-only yang memakai `import "server-only"` dan shared typed wrapper dari `apiClient.ts`.
- Membaca cookie `rt_session` melalui `cookies()` dari `next/headers`.
- Menggunakan `API_BASE_URL` privat untuk request langsung ke Flask; dengan demikian kontrak apiClient menggunakan API_BASE_URL untuk Server Components tetap terpenuhi.
- Menambahkan `Authorization: Bearer <token>` pada request server-to-server.
- Menggunakan `cache: "no-store"` untuk response yang bergantung pada sesi pengguna.
- Tidak boleh diimpor oleh Client Components.

**Next.js session Route Handlers:**

- `POST /api/session` memvalidasi token ke Flask dan menetapkan cookie HttpOnly untuk Server Components.
- `GET /api/session` memvalidasi cookie dan mengembalikan profil serta access token untuk AuthContext bootstrap.
- `POST /api/session/logout` menghapus cookie; AuthContext dibersihkan oleh frontend.
- Tidak ada catch-all proxy Next.js; API Client Components memanggil Flask secara langsung.

**Environment variable frontend:**

- `NEXT_PUBLIC_API_BASE_URL` digunakan Client Components dan berisi base URL publik Flask.
- `API_BASE_URL` digunakan oleh shared typed API client melalui `serverApiClient.ts` untuk Server Components dan Route Handlers.
- `APP_ORIGIN` menentukan origin frontend yang diizinkan pada Route Handler session.
- `SESSION_COOKIE_MAX_AGE` harus sama dengan `JWT_ACCESS_TOKEN_EXPIRES` di backend.
- `NEXT_PUBLIC_API_BASE_URL` tidak boleh berisi secret; hanya URL API.

### 8.7 Pencarian Card dengan Debounce

Komponen pencarian di `/boards/[id]` menerapkan debounce 300 ms `[REQUIRED]` sebelum mengirim request ke `GET /api/boards/<id>/cards/search?q=<query>`.

```typescript
// Pola debounce
const [query, setQuery] = useState('')
useEffect(() => {
  if (!query) return
  const timer = setTimeout(() => {
    apiClient.get(`/api/boards/${id}/cards/search?q=${encodeURIComponent(query)}`)
  }, 300)
  return () => clearTimeout(timer)
}, [query])
```

---

## 9. Desain Notifikasi

### 9.1 Pengambilan Notifikasi (Paginated)

Endpoint `GET /api/notifications?page=<p>&per_page=<n>` mengembalikan:

```json
{
  "data": {
    "items": [
      {
        "id": 1,
        "event_type": "card_assigned",
        "card_id": "<uuid>",
        "actor_id": 2,
        "is_read": false,
        "created_at": "2026-11-28T10:00:00"
      }
    ],
    "page": 1,
    "per_page": 20,
    "total": 42
  }
}
```

Service layer di `notifications/service.py` memfilter berdasarkan `recipient_id = current_user_id` dan mengurutkan berdasarkan `created_at DESC`.

### 9.2 Mark as Read

`PATCH /api/notifications/<id>/read` menetapkan `is_read = true` pada record notifikasi yang dimaksud. Service layer memverifikasi bahwa `notification.recipient_id == current_user_id` sebelum melakukan update; jika bukan milik pengguna tersebut, kembalikan HTTP 403.

### 9.3 Unread Count

`useNotifications` menghitung `unreadCount` dari response:
```typescript
const unreadCount = notifications.filter(n => !n.is_read).length
```

Nilai ini diteruskan ke `NotificationBell` untuk ditampilkan sebagai badge.

### 9.4 Polling 30 Detik `[REQUIRED]`

`useNotifications` menggunakan `setInterval` dengan cleanup yang tepat. Polling **tidak** menggunakan `waitForTimeout` di test suite.

### 9.5 Pembuatan Notifikasi — Service Layer `[DECISION]`

Dua trigger yang diimplementasikan:

**Trigger 1 — card_assigned:**
Dipanggil dari `cards/service.py` setelah `CardAssignment` berhasil dibuat.

```python
# Di cards/service.py setelah insert CardAssignment
def create_assignment(card_id, user_id, actor_id):
    assignment = CardAssignment(card_id=card_id, user_id=user_id)
    db.session.add(assignment)
    # [DECISION] Buat notifikasi
    if actor_id != user_id:
        notification = Notification(
            recipient_id=user_id,
            actor_id=actor_id,
            card_id=card_id,
            event_type='card_assigned',
            is_read=False
        )
        db.session.add(notification)
    db.session.commit()
```

**Trigger 2 — comment_added:**
Dipanggil dari `comments/service.py` setelah Comment berhasil dibuat. Notifikasi dikirim kepada seluruh assignee Card, kecuali pembuat komentar. Pengguna yang bukan assignee tidak menerima notifikasi event ini.

```python
# Di comments/service.py setelah insert Comment
def create_comment(card_id, user_id, body):
    comment = Comment(card_id=card_id, user_id=user_id, body=body)
    db.session.add(comment)
    # [DECISION] Buat notifikasi untuk assignees
    assignees = CardAssignment.query.filter_by(card_id=card_id).all()
    for a in assignees:
        if a.user_id != user_id:  # jangan notifikasi pembuat komentar
            db.session.add(Notification(
                recipient_id=a.user_id,
                actor_id=user_id,
                card_id=card_id,
                event_type='comment_added',
                is_read=False
            ))
    db.session.commit()
```

Pembuatan notifikasi dilakukan dalam transaksi yang sama dengan operasi utama. Jika notifikasi gagal dibuat, seluruh transaksi di-rollback.

> Event lain di luar `card_assigned` dan `comment_added` tidak menghasilkan notifikasi pada MVP. Ini mencakup pembuatan, perubahan, pemindahan, dan penghapusan Card; pengubahan dan penghapusan Comment; perubahan Column; serta perubahan membership. `[DECISION]`

---

## 10. Desain Analytics

### 10.1 Endpoint

`GET /api/boards/<id>/analytics` — hanya dapat diakses oleh Board Administrator.

### 10.2 Response Structure

Contoh response analytics. Nilai berikut hanya ilustrasi:

```json
{
  "data": {
    "cards_per_column": [
      { "column_id": "<uuid>", "column_name": "To Do", "count": 5 },
      { "column_id": "<uuid>", "column_name": "Done", "count": 3 }
    ],
    "completed_this_week": 2,
    "member_activity": [
      {
        "user_id": 1,
        "name": "Alya",
        "active_assigned_cards": 3,
        "cards_created": 4,
        "comments_created": 5
      },
      {
        "user_id": 2,
        "name": "Budi",
        "active_assigned_cards": 0,
        "cards_created": 0,
        "comments_created": 0
      }
    ]
  }
}
```

`completed_this_week` selalu berupa integer. `member_activity` selalu berupa array dan mencakup seluruh anggota board, termasuk anggota tanpa aktivitas. Jika board belum memiliki anggota, array bernilai kosong. `[DECISION]`
### 10.3 Cards Per Column `[REQUIRED]`

Dihitung menggunakan SQLAlchemy join antara `Column` dan `Card` dengan filter `deleted_at IS NULL`:

```python
# Di analytics/service.py
from sqlalchemy import func

results = (
    db.session.query(Column.id, Column.name, func.count(Card.id))
    .outerjoin(Card, (Card.column_id == Column.id) & (Card.deleted_at == None))
    .filter(Column.board_id == board_id)
    .group_by(Column.id, Column.name)
    .all()
)
```

### 10.4 Completed This Week `[DECISION]`

Definisi penyelesaian menggunakan `Column.is_done` dan `Card.completed_at`.

Aturan:
1. `Column.is_done` adalah penanda bahwa seluruh Card yang berada pada Column tersebut berstatus selesai.
2. `Card.completed_at` menggunakan `db.DateTime(timezone=True)` dan dikelola sepenuhnya oleh backend.
3. Saat Card dibuat pada Column dengan `is_done=true`, backend mengisi `completed_at` menggunakan waktu UTC saat ini.
4. Saat Card dipindahkan dari Column biasa ke Column selesai, backend memperbarui `completed_at` dengan waktu UTC saat ini.
5. Saat Card dipindahkan keluar dari Column selesai, `completed_at` tetap dipertahankan sebagai waktu penyelesaian terakhir.
6. Jika Card yang pernah selesai dipindahkan kembali ke Column selesai setelah berada di Column biasa, `completed_at` diperbarui ke waktu UTC terbaru.
7. Saat `Column.is_done` diubah dari false menjadi true, backend mengisi `completed_at` untuk seluruh Card aktif di Column tersebut dengan waktu UTC saat perubahan. Saat diubah dari true menjadi false, timestamp dipertahankan.

`completed_this_week` menghitung jumlah Card yang memenuhi semua kondisi:
- `Card.deleted_at IS NULL`.
- Column tempat Card berada saat ini memiliki `is_done = true`.
- `Card.completed_at` berada pada minggu ISO berjalan.

Minggu ISO dimulai Senin pukul 00:00 UTC. Batas awal bersifat inklusif dan batas akhir Senin berikutnya pukul 00:00 UTC bersifat eksklusif. Nilai response berupa integer, termasuk nol. `[DECISION]`

Jangan menggunakan `Card.updated_at` sebagai satu-satunya penanda penyelesaian karena perubahan judul atau deskripsi juga memperbarui timestamp tersebut.

Contoh implementasi di `analytics/service.py`:

```python
from datetime import datetime, timedelta, timezone
from sqlalchemy import func

now_utc = datetime.now(timezone.utc)

week_start = now_utc.replace(
    hour=0,
    minute=0,
    second=0,
    microsecond=0,
)
week_start -= timedelta(days=week_start.weekday())
week_end = week_start + timedelta(days=7)

completed_this_week = (
    db.session.query(func.count(Card.id))
    .join(Column, Column.id == Card.column_id)
    .filter(
        Column.board_id == board_id,
        Column.is_done.is_(True),
        Card.deleted_at.is_(None),
        Card.completed_at >= week_start,
        Card.completed_at < week_end,
    )
    .scalar()
    or 0
)
```

Perhitungan ini menggunakan waktu UTC dan hanya menghitung Card yang saat ini berada pada Column selesai. Card yang sudah dibuka kembali tidak dihitung, meskipun `completed_at` historisnya tetap tersimpan.
### 10.5 Member Activity `[DECISION]`

`member_activity` merupakan ringkasan aktivitas setiap anggota board. Setiap anggota memiliki field:

| Field | Definisi |
|---|---|
| `user_id` | ID pengguna |
| `name` | Nama pengguna |
| `active_assigned_cards` | Jumlah Card aktif yang ditugaskan kepada anggota pada board |
| `cards_created` | Jumlah Card aktif pada board yang dibuat oleh anggota |
| `comments_created` | Jumlah komentar anggota pada Card aktif di board |

Ketentuan:
1. Semua anggota yang tercatat pada `BoardMembership` harus ditampilkan, termasuk anggota tanpa aktivitas.
2. Nilai metrik anggota tanpa aktivitas adalah nol.
3. Card aktif wajib memenuhi `Card.deleted_at IS NULL`.
4. Perhitungan jumlah Card menggunakan distinct ID untuk mencegah penghitungan ganda.
5. `comments_created` hanya menghitung komentar pada Card aktif dalam board yang sedang dianalisis.
6. Seluruh perhitungan dilakukan di SQLAlchemy service layer. `[DECISION]`

Contoh implementasi agregasi terpisah di `analytics/service.py`:

```python
from sqlalchemy import func

assigned_counts = (
    db.session.query(
        CardAssignment.user_id.label("user_id"),
        func.count(
            func.distinct(CardAssignment.card_id)
        ).label("active_assigned_cards"),
    )
    .join(Card, Card.id == CardAssignment.card_id)
    .join(Column, Column.id == Card.column_id)
    .filter(
        Column.board_id == board_id,
        Card.deleted_at.is_(None),
    )
    .group_by(CardAssignment.user_id)
    .subquery()
)

created_counts = (
    db.session.query(
        Card.created_by.label("user_id"),
        func.count(
            func.distinct(Card.id)
        ).label("cards_created"),
    )
    .join(Column, Column.id == Card.column_id)
    .filter(
        Column.board_id == board_id,
        Card.deleted_at.is_(None),
        Card.created_by.isnot(None),
    )
    .group_by(Card.created_by)
    .subquery()
)

comment_counts = (
    db.session.query(
        Comment.user_id.label("user_id"),
        func.count(
            func.distinct(Comment.id)
        ).label("comments_created"),
    )
    .join(Card, Card.id == Comment.card_id)
    .join(Column, Column.id == Card.column_id)
    .filter(
        Column.board_id == board_id,
        Card.deleted_at.is_(None),
    )
    .group_by(Comment.user_id)
    .subquery()
)

activity_rows = (
    db.session.query(
        User.id.label("user_id"),
        User.name.label("name"),
        func.coalesce(
            assigned_counts.c.active_assigned_cards, 0
        ).label("active_assigned_cards"),
        func.coalesce(
            created_counts.c.cards_created, 0
        ).label("cards_created"),
        func.coalesce(
            comment_counts.c.comments_created, 0
        ).label("comments_created"),
    )
    .join(BoardMembership, BoardMembership.user_id == User.id)
    .outerjoin(assigned_counts, assigned_counts.c.user_id == User.id)
    .outerjoin(created_counts, created_counts.c.user_id == User.id)
    .outerjoin(comment_counts, comment_counts.c.user_id == User.id)
    .filter(BoardMembership.board_id == board_id)
    .order_by(User.name.asc())
    .all()
)

member_activity = [
    {
        "user_id": row.user_id,
        "name": row.name,
        "active_assigned_cards": row.active_assigned_cards,
        "cards_created": row.cards_created,
        "comments_created": row.comments_created,
    }
    for row in activity_rows
]
```

Agregasi dibuat sebagai subquery terpisah agar join antara assignment, card, dan comment tidak menggandakan nilai metrik. `BoardMembership` menjadi sumber anggota sehingga anggota dengan aktivitas nol tetap ditampilkan.

`ActivityLog` tetap opsional dan tidak diwajibkan untuk menghitung ketiga metrik tersebut. `[DECISION]`
### 10.6 SQLAlchemy Service Layer

Seluruh query analytics berada di `analytics/service.py` menggunakan SQLAlchemy joins. Tidak ada query raw SQL atau logika analytics di `routes.py`. `[REQUIRED]`

---

## 11. Arsitektur Pengujian

### 11.1 Backend — pytest

**Struktur direktori:**

```text
tests/
├── conftest.py           ← fixtures: app, db, test client, auth headers
├── test_auth.py          ← register, login, JWT validation
├── test_boards.py        ← CRUD board, membership, authorization
├── test_columns.py       ← CRUD column, reorder, Float order
├── test_cards.py         ← CRUD card, position, assignment, soft-delete
├── test_comments.py      ← 201/400/401/403 comment tests
├── test_notifications.py ← pagination, mark-read, ownership
└── test_analytics.py     ← cards per column, 403 for non-admin
```

**Kasus uji wajib — Notification triggers [DECISION]:**
- Assignment trigger: assignment berhasil menghasilkan satu notifikasi `card_assigned` kepada pengguna yang ditugaskan.
- Self-assignment: assignment kepada diri sendiri tidak menghasilkan notifikasi kepada diri sendiri.
- Comment trigger: komentar baru menghasilkan notifikasi `comment_added` untuk setiap assignee selain pembuat komentar.
- Comment exclusion: pembuat komentar tidak menerima notifikasi dari komentarnya sendiri.
- Event exclusion: pembuatan, perubahan, pemindahan, dan penghapusan Card; perubahan dan penghapusan Comment; perubahan Column; serta perubahan membership tidak menghasilkan notifikasi.
- Transaction atomicity: kegagalan pembuatan notifikasi menyebabkan operasi utama dalam transaksi yang sama di-rollback.

**Kasus uji wajib — Comment tests `[REQUIRED]`:**

| Test | Expected HTTP |
|---|---|
| `POST /api/cards/<id>/comments` dengan body valid, terautentikasi | 201 |
| `POST /api/cards/<id>/comments` dengan body kosong | 400 |
| `POST /api/cards/<id>/comments` tanpa JWT | 401 |
| `PATCH /api/comments/<id>` oleh bukan pemilik | 403 |

**Kasus uji lainnya:**

- Autentikasi: register berhasil (201), duplikat email (409/422), login sukses (200), login gagal (401), token expired (401).
- Client Components memanggil Flask langsung melalui typed `apiClient.ts`, `NEXT_PUBLIC_API_BASE_URL`, dan Bearer token dari AuthContext.
- Client login: `POST /api/auth/login` mengembalikan JWT dan frontend menyimpannya dalam AuthContext sesuai brief.
- Client Components memanggil Flask langsung melalui typed `apiClient.ts`, `NEXT_PUBLIC_API_BASE_URL`, dan Bearer token dari AuthContext.
- Cookie attributes: salinan cookie `rt_session` memiliki HttpOnly, SameSite=Lax, Path=/, host-only; Secure aktif pada production.
- Session bootstrap: `GET /api/session` memvalidasi cookie dan memulihkan profil serta access token ke AuthContext setelah page refresh.
- Server session protection: Server Components tanpa cookie valid tidak dapat mengambil data terproteksi; Flask mengembalikan HTTP 401.
- Expired session: JWT kedaluwarsa menyebabkan HTTP 401, AuthContext dibersihkan, dan cookie sesi dihapus.
- Logout: frontend membersihkan AuthContext dan `POST /api/session/logout` menghapus cookie; request berikutnya tidak lagi terautentikasi.
- Session CSRF protection: request ke `POST /api/session` dan `POST /api/session/logout` dengan Origin yang tidak diizinkan ditolak.
- Client API: `apiClient.ts` menggunakan `NEXT_PUBLIC_API_BASE_URL` dan melampirkan Bearer token dari AuthContext pada endpoint terproteksi.
- Server API: `serverApiClient.ts` menggunakan `API_BASE_URL` privat dan Bearer token dari cookie HttpOnly; cookie tidak dibaca oleh JavaScript.

- Otorisasi: Board Member tidak dapat mengakses analytics (403), non-member tidak dapat mengakses board (403).
- Column authorization: Board Member dan Board Administrator dapat membuat, memperbarui, menghapus, dan reorder Column; non-member mendapat HTTP 403.
- Column deletion: Board Member dapat menghapus Column kosong.
- Column deletion protection: Board Member mendapat HTTP 403 jika mencoba menghapus Column yang memiliki Card aktif maupun soft-deleted.
- Administrator column deletion: Board Administrator dapat menghapus Column berisi Card dan cascade mengikuti §4.5.
- Card authorization: Board Member dapat membuat, memperbarui, dan memindahkan Card dalam Board; Board Member dapat menghapus Card sendiri.
- Card ownership: Board Member yang bukan pembuat Card mendapat HTTP 403 saat menghapusnya; Board Administrator dapat menghapus Card milik anggota lain.
- Board administration: Board Member mendapat HTTP 403 saat mengubah/menghapus Board, mengelola membership, atau mengakses Analytics.
- Comment ownership: Board Member maupun Board Administrator mendapat HTTP 403 saat mengedit atau menghapus komentar milik pengguna lain.
- CardPositionSchema: `column_id` bukan UUID (422), `order` = 0 (422), `order` negatif (422).
- Float order: urutan card setelah reorder tersimpan di database, rebalancing berfungsi.
- Soft-delete: card yang di-delete tidak muncul di list, search, dan my-tasks.
- Completed this week: hanya menghitung Card aktif yang saat ini berada di Column is_done=true dan completed_at berada dalam minggu ISO UTC.
- Completion timestamp: Card yang dibuat pada Column selesai mendapat completed_at; perpindahan ke Column selesai memperbarui timestamp; perpindahan keluar mempertahankan timestamp tetapi tidak dihitung selesai.
- Completion boundaries: pengujian Senin pukul 00:00 UTC sebagai batas inklusif dan Senin berikutnya sebagai batas eksklusif.
- Member activity: semua anggota board ditampilkan, termasuk nilai nol; assignment, card creation, dan komentar dihitung tanpa duplikasi.
- Member activity soft-delete: Card yang dihapus tidak dihitung pada ketiga metrik aktivitas.
- Duplicate assignment: HTTP 409 dengan error envelope.
- Non-board-member assignment: HTTP 400 dengan pesan "User is not a board member".

**Jalankan test:**

```bash
pytest -v
```

### 11.2 Frontend — Playwright E2E `[REQUIRED]`

**Target:** deployed frontend di URL Vercel.

**Larangan:** `waitForTimeout` **tidak diizinkan**. Gunakan:
- `expect(locator).toBeVisible()`
- `page.waitForResponse(urlOrPredicate)`
- `page.waitForSelector(selector)`
- Action-based waits (Playwright auto-waiting)

**Empat Skenario Autentikasi `[REQUIRED]`:**

```typescript
// 1. Login berhasil
test('login berhasil mengarahkan ke dashboard', async ({ page }) => {
  await page.goto('/login')
  await page.fill('[name=email]', 'user@example.com')
  await page.fill('[name=password]', 'password123')
  await page.click('button[type=submit]')
  await expect(page).toHaveURL('/')
})

// 2. Kredensial salah
test('kredensial salah menampilkan pesan error', async ({ page }) => {
  await page.goto('/login')
  await page.fill('[name=email]', 'wrong@example.com')
  await page.fill('[name=password]', 'wrongpass')
  await page.click('button[type=submit]')
  await expect(page.locator('[data-testid=error-message]')).toBeVisible()
})

// 3. Redirect dari halaman terlindungi
test('pengguna belum login diarahkan ke /login', async ({ page }) => {
  await page.goto('/boards/1')
  await expect(page).toHaveURL('/login')
})

// 4. Setelah logout
test('setelah logout tidak dapat akses halaman terlindungi', async ({ page }) => {
  // ... login terlebih dahulu
  await page.click('[data-testid=logout-button]')
  await page.goto('/')
  await expect(page).toHaveURL('/login')
})
```

**Eight-Step Kanban Journey `[REQUIRED]`:**

| Langkah | Aksi | Verifikasi |
|---|---|---|
| 1 | Login menggunakan akun valid | Dashboard terbuka |
| 2 | Buat board baru | Board muncul di dashboard |
| 3 | Tambahkan kolom pertama ("To Do") | Kolom tampil di board |
| 4 | Tambahkan kolom kedua ("Done") | Kolom kedua tampil |
| 5 | Buat card di kolom "To Do" | Card muncul di kolom |
| 6 | Drag card ke kolom "Done" | Card tampil di kolom "Done" (optimistic) |
| 7 | Reload halaman board | Card masih di kolom "Done" (persistence) |
| 7b | Buka card, tambah komentar, edit komentar | Komentar tampil dan terupdate |
| 8 | Ketik kata kunci di search bar (tunggu 300 ms) | Card muncul di hasil pencarian |
| 8b | Verifikasi notification bell menampilkan unread count | Badge menampilkan angka > 0 |

**HTML Report `[REQUIRED]`:**

```bash
npx playwright test --reporter=html
# Output: playwright-report/index.html
```

---

## 12. Arsitektur Deployment

### 12.1 Backend — Railway

**Konfigurasi:**

```
# Procfile
web: gunicorn "app:create_app()" --bind 0.0.0.0:$PORT --workers 2
```

**Environment variables backend (`.env.example`):**

```bash
DATABASE_URL=postgresql://user:password@host:port/dbname
JWT_SECRET_KEY=change-this-to-a-secure-random-string
JWT_ACCESS_TOKEN_EXPIRES=3600
FLASK_ENV=production
FRONTEND_URL=https://revotask.vercel.app
```

**Database migrations:**

```bash
flask db upgrade
```

Migrasi dijalankan setelah deploy, sebelum traffic diterima. Railway mendukung release commands untuk ini.

**CORS `[DECISION]`:**

```python
# Di app/__init__.py
from flask_cors import CORS
CORS(app, origins=[os.getenv('FRONTEND_URL')])
```

CORS hanya mengizinkan origin dari domain Vercel frontend.

### 12.2 Frontend — Vercel

**Environment variables frontend (`.env.example`):**

```bash
API_BASE_URL=https://revotask-backend.railway.app
NEXT_PUBLIC_API_BASE_URL=https://revotask-backend.railway.app
APP_ORIGIN=https://revotask.vercel.app
SESSION_COOKIE_MAX_AGE=3600
```

Client Components menggunakan NEXT_PUBLIC_API_BASE_URL yang berisi URL API publik tanpa secret; API_BASE_URL tetap server-only, sedangkan APP_ORIGIN dan SESSION_COOKIE_MAX_AGE hanya digunakan untuk pengelolaan cookie session. `[DECISION]`

### 12.3 Verifikasi Deployment

| Langkah | Perintah / Aksi | Expected Result |
|---|---|---|
| Health check | `GET https://backend.railway.app/api/health` | HTTP 200, `{"data": {"status": "ok"}}` |
| Register | `POST /api/auth/register` via Postman | HTTP 201 |
| Backend login verification | `POST /api/auth/login` via Postman | HTTP 200; JWT diterima oleh Postman untuk verifikasi API, bukan disimpan oleh browser aplikasi |
| Frontend login | `POST /api/auth/login` ke Flask melalui `NEXT_PUBLIC_API_BASE_URL` | HTTP 200; response `data.access_token` diterima dan disimpan pada AuthContext. Setelah itu Client Component mengirim `{"access_token":"<jwt>"}` ke Next.js `POST /api/session`; endpoint session memvalidasi token dan menetapkan cookie HttpOnly `rt_session`, tanpa mengembalikan JWT pada response session. |
| Frontend | Buka Vercel URL di browser | Homepage tampil |
| E2E | `npx playwright test --project=chromium` | Semua test hijau |

---

## 13. Traceabilitas Requirement ke Desain

| Requirement ID | Fitur | Bagian Desain | Backend Blueprint/API | Frontend |
|---|---|---|---|---|
| FR-01 | Authentication | §3, §6.1, §7 | `auth` / POST /register, /login | `/register`, `/login` |
| FR-02 | User Profile | §6.1, §7 | `users` / GET/PATCH /api/users/me | `/profile` |
| FR-03 | Board Management | §6.1, §7 | `boards` / board CRUD endpoints | `/`, `/boards/[id]` |
| FR-03.6 | Board Membership | §6.2 (DECISION), §7 | `boards` / membership endpoints | Board management UI |
| FR-04 | Column Management | §5 (Float), §6.1 | `columns` / column CRUD + reorder | `/boards/[id]` |
| FR-05 | Card Management | §4, §5, §6.1 | `cards` / card CRUD + position | `/boards/[id]`, `CardDetailModal` |
| FR-05 (position) | Card Position | §5, §6.1 | `cards` / PATCH /api/cards/<id>/position | `useDragAndDrop` |
| FR-05 (assignment) | Card Assignment | §6.2 (DECISION) | `cards` / assignees endpoints | `CardDetailModal`, `/my-tasks` |
| FR-06 | Comments | §8.4, §11.1 | `comments` / comment CRUD | `CommentList` dalam `BaseModal` |
| FR-07 | Notifications | §9 | `notifications` / list + mark-read | `useNotifications`, `NotificationBell` |
| FR-08 | Analytics | §10 | `analytics` / GET /api/boards/<id>/analytics | Board admin panel |
| FR-09 | My Tasks | §8.3 | `cards` / GET /api/cards?assignee=me | `/my-tasks` |
| FR-10 | Card Search | §8.7 | `cards` / search endpoint | Search bar 300ms debounce |
| FR-11 | Health Check | §12.3 | App-level / GET /api/health | Deployment verification |
| NFR-01 | Security | §7.1–7.3 | `auth`, semua blueprint | — |
| NFR-02 | Backend Architecture | §3.2–3.4 | 8 Blueprints | — |
| NFR-03 | Response Format | §3.5 | Semua blueprint | `apiClient.ts` |
| NFR-04 | Frontend Architecture | §8.2–8.5 | — | Semua komponen dan halaman |
| NFR-05 | API Client & Auth | §8.6, §7.6 | — | `apiClient.ts`, `AuthContext` |
| NFR-06 | Drag and Drop | §8.5 | `cards` / PATCH position | `useDragAndDrop` |
| NFR-07 | Notifications | §9.4 | `notifications` | `useNotifications`, cleanup |
| NFR-08 | Testing | §11 | `tests/` | Playwright test suite |
| NFR-09 | Deployment | §12 | Railway | Vercel |

---

## 14. Keputusan Desain Terbuka

### 14.1 Mandatory Requirements — Sudah Ditetapkan

| Requirement | Status |
|---|---|
| 8 Flask Blueprints dengan routes/service/schema | Ditetapkan — lihat §3.2 |
| Card UUID PK, Float order, timestamps | Ditetapkan — lihat §4.3 |
| Column UUID PK | Ditetapkan — lihat §4.3 |
| CardPositionSchema: UUID column_id, positive Float order | Ditetapkan — lihat §4.5, §6.1 |
| Soft-delete Card dengan deleted_at | Ditetapkan — lihat §4.3 |
| CardAssignment unique constraint | Ditetapkan — lihat §4.3 |
| 30-detik notification polling | Ditetapkan — lihat §9.4 |
| Native HTML5 Drag and Drop dengan optimistic update | Ditetapkan — lihat §8.5 |
| Comment owner-only edit/delete | Ditetapkan — lihat §7.5 |
| Pagination notifikasi (page, per_page) | Ditetapkan — lihat §9.1 |

### 14.2 Keputusan Implementasi yang Disetujui `[DECISION]`

| Keputusan | Pilihan yang Diimplementasikan |
|---|---|
| Password hashing | bcrypt |
| JWT expiry | Dikonfigurasi via `JWT_ACCESS_TOKEN_EXPIRES` env var |
| Logout | Client-side, tidak ada backend endpoint |
| Board Membership endpoints | POST/PATCH/DELETE `/api/boards/<id>/members/...` |
| Card Assignment endpoints | POST/DELETE `/api/cards/<id>/assignees/...` |
| Search endpoint path | `GET /api/boards/<id>/cards/search?q=` |
| Duplicate assignment response | HTTP 409 |
| Non-member assignment response | HTTP 400 |
| Float order rebalancing | Tersedia untuk precision exhaustion |
| Notification triggers | Hanya `card_assigned` dan `comment_added`; event lainnya di luar cakupan MVP [DECISION] |
| Search case-sensitivity | Case-insensitive |

### 14.3 Status Keputusan Desain

| ID | Area | Keputusan yang Diselesaikan | Rujukan |
|---|---|---|---|
| OQ-01 | Completed This Week | `completed_this_week` menghitung Card aktif pada Column `is_done=true` berdasarkan `completed_at` dalam minggu ISO UTC (Senin 00:00 inklusif sampai Senin berikutnya eksklusif). | §10.4 |
| OQ-02 | Member Activity | `member_activity` memuat seluruh anggota Board dan tiga metrik: `active_assigned_cards`, `cards_created`, dan `comments_created`, termasuk nilai nol; agregasi mencegah penggandaan akibat join. | §10.5 |
| OQ-03 | Authorization | Matriks hak Board Member dan Administrator ditetapkan; Card delete dibatasi berdasarkan kepemilikan, Column delete berdasarkan role/isi, dan Comment edit/delete tetap owner-only. | §1.4, §6.1, §7.4–§7.5 |
| OQ-04 | Column Reorder | `PATCH /api/boards/<id>/columns/reorder` memakai payload `{"ordered_ids": ["uuid-1", "uuid-2"]}`; daftar ID divalidasi terhadap Board terkait. | §6.1 |
| OQ-05 | Card Assignment | Endpoint tambahan `[DECISION]`: `POST /api/cards/<id>/assignees` dan `DELETE /api/cards/<id>/assignees/<user_id>`; validasi membership, duplicate conflict 409, dan unique constraint. | §4.3, §6.1, §9 |
| OQ-06 | Notifications | Cakupan MVP hanya `card_assigned` dan `comment_added`; tipe event lain tetap `[UNCONFIRMED]` dan tidak masuk implementasi MVP. | §4.4, §9.5, §11.1 |
| OQ-07 | Card Soft-delete | Penghapusan Card individual menggunakan `deleted_at`; query aktif mengecualikan Card terhapus; penghapusan Board/Column memakai cascade permanen dalam transaksi. `[DECISION]` | §4.3–§4.5 |
| OQ-08 | Search | Endpoint pilihan `[DECISION]`: `GET /api/boards/<id>/cards/search?q=<query>`; pencarian per-Board berdasarkan judul, Card aktif saja, debounce frontend 300 ms. | §6.1, §8.7 |
| OQ-09 | Authentication | JWT disimpan pada AuthContext; Client Components memakai `NEXT_PUBLIC_API_BASE_URL`; Server Components memakai `API_BASE_URL` privat dan cookie HttpOnly `rt_session` sebagai mirror SSR. | §2.3, §7.2, §7.6, §8.6, §12.2 |

**Status:** OQ-01 sampai OQ-09 telah diselesaikan untuk cakupan MVP. Untuk OQ-06, jenis event notifikasi di luar dua trigger MVP tetap `[UNCONFIRMED]` dan tidak termasuk implementasi saat ini.
---

## 15. Checklist Konsistensi Desain Final

Checklist ini memverifikasi konsistensi antara requirements.md dan design.md.

| # | Verifikasi | Status |
|---|---|---|
| 1 | Tepat delapan Blueprint tersedia: auth, boards, columns, cards, comments, notifications, analytics, users | ✅ §3.2 |
| 2 | Setiap Blueprint memiliki routes.py, service.py, schema.py | ✅ §3.2 |
| 3 | Health endpoint terdaftar di app-level, bukan Blueprint ke-9 | ✅ §3.2, §6.1 |
| 4 | Semua 26 endpoint wajib memiliki path yang tepat | ✅ §6.1 |
| 5 | Card.id adalah UUID PK | ✅ §4.3 |
| 6 | Column.id adalah UUID PK (diperlukan oleh CardPositionSchema) | ✅ §4.3 |
| 7 | Card.order menggunakan db.Float | ✅ §4.3 |
| 8 | Column.order menggunakan db.Float | ✅ §4.3 |
| 9 | Card memiliki created_at, updated_at, deleted_at | ✅ §4.3 |
| 10 | CardPositionSchema memvalidasi UUID column_id | ✅ §6.1 (PATCH /position) |
| 11 | CardPositionSchema memvalidasi positive Float order | ✅ §6.1 (PATCH /position) |
| 12 | CardAssignment memiliki unique constraint pada (card_id, user_id) | ✅ §4.3 |
| 13 | BoardMembership memiliki unique constraint pada (board_id, user_id) | ✅ §4.3 |
| 14 | Card.deleted_at adalah soft-delete marker | ✅ §4.3, §4.5 |
| 15 | Semua query card aktif memfilter deleted_at IS NULL | ✅ §4.5 |
| 16 | Field database menggunakan nama `order`, bukan `position` | ✅ §5, §4.3 |
| 17 | Server Components membaca token melalui cookie HttpOnly dan memakai API_BASE_URL privat | ✅ §7.6, §8.6 |
| 18 | AuthContext menyimpan JWT access token dan profil pengguna sesuai assignment brief | ✅ §7.6 |
| 19 | CardDetailModal adalah Client Component | ✅ §8.3, §8.4 |
| 20 | CommentList di-render di dalam BaseModal | ✅ §8.4 |
| 21 | useDragAndDrop menggunakan native HTML5 DnD | ✅ §8.5 |
| 22 | Optimistic update + rollback pada drag-and-drop | ✅ §8.5 |
| 23 | Search menggunakan 300 ms debounce | ✅ §8.7 |
| 24 | Notification polling setiap 30 detik dengan cleanup | ✅ §9.4 |
| 25 | Analytics tidak menggunakan updated_at sebagai penanda completion | ✅ §10.4 |
| 26 | Analytics endpoints hanya untuk Board Administrator | ✅ §6.1 (FR-08) |
| 27 | Comment tests mencakup 201, 400, 401, 403 | ✅ §11.1 |
| 28 | Playwright tidak menggunakan waitForTimeout | ✅ §11.2 |
| 29 | HTML test report dihasilkan | ✅ §11.2 |
| 30 | Backend di-deploy ke Railway | ✅ §12.1 |
| 31 | Frontend di-deploy ke Vercel | ✅ §12.2 |
| 32 | Tidak ada secret di frontend bundle | ✅ §12.2 |
| 33 | API_BASE_URL hanya digunakan server-side oleh Server Components dan Route Handlers | ✅ §8.6 |
| 34 | Client Components memakai NEXT_PUBLIC_API_BASE_URL dan Bearer JWT dari AuthContext | ✅ §8.6 |
| 35 | Profile API tidak mengekspos atau mengubah password | ✅ §6.1 (GET/PATCH /api/users/me) |
| 36 | Edit/delete komentar hanya untuk pemilik (owner-only) | ✅ §7.5 |
| 37 | Semua success response menggunakan {"data": ...} | ✅ §3.5 |
| 38 | Semua error response menggunakan {"error": "..."} | ✅ §3.5 |
| 39 | completed_this_week menghitung Card aktif yang saat ini berada pada Column is_done=true berdasarkan completed_at dalam minggu ISO UTC | ✅ §10.4 |
| 40 | member_activity menampilkan seluruh anggota board dan tiga metrik dengan nilai nol untuk anggota tanpa aktivitas | ✅ §10.5 |
| 41 | Hanya `card_assigned` dan `comment_added` menghasilkan notifikasi pada MVP; self-assignment tidak menghasilkan notifikasi kepada diri sendiri | ✅ §9.5, §11.1 |
| 42 | GET /api/cards/<id> tidak dijadikan mandatory endpoint | ✅ Tidak ada di §6.1; hanya disebutkan sebagai DECISION opsional |
| 43 | Column API menerima dan mengembalikan is_done; completed_at dikelola backend saat transisi status | ✅ §4.3, §6.1, §10.4 |
| 44 | Analytics member activity memakai agregasi terpisah dan mempertahankan anggota dengan nilai nol | ✅ §10.5 |
| 45 | Column create, update, dan reorder diizinkan untuk seluruh Board Member; delete Column dibatasi berdasarkan role dan isi Column | ✅ §6.1, §7.4 |
| 46 | Board Member hanya dapat menghapus Card milik sendiri; Board Administrator dapat menghapus Card anggota lain | ✅ §6.1, §7.4 |
| 47 | Edit/delete Comment tetap owner-only, termasuk bagi Board Administrator | ✅ §7.5, §11.1 |
| 48 | Operasi resource board memeriksa membership dan kepemilikan Board untuk mencegah IDOR | ✅ §7.4 |

---

**End of RevoTask Technical System Design v1.0**
