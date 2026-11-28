# RevoTask — Requirements Analysis v4 (Corrected)

## 0. Document Conventions

Dokumen ini menjadi dasar untuk menyusun `design.md`, `tasks.md`, dan implementasi aplikasi RevoTask.

Setiap requirement memiliki klasifikasi berikut:

| Label | Meaning |
|---|---|
| `[REQUIRED]` | Secara eksplisit diwajibkan dalam coursework assignment brief atau koreksi yang telah ditetapkan. |
| `[DECISION]` | Keputusan implementasi yang diperlukan untuk melengkapi kebutuhan, tetapi tidak ditentukan secara eksplisit oleh brief. |
| `[UNCONFIRMED]` | Detail requirement yang belum didefinisikan dan harus diputuskan sebelum implementasi terkait dilakukan. |

Keputusan teknis tidak boleh diperlakukan sebagai persyaratan wajib tugas apabila tidak dinyatakan demikian dalam brief.

## 1. Project Overview

### 1.1 Project Description

RevoTask merupakan aplikasi manajemen tugas berbasis Kanban yang memiliki fungsi serupa Trello.

Aplikasi memungkinkan pengguna membuat dan mengelola board, mengatur pekerjaan melalui kolom, membuat dan memindahkan card menggunakan drag-and-drop, berkolaborasi melalui komentar, serta melihat tugas yang diberikan kepada mereka.

Aplikasi dikembangkan menggunakan pendekatan AI-driven software development life cycle dengan Kiro dan Kiro CLI sebagai alat bantu utama. Seluruh hasil AI harus ditinjau dan diperbaiki sebelum digunakan.

### 1.2 User Roles

| Role | Responsibilities |
|---|---|
| Board Member | Membuat dan mengelola board, mengatur kolom, memindahkan card, berkolaborasi melalui komentar, dan melacak tugas yang diberikan kepadanya. |
| Board Administrator | Mengelola akses anggota board, mengawasi card, serta memantau aktivitas tim melalui analytics dan notifications. |

Kewenangan yang lebih spesifik untuk setiap tindakan harus mengikuti ketentuan endpoint dan pertanyaan terbuka dalam dokumen ini. Tidak semua hak akses tambahan yang muncul pada analisis AI otomatis dianggap wajib.

### 1.3 Technology Stack

**Backend**
- Python dan Flask.
- SQLAlchemy.
- Flask-Migrate.
- Flask-JWT-Extended.
- Marshmallow.
- PostgreSQL.
- python-dotenv.
- Gunicorn.

**Frontend**
- Next.js.
- React.
- TypeScript.
- Tailwind CSS.
- react-hot-toast.
- Playwright.

**Deployment**
- Railway untuk backend Flask.
- Vercel untuk frontend Next.js.

**AI Development Tools**
- Kiro.
- Kiro CLI.

## 2. Functional Requirements

### FR-01 — Authentication

**Classification:** `[REQUIRED]`  
**Blueprint:** `auth`  
**Frontend pages:** `/register`, `/login`

| ID | Requirement |
|---|---|
| FR-01.1 | Pengguna dapat membuat akun baru dengan password yang disimpan dalam bentuk hash. |
| FR-01.2 | Pengguna dapat login menggunakan kredensial akun dan memperoleh JWT yang memiliki masa berlaku. |
| FR-01.3 | Endpoint yang membutuhkan autentikasi harus menolak permintaan tanpa JWT valid. |
| FR-01.4 | Frontend menyediakan mekanisme logout dan melindungi halaman yang memerlukan autentikasi. |

**Required API endpoints**

| Method | Path | Description |
|---|---|---|
| POST | `/api/auth/register` | Membuat akun pengguna. |
| POST | `/api/auth/login` | Memverifikasi kredensial dan mengembalikan JWT. |

Logout merupakan kebutuhan frontend. Endpoint backend `/api/auth/logout` tidak diwajibkan oleh brief.

**Acceptance Criteria**

- AC-01.1: Register dengan data valid menghasilkan HTTP 201 dan response `{"data": {...}}`.
- AC-01.2: Password tidak disimpan sebagai plaintext dan tidak dikembalikan dalam response.
- AC-01.3: Register dengan email yang sudah terdaftar atau field wajib yang tidak lengkap menghasilkan response error dan akun baru tidak dibuat.
- AC-01.4: Login dengan kredensial valid menghasilkan HTTP 200 dan JWT dengan expiry.
- AC-01.5: Login dengan kredensial tidak valid menghasilkan response error dan HTTP 401.
- AC-01.6: Permintaan ke endpoint terlindungi tanpa JWT, atau dengan JWT kedaluwarsa/tidak valid, ditolak dengan HTTP 401.
- AC-01.7: Logout mengakhiri sesi pengguna pada frontend dan pengguna yang belum login tidak dapat mengakses halaman terlindungi.

**Implementation Decisions**

- `[DECISION]` Gunakan bcrypt untuk password hashing.
- `[DECISION]` JWT access token dapat menggunakan konfigurasi expiry melalui environment variable.
- `[DECISION]` Logout dilakukan dengan menghapus token dari sesi frontend dan membersihkan cookie autentikasi apabila menggunakan cookie.

### FR-02 — User Profile

**Classification:** `[REQUIRED]`  
**Blueprint:** `users`  
**Frontend page:** `/profile`

| ID | Requirement |
|---|---|
| FR-02.1 | Pengguna dapat melihat profil miliknya sendiri. |
| FR-02.2 | Pengguna dapat memperbarui nama dan email melalui profile endpoint. |
| FR-02.3 | Informasi password harus dikecualikan dari response profile. |
| FR-02.4 | Endpoint profile tidak digunakan untuk mengganti password. |

**Required API endpoints**

| Method | Path | Description |
|---|---|---|
| GET | `/api/users/me` | Mengambil profil pengguna yang sedang login. |
| PATCH | `/api/users/me` | Memperbarui nama dan email pengguna. |

**Acceptance Criteria**

- AC-02.1: GET `/api/users/me` menghasilkan HTTP 200 dengan response `{"data": {...}}`.
- AC-02.2: Response tidak memuat `password`, `password_hash`, atau kredensial rahasia lainnya.
- AC-02.3: PATCH `/api/users/me` dengan nama baru memperbarui nama dan hasilnya terlihat pada GET berikutnya.
- AC-02.4: PATCH `/api/users/me` dengan email baru memperbarui email setelah validasi email dilakukan.
- AC-02.5: Pengguna tidak dapat mengubah profil milik pengguna lain melalui endpoint ini.

**Implementation Decisions**

- `[DECISION]` `avatar_url` boleh ditambahkan sebagai field opsional, tetapi bukan persyaratan wajib.
- `[DECISION]` Validasi format email dan konflik email menggunakan unique constraint pada database.

### FR-03 — Board Management

**Classification:** `[REQUIRED]`  
**Blueprint:** `boards`  
**Frontend pages:** `/` dan `/boards/[id]`

| ID | Requirement |
|---|---|
| FR-03.1 | Pengguna yang telah login dapat membuat board. |
| FR-03.2 | Pengguna dapat melihat daftar board miliknya. |
| FR-03.3 | Pengguna dapat melihat detail board beserta kolom dan card yang berada di dalamnya. |
| FR-03.4 | Board dapat diperbarui melalui endpoint update board, termasuk nama board. |
| FR-03.5 | Board dapat dihapus melalui endpoint delete board. |
| FR-03.6 | Board Administrator dapat mengelola akses anggota board sesuai perannya. |

**Required API endpoints**

| Method | Path | Description |
|---|---|---|
| POST | `/api/boards` | Membuat board. |
| GET | `/api/boards` | Mengambil semua board pengguna yang sedang login. |
| GET | `/api/boards/<id>` | Mengambil detail board, termasuk nested columns dan cards. |
| PATCH | `/api/boards/<id>` | Memperbarui nama board. |
| DELETE | `/api/boards/<id>` | Menghapus board. |

**Acceptance Criteria**

- AC-03.1: POST `/api/boards` dengan data valid menghasilkan HTTP 201.
- AC-03.2: GET `/api/boards` hanya menampilkan board yang dapat diakses pengguna.
- AC-03.3: GET `/api/boards/<id>` menghasilkan detail board beserta kolom dan card di dalamnya.
- AC-03.4: PATCH `/api/boards/<id>` memperbarui nama board dan perubahan terlihat pada GET berikutnya.
- AC-03.5: DELETE `/api/boards/<id>` menghapus board dan data turunannya sesuai aturan cascade.
- AC-03.6: Pengguna yang tidak memiliki akses ke suatu board tidak dapat membaca atau mengubah board tersebut.

**Board Membership Acceptance Criteria** `[DECISION]`

Kriteria berikut berlaku untuk endpoint membership yang diimplementasikan sebagai keputusan desain. Kapabilitas Board Administrator dalam mengelola anggota merupakan tanggung jawab wajib sesuai brief.

- AC-03.7: `[DECISION]` Board Administrator dapat mengundang pengguna terdaftar ke board melalui `POST /api/boards/<id>/members`; operasi berhasil menghasilkan HTTP 201 dan membership record baru terbuat.
- AC-03.8: `[DECISION]` Mengundang email yang tidak terdaftar sebagai pengguna menghasilkan HTTP 404 dan tidak membuat membership record baru.
- AC-03.9: `[DECISION]` Board Administrator dapat mengubah role anggota melalui `PATCH /api/boards/<id>/members/<user_id>`; operasi berhasil menghasilkan HTTP 200 dan role yang diperbarui tersimpan serta terlihat pada query berikutnya.
- AC-03.10: `[DECISION]` Board Administrator dapat menghapus anggota melalui `DELETE /api/boards/<id>/members/<user_id>`; operasi berhasil menghasilkan HTTP 200 dan anggota yang dihapus menerima HTTP 403 saat mengakses board tersebut sesudahnya.
- AC-03.11: `[DECISION]` Board Member yang bukan Administrator tidak dapat menambah, mengubah role, atau menghapus anggota lain; percobaan tersebut ditolak dengan HTTP 403.

**Implementation Decisions**

- `[DECISION]` Gunakan tabel `BoardMembership` untuk menghubungkan pengguna dengan board.
- `[DECISION]` Gunakan role `member` dan `administrator` pada setiap membership.
- `[DECISION]` Endpoint untuk menambahkan, menghapus, dan mengubah role anggota dapat menggunakan:
  - `POST /api/boards/<id>/members`
  - `PATCH /api/boards/<id>/members/<user_id>`
  - `DELETE /api/boards/<id>/members/<user_id>`

Ketiga endpoint membership tersebut merupakan keputusan implementasi untuk mendukung kebutuhan pengelolaan akses. Path dan payload-nya tidak ditentukan secara eksplisit dalam brief.

### FR-04 — Column Management

**Classification:** `[REQUIRED]`  
**Blueprint:** `columns`  
**Frontend page:** `/boards/[id]`

| ID | Requirement |
|---|---|
| FR-04.1 | Pengguna dapat menambahkan kolom ke board. |
| FR-04.2 | Nama kolom dapat diperbarui. |
| FR-04.3 | Kolom dapat dihapus. |
| FR-04.4 | Kolom dapat diurutkan ulang menggunakan Float order strategy. |

**Required API endpoints**

| Method | Path | Description |
|---|---|---|
| POST | `/api/boards/<id>/columns` | Menambahkan kolom pada board. |
| PATCH | `/api/columns/<id>` | Memperbarui nama kolom. |
| DELETE | `/api/columns/<id>` | Menghapus kolom. |
| PATCH | `/api/boards/<id>/columns/reorder` | Mengurutkan ulang kolom dengan Float order strategy. |

**Acceptance Criteria**

- AC-04.1: POST `/api/boards/<id>/columns` membuat kolom baru dan menghasilkan HTTP 201.
- AC-04.2: PATCH `/api/columns/<id>` mengubah nama kolom.
- AC-04.3: DELETE `/api/columns/<id>` menghapus kolom.
- AC-04.4: PATCH `/api/boards/<id>/columns/reorder` mengubah urutan kolom.
- AC-04.5: Urutan kolom disimpan menggunakan tipe Float, bukan hanya urutan visual pada frontend.
- AC-04.6: Kolom dari board yang berbeda tidak boleh dipindahkan ke board tanpa validasi akses.

**Implementation Decisions**

- `[DECISION]` Payload reorder dapat menggunakan daftar ID kolom yang telah diurutkan, kemudian service menetapkan nilai Float `order` yang sesuai.
- `[DECISION]` Strategi midpoint dapat digunakan untuk penyisipan di antara dua kolom. Rebalancing dapat dilakukan apabila presisi Float tidak lagi menyediakan nilai tengah yang dapat direpresentasikan.
- `[DECISION]` Hak akses untuk membuat, mengubah, dan menghapus kolom perlu ditentukan secara konsisten dengan role board.

### FR-05 — Card Management

**Classification:** `[REQUIRED]`  
**Blueprint:** `cards`  
**Frontend pages:** `/boards/[id]`, `/my-tasks`

| ID | Requirement |
|---|---|
| FR-05.1 | Pengguna dapat membuat card di dalam kolom. |
| FR-05.2 | Pengguna dapat memperbarui detail card. |
| FR-05.3 | Pengguna dapat menghapus card. |
| FR-05.4 | Card dapat dipindahkan antar-kolom menggunakan endpoint position. |
| FR-05.5 | Perpindahan card menggunakan Float `order`. |
| FR-05.6 | Card menggunakan UUID sebagai primary key. |
| FR-05.7 | Card memiliki field `created_at`, `updated_at`, dan `deleted_at`. |

**Required API endpoints**

| Method | Path | Description |
|---|---|---|
| POST | `/api/columns/<id>/cards` | Membuat card pada kolom. |
| PATCH | `/api/cards/<id>` | Memperbarui detail card. |
| DELETE | `/api/cards/<id>` | Menghapus card. |
| PATCH | `/api/cards/<id>/position` | Memindahkan card dan memperbarui kolom serta order. |

**CardPositionSchema**

Schema ini wajib digunakan untuk memvalidasi request pemindahan card.

| Field | Type | Validation |
|---|---|---|
| `column_id` | UUID | Required dan harus berupa UUID valid. |
| `order` | Float | Required dan harus bernilai lebih besar dari 0. |

Contoh payload:

```json
{
  "column_id": "550e8400-e29b-41d4-a716-446655440000",
  "order": 1.5
}
```

**Acceptance Criteria**

- AC-05.1: POST `/api/columns/<id>/cards` dengan data valid menghasilkan HTTP 201.
- AC-05.2: PATCH `/api/cards/<id>` memperbarui detail card.
- AC-05.3: DELETE `/api/cards/<id>` menjalankan mekanisme penghapusan card yang telah ditentukan.
- AC-05.4: Card menggunakan UUID sebagai primary key.
- AC-05.5: Card memiliki `created_at`, `updated_at`, `deleted_at`, dan Float `order`.
- AC-05.6: PATCH `/api/cards/<id>/position` dengan `column_id` UUID valid dan `order` positif menghasilkan HTTP 200.
- AC-05.7: `CardPositionSchema` menolak `column_id` yang bukan UUID valid.
- AC-05.8: `CardPositionSchema` menolak `order` yang bernilai nol atau negatif.
- AC-05.9: Card tidak dapat dipindahkan ke kolom yang tidak dapat diakses atau tidak sesuai dengan board asalnya.
- AC-05.10: Perubahan posisi card tersimpan di database dan tetap terlihat setelah halaman board dimuat ulang.

**Card Assignment Acceptance Criteria** `[DECISION]`

Kriteria berikut berlaku untuk endpoint assignment yang diimplementasikan sebagai keputusan desain untuk mendukung My Tasks dan notification generation.

- AC-05.11: `[DECISION]` Board Member atau Administrator dapat menugaskan anggota board ke card melalui `POST /api/cards/<id>/assignees`; operasi berhasil menghasilkan HTTP 201 dan assignment tersimpan. Card muncul pada `GET /api/cards?assignee=me` milik pengguna yang ditugaskan.
- AC-05.12: `[DECISION]` Pengguna yang bukan anggota board tidak dapat ditugaskan ke card; percobaan tersebut ditolak dengan HTTP 400 dan response `{"error": "User is not a board member"}`.
- AC-05.13: `[DECISION]` Board Member atau Administrator dapat menghapus assignment melalui `DELETE /api/cards/<id>/assignees/<user_id>`; operasi berhasil menghasilkan HTTP 200 dan card tidak lagi muncul pada My Tasks pengguna yang dihapus dari assignment.
- AC-05.14: `[DECISION]` Assignment duplikat — pengguna yang sama pada card yang sama — ditolak dengan HTTP 409 dan response error envelope `{"error": "..."}`; database mencegah duplikasi melalui unique constraint pada kombinasi `card_id` dan `user_id` pada tabel `CardAssignment`.

**Implementation Decisions**

- `[DECISION]` Gunakan `deleted_at` sebagai penanda soft delete untuk penghapusan satu card.
- `[DECISION]` Query card aktif harus mengecualikan card dengan `deleted_at IS NOT NULL`.
- `[DECISION]` Penghapusan board atau column secara permanen dapat menghapus card anak dan data turunannya melalui cascade dalam satu transaksi. Ini berbeda dari penghapusan satu card melalui endpoint DELETE, yang menggunakan soft delete.
- `[DECISION]` Field tambahan seperti `description`, `due_date`, dan `label_color` dapat disediakan jika dibutuhkan oleh UI.
- `[DECISION]` Gunakan `CardAssignment` untuk menyimpan hubungan card dan pengguna yang ditugaskan.

### FR-06 — Comments

**Classification:** `[REQUIRED]`  
**Blueprint:** `comments`  
**Frontend components:** `CardDetailModal.tsx`, `CommentList.tsx`, `BaseModal.tsx`

`CardDetailModal.tsx` merupakan Client Component. Data card yang ditampilkan di dalam modal diambil dari response nested board (`GET /api/boards/<id>`), yang sudah memuat seluruh kolom dan card. Komentar dimuat secara terpisah melalui `GET /api/cards/<id>/comments`. `CommentList.tsx` di-render di dalam `BaseModal` yang ditampilkan oleh `CardDetailModal`. `[DECISION]` Apabila deep-linking ke card individual dibutuhkan di masa mendatang, endpoint `GET /api/cards/<id>` dapat ditambahkan sebagai endpoint opsional.

| ID | Requirement |
|---|---|
| FR-06.1 | Pengguna dapat menambahkan komentar pada card. |
| FR-06.2 | Pemilik komentar dapat mengubah komentar miliknya sendiri. |
| FR-06.3 | Pemilik komentar dapat menghapus komentar miliknya sendiri. |
| FR-06.4 | Komentar dapat dilihat pada detail card. |

**Required API endpoints**

| Method | Path | Description |
|---|---|---|
| POST | `/api/cards/<id>/comments` | Menambahkan komentar. |
| PATCH | `/api/comments/<id>` | Memperbarui komentar milik sendiri. |
| DELETE | `/api/comments/<id>` | Menghapus komentar milik sendiri. |
| GET | `/api/cards/<id>/comments` | Mengambil daftar komentar pada card. |

**Acceptance Criteria**

- AC-06.1: POST `/api/cards/<id>/comments` dengan body valid menghasilkan HTTP 201.
- AC-06.2: POST tanpa content atau dengan content kosong menghasilkan HTTP 400.
- AC-06.3: POST tanpa autentikasi menghasilkan HTTP 401.
- AC-06.4: PATCH atau DELETE oleh pengguna yang bukan pemilik komentar menghasilkan HTTP 403.
- AC-06.5: Pemilik komentar dapat memperbarui komentar miliknya.
- AC-06.6: Pemilik komentar dapat menghapus komentar miliknya.
- AC-06.7: GET `/api/cards/<id>/comments` mengembalikan daftar komentar dengan format `{"data": [...]}`.

Ketentuan owner-only berlaku pada operasi edit dan delete. Administrator tidak otomatis memperoleh hak untuk mengedit atau menghapus komentar milik pengguna lain.

### FR-07 — Notifications

**Classification:** `[REQUIRED]`  
**Blueprint:** `notifications`  
**Frontend components/hooks:** `NotificationBell.tsx`, `useNotifications.ts`

| ID | Requirement |
|---|---|
| FR-07.1 | Pengguna dapat mengambil daftar notifikasi miliknya. |
| FR-07.2 | Daftar notifikasi harus mendukung pagination dengan `page` dan `per_page`. |
| FR-07.3 | Pengguna dapat menandai notifikasi sebagai telah dibaca. |
| FR-07.4 | Frontend melakukan polling notifikasi setiap 30 detik. |
| FR-07.5 | Notification bell menampilkan jumlah notifikasi yang belum dibaca. |

**Required API endpoints**

| Method | Path | Description |
|---|---|---|
| GET | `/api/notifications?page=<page>&per_page=<per_page>` | Mengambil notifikasi pengguna dengan pagination. |
| PATCH | `/api/notifications/<id>/read` | Menandai satu notifikasi sebagai telah dibaca. |

**Acceptance Criteria**

- AC-07.1: GET `/api/notifications?page=1&per_page=10` menghasilkan HTTP 200.
- AC-07.2: Hasil pagination hanya memuat notifikasi milik pengguna yang sedang login.
- AC-07.3: PATCH `/api/notifications/<id>/read` memperbarui status notifikasi terkait.
- AC-07.4: Pengguna tidak dapat membaca atau mengubah notifikasi milik pengguna lain.
- AC-07.5: `useNotifications.ts` melakukan request saat komponen diinisialisasi dan mengulangi polling setiap 30 detik selama pengguna terautentikasi.
- AC-07.6: Notification bell menunjukkan unread count sesuai data notifikasi yang diterima.

**Implementation Decisions**

- `[DECISION]` Default nilai pagination dapat menggunakan `page=1` dan `per_page=20`.
- `[DECISION]` Endpoint `PATCH /api/notifications/read-all` dapat ditambahkan sebagai fitur tambahan, tetapi bukan endpoint wajib.
- `[DECISION]` Jenis event notifikasi dan kondisi pembuatannya perlu ditentukan dalam design document. Jenis event tambahan di luar dua event di bawah bersifat `[UNCONFIRMED]` hingga brief memberikan definisi yang lebih rinci.

**Notification Generation — Implementation Decisions**

Brief menetapkan kebutuhan notification bell dan unread count, tetapi tidak mendefinisikan event type secara eksplisit. Dua trigger berikut ditetapkan sebagai keputusan implementasi untuk memastikan notification bell dapat menampilkan data yang bermakna:

| ID | Trigger | Classification |
|---|---|---|
| FR-07.6 | Notifikasi dibuat ketika sebuah card ditugaskan kepada pengguna (`card_assigned`). | `[DECISION]` |
| FR-07.7 | Notifikasi dibuat ketika komentar ditambahkan pada card yang ditugaskan kepada pengguna (`comment_added`). | `[DECISION]` |

Pembuatan notifikasi dilakukan oleh service layer, bukan langsung dari route handler.

**Acceptance Criteria — Notification Generation**

- AC-07.7: Setelah card ditugaskan kepada pengguna B oleh pengguna A, pengguna B memiliki setidaknya satu notifikasi dengan `is_read = false` yang merujuk pada card tersebut.
- AC-07.8: Setelah komentar ditambahkan pada card, seluruh pengguna yang ditugaskan pada card tersebut — kecuali pembuat komentar — menerima notifikasi baru dengan `is_read = false`.
- AC-07.9: Notifikasi yang dibuat dari dua trigger di atas muncul pada `GET /api/notifications` milik penerima dan meningkatkan unread count pada notification bell.

### FR-08 — Board Analytics

**Classification:** `[REQUIRED]`  
**Blueprint:** `analytics`  
**Frontend page:** `/boards/[id]` — analytics panel untuk administrator

| ID | Requirement |
|---|---|
| FR-08.1 | Board Administrator dapat melihat analytics board. |
| FR-08.2 | Analytics menampilkan total card pada setiap kolom. |
| FR-08.3 | Analytics menampilkan jumlah card yang selesai pada minggu berjalan. |
| FR-08.4 | Analytics menampilkan aktivitas anggota board. |
| FR-08.5 | Perhitungan analytics menggunakan SQLAlchemy joins di service layer. |

**Required API endpoint**

| Method | Path | Description |
|---|---|---|
| GET | `/api/boards/<id>/analytics` | Mengambil analytics sebuah board. |

**Acceptance Criteria**

- AC-08.1: Board Administrator dapat mengakses endpoint analytics board miliknya.
- AC-08.2: Pengguna yang tidak memiliki hak administrator ditolak dengan HTTP 403.
- AC-08.3: Response menggunakan envelope `{"data": {...}}`.
- AC-08.4: Analytics memuat total card per kolom.
- AC-08.5: Analytics memuat angka card yang selesai pada minggu berjalan.
- AC-08.6: Analytics memuat data aktivitas anggota.
- AC-08.7: Query perhitungan analytics berada pada service layer dan menggunakan SQLAlchemy joins.

**Open Definitions**

- `[UNCONFIRMED]` Definisi card yang dianggap selesai belum ditentukan. Tidak boleh menganggap setiap perubahan `updated_at` sebagai penyelesaian card karena update biasa juga mengubah timestamp.
- `[UNCONFIRMED]` Rentang aktivitas anggota yang harus ditampilkan belum ditentukan.
- `[DECISION]` `ActivityLog` atau mekanisme pencatatan event lain dapat digunakan jika dibutuhkan untuk menghasilkan member activity yang akurat.
- `[DECISION]` Setelah definisi penyelesaian card ditentukan, sistem dapat menggunakan event completion atau field khusus untuk mencatat waktu penyelesaian.

### FR-09 — My Tasks

**Classification:** `[REQUIRED]`  
**Blueprint:** `cards`  
**Frontend page:** `/my-tasks`

| ID | Requirement |
|---|---|
| FR-09.1 | Pengguna dapat melihat card yang ditugaskan kepadanya. |
| FR-09.2 | My Tasks mengambil data melalui endpoint `GET /api/cards?assignee=me`. |
| FR-09.3 | Daftar tugas dikelompokkan berdasarkan nama board. |

**Required API endpoint**

| Method | Path | Description |
|---|---|---|
| GET | `/api/cards?assignee=me` | Mengambil card yang ditugaskan kepada pengguna saat ini. |

**Acceptance Criteria**

- AC-09.1: Endpoint hanya mengembalikan card yang ditugaskan kepada pengguna terautentikasi.
- AC-09.2: Pengguna tidak dapat memperoleh tugas milik pengguna lain.
- AC-09.3: Card yang telah dihapus tidak ditampilkan.
- AC-09.4: Hasil kosong menghasilkan HTTP 200 dengan `{"data": []}`.
- AC-09.5: Frontend mengelompokkan daftar card berdasarkan board name.

**Implementation Decisions**

- `[DECISION]` Gunakan tabel `CardAssignment` untuk menghubungkan card dan pengguna.
- `[DECISION]` Karena brief tidak memberikan endpoint khusus untuk membuat assignment, endpoint penugasan dapat dirancang, misalnya:
  - `POST /api/cards/<id>/assignees`
  - `DELETE /api/cards/<id>/assignees/<user_id>`

Endpoint tambahan tersebut harus ditetapkan dalam design document dan tidak boleh dicampur dengan daftar endpoint wajib.

### FR-10 — Card Search

**Classification:** `[REQUIRED]`  
**Blueprint:** `cards`  
**Frontend page:** `/boards/[id]`

| ID | Requirement |
|---|---|
| FR-10.1 | Pengguna dapat mencari card pada board. |
| FR-10.2 | Frontend menerapkan debounce selama 300 ms sebelum mengirim request pencarian. |

**Implementation Decision — API**

Brief menetapkan kebutuhan pencarian card, tetapi tidak memberikan path backend search secara eksplisit. Path berikut digunakan sebagai keputusan desain:

| Method | Path | Description |
|---|---|---|
| GET | `/api/boards/<id>/cards/search?q=<query>` | Mencari card berdasarkan judul pada board tertentu. |

**Acceptance Criteria**

- AC-10.1: Pengguna dapat memasukkan kata kunci untuk mencari card pada board.
- AC-10.2: Frontend tidak mengirim request sebelum 300 ms berlalu sejak input terakhir.
- AC-10.3: Hasil pencarian hanya berasal dari board yang dapat diakses pengguna.
- AC-10.4: Hasil pencarian tidak mencakup card yang telah dihapus.

**Implementation Decisions**

- `[DECISION]` Pencarian dilakukan berdasarkan judul card.
- `[DECISION]` Pencarian dapat dibuat case-insensitive.
- `[DECISION]` Gunakan endpoint per-board seperti yang tercantum di atas.

### FR-11 — Backend Health Check

**Classification:** `[REQUIRED]`  
**Backend application-level route**

| Method | Path | Description |
|---|---|---|
| GET | `/api/health` | Memastikan backend yang telah di-deploy dapat merespons. |

Endpoint health tidak menambah Blueprint kesembilan. Endpoint dapat didaftarkan pada application-level route. Deliverable deployment secara eksplisit mewajibkan verifikasi `GET /api/health` dengan HTTP 200 pada public backend URL, sehingga endpoint ini diklasifikasikan sebagai `[REQUIRED]`.

**Acceptance Criteria**

- AC-11.1: GET `/api/health` pada public deployment menghasilkan HTTP 200.
- AC-11.2: Endpoint dapat diverifikasi menggunakan Postman dengan public backend URL.

## 3. Non-Functional Requirements

### NFR-01 — Security

- NFR-01.1 `[REQUIRED]`: Password harus disimpan dalam bentuk hash.
- NFR-01.2 `[REQUIRED]`: Login menghasilkan JWT yang memiliki expiry.
- NFR-01.3 `[REQUIRED]`: Endpoint terlindungi memerlukan autentikasi.
- NFR-01.4 `[REQUIRED]`: Response profile dan response user tidak boleh membocorkan password.
- NFR-01.5 `[DECISION]`: Gunakan bcrypt untuk hashing password.

**Acceptance Criteria:** Password tersimpan sebagai hash; JWT memiliki expiry; endpoint terlindungi menolak request tanpa token valid; response tidak memuat password atau password hash.

### NFR-02 — Backend Architecture

- NFR-02.1 `[REQUIRED]`: Backend disusun menggunakan tepat delapan feature Blueprints: `auth`, `boards`, `columns`, `cards`, `comments`, `notifications`, `analytics`, `users`.
- NFR-02.2 `[REQUIRED]`: Setiap Blueprint memiliki tiga file utama: `routes.py`, `service.py`, dan `schema.py`.
- NFR-02.3 `[REQUIRED]`: `routes.py` menangani HTTP request dan response.
- NFR-02.4 `[REQUIRED]`: `service.py` menangani business logic dan query database.
- NFR-02.5 `[REQUIRED]`: `schema.py` menangani validasi dan serialisasi menggunakan Marshmallow.

**Acceptance Criteria:** Delapan Blueprint tersedia dan masing-masing memiliki tiga file tersebut. Pemisahan tanggung jawab routes, services, dan schemas dapat diperiksa dari struktur kode.

### NFR-03 — API Response Format

- NFR-03.1 `[REQUIRED]`: Semua success response menggunakan format `{"data": ...}`.
- NFR-03.2 `[REQUIRED]`: Semua error response menggunakan format `{"error": "..."}`.
- NFR-03.3 `[REQUIRED]`: API menggunakan HTTP status code yang sesuai dengan hasil operasi.

**Acceptance Criteria:** Semua endpoint yang diuji menggunakan JSON envelope yang konsisten, termasuk health, authentication, board, column, card, comment, notification, analytics, dan user.

### NFR-04 — Frontend Architecture

- NFR-04.1 `[REQUIRED]`: Frontend memiliki halaman `/register`, `/login`, `/`, `/boards/[id]`, `/my-tasks`, dan `/profile`.
- NFR-04.2 `[REQUIRED]`: Dashboard `/` menggunakan Server Component.
- NFR-04.3 `[REQUIRED]`: Board Detail `/boards/[id]` menggunakan Server Component untuk data fetching yang tidak memerlukan interaktivitas client.
- NFR-04.4 `[REQUIRED]`: `CardDetailModal.tsx` merupakan Client Component.
- NFR-04.5 `[REQUIRED]`: `CommentList.tsx` dikomposisikan di dalam `BaseModal.tsx` dan ditampilkan melalui Card Detail Modal.
- NFR-04.6 `[REQUIRED]`: Shared components mencakup `BaseButton`, `BaseBadge`, dan `BaseModal`.
- NFR-04.7 `[REQUIRED]`: Custom hooks mencakup `useDragAndDrop`, `useNotifications`, dan `useErrorHandler`.
- NFR-04.8 `[REQUIRED]`: API calls menggunakan typed `apiClient.ts`.

**Acceptance Criteria:** Struktur frontend memiliki halaman, shared components, hooks, dan modal yang telah ditentukan. Dashboard dan Board Detail tetap menggunakan Server Components untuk pekerjaan server-side yang sesuai.

### NFR-05 — API Client and Authentication Context

- NFR-05.1 `[REQUIRED]`: `apiClient.ts` menggunakan `NEXT_PUBLIC_API_BASE_URL` untuk Client Components.
- NFR-05.2 `[REQUIRED]`: `apiClient.ts` menggunakan `API_BASE_URL` untuk Server Components.
- NFR-05.3 `[REQUIRED]`: API client melampirkan Authorization Bearer token ketika token tersedia.
- NFR-05.4 `[REQUIRED]`: Error non-2xx diproses melalui typed `ApiError`.
- NFR-05.5 `[REQUIRED]`: JWT disimpan dalam AuthContext setelah login berhasil.

**Authentication Implementation Decision**

`AuthContext` merupakan state frontend dan tidak dapat langsung dibaca oleh Server Components. Browser `localStorage` juga tidak tersedia di lingkungan Server Components.

Untuk menjaga kompatibilitas server dan client:

1. Setelah login, frontend menyimpan JWT pada AuthContext sebagaimana diminta brief.
2. `[DECISION]` Frontend juga dapat menggunakan Next.js Route Handler untuk menetapkan JWT ke Secure, HttpOnly, SameSite cookie.
3. Server Components membaca cookie pada request server dan meneruskan token ke `apiClient.ts`.
4. Client Components menggunakan token yang tersedia melalui AuthContext untuk mengirim Authorization Bearer header.
5. `[DECISION]` Mekanisme session bootstrap dapat digunakan untuk menyelaraskan status AuthContext setelah refresh.
6. Logout membersihkan AuthContext dan cookie melalui mekanisme frontend.

**Acceptance Criteria:** Server Components dapat mengakses data yang memerlukan autentikasi tanpa mengandalkan browser localStorage; Client Components dapat menggunakan AuthContext untuk request terautentikasi.

### NFR-06 — Drag and Drop

- NFR-06.1 `[REQUIRED]`: Drag-and-drop menggunakan native HTML5 Drag and Drop API.
- NFR-06.2 `[REQUIRED]`: Perubahan UI dilakukan secara optimistic setelah drop.
- NFR-06.3 `[REQUIRED]`: Jika API gagal, UI mengembalikan card ke posisi sebelumnya.

**Acceptance Criteria:** Card dapat dipindah antar-kolom; frontend mengirim PATCH `/api/cards/<id>/position`; perubahan tersimpan setelah reload; kegagalan API menyebabkan rollback UI.

### NFR-07 — Notifications

- NFR-07.1 `[REQUIRED]`: Hook `useNotifications.ts` melakukan polling setiap 30 detik.
- NFR-07.2 `[REQUIRED]`: `NotificationBell.tsx` menampilkan unread count.
- NFR-07.3 `[REQUIRED]`: Polling memiliki cleanup yang tepat ketika komponen dilepas atau pengguna logout.

**Acceptance Criteria:** Notifikasi diperbarui sesuai interval; polling berhenti ketika tidak lagi diperlukan; unread count sesuai respons API.

### NFR-08 — Testing

- NFR-08.1 `[REQUIRED]`: Backend unit dan integration tests menggunakan pytest.
- NFR-08.2 `[REQUIRED]`: `pytest -v` harus berhasil.
- NFR-08.3 `[REQUIRED]`: Comment tests mencakup HTTP 201, 400, 401, dan 403.
- NFR-08.4 `[REQUIRED]`: Playwright menjalankan E2E tests terhadap deployed frontend.
- NFR-08.5 `[REQUIRED]`: Playwright tidak menggunakan `waitForTimeout`.
- NFR-08.6 `[REQUIRED]`: Hasil testing Playwright tersedia dalam HTML report.

**Acceptance Criteria — Comment Tests**

| Test | Expected Result |
|---|---|
| Comment berhasil dibuat | HTTP 201 |
| Comment tanpa content | HTTP 400 |
| Membuat comment tanpa login | HTTP 401 |
| Mengedit atau menghapus comment yang bukan miliknya | HTTP 403 |

**Acceptance Criteria — Playwright Authentication**

Empat skenario wajib:

1. Login berhasil dan pengguna diarahkan ke halaman yang benar.
2. Kredensial salah menghasilkan pesan error.
3. Pengguna yang belum login diarahkan dari halaman terlindungi.
4. Setelah logout, pengguna tidak dapat kembali mengakses halaman terlindungi.

**Acceptance Criteria — Eight-Step Kanban Journey**

Cakupan perjalanan Kanban delapan langkah `[REQUIRED]` wajib terpenuhi dalam Playwright test suite. Urutan dan pengelompokan langkah merupakan fleksibilitas implementasi `[DECISION]` dan dapat disesuaikan saat `tasks.md` disusun, tetapi seluruh delapan langkah harus tetap tercakup:

1. Login menggunakan akun yang valid.
2. Membuat board baru.
3. Menambahkan kolom pertama.
4. Menambahkan kolom kedua.
5. Membuat card pada kolom pertama.
6. Memindahkan card ke kolom kedua menggunakan drag-and-drop.
7. Reload board dan memverifikasi posisi card tetap tersimpan; membuka card dan menambahkan serta mengedit komentar.
8. Mencari card dan memverifikasi notification bell menampilkan status unread sesuai data.

Kedelapan langkah ini wajib tercakup dalam test suite. Urutan dan pemecahan langkah merupakan keputusan implementasi `[DECISION]` dan dapat disesuaikan saat `tasks.md` disusun, tetapi seluruh fitur wajib dalam brief harus tetap tercakup.

### NFR-09 — Deployment

- NFR-09.1 `[REQUIRED]`: Backend Flask di-deploy ke Railway.
- NFR-09.2 `[REQUIRED]`: Frontend Next.js di-deploy ke Vercel.
- NFR-09.3 `[REQUIRED]`: Database migration diterapkan melalui `flask db upgrade`.
- NFR-09.4 `[REQUIRED]`: Konfigurasi deployment menggunakan environment variables.
- NFR-09.5 `[REQUIRED]`: Tidak ada secret yang ditanamkan ke frontend bundle.

**Acceptance Criteria**

- Backend memiliki public URL.
- GET `/api/health` menghasilkan HTTP 200.
- POST `/api/auth/register` dan POST `/api/auth/login` berhasil diverifikasi menggunakan Postman.
- Semua delapan Blueprint dapat diakses dan menggunakan JSON envelope yang ditentukan.
- Frontend memiliki public Vercel URL.
- Seluruh halaman wajib dapat dibuka.
- Fitur inti bekerja pada desktop dan mobile.
- Playwright E2E berhasil dijalankan terhadap aplikasi live.

## 4. Data Model

### 4.1 Entities

Tipe primary key yang tidak disebut secara eksplisit oleh brief merupakan keputusan implementasi. Dua pengecualian berlaku:

1. `Card.id` wajib UUID karena dinyatakan secara eksplisit dalam assignment brief.
2. `Column.id` wajib UUID karena `CardPositionSchema.column_id` — yang merupakan kontrak wajib pada endpoint `PATCH /api/cards/<id>/position` — memvalidasi `column_id` sebagai UUID. Agar tipe di API dan database konsisten, `Column.id` harus bertipe UUID. Ini merupakan konsekuensi langsung dari persyaratan wajib tersebut, bukan pilihan bebas.

Semua primary key entitas lain bersifat keputusan implementasi dan dapat menggunakan Integer autoincrement.

| Entity | Attribute | Type | Classification |
|---|---|---|---|
| User | id | Integer PK | `[DECISION]` |
| User | name | String | `[REQUIRED]` |
| User | email | String, unique | `[REQUIRED]` |
| User | password_hash | String | `[REQUIRED]` |
| User | avatar_url | String, nullable | `[DECISION]` |
| Board | id | Integer PK | `[DECISION]` |
| Board | name | String | `[REQUIRED]` |
| Board | description | Text, nullable | `[DECISION]` |
| Board | created_by | FK to User | `[DECISION]` |
| Board | created_at | DateTime | `[DECISION]` |
| BoardMembership | board_id | FK to Board | `[DECISION]` |
| BoardMembership | user_id | FK to User | `[DECISION]` |
| BoardMembership | role | Enum(member, administrator) | `[DECISION]` |
| Column | id | UUID PK | `[REQUIRED]` — diperlukan agar konsisten dengan `CardPositionSchema.column_id` yang memvalidasi UUID |
| Column | board_id | FK to Board | `[REQUIRED]` |
| Column | name | String | `[REQUIRED]` |
| Column | order | Float | `[REQUIRED]` |
| Card | id | UUID PK | `[REQUIRED]` |
| Card | column_id | FK to Column UUID | `[REQUIRED]` |
| Card | title | String | `[REQUIRED]` |
| Card | description | Text, nullable | `[DECISION]` |
| Card | order | Float | `[REQUIRED]` |
| Card | created_at | DateTime | `[REQUIRED]` |
| Card | updated_at | DateTime | `[REQUIRED]` |
| Card | deleted_at | DateTime, nullable | `[REQUIRED]` |
| CardAssignment | card_id | FK to Card UUID | `[DECISION]` |
| CardAssignment | user_id | FK to User | `[DECISION]` |
| Comment | id | Integer PK | `[DECISION]` |
| Comment | card_id | FK to Card UUID | `[DECISION]` |
| Comment | user_id | FK to User | `[DECISION]` |
| Comment | body | Text | `[REQUIRED]` |
| Comment | created_at | DateTime | `[DECISION]` |
| Comment | updated_at | DateTime | `[DECISION]` |
| Notification | id | Integer PK | `[DECISION]` |
| Notification | recipient_id | FK to User | `[DECISION]` |
| Notification | is_read | Boolean | `[DECISION]` |
| Notification | created_at | DateTime | `[DECISION]` |
| Notification | actor_id | FK to User, nullable | `[DECISION]` — pengguna yang memicu notifikasi (misalnya, yang melakukan assignment atau menambahkan komentar). |
| Notification | card_id | FK to Card UUID, nullable | `[DECISION]` — card yang menjadi konteks notifikasi; diperlukan agar frontend dapat melakukan navigasi ke card terkait. |
| Notification | event_type | String, nullable | `[DECISION]` — tipe event pemicu notifikasi (contoh: `card_assigned`, `comment_added`). Jenis event tambahan bersifat `[UNCONFIRMED]`. |
| ActivityLog | id | Integer PK | `[DECISION]` |
| ActivityLog | board_id | FK to Board | `[DECISION]` |
| ActivityLog | user_id | FK to User | `[DECISION]` |
| ActivityLog | event_type | String | `[DECISION]` |
| ActivityLog | created_at | DateTime | `[DECISION]` |

`ActivityLog` bersifat opsional sebagai model implementasi untuk mendukung perhitungan member activity dan event penyelesaian card setelah definisinya dipastikan.

### 4.2 Entity Relationships

```text
User
├── BoardMembership ── Board
├── CardAssignment ─── Card
├── Comment ────────── Card
├── Notification
└── ActivityLog

Board
├── Column
│    └── Card
│         ├── CardAssignment
│         └── Comment
└── ActivityLog
```

### 4.3 Database Constraints

- `[REQUIRED]` `Card.id` menggunakan UUID primary key.
- `[REQUIRED]` `Column.id` menggunakan UUID primary key — konsekuensi langsung dari `CardPositionSchema.column_id` yang memvalidasi UUID pada endpoint `PATCH /api/cards/<id>/position`.
- `[REQUIRED]` `Card.order` menggunakan Float.
- `[REQUIRED]` `Column.order` menggunakan Float untuk mendukung Float order strategy.
- `[DECISION]` `BoardMembership` memiliki unique constraint pada kombinasi `board_id` dan `user_id`.
- `[DECISION]` `CardAssignment` memiliki unique constraint pada kombinasi `card_id` dan `user_id`.
- `[DECISION]` `Card.deleted_at` digunakan sebagai soft-delete marker.
- `[DECISION]` Query card aktif harus memfilter `deleted_at IS NULL`.
- `[DECISION]` Penghapusan parent board atau column menghapus seluruh child records melalui cascade dalam transaksi.
- `[DECISION]` Penghapusan card individual menggunakan soft delete; penghapusan parent menggunakan cascade permanen.

### 4.4 Float Order Strategy

Float digunakan untuk menentukan posisi kolom dan card.

Contoh penyisipan di antara dua nilai:

```text
A.order = 1.0
B.order = 2.0

new_order = (1.0 + 2.0) / 2.0
new_order = 1.5
```

Contoh penambahan setelah nilai terakhir:

```text
B.order = 2.0
new_order = 2.0 + 1.0
new_order = 3.0
```

Contoh penambahan sebelum nilai pertama:

```text
A.order = 1.0
new_order = 1.0 / 2.0
new_order = 0.5
```

Strategi midpoint dapat mengurangi kebutuhan pembaruan seluruh record pada operasi reorder. `[DECISION]` Rebalancing harus tersedia apabila presisi Float mulai membatasi penyisipan posisi baru.

### 4.5 CardPositionSchema Contract

```python
class CardPositionSchema(Schema):
    column_id = fields.UUID(required=True)
    order = fields.Float(
        required=True,
        validate=validate.Range(min=0, min_inclusive=False)
    )
```

Schema tersebut memvalidasi bentuk UUID dan angka Float positif. Service layer tetap harus memeriksa apakah kolom tujuan benar-benar ada dan dapat diakses pengguna.

## 5. Backend Architecture

### 5.1 Required Blueprint Structure

Struktur direktori mengikuti rubric assignment:

```text
backend/
└── app/
    ├── blueprints/
    │   ├── auth/
    │   │   ├── routes.py
    │   │   ├── service.py
    │   │   └── schema.py
    │   ├── boards/
    │   │   ├── routes.py
    │   │   ├── service.py
    │   │   └── schema.py
    │   ├── columns/
    │   │   ├── routes.py
    │   │   ├── service.py
    │   │   └── schema.py
    │   ├── cards/
    │   │   ├── routes.py
    │   │   ├── service.py
    │   │   └── schema.py
    │   ├── comments/
    │   │   ├── routes.py
    │   │   ├── service.py
    │   │   └── schema.py
    │   ├── notifications/
    │   │   ├── routes.py
    │   │   ├── service.py
    │   │   └── schema.py
    │   ├── analytics/
    │   │   ├── routes.py
    │   │   ├── service.py
    │   │   └── schema.py
    │   └── users/
    │       ├── routes.py
    │       ├── service.py
    │       └── schema.py
    ├── models.py
    └── __init__.py
```

Tepat delapan feature Blueprints diwajibkan. Health endpoint dapat didaftarkan pada level aplikasi, bukan dibuat sebagai Blueprint kesembilan.

### 5.2 Layer Responsibilities

| Layer | Responsibility |
|---|---|
| `routes.py` | Menerima HTTP request, melakukan pemanggilan service, dan mengembalikan HTTP response. |
| `service.py` | Mengelola business logic dan SQLAlchemy database queries. |
| `schema.py` | Melakukan request validation dan response serialization menggunakan Marshmallow. |

Tidak boleh meletakkan business logic dan query database langsung di dalam route handler.

### 5.3 API Response Envelope

Success:

```json
{
  "data": {}
}
```

Collection:

```json
{
  "data": []
}
```

Error:

```json
{
  "error": "Human-readable error message"
}
```

HTTP status code yang digunakan harus sesuai dengan hasil operasi. Secara khusus, comment tests harus memenuhi status 201, 400, 401, dan 403 yang dinyatakan dalam grading rubric.

## 6. Frontend Architecture

### 6.1 Required Pages

| Route | Page | Component Type |
|---|---|---|
| `/register` | Registration | Client Component |
| `/login` | Login | Client Component |
| `/` | Dashboard / Board List | Server Component |
| `/boards/[id]` | Board Detail | Server Component untuk data fetching |
| `/my-tasks` | My Tasks | Sesuai kebutuhan interaksi dan data fetching |
| `/profile` | User Profile | Sesuai kebutuhan interaksi dan data fetching |

### 6.2 Required Components

```text
frontend/
└── src/
    └── components/
        ├── shared/
        │   ├── BaseButton.tsx
        │   ├── BaseBadge.tsx
        │   └── BaseModal.tsx
        ├── cards/
        │   └── CardDetailModal.tsx
        └── comments/
            └── CommentList.tsx
```

- `BaseButton`: variants primary, secondary, dan destructive.
- `BaseBadge`: mendukung variasi warna.
- `BaseModal`: reusable modal shell.
- `CardDetailModal.tsx`: Client Component. Menerima data card yang dipilih dari response nested board (`GET /api/boards/<id>`). Komentar dimuat secara terpisah melalui `GET /api/cards/<id>/comments`.
- `CommentList.tsx`: digunakan di dalam BaseModal yang ditampilkan melalui CardDetailModal.

### 6.3 Required Custom Hooks

| Hook | Responsibility |
|---|---|
| `useDragAndDrop.ts` | Native HTML5 drag-and-drop, optimistic update, API request, dan rollback. |
| `useNotifications.ts` | Polling notifikasi setiap 30 detik. |
| `useErrorHandler.ts` | Mengubah API errors menjadi pesan yang ditampilkan dengan react-hot-toast. |

### 6.4 API Client Structure

`lib/apiClient.ts` menjadi typed fetch wrapper untuk seluruh request frontend.

Environment variables:

| Context | Environment Variable |
|---|---|
| Server Components | `API_BASE_URL` |
| Client Components | `NEXT_PUBLIC_API_BASE_URL` |

API client juga harus melampirkan Authorization Bearer token apabila tersedia dan memproses response error melalui typed `ApiError`.

## 7. Complete API Reference

### 7.1 Required Endpoints

| # | Method | Path | Blueprint |
|---:|---|---|---|
| 1 | POST | `/api/auth/register` | auth |
| 2 | POST | `/api/auth/login` | auth |
| 3 | POST | `/api/boards` | boards |
| 4 | GET | `/api/boards` | boards |
| 5 | GET | `/api/boards/<id>` | boards |
| 6 | PATCH | `/api/boards/<id>` | boards |
| 7 | DELETE | `/api/boards/<id>` | boards |
| 8 | POST | `/api/boards/<id>/columns` | columns |
| 9 | PATCH | `/api/columns/<id>` | columns |
| 10 | DELETE | `/api/columns/<id>` | columns |
| 11 | PATCH | `/api/boards/<id>/columns/reorder` | columns |
| 12 | POST | `/api/columns/<id>/cards` | cards |
| 13 | PATCH | `/api/cards/<id>` | cards |
| 14 | DELETE | `/api/cards/<id>` | cards |
| 15 | PATCH | `/api/cards/<id>/position` | cards |
| 16 | POST | `/api/cards/<id>/comments` | comments |
| 17 | PATCH | `/api/comments/<id>` | comments |
| 18 | DELETE | `/api/comments/<id>` | comments |
| 19 | GET | `/api/cards/<id>/comments` | comments |
| 20 | GET | `/api/notifications` | notifications |
| 21 | PATCH | `/api/notifications/<id>/read` | notifications |
| 22 | GET | `/api/boards/<id>/analytics` | analytics |
| 23 | GET | `/api/users/me` | users |
| 24 | PATCH | `/api/users/me` | users |
| 25 | GET | `/api/cards?assignee=me` | cards |
| 26 | GET | `/api/health` | Application-level |

### 7.2 Additional Implementation Endpoints

Path berikut merupakan keputusan desain untuk memenuhi kebutuhan frontend atau melengkapi perilaku yang tidak memiliki endpoint eksplisit pada brief.

| Method | Path | Purpose | Classification |
|---|---|---|---|
| POST | `/api/boards/<id>/members` | Menambahkan anggota board | `[DECISION]` |
| PATCH | `/api/boards/<id>/members/<user_id>` | Mengubah role anggota | `[DECISION]` |
| DELETE | `/api/boards/<id>/members/<user_id>` | Menghapus anggota | `[DECISION]` |
| POST | `/api/cards/<id>/assignees` | Menugaskan pengguna ke card | `[DECISION]` |
| DELETE | `/api/cards/<id>/assignees/<user_id>` | Menghapus assignment | `[DECISION]` |
| GET | `/api/boards/<id>/cards/search?q=<query>` | Pencarian card | `[DECISION]` |
| PATCH | `/api/notifications/read-all` | Menandai semua notifikasi telah dibaca | `[DECISION]` |

Tidak ada endpoint backend wajib untuk mengganti password profile atau endpoint `/api/auth/logout`.

## 8. Traceability Matrix

| Feature | Backend/API | Frontend | Acceptance Criteria |
|---|---|---|---|
| Register | POST `/api/auth/register` | `/register` | AC-01.1, AC-01.2, AC-01.3 |
| Login | POST `/api/auth/login` | `/login` | AC-01.4, AC-01.5 |
| Logout | Client-side session handling | AuthContext | AC-01.7 |
| Protected Routes | All authenticated endpoints | Route guards | AC-01.6 |
| User Profile | GET/PATCH `/api/users/me` | `/profile` | AC-02.1–AC-02.5 |
| Board List | GET `/api/boards` | `/` | AC-03.2 |
| Board Create | POST `/api/boards` | `/` | AC-03.1 |
| Board Detail | GET `/api/boards/<id>` | `/boards/[id]` | AC-03.3 |
| Board Update | PATCH `/api/boards/<id>` | Board Detail | AC-03.4 |
| Board Delete | DELETE `/api/boards/<id>` | Board Detail | AC-03.5 |
| Board Access Control | All board endpoints | Route guards, Board Detail | AC-03.6 |
| Board Membership | POST `/api/boards/<id>/members`, PATCH `/api/boards/<id>/members/<user_id>`, DELETE `/api/boards/<id>/members/<user_id>` `[DECISION]` | Board management UI | AC-03.7–AC-03.11 |
| Column Create | POST `/api/boards/<id>/columns` | Board Detail | AC-04.1 |
| Column Update | PATCH `/api/columns/<id>` | Board Detail | AC-04.2 |
| Column Delete | DELETE `/api/columns/<id>` | Board Detail | AC-04.3 |
| Column Reorder | PATCH `/api/boards/<id>/columns/reorder` | `useDragAndDrop` | AC-04.4, AC-04.5 |
| Card Create | POST `/api/columns/<id>/cards` | Board Detail | AC-05.1, AC-05.4, AC-05.5 |
| Card Update | PATCH `/api/cards/<id>` | `CardDetailModal.tsx` | AC-05.2 |
| Card Delete | DELETE `/api/cards/<id>` | Board Detail | AC-05.3 |
| Card Position | PATCH `/api/cards/<id>/position` | `useDragAndDrop` | AC-05.6–AC-05.10 |
| Card Assignment | POST `/api/cards/<id>/assignees`, DELETE `/api/cards/<id>/assignees/<user_id>` `[DECISION]` | Card Detail / My Tasks | AC-05.11–AC-05.14 |
| My Tasks | GET `/api/cards?assignee=me` | `/my-tasks` | AC-09.1–AC-09.5 |
| Comments | GET/POST/PATCH/DELETE comment endpoints | `CardDetailModal` → `BaseModal` → `CommentList` | AC-06.1–AC-06.7 |
| Notifications | GET `/api/notifications`, PATCH `/api/notifications/<id>/read` | `useNotifications`, `NotificationBell` | AC-07.1–AC-07.9 |
| Analytics | GET `/api/boards/<id>/analytics` | Board Detail analytics panel | AC-08.1–AC-08.7 |
| Search | GET `/api/boards/<id>/cards/search?q=` `[DECISION]` | Board search with 300 ms debounce | AC-10.1–AC-10.4 |
| Health Check | GET `/api/health` | Deployment verification | AC-11.1, AC-11.2 |

## 9. Open Questions and Resolutions

Tabel berikut mempertahankan pertanyaan dan dampak awal, sekaligus mencatat keputusan yang sudah ditetapkan pada `design.md`. Label `[DECISION]` tetap dibedakan dari ketentuan `[REQUIRED]` pada assignment brief.

| ID | Area | Pertanyaan Awal | Dampak Awal | Status dan Resolusi |
|---|---|---|---|---|
| OQ-01 | Analytics | Bagaimana definisi card yang dianggap selesai? | Menentukan perhitungan `completed_this_week`. | **Resolved — [DECISION].** Hitung Card aktif yang berada pada Column `is_done=true` dengan `completed_at` dalam minggu ISO UTC: Senin 00:00 inklusif sampai Senin berikutnya eksklusif. Lihat design §10.4. |
| OQ-02 | Analytics | Aktivitas apa yang harus dihitung sebagai member activity? | Menentukan isi analytics dan kebutuhan ActivityLog. | **Resolved — [DECISION].** Sertakan semua anggota board, termasuk nilai nol; metriknya `active_assigned_cards`, `cards_created`, dan `comments_created`. Agregasi dipisah agar join tidak menggandakan hitungan. Lihat design §10.5. |
| OQ-03 | Authorization | Hak spesifik Board Member dan Board Administrator pada setiap operasi belum dijelaskan seluruhnya. | Menentukan authorization checks pada services. | **Resolved — [DECISION].** Matriks role menetapkan hak Board Member dan Administrator; Member hanya menghapus Card miliknya dan hanya dapat menghapus Column kosong, sedangkan Administrator memiliki hak administrasi Board, membership, analytics, penghapusan Card anggota lain, dan Column populated. Edit/delete Comment tetap owner-only untuk kedua role. Lihat design §1.4, §6.1, §7.4–§7.5. |
| OQ-04 | Column Reorder | Format payload reorder yang paling sesuai belum ditetapkan oleh brief. | Menentukan kontrak API dan strategi Float order. | **Resolved — [DECISION].** `PATCH /api/boards/<id>/columns/reorder` menggunakan payload `{"ordered_ids": ["uuid-1", "uuid-2"]}`; ID yang dikirim harus valid untuk Board terkait. Lihat design §6.1. |
| OQ-05 | Assignment | Endpoint penugasan card belum disediakan secara eksplisit. | Menentukan cara pengguna mendapatkan card di My Tasks. | **Resolved — [DECISION]; endpoint tambahan, bukan endpoint wajib brief.** Gunakan `POST /api/cards/<id>/assignees` (201) dan `DELETE /api/cards/<id>/assignees/<user_id>` (200); non-member ditolak (400), assignment duplikat ditolak (409), dan database menerapkan unique constraint. Lihat design §4.3, §6.1, §9. |
| OQ-06 | Notifications | Dua trigger notifikasi (`card_assigned` dan `comment_added`) telah ditetapkan sebagai `[DECISION]` pada FR-07. Jenis event tambahan di luar kedua trigger tersebut masih bersifat `[UNCONFIRMED]`. | Jenis event tambahan perlu dikonfirmasi sebelum implementasi diperluas. | **Resolved untuk cakupan MVP.** Hanya `card_assigned` dan `comment_added` menghasilkan notifikasi. Jenis event tambahan tetap `[UNCONFIRMED]` dan tidak ditambahkan ke MVP. Lihat design §4.4, §9.5, §11.1. |
| OQ-07 | Card Deletion | Soft-delete ditetapkan sebagai keputusan implementasi, bukan aturan eksplisit brief. | Menentukan perilaku DELETE dan cascade. | **Resolved — [DECISION], bukan [REQUIRED] brief.** Penghapusan Card individual memakai `deleted_at` dan query aktif mengecualikan Card terhapus; penghapusan Board/Column memakai cascade permanen dalam transaksi. Lihat design §4.3–§4.5. |
| OQ-08 | Search | Path search tidak ditetapkan dalam daftar API backend. | Menentukan kontrak endpoint pencarian. | **Resolved — [DECISION].** Gunakan `GET /api/boards/<id>/cards/search?q=<query>`; pencarian dibatasi pada Board yang dapat diakses, tidak menampilkan Card terhapus, dan frontend menerapkan debounce 300 ms. Pencarian berdasarkan judul; case-insensitive merupakan pilihan implementasi. Lihat design §6.1, §8.7. |
| OQ-09 | Authentication | Strategi token sharing antara Server Components dan Client Components perlu difinalisasi. | Menentukan cookie, route handler, dan session bootstrap. | **Resolved — persyaratan brief dipertahankan.** JWT disimpan dalam AuthContext; Client Components memakai `NEXT_PUBLIC_API_BASE_URL` dan Bearer JWT; Server Components memakai `API_BASE_URL` privat dan token dari cookie HttpOnly `rt_session`. Cookie mirror dan Route Handler session merupakan `[DECISION]` untuk kebutuhan SSR, bukan pengganti JWT di AuthContext. Lihat design §2.3, §7.2, §7.6, §8.6, §12.2. |

**Catatan klasifikasi:** endpoint Assignment, soft-delete, payload reorder, path Search, dan cookie mirror adalah keputusan desain tambahan (`[DECISION]`), bukan persyaratan wajib baru. OQ-06 hanya ditutup untuk lingkup MVP; event di luar dua trigger tetap `[UNCONFIRMED]`.
## 10. Project Deliverables

### 10.1 Specification Documents

Folder `/specs` wajib memiliki:

```text
specs/
├── requirements.md
├── design.md
├── tasks.md
└── CHANGELOG.md
```

Acceptance criteria harus terhubung ke route Flask atau page Next.js pada `design.md`. Setiap route dan page harus memiliki task terkait pada `tasks.md`.

`CHANGELOG.md` harus berisi minimal lima refinement entries, masing-masing menunjukkan kondisi before dan after.

### 10.2 Steering Guidelines

Folder `/guidelines` wajib memiliki:

```text
guidelines/
├── backend.md
├── frontend.md
└── database.md
```

Setiap guideline harus mempunyai tiga bagian:
- Rule.
- Rationale.
- Concrete RevoTask Example.

Guidelines tidak boleh saling bertentangan atau tumpang tindih.

Harus terdapat dokumentasi perbandingan terukur sebelum dan sesudah guidelines diterapkan serta violation report berisi sedikitnya tiga pelanggaran pada kode hasil AI, guideline yang dilanggar, dan perbaikan yang dilakukan.

### 10.3 Source Code Repository

Repository GitHub harus mencakup:

- Folder `/specs` dan `/guidelines`.
- Backend `app/blueprints/` dengan delapan feature folders.
- Frontend `components/shared/`, `hooks/`, dan `lib/`.
- `.gitignore` yang mengecualikan secret `.env*`, `__pycache__`, `.next/`, dan `node_modules/`.
- `.env.example` untuk backend dan frontend.
- Riwayat commit bermakna yang mencerminkan tahapan pengembangan.

### 10.4 Deployment Evidence

**Backend**
- Public Railway URL.
- Database migrations diterapkan menggunakan `flask db upgrade`.
- Semua delapan Blueprint dapat diakses.
- JSON envelope konsisten.
- GET `/api/health`, POST `/api/auth/register`, dan POST `/api/auth/login` telah diverifikasi dengan Postman.

**Frontend**
- Public Vercel URL.
- Seluruh halaman wajib dapat dimuat.
- Fitur utama terhubung ke backend deployment.
- Verifikasi desktop dan mobile melalui browser DevTools.

### 10.5 Required Live Features

Aplikasi live harus menunjukkan:
- Register dan login.
- Membuat board.
- Menambahkan kolom.
- Membuat serta memindahkan card.
- Posisi card tetap tersimpan setelah reload.
- Membuka card dan menambahkan serta mengedit komentar.
- Pencarian card.
- Notification bell dengan unread count.
- Profile management dan My Tasks.

### 10.6 Project Documentation

`README.md` harus berisi:

1. Project overview.
2. AI workflow summary.
3. Implemented features.
4. Technology stack.
5. Local backend setup.
6. Local frontend setup.
7. Migration commands.
8. Backend testing commands.
9. Frontend testing commands.
10. Playwright testing and HTML report instructions.
11. Screenshots aplikasi dan evidence deployment.

### 10.7 Testing Evidence

- `pytest -v` berhasil.
- Comment tests mencakup 201, 400, 401, dan 403.
- Playwright terhadap live Vercel URL berhasil.
- Empat authentication scenarios terpenuhi.
- Kanban journey mencakup delapan langkah.
- Tidak ada `waitForTimeout` di test suite.
- HTML report tersedia dalam repository.
- Evidence screenshot memperlihatkan hasil pengujian.

## 11. Final Consistency Rules

Sebelum dokumen ini diteruskan ke design dan tasks, seluruh dokumen turunan harus mempertahankan aturan berikut:

1. `Card.id` selalu UUID.
2. `Column.id` menggunakan UUID karena diperlukan oleh `CardPositionSchema.column_id` — ini adalah `[REQUIRED]`, bukan `[DECISION]`.
3. `Card.order` dan `Column.order` menggunakan Float.
4. Nama field posisi selalu `order`, bukan `position`.
5. Card memiliki `created_at`, `updated_at`, dan `deleted_at`.
6. CardPositionSchema memvalidasi UUID `column_id` dan positive Float `order`.
7. Analytics menggunakan path `GET /api/boards/<id>/analytics`.
8. Column reorder menggunakan path `PATCH /api/boards/<id>/columns/reorder`.
9. Card position menggunakan path `PATCH /api/cards/<id>/position`.
10. Profile endpoint hanya memperbarui name dan email; tidak menyediakan password change.
11. Edit dan delete komentar dibatasi kepada pemilik komentar.
12. Notifications mendukung pagination `page` dan `per_page`.
13. Notification polling berjalan setiap 30 detik.
14. `CardDetailModal.tsx` merupakan Client Component dan menggunakan `CommentList.tsx` di dalam `BaseModal.tsx`. Data card diterima dari response nested board `GET /api/boards/<id>`.
15. Dashboard dan Board Detail menggunakan Server Components sesuai kebutuhan data fetching.
16. Semua success dan error API mengikuti JSON envelope yang diwajibkan.
17. Semua requirement wajib memiliki acceptance criterion.
18. Semua keputusan implementasi yang belum ditentukan brief harus diberi label `[DECISION]`.
19. Semua detail yang belum jelas harus dicatat sebagai `[UNCONFIRMED]`.
20. Tidak boleh menambahkan endpoint, field, atau hak akses tambahan sebagai persyaratan wajib tanpa dasar dari assignment brief.
21. Dua trigger notifikasi (`card_assigned`, `comment_added`) ditetapkan sebagai `[DECISION]`. Jenis event tambahan bersifat `[UNCONFIRMED]` hingga brief memberikan definisi lebih lanjut.

**End of Requirements Analysis v4 — Corrected**
