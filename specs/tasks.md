# RevoTask — Implementation Tasks

**Versi:** 1.0  
**Requirements:** `specs/requirements.md` v4 — Corrected  
**Technical Design:** `specs/design.md` v1.0  
**Status:** Draft — menunggu penyelesaian specification blockers

---

## Petunjuk Pengerjaan

- Kerjakan task berdasarkan urutan fase dan dependency.
- Tandai `[x]` hanya setelah implementasi dan verifikasi selesai.
- Jangan menandai task selesai hanya karena file atau endpoint sudah dibuat.
- Setiap endpoint harus diuji untuk jalur berhasil dan jalur gagal yang relevan.
- Pertahankan pemisahan `routes.py`, `service.py`, dan `schema.py`.
- Jangan membuat Blueprint kesembilan.
- Pertahankan label `[REQUIRED]`, `[DECISION]`, dan `[UNCONFIRMED]` dari dokumen spesifikasi.
- Task yang ditandai **BLOCKER** harus diselesaikan sebelum implementasi terkait dimulai.

### Prioritas

| Label | Arti |
|---|---|
| P0 | Blocker atau fondasi yang harus diselesaikan lebih dahulu |
| P1 | Implementasi fitur wajib |
| P2 | Dokumentasi, evidence, dan penyempurnaan deliverable |

---

# Phase 0 — Specification Alignment

Fase ini harus diselesaikan sebelum implementasi autentikasi dan kontrak API difinalisasi.

- [x] **T001 [P0] — Rekonsiliasi autentikasi dengan assignment brief asli.**
  - Brief asli mewajibkan login melalui `POST /api/auth/login` dan penyimpanan JWT pada `AuthContext`.
  - Brief asli mewajibkan `NEXT_PUBLIC_API_BASE_URL` untuk Client Components, `API_BASE_URL` untuk Server Components, dan Authorization Bearer ketika token tersedia.
  - Keputusan final: JWT disimpan dalam AuthContext; cookie HttpOnly `rt_session` menjadi salinan token untuk kebutuhan Server Components dan session bootstrap.
  - Client Components memanggil Flask langsung melalui `NEXT_PUBLIC_API_BASE_URL`; tidak menggunakan BFF proxy untuk seluruh API request.
  - Server Components memakai `serverApiClient.ts`, `API_BASE_URL`, dan cookie HttpOnly.
  - `requirements.md` dipertahankan karena NFR-05-nya sesuai dengan brief asli; desain BFF-only sebelumnya yang harus dikoreksi.
- [x] **T002 [P0] — Sinkronisasi Open Questions.**
  - Tabel OQ-01 sampai OQ-09 pada `requirements.md` mempertahankan pertanyaan/dampak awal dan mencatat status serta resolusi.
  - Tabel status keputusan `design.md` §14.3 telah dilengkapi untuk seluruh OQ-01 sampai OQ-09.
  - OQ-04 menetapkan payload `ordered_ids`; OQ-05 menetapkan endpoint Assignment tambahan berlabel `[DECISION]`; OQ-08 menetapkan path Search dan debounce.
  - OQ-06 diselesaikan untuk cakupan MVP; jenis event tambahan tetap `[UNCONFIRMED]` dan tidak dinaikkan menjadi requirement.
  - OQ-07, OQ-05, OQ-04, dan OQ-08 tetap berstatus keputusan implementasi (`[DECISION]`), bukan persyaratan wajib assignment brief.
  - OQ-09 diselaraskan dengan keputusan hybrid hasil T001: JWT AuthContext dan environment variable sesuai brief; cookie HttpOnly merupakan mirror SSR `[DECISION]`.

- [x] **T003 [P0] — Audit kontrak endpoint dan request payload.**
  - Memverifikasi 26 pasangan method/path `[REQUIRED]` pada requirements §7.1 dan design §6.1; seluruh pasangan harus identik dan tidak duplikat.
  - Mengaudit request body/query, autentikasi dan role, response envelope `data`/`error`, serta status HTTP pada API reference design.
  - Memisahkan endpoint tambahan `[DECISION]` dari 26 endpoint wajib; `PATCH /api/notifications/read-all` tetap opsional dan bukan endpoint wajib MVP.
  - Menerapkan kontrak autentikasi hybrid hasil T001: Client Components memanggil Flask langsung dengan Bearer JWT dari AuthContext; Server Components memakai API_BASE_URL privat dan cookie mirror `rt_session`; Route Handlers session bukan BFF proxy untuk API Flask.
  - Menyelaraskan kontrak `POST /api/session`, tabel verifikasi login deployment, diagram arsitektur, dan contoh encoding query search.

- [x] **T004 [P1] — Finalisasi traceability.**
  - Pastikan setiap requirement memiliki acceptance criterion.
  - Pastikan setiap endpoint memiliki task implementasi dan task pengujian.
  - Pastikan setiap halaman frontend memiliki task implementasi.
  - Pastikan task mengacu pada ID requirement dan acceptance criterion yang tepat.
  - Gunakan traceability matrix setelah T004 untuk menghubungkan FR/NFR, acceptance criteria, task implementasi, task pengujian, dan halaman/UI.
  - Pertahankan klasifikasi `[REQUIRED]`, `[DECISION]`, dan `[UNCONFIRMED]` sesuai requirements.md dan design.md.

## Traceability Matrix — Requirements, Design, Tasks, and Tests

Matriks ini menghubungkan requirement, acceptance criteria, kontrak API/halaman pada `design.md`, task implementasi, dan task pengujian. Satu task dapat mendukung beberapa requirement. Status `[DECISION]` tidak boleh dinaikkan menjadi `[REQUIRED]`.

### Functional Requirements

| Requirement | Acceptance Criteria | API / Design / Page | Implementation Tasks | Test Tasks |
|---|---|---|---|---|
| FR-01 Authentication | AC-01.1–AC-01.6 `[REQUIRED]`; AC-01.7 `[DECISION]` | Register/login Flask, protected endpoints; `/register`, `/login`; session cookie mirror SSR `[DECISION]` | T028–T036, T083 | T097, T107, T109 |
| FR-02 User Profile | AC-02.1–AC-02.5 | GET/PATCH `/api/users/me`; `/profile` | T037–T039, T092 | T097 |
| FR-03 Board Management | AC-03.1–AC-03.6 `[REQUIRED]`; AC-03.7–AC-03.11 membership `[DECISION]` | Board CRUD; `/`, `/boards/[id]`; membership endpoints `[DECISION]` | T040–T046, T085 | T098, T108 |
| FR-04 Column Management | AC-04.1–AC-04.5 | Column create/update/delete/reorder; `/boards/[id]` | T047–T051, T086, T088 | T099, T108 |
| FR-05 Card Management | AC-05.1–AC-05.10 `[REQUIRED]`; AC-05.11–AC-05.14 assignment `[DECISION]` | Card CRUD/position; assignment endpoint `[DECISION]`; `/boards/[id]`, `/my-tasks` | T052–T060, T087, T088, T091 | T100, T101, T108 |
| FR-06 Comments | AC-06.1–AC-06.7 | Comment create/read/update/delete; CardDetailModal, CommentList, BaseModal | T063–T065, T089, T090 | T102, T108 |
| FR-07 Notifications | AC-07.1–AC-07.6 `[REQUIRED]`; AC-07.7–AC-07.9 event generation `[DECISION]` | GET notifications, PATCH mark-read; useNotifications, NotificationBell | T066–T071, T093 | T103, T108 |
| FR-08 Board Analytics | AC-08.1–AC-08.7 | GET `/api/boards/<id>/analytics`; Board Detail analytics panel | T072–T077, T094 | T104 |
| FR-09 My Tasks | AC-09.1–AC-09.5 | GET `/api/cards?assignee=me`; `/my-tasks` | T057–T060, T091 | T101 |
| FR-10 Card Search | AC-10.1–AC-10.4; endpoint path `[DECISION]` | GET `/api/boards/<id>/cards/search?q=<query>` `[DECISION]`; search UI on `/boards/[id]` | T061, T062 | T100, T108 |
| FR-11 Backend Health Check | AC-11.1–AC-11.2 | Application-level GET `/api/health`; not a ninth Blueprint | T013 | T114 |

### Non-Functional Requirements

NFR acceptance criteria remain as described in each source section of `requirements.md`; this matrix does not invent new numbered AC identifiers.

| Requirement | Source Acceptance Criteria Summary | Implementation Tasks | Test / Verification Tasks |
|---|---|---|---|
| NFR-01 Security | Password hashing, JWT expiry, protected routes, no credential disclosure | T006, T028–T038, T082, T083 | T097, T107, T109 |
| NFR-02 Backend Architecture | Exactly eight Blueprints; routes/service/schema separation | T008–T012 | T105 |
| NFR-03 API Response Format | Success `data`, error `error`, suitable HTTP status | T011, T012, all endpoint implementation tasks | T097–T105, T114 |
| NFR-04 Frontend Architecture | Six required pages, Server/Client Components, shared components, hooks, typed client | T078–T095 | T107–T110 |
| NFR-05 API Client and Authentication | Client `NEXT_PUBLIC_API_BASE_URL`; server `API_BASE_URL`; Bearer token from AuthContext; typed ApiError | T001, T032, T035, T082, T083 | T107, T109 |
| NFR-06 Drag and Drop | Native HTML5, optimistic update, rollback on API failure | T050–T056, T088 | T099, T100, T108 |
| NFR-07 Notifications | 30-second polling, unread count, cleanup | T066–T071, T093 | T103, T108 |
| NFR-08 Testing | pytest, required comment status coverage, deployed Playwright, no waitForTimeout, HTML report | T096–T110 | T105, T107–T110 |
| NFR-09 Deployment | Railway, Vercel, production migration, environment variables, no frontend secrets | T006, T007, T111–T117 | T114 |

### Frontend Page-to-Task Mapping

| Required Page / UI | Design Reference | Implementation Tasks | Test / Verification Tasks |
|---|---|---|---|
| `/register` | Design §8.3 | T034, T078–T082 | T097, T107, T108 |
| `/login` | Design §8.3 and §7.6 | T032–T036, T082, T083 | T097, T107, T109 |
| `/` Dashboard | Design §8.3 | T046, T078–T082, T085 | T108, T114 |
| `/boards/[id]` | Design §8.3 | T062, T084–T090, T085–T088, T094 | T098–T100, T102, T104, T108 |
| `/my-tasks` | Design §8.3 | T060, T091 | T101 |
| `/profile` | Design §8.3 | T039, T092 | T097 |
| Notification UI | Design §8.3 and §9 | T071, T093 | T103, T108 |

### Scope and Classification Rules

- Dua puluh enam pasangan method/path Flask pada `requirements.md` §7.1 adalah endpoint `[REQUIRED]`; konsistensi kontraknya diaudit pada T003.
- Endpoint Board Membership dan Card Assignment merupakan tambahan `[DECISION]`, bukan endpoint wajib brief.
- Path backend Card Search merupakan `[DECISION]`; kebutuhan pencarian dan debounce frontend tetap tercakup dalam FR-10.
- `PATCH /api/notifications/read-all` tetap `[DECISION]` opsional dan bukan endpoint wajib MVP.
- `POST /api/session`, `GET /api/session`, dan `POST /api/session/logout` adalah Next.js Route Handlers untuk cookie mirror SSR, bukan endpoint Flask tambahan.
- ActivityLog tetap opsional sesuai `design.md` §4.3 dan §10.5.
- Setiap task implementasi dan pengujian harus menjaga rujukan FR/AC dan klasifikasi pada matriks ini. Jangan menambahkan requirement atau acceptance criterion baru tanpa sumber.

# Phase 1 — Project Foundation

## 1.1 Repository and Environment

- [x] **T005 [P1] — Audit struktur repository.**
  - Pastikan folder `backend`, `frontend`, `specs`, `guidelines`, dan `screenshots` tersedia.
  - Periksa struktur direktori dan file yang sudah dibuat sebelum menambahkan file baru.
  - Hindari membuat file atau folder duplikat.

- [x] **T006 [P1] — Konfigurasi environment backend.**
  - Siapkan konfigurasi Flask menggunakan environment variables.
  - Siapkan `.env.example` untuk backend.
  - Pastikan secret dan kredensial database tidak ditulis langsung ke source code.
  - Pastikan `.env` masuk ke `.gitignore`.
  - Konfigurasikan CORS agar hanya mengizinkan origin frontend pada `FRONTEND_URL` serta header `Authorization` dan `Content-Type`; API Bearer tidak memerlukan credential cookies.
- [x] **T007 [P1] — Konfigurasi environment frontend.**
  - Siapkan konfigurasi environment Next.js.
  - Siapkan `.env.example` untuk frontend.
  - Terapkan keputusan autentikasi hasil T001.
  - Jangan mengekspos secret atau private backend configuration ke frontend bundle.

## 1.2 Backend Application Structure

- [x] **T008 [P1] — Implementasikan Flask application factory.**
  - Siapkan `create_app()`.
  - Siapkan konfigurasi development dan production.
  - Daftarkan extension dan Blueprint dari application factory.
  - Pastikan aplikasi dapat dijalankan secara lokal.

- [x] **T009 [P1] — Konfigurasi extension backend.**
  - Integrasikan Flask-SQLAlchemy.
  - Integrasikan Flask-Migrate.
  - Integrasikan Flask-JWT-Extended.
  - Integrasikan Marshmallow.
  - Integrasikan konfigurasi dotenv.

- [x] **T010 [P1] — Buat tepat delapan feature Blueprints.**
  - `auth`
  - `boards`
  - `columns`
  - `cards`
  - `comments`
  - `notifications`
  - `analytics`
  - `users`
  - Setiap Blueprint mempunyai `routes.py`, `service.py`, dan `schema.py`.

- [x] **T011 [P1] — Implementasikan format response API bersama.**
  - Success response menggunakan `{"data": ...}`.
  - Error response menggunakan `{"error": "..."}`.
  - Gunakan HTTP status code sesuai hasil operasi.
  - Hindari response yang membocorkan password, password hash, atau JWT kepada caller yang tidak berwenang.

- [x] **T012 [P1] — Implementasikan error handling terpusat.**
  - Tangani validation error.
  - Tangani resource not found.
  - Tangani unauthorized dan forbidden.
  - Tangani konflik data seperti email atau assignment duplikat.
  - Pastikan error response mengikuti envelope yang ditetapkan.

- [x] **T013 [P1] — Implementasikan endpoint health check.**
  - Buat `GET /api/health`.
  - Daftarkan pada application-level route.
  - Jangan membuat Blueprint kesembilan.
  - Pastikan response sukses menggunakan HTTP 200 dan format JSON yang ditetapkan.

# Phase 2 — Database and Models

## 2.1 SQLAlchemy Models

- [x] **T014 [P1] — Implementasikan model User.**
  - Field identitas, nama, email, dan password hash.
  - Email memiliki unique constraint.
  - Password disimpan sebagai hash.
  - Password dan password hash tidak pernah diserialisasi ke response.

- [x] **T015 [P1] — Implementasikan model Board.**
  - Field nama, deskripsi jika digunakan, creator, dan timestamp.
  - Relasi Board dengan User dan BoardMembership.
  - Terapkan aturan foreign key sesuai design.

- [x] **T016 [P1] — Implementasikan model BoardMembership.**
  - Hubungkan Board dengan User.
  - Simpan role `member` atau `administrator`.
  - Terapkan unique constraint pada kombinasi `board_id` dan `user_id`.

- [x] **T017 [P1] — Implementasikan model Column.**
  - Gunakan UUID sebagai primary key.
  - Hubungkan Column dengan Board.
  - Simpan nama dan Float `order`.
  - Implementasikan `is_done` sesuai keputusan analytics.

- [x] **T018 [P1] — Implementasikan model Card.**
  - Gunakan UUID sebagai primary key.
  - Hubungkan Card ke Column UUID.
  - Gunakan Float `order`.
  - Implementasikan `created_at`, `updated_at`, `deleted_at`, dan `completed_at`.
  - Pastikan tipe database mengikuti design.

- [x] **T019 [P1] — Implementasikan model CardAssignment.**
  - Hubungkan Card dan User.
  - Terapkan unique constraint `(card_id, user_id)`.
  - Pastikan hanya anggota board yang dapat ditugaskan.

- [x] **T020 [P1] — Implementasikan model Comment.**
  - Hubungkan Comment dengan Card dan User.
  - Simpan isi komentar dan timestamp.
  - Pertahankan informasi pemilik komentar untuk authorization owner-only.

- [x] **T021 [P1] — Implementasikan model Notification.**
  - Simpan recipient, actor, card context, event type, read status, dan timestamp.
  - Terapkan tipe event yang ditentukan design.
  - Pastikan penerima notifikasi dapat diidentifikasi secara konsisten.

- [x] **T022 [P1] — Implementasikan ActivityLog jika dibutuhkan oleh design.**
  - Simpan board, user, event type, dan timestamp apabila digunakan.
  - Jangan menjadikan ActivityLog sebagai syarat wajib untuk metrik jika design menetapkan query berdasarkan relasi data langsung.
  - Keputusan: tidak diimplementasikan untuk MVP karena design.md §4.3 dan §10.5 menetapkan ActivityLog opsional.

## 2.2 Constraints, Relationships, and Migrations

- [x] **T023 [P1] — Terapkan konsistensi UUID dan foreign key.**
  - `Column.id` menggunakan UUID.
  - `Card.id` menggunakan UUID.
  - `Card.column_id` menggunakan UUID foreign key.
  - Seluruh foreign key Card UUID mengikuti tipe native PostgreSQL UUID sesuai design.

- [x] **T024 [P1] — Terapkan database constraints.**
  - Unique email.
  - Unique BoardMembership.
  - Unique CardAssignment.
  - Required fields dan nullable fields mengikuti design.
  - Float order untuk Column dan Card.

- [x] **T025 [P1] — Implementasikan cascade dan soft delete.**
  - DELETE satu Card menggunakan `deleted_at`.
  - Query card aktif mengecualikan `deleted_at IS NOT NULL`.
  - DELETE Board dan Column mengikuti cascade yang ditentukan design.
  - Pertahankan aturan relasi Notification dan ActivityLog sesuai keputusan cascade.
  - Pastikan satu transaksi tidak meninggalkan data relasi yang inkonsisten.

- [x] **T026 [P1] — Implementasikan migration awal.**
  - Konfigurasi Flask-Migrate.
  - Buat migration untuk seluruh model.
  - Audit hasil migration.
  - Terapkan migration ke database development menggunakan `flask db upgrade`.

- [x] **T027 [P1] — Verifikasi skema database.**
  - Periksa tabel dan kolom melalui PostgreSQL.
  - Periksa primary key dan foreign key.
  - Periksa unique constraint.
  - Pastikan UUID dan Float order sesuai kontrak.
  - Uji pembuatan dan penghapusan relasi penting.

# Phase 3 — Authentication and User Profile

## 3.1 Backend Authentication

- [x] **T028 [P1] — Implementasikan registration schema.**
  - Validasi nama, email, dan password.
  - Tolak field wajib yang tidak tersedia.
  - Validasi format data.
  - Pastikan password tidak disimpan dalam bentuk plaintext.

- [x] **T029 [P1] — Implementasikan registration service dan route.**
  - Implementasikan `POST /api/auth/register`.
  - Hash password sebelum penyimpanan.
  - Tangani email duplikat.
  - Response sukses mengikuti envelope dan HTTP status yang disepakati.

- [x] **T030 [P1] — Implementasikan login schema dan service.**
  - Implementasikan `POST /api/auth/login`.
  - Verifikasi email dan password.
  - Buat JWT menggunakan Flask-JWT-Extended.
  - Terapkan expiry token.

- [x] **T031 [P1] — Implementasikan proteksi endpoint.**
  - Gunakan `@jwt_required()` pada endpoint yang memerlukan autentikasi.
  - Request tanpa token valid menghasilkan HTTP 401.
  - Ambil identitas pengguna dari token yang tervalidasi.

## 3.2 Frontend Session Architecture

- [x] **T032 [P0] — Implementasikan hybrid JWT AuthContext dan HttpOnly session cookie.**
  - Login memanggil Flask `POST /api/auth/login` melalui `apiClient.ts`.
  - Simpan access token dan profil pada AuthContext dalam memory state.
  - Sinkronkan salinan token ke cookie HttpOnly melalui `POST /api/session` setelah validasi server-side.
  - Pulihkan profil dan access token melalui `GET /api/session` setelah refresh.
  - Jangan gunakan localStorage atau sessionStorage.
  - Server Components membaca cookie; Client Components memakai token dari AuthContext.
- [x] **T033 [P1] — Implementasikan frontend login flow.**
  - Halaman `/login`.
  - Validasi form.
  - Tampilkan pesan kesalahan login.
  - Setelah login sukses, arahkan pengguna ke halaman yang sesuai.
  - Terapkan session flow sesuai keputusan T032.

- [x] **T034 [P1] — Implementasikan frontend registration flow.**
  - Halaman `/register`.
  - Validasi form.
  - Kirim data ke endpoint registrasi.
  - Tampilkan hasil berhasil atau gagal.
  - Tangani email yang sudah terdaftar.

- [x] **T035 [P1] — Implementasikan AuthContext dan session bootstrap.**
  - Pulihkan status autentikasi setelah page refresh.
  - Pisahkan state profil dan status loading.
  - Jangan menyimpan password.
  - Terapkan penyimpanan JWT sesuai hasil keputusan T032.

- [x] **T036 [P1] — Implementasikan logout.**
  - Bersihkan state autentikasi.
  - Hapus session sesuai pendekatan yang telah dipilih.
  - Pastikan pengguna tidak dapat mengakses kembali halaman terlindungi setelah logout.

## 3.3 User Profile

- [x] **T037 [P1] — Implementasikan profile schema dan service.**
  - Field yang dapat diperbarui hanya name dan email.
  - Password tidak dapat diperbarui melalui endpoint profile.
  - Response profile tidak memuat password atau password hash.

- [x] **T038 [P1] — Implementasikan profile endpoints.**
  - `GET /api/users/me`.
  - `PATCH /api/users/me`.
  - Batasi akses ke pengguna yang sedang terautentikasi.

- [x] **T039 [P1] — Implementasikan halaman `/profile`.**
  - Tampilkan profil pengguna.
  - Sediakan form perubahan nama dan email.
  - Tampilkan validation dan API errors.
  - Pastikan perubahan tersimpan setelah reload.

# Phase 4 — Boards and Membership

- [x] **T040 [P1] — Implementasikan Board schema.**
  - Validasi request create, update, dan response Board.
  - Serialisasi Board sesuai response nested design.
  - Sertakan Column dan active Card sesuai kontrak board detail.

- [x] **T041 [P1] — Implementasikan Board service.**
  - Membuat Board.
  - Mengambil daftar Board pengguna.
  - Mengambil detail Board.
  - Memperbarui Board.
  - Menghapus Board.

- [ ] **T042 [P1] — Implementasikan Board endpoints.**
  - `POST /api/boards`.
  - `GET /api/boards`.
  - `GET /api/boards/<id>`.
  - `PATCH /api/boards/<id>`.
  - `DELETE /api/boards/<id>`.

- [ ] **T043 [P1] — Implementasikan Board authorization.**
  - Periksa membership pada setiap akses board.
  - Bedakan Board Member dan Board Administrator.
  - Terapkan hak akses pada service layer.
  - Non-member tidak dapat mengakses data board.

- [x] **T044 [P1] — Implementasikan membership service.**
  - Tambah anggota board.
  - Ubah role anggota.
  - Hapus anggota board.
  - Cegah membership duplikat.
  - Validasi hak Board Administrator sesuai design.

- [x] **T045 [P1] — Implementasikan membership endpoints.**
  - `POST /api/boards/<id>/members`.
  - `PATCH /api/boards/<id>/members/<user_id>`.
  - `DELETE /api/boards/<id>/members/<user_id>`.
  - Pertahankan statusnya sebagai endpoint `[DECISION]`.

- [x] **T046 [P1] — Implementasikan dashboard Board.**
  - Halaman `/`.
  - Daftar hanya board yang dapat diakses pengguna.
  - Sediakan aksi membuat dan membuka board.
  - Gunakan Server Component untuk data fetching dashboard.

# Phase 5 — Columns

- [ ] **T047 [P1] — Implementasikan Column schema dan service.**
  - Validasi nama, board, dan Float order.
  - Validasi akses pengguna ke board.
  - Pastikan Column selalu terhubung dengan Board.

- [x] **T048 [P1] — Implementasikan Column endpoints.**
  - `POST /api/boards/<id>/columns`.
  - `PATCH /api/columns/<id>`.
  - `DELETE /api/columns/<id>`.

- [ ] **T049 [P1] — Implementasikan aturan penghapusan Column.**
  - Board Member hanya dapat menghapus Column yang tidak memiliki Card.
  - Pemeriksaan mencakup Card yang sudah soft-deleted.
  - Board Administrator dapat menghapus Column populated sesuai design.
  - Terapkan cascade secara transaksional.

- [ ] **T050 [P1] — Finalisasi kontrak reorder Column.**
  - Tetapkan request payload dan validasinya berdasarkan design.
  - Validasi seluruh Column termasuk kepemilikan board.
  - Terapkan Float order strategy.
  - Pastikan perubahan urutan tersimpan.

- [ ] **T051 [P1] — Implementasikan endpoint reorder Column.**
  - `PATCH /api/boards/<id>/columns/reorder`.
  - Terapkan kontrak payload hasil T050.
  - Tangani data tidak valid dan Column yang tidak termasuk board.
  - Uji hasil setelah reload.

# Phase 6 — Cards, Assignment, Search, and My Tasks

## 6.1 Card CRUD and Position

- [ ] **T052 [P1] — Implementasikan Card schema.**
  - Card ID menggunakan UUID.
  - Column ID menggunakan UUID.
  - `order` menggunakan Float.
  - Validasi title dan field lain sesuai design.
  - Terapkan CardPositionSchema dengan UUID `column_id` dan positive Float `order`.

- [ ] **T053 [P1] — Implementasikan Card creation dan update.**
  - `POST /api/columns/<id>/cards`.
  - `PATCH /api/cards/<id>`.
  - Periksa akses ke board asal.
  - Perbarui `updated_at` secara konsisten.

- [ ] **T054 [P1] — Implementasikan Card soft delete.**
  - `DELETE /api/cards/<id>`.
  - Set `deleted_at`.
  - Jangan menghapus row Card secara permanen.
  - Keluarkan Card terhapus dari query aktif.
  - Terapkan hak Board Member dan Administrator.

- [ ] **T055 [P1] — Implementasikan Card position service.**
  - `PATCH /api/cards/<id>/position`.
  - Validasi UUID `column_id`.
  - Validasi Float `order` positif.
  - Validasi Column tujuan dapat diakses dan berasal dari board yang sama.
  - Pastikan posisi baru tersimpan di database.

- [ ] **T056 [P1] — Implementasikan Card done/completion lifecycle.**
  - Implementasikan `Column.is_done`.
  - Implementasikan `Card.completed_at`.
  - Card yang dibuat langsung di done column mendapat completion timestamp.
  - Perpindahan non-done ke done mengisi timestamp.
  - Perpindahan keluar dari done mempertahankan timestamp historis.
  - Perpindahan kembali ke done memperbarui timestamp sesuai design.
  - Perubahan `Column.is_done` mengikuti aturan yang ditetapkan design.

## 6.2 Card Assignment

- [ ] **T057 [P1] — Implementasikan assignment schema dan service.**
  - Validasi Card dan User.
  - Pastikan User adalah anggota board.
  - Cegah assignment duplikat.
  - Terapkan unique constraint database.

- [ ] **T058 [P1] — Implementasikan assignment endpoints.**
  - `POST /api/cards/<id>/assignees`.
  - `DELETE /api/cards/<id>/assignees/<user_id>`.
  - Create assignment menghasilkan HTTP 201.
  - User non-member ditolak dengan HTTP 400 sesuai kontrak.
  - Assignment duplikat ditolak dengan HTTP 409.
  - Delete assignment menghasilkan HTTP 200.

## 6.3 My Tasks

- [ ] **T059 [P1] — Implementasikan endpoint My Tasks.**
  - `GET /api/cards?assignee=me`.
  - Hanya mengembalikan card milik pengguna yang terautentikasi.
  - Tidak menampilkan card yang telah dihapus.
  - Hasil kosong tetap menghasilkan HTTP 200 dan `{"data": []}`.

- [ ] **T060 [P1] — Implementasikan halaman `/my-tasks`.**
  - Tampilkan card yang ditugaskan kepada pengguna.
  - Kelompokkan card berdasarkan nama board.
  - Tampilkan informasi card yang relevan.
  - Pastikan data tidak mencakup assignment pengguna lain.

## 6.4 Card Search

- [ ] **T061 [P1] — Implementasikan Card search service dan endpoint.**
  - `GET /api/boards/<id>/cards/search?q=<query>`.
  - Cari berdasarkan judul card.
  - Terapkan pencarian case-insensitive sesuai keputusan design.
  - Batasi hasil pada board yang dapat diakses pengguna.
  - Jangan menampilkan card yang telah dihapus.

- [ ] **T062 [P1] — Implementasikan frontend Card search.**
  - Sediakan input pencarian di Board Detail.
  - Terapkan debounce 300 ms.
  - Jangan mengirim request sebelum interval debounce terpenuhi.
  - Tampilkan hasil dan empty state.

# Phase 7 — Comments and Notifications

## 7.1 Comments

- [ ] **T063 [P1] — Implementasikan Comment schema dan service.**
  - Validasi content tidak kosong.
  - Simpan pemilik komentar.
  - Periksa akses pengguna terhadap board dan card.
  - Terapkan aturan owner-only untuk edit dan delete.

- [ ] **T064 [P1] — Implementasikan Comment endpoints.**
  - `POST /api/cards/<id>/comments`.
  - `GET /api/cards/<id>/comments`.
  - `PATCH /api/comments/<id>`.
  - `DELETE /api/comments/<id>`.

- [ ] **T065 [P1] — Terapkan otorisasi Comment.**
  - Pengguna bukan pemilik komentar tidak dapat mengedit.
  - Pengguna bukan pemilik komentar tidak dapat menghapus.
  - Administrator tidak otomatis memiliki hak edit/delete komentar milik orang lain.
  - Pastikan hasil penolakan menggunakan HTTP 403.

## 7.2 Notifications

- [ ] **T066 [P1] — Implementasikan Notification query dan pagination.**
  - `GET /api/notifications`.
  - Mendukung query `page` dan `per_page`.
  - Hanya mengembalikan notifikasi pengguna yang login.
  - Terapkan default pagination yang dipilih design.

- [ ] **T067 [P1] — Implementasikan Notification read endpoint.**
  - `PATCH /api/notifications/<id>/read`.
  - Hanya penerima yang dapat mengubah status notifikasi.
  - Pengguna tidak dapat mengubah notifikasi milik orang lain.
  - `PATCH /api/notifications/read-all` berstatus `[DECISION]` opsional dan bukan endpoint wajib MVP; implementasikan hanya bila scope tambahan disetujui.

- [ ] **T068 [P1] — Implementasikan event `card_assigned`.**
  - Buat notifikasi kepada pengguna yang ditugaskan.
  - Jangan membuat notifikasi apabila aktor menugaskan dirinya sendiri.
  - Simpan actor dan card context sesuai design.

- [ ] **T069 [P1] — Implementasikan event `comment_added`.**
  - Buat notifikasi kepada seluruh assignee card.
  - Kecualikan pembuat komentar.
  - Jangan mengirim notifikasi untuk event lain yang tidak termasuk MVP.

- [ ] **T070 [P1] — Pastikan Notification generation bersifat transaksional.**
  - Perubahan assignment dan notifikasi harus konsisten.
  - Pembuatan komentar dan notifikasi harus konsisten.
  - Jika transaksi gagal, jangan meninggalkan notifikasi yang tidak memiliki event sumber.

- [ ] **T071 [P1] — Implementasikan frontend notification hook dan bell.**
  - `useNotifications.ts`.
  - Polling 30 detik selama pengguna terautentikasi.
  - Cleanup polling saat komponen dilepas atau pengguna logout.
  - `NotificationBell.tsx` menampilkan unread count.
  - Menandai notifikasi sebagai dibaca memperbarui tampilan.

# Phase 8 — Board Analytics

- [ ] **T072 [P1] — Implementasikan analytics authorization.**
  - `GET /api/boards/<id>/analytics`.
  - Hanya Board Administrator yang dapat mengakses.
  - Board Member yang tidak memiliki hak administrator menerima HTTP 403.

- [ ] **T073 [P1] — Implementasikan total Card per Column.**
  - Hitung Card aktif per Column.
  - Keluarkan Card dengan `deleted_at IS NOT NULL`.
  - Pastikan hasil hanya berasal dari board terkait.

- [ ] **T074 [P1] — Implementasikan `completed_this_week`.**
  - Gunakan `Column.is_done` dan `Card.completed_at`.
  - Gunakan batas minggu ISO UTC.
  - Gunakan awal Senin 00:00 UTC inklusif sampai Senin berikutnya eksklusif.
  - Hitung Card aktif saja.
  - Jangan menggunakan `updated_at` sebagai penanda completion.

- [ ] **T075 [P1] — Implementasikan `member_activity`.**
  - Sertakan seluruh Board Member.
  - Sertakan anggota dengan nilai aktivitas nol.
  - Hitung `active_assigned_cards`.
  - Hitung `cards_created`.
  - Hitung `comments_created` sesuai definisi design.
  - Pastikan penghitungan terpisah tidak menggandakan jumlah akibat join antar-relasi.

- [ ] **T076 [P1] — Implementasikan analytics query pada service layer.**
  - Gunakan SQLAlchemy joins/subqueries sesuai kontrak requirement dan design.
  - Hindari N+1 query yang tidak perlu.
  - Jangan meletakkan query analytics dalam route handler.
  - Pastikan response menggunakan `{"data": {...}}`.

- [ ] **T077 [P1] — Implementasikan analytics panel pada Board Detail.**
  - Tampilkan total Card setiap Column.
  - Tampilkan `completed_this_week`.
  - Tampilkan aktivitas anggota.
  - Batasi panel kepada Board Administrator.

# Phase 9 — Frontend Foundation and Shared Components

- [ ] **T078 [P1] — Siapkan struktur Next.js frontend.**
  - Gunakan React dan TypeScript.
  - Siapkan Tailwind CSS.
  - Siapkan struktur App Router.
  - Siapkan konfigurasi lint dan build.

- [ ] **T079 [P1] — Implementasikan shared components.**
  - `BaseButton.tsx`.
  - `BaseBadge.tsx`.
  - `BaseModal.tsx`.
  - Pastikan komponen dapat digunakan ulang dan mendukung variasi yang dibutuhkan UI.

- [ ] **T080 [P1] — Implementasikan `useErrorHandler.ts`.**
  - Integrasikan typed API error.
  - Tampilkan error melalui react-hot-toast.
  - Hindari menampilkan error teknis internal kepada pengguna.

- [ ] **T081 [P1] — Implementasikan typed `ApiError`.**
  - Simpan HTTP status dan pesan error.
  - Tangani response non-2xx secara konsisten.
  - Pertahankan format error envelope backend.

- [ ] **T082 [P0] — Implementasikan typed API client sesuai assignment brief.**
  - Client Components menggunakan `NEXT_PUBLIC_API_BASE_URL`.
  - Server Components menggunakan `API_BASE_URL` privat melalui `serverApiClient.ts`.
  - Client API request melampirkan Authorization Bearer dari AuthContext ketika token tersedia.
  - Error non-2xx diproses melalui typed `ApiError`.
  - Jangan menyebarkan raw fetch calls dengan inline types ke komponen.
- [ ] **T083 [P1] — Implementasikan Next.js session cookie Route Handlers.**
  - `POST /api/session` memvalidasi JWT ke Flask dan menetapkan cookie HttpOnly `rt_session`.
  - `GET /api/session` memvalidasi cookie dan mengembalikan profil serta access token untuk AuthContext bootstrap.
  - `POST /api/session/logout` memeriksa Origin dan menghapus cookie.
  - Terapkan HttpOnly, Secure pada production, SameSite=Lax, Path=/, host-only, dan Max-Age sesuai expiry JWT.
  - Route Handlers hanya mengelola cookie session; jangan membuat catch-all API proxy.
  - Pastikan route session tidak mengembalikan password atau password hash.
# Phase 10 — Board User Interface

- [ ] **T084 [P1] — Implementasikan Board Detail Server Component.**
  - Halaman `/boards/[id]`.
  - Ambil nested Board, Column, dan active Card.
  - Gunakan server-side data fetching sesuai design.
  - Tampilkan loading, error, dan not-found state yang sesuai.

- [ ] **T085 [P1] — Implementasikan Board management UI.**
  - Membuat Board.
  - Mengedit Board.
  - Menghapus Board.
  - Membuka Board Detail.
  - Menampilkan aksi berdasarkan role pengguna.
  - Sediakan UI untuk mengundang pengguna terdaftar, mengubah role anggota, dan menghapus anggota Board sesuai hak Administrator.
  - Fitur membership merupakan endpoint tambahan `[DECISION]`, bukan bagian dari 26 endpoint Flask `[REQUIRED]`.

- [ ] **T086 [P1] — Implementasikan Column management UI.**
  - Tambah Column.
  - Edit nama Column.
  - Hapus Column.
  - Reorder Column.
  - Terapkan pembatasan penghapusan sesuai role dan isi Column.

- [ ] **T087 [P1] — Implementasikan Card management UI.**
  - Membuat Card.
  - Mengedit Card.
  - Menghapus Card.
  - Menampilkan Card berdasarkan Float order.
  - Menyediakan kontrol assignment sesuai hak akses.

- [ ] **T088 [P1] — Implementasikan native HTML5 drag-and-drop.**
  - Buat hook `useDragAndDrop.ts`.
  - Mendukung pemindahan Card antar-Column.
  - Mendukung reorder sesuai kebutuhan design.
  - Lakukan optimistic update setelah drop.
  - Kirim perubahan posisi ke backend.
  - Rollback UI jika API gagal.
  - Pastikan perubahan tersimpan setelah reload.

- [ ] **T089 [P1] — Implementasikan CardDetailModal.**
  - `CardDetailModal.tsx` merupakan Client Component.
  - Gunakan data Card dari nested Board response.
  - Render `CommentList.tsx` melalui `BaseModal.tsx`.
  - Sediakan interaksi Card Detail sesuai design.

- [ ] **T090 [P1] — Implementasikan CommentList UI.**
  - Ambil komentar dari `GET /api/cards/<id>/comments`.
  - Tambah komentar.
  - Edit komentar milik sendiri.
  - Hapus komentar milik sendiri.
  - Tampilkan status loading, empty, dan error.
  - Jangan menampilkan aksi edit/delete kepada pengguna yang bukan pemilik komentar.

# Phase 11 — Frontend Supporting Features

- [ ] **T091 [P1] — Implementasikan My Tasks UI.**
  - Gunakan endpoint `GET /api/cards?assignee=me`.
  - Kelompokkan berdasarkan board name.
  - Sediakan navigasi menuju Board Detail.
  - Tampilkan empty state jika tidak ada assignment.

- [ ] **T092 [P1] — Implementasikan profile management UI.**
  - Ambil profil pengguna.
  - Update nama dan email.
  - Tampilkan validasi dan error.
  - Jangan menyediakan password change pada endpoint profile.

- [ ] **T093 [P1] — Implementasikan NotificationBell dan notification list.**
  - Tampilkan unread count.
  - Refresh data dengan polling 30 detik.
  - Tandai notifikasi sebagai dibaca.
  - Tampilkan informasi Card yang relevan.

- [ ] **T094 [P1] — Implementasikan Board analytics panel.**
  - Tampilkan metrik analytics.
  - Tampilkan member activity.
  - Batasi akses panel berdasarkan role administrator.

- [ ] **T095 [P1] — Implementasikan responsive layout.**
  - Periksa dashboard.
  - Periksa Board Detail.
  - Periksa modal Card dan Comment.
  - Periksa navigation, notification bell, profile, dan My Tasks.
  - Pastikan interaksi inti tetap dapat digunakan pada desktop dan mobile.

# Phase 12 — Backend Testing

- [ ] **T096 [P1] — Siapkan pytest test environment.**
  - Siapkan konfigurasi test.
  - Gunakan database test yang terpisah.
  - Siapkan fixtures untuk user, board, membership, column, card, dan assignment.
  - Pastikan test dapat dijalankan berulang secara konsisten.

- [ ] **T097 [P1] — Uji authentication dan user-profile endpoints.**
  - Register berhasil.
  - Register dengan email duplikat.
  - Login berhasil.
  - Login gagal.
  - Token tidak valid.
  - Token kedaluwarsa.
  - GET `/api/users/me` mengembalikan profil pengguna terautentikasi dengan HTTP 200 dan envelope `data` (AC-02.1).
  - Response profile tidak memuat password atau password hash (AC-02.2).
  - PATCH `/api/users/me` memperbarui name; GET berikutnya memperlihatkan perubahan (AC-02.3).
  - PATCH `/api/users/me` memperbarui email setelah validasi; GET berikutnya memperlihatkan perubahan (AC-02.4).
  - Pengguna tidak dapat membaca atau mengubah profil pengguna lain; identitas berasal dari JWT terverifikasi (AC-02.5).

- [ ] **T098 [P1] — Uji Board dan Membership endpoints.**
  - CRUD Board.
  - Akses non-member.
  - Hak Member dan Administrator.
  - Tambah, ubah role, dan hapus membership.
  - Unique membership constraint.

- [ ] **T099 [P1] — Uji Column endpoints.**
  - Create, update, delete.
  - Reorder.
  - Validasi akses board.
  - Aturan delete Column kosong dan populated.
  - Cascade dan transaksi.

- [ ] **T100 [P1] — Uji Card endpoints.**
  - Create, update, soft delete.
  - UUID primary key.
  - UUID `column_id`.
  - Positive Float `order`.
  - Pemindahan antar-Column dalam board yang sama.
  - Penolakan destination yang tidak dapat diakses.
  - Persistensi posisi setelah reload/query ulang.
  - Uji pencarian Card per-Board `[DECISION]`: hasil sesuai kata kunci dan hanya berasal dari Board yang dapat diakses pengguna (AC-10.1, AC-10.3).
  - Pastikan Card yang telah dihapus tidak muncul dalam hasil pencarian (AC-10.4).
  - Pengujian debounce 300 ms dilakukan melalui frontend dan E2E (T062 dan T108; AC-10.2).

- [ ] **T101 [P1] — Uji Card Assignment dan My Tasks.**
  - Assignment berhasil.
  - Assignment kepada non-member ditolak HTTP 400.
  - Assignment duplikat ditolak HTTP 409.
  - Delete assignment berhasil.
  - My Tasks hanya menampilkan assignment pengguna yang login.
  - Card terhapus tidak muncul di My Tasks.

- [ ] **T102 [P1] — Uji Comment endpoints.**
  - Comment berhasil dibuat HTTP 201.
  - Comment tanpa content ditolak HTTP 400.
  - Request tanpa autentikasi ditolak HTTP 401.
  - Edit/delete oleh non-owner ditolak HTTP 403.
  - Owner dapat mengedit dan menghapus komentarnya sendiri.
  - Admin tidak dapat melewati aturan owner-only.

- [ ] **T103 [P1] — Uji Notification endpoints dan event generation.**
  - Pagination `page` dan `per_page`.
  - Isolasi notifikasi berdasarkan recipient.
  - Mark as read.
  - Event `card_assigned`.
  - Event `comment_added`.
  - Pengecualian self-assignment dan comment author.
  - Tidak ada notifikasi untuk event yang dikecualikan.
  - Atomicity pembuatan notifikasi.

- [ ] **T104 [P1] — Uji Analytics.**
  - Total Card per Column.
  - `completed_this_week` pada batas minggu ISO UTC.
  - Card soft-deleted tidak dihitung.
  - `member_activity` mencakup anggota dengan nilai nol.
  - Board Member menerima HTTP 403.
  - Query tidak menggandakan jumlah akibat relasi join.

- [ ] **T105 [P1] — Jalankan seluruh backend tests.**
  - Jalankan `pytest -v`.
  - Perbaiki seluruh test failure.
  - Periksa regression pada test yang sebelumnya sudah lulus.
  - Simpan hasil testing sebagai evidence.

# Phase 13 — Frontend E2E Testing

- [ ] **T106 [P1] — Siapkan Playwright.**
  - Konfigurasikan Playwright.
  - Siapkan base URL untuk deployed frontend.
  - Siapkan test data dan akun pengujian.
  - Aktifkan HTML reporter.

- [ ] **T107 [P1] — Implementasikan empat authentication scenarios.**
  - Login berhasil mengarahkan pengguna ke halaman yang benar.
  - Kredensial salah menampilkan error.
  - Pengguna belum login diarahkan dari halaman terlindungi.
  - Setelah logout pengguna tidak dapat mengakses kembali halaman terlindungi.

- [ ] **T108 [P1] — Implementasikan Kanban journey delapan langkah.**
  - Login dengan akun valid.
  - Membuat Board.
  - Menambahkan Column pertama.
  - Menambahkan Column kedua.
  - Membuat Card pada Column pertama.
  - Memindahkan Card ke Column kedua dengan drag-and-drop.
  - Reload Board, memverifikasi posisi tersimpan, lalu menambahkan dan mengedit komentar.
  - Mencari Card dan memverifikasi notification bell menunjukkan unread status sesuai data.

- [ ] **T109 [P1] — Uji hybrid authentication dan Server Component session.**
  - Login Flask mengembalikan JWT dan token masuk ke AuthContext.
  - Client API menggunakan NEXT_PUBLIC_API_BASE_URL dan Authorization Bearer.
  - POST /api/session menetapkan cookie HttpOnly setelah token tervalidasi.
  - GET /api/session memulihkan token dan profil setelah refresh.
  - Server Components memakai API_BASE_URL dan token dari cookie.
  - Logout membersihkan AuthContext dan menghapus cookie.
  - CORS hanya mengizinkan origin frontend yang ditetapkan dan header Authorization yang diperlukan.
  - Tidak ada token dalam localStorage atau sessionStorage.
- [ ] **T110 [P1] — Bersihkan seluruh E2E tests.**
  - Tidak menggunakan `waitForTimeout`.
  - Gunakan locator dan assertion yang stabil.
  - Periksa flakiness.
  - Jalankan Playwright pada target deployed frontend.
  - Pastikan HTML report dihasilkan.

# Phase 14 — Deployment

## 14.1 Backend Deployment

- [ ] **T111 [P1] — Siapkan backend production configuration.**
  - Gunakan Gunicorn.
  - Siapkan environment variables production.
  - Pastikan secret hanya berada di environment backend.
  - Siapkan koneksi PostgreSQL production.

- [ ] **T112 [P1] — Deploy backend ke Railway.**
  - Konfigurasikan service.
  - Konfigurasikan environment variables.
  - Deploy aplikasi.
  - Catat public backend URL.
  - Periksa startup log.

- [ ] **T113 [P1] — Terapkan database migration production.**
  - Jalankan `flask db upgrade`.
  - Verifikasi migration berhasil.
  - Verifikasi tabel dan constraints.
  - Jangan menjalankan migration tanpa memeriksa status database.

- [ ] **T114 [P1] — Verifikasi backend production.**
  - `GET /api/health`.
  - `POST /api/auth/register`.
  - `POST /api/auth/login`.
  - Verifikasi delapan Blueprint.
  - Periksa response JSON envelope.
  - Gunakan Postman untuk pengujian API yang diwajibkan.

## 14.2 Frontend Deployment

- [ ] **T115 [P1] — Siapkan frontend production configuration.**
  - Konfigurasikan private environment variables sesuai keputusan autentikasi.
  - Pastikan tidak ada secret di frontend bundle.
  - Pastikan frontend menggunakan backend URL yang benar melalui arsitektur yang dipilih.

- [ ] **T116 [P1] — Deploy frontend ke Vercel.**
  - Konfigurasikan project.
  - Konfigurasikan environment variables.
  - Deploy aplikasi.
  - Catat public Vercel URL.
  - Periksa build log dan runtime log.

- [ ] **T117 [P1] — Verifikasi aplikasi live.**
  - Buka seluruh halaman wajib.
  - Uji register dan login.
  - Uji Board, Column, dan Card.
  - Uji drag-and-drop dan persistensi posisi.
  - Uji Comment.
  - Uji Search.
  - Uji NotificationBell.
  - Uji Profile dan My Tasks.
  - Periksa desktop dan mobile.

# Phase 15 — Documentation and Evidence

- [ ] **T118 [P1] — Lengkapi README.md.**
  - Project overview.
  - AI workflow summary.
  - Implemented features.
  - Technology stack.
  - Local backend setup.
  - Local frontend setup.
  - Migration commands.
  - Backend testing commands.
  - Frontend testing commands.
  - Playwright dan HTML report instructions.
  - Screenshots dan deployment evidence.

- [ ] **T119 [P1] — Lengkapi backend guideline.**
  - Rule.
  - Rationale.
  - Concrete RevoTask Example.

- [ ] **T120 [P1] — Lengkapi frontend guideline.**
  - Rule.
  - Rationale.
  - Concrete RevoTask Example.

- [ ] **T121 [P1] — Lengkapi database guideline.**
  - Rule.
  - Rationale.
  - Concrete RevoTask Example.

- [ ] **T122 [P1] — Buat guideline comparison report.**
  - Catat kondisi sebelum guideline diterapkan.
  - Catat kondisi setelah guideline diterapkan.
  - Gunakan perbandingan yang terukur.
  - Simpan evidence yang mendukung hasil perbandingan.

- [ ] **T123 [P1] — Buat guideline violation report.**
  - Sertakan minimal tiga contoh pelanggaran pada kode hasil AI.
  - Sebutkan guideline yang dilanggar.
  - Tunjukkan perbaikan yang dilakukan.
  - Simpan contoh before dan after.

- [ ] **T124 [P1] — Lengkapi CHANGELOG.md.**
  - Sertakan minimal lima refinement entries.
  - Setiap entry menjelaskan kondisi before.
  - Setiap entry menjelaskan kondisi after.
  - Hubungkan refinement dengan perubahan spesifikasi atau implementasi yang relevan.

- [ ] **T125 [P1] — Lengkapi repository hygiene.**
  - Pastikan `.gitignore` mengecualikan `.env*`, `__pycache__`, `.next/`, dan `node_modules/`.
  - Pastikan `.env.example` tersedia untuk backend dan frontend.
  - Pastikan tidak ada secret yang ikut ter-commit.
  - Pastikan struktur `/specs` dan `/guidelines` masuk repository.

- [ ] **T126 [P1] — Simpan screenshot dan deployment evidence.**
  - Screenshot halaman aplikasi.
  - Screenshot fitur inti.
  - Screenshot hasil Playwright HTML report.
  - Screenshot verifikasi API.
  - Bukti backend dan frontend deployment.

- [ ] **T127 [P1] — Rapikan riwayat Git.**
  - Buat commit bermakna berdasarkan tahapan pekerjaan.
  - Pastikan perubahan spesifikasi dan implementasi dapat ditelusuri.
  - Pastikan file backup sementara tidak ikut ter-commit kecuali memang dibutuhkan sebagai evidence.

# Phase 16 — Final Acceptance Audit

- [ ] **T128 [P0] — Audit seluruh required backend endpoints.**
  - Cocokkan implementasi dengan API reference.
  - Pastikan seluruh method dan path wajib tersedia.
  - Pastikan endpoint tambahan tetap terklasifikasi `[DECISION]`.

- [ ] **T129 [P0] — Audit tepat delapan Blueprint.**
  - Periksa nama delapan Blueprint.
  - Periksa setiap Blueprint memiliki `routes.py`, `service.py`, dan `schema.py`.
  - Pastikan tidak ada Blueprint kesembilan.

- [ ] **T130 [P0] — Audit database dan authorization.**
  - UUID Card dan Column.
  - Float order.
  - Soft delete.
  - Cascade.
  - Hak Board Member dan Administrator.
  - Owner-only comments.
  - Membership dan assignment constraints.

- [ ] **T131 [P0] — Audit frontend requirements.**
  - Semua halaman wajib tersedia.
  - Server Components digunakan sesuai requirement.
  - CardDetailModal adalah Client Component.
  - CommentList dikomposisikan melalui BaseModal.
  - Shared components dan custom hooks tersedia.

- [ ] **T132 [P0] — Audit security dan environment.**
  - Password tersimpan sebagai hash.
  - JWT memiliki expiry.
  - Tidak ada secret dalam frontend bundle.
  - Autentikasi browser mengikuti keputusan spesifikasi final.
  - Protected endpoints menolak request tanpa autentikasi valid.

- [ ] **T133 [P0] — Audit testing dan deployment.**
  - `pytest -v` berhasil.
  - Comment tests memenuhi HTTP 201, 400, 401, dan 403.
  - Empat authentication scenarios terpenuhi.
  - Kanban journey delapan langkah terpenuhi.
  - Playwright tidak menggunakan `waitForTimeout`.
  - HTML report tersedia.
  - Backend Railway dan frontend Vercel dapat diakses.

- [ ] **T134 [P0] — Final traceability review.**
  - Setiap acceptance criterion memiliki implementasi.
  - Setiap endpoint memiliki pengujian.
  - Setiap halaman memiliki pengujian yang relevan.
  - Seluruh deliverable dokumentasi tersedia.
  - Tidak ada keputusan desain yang bertentangan dengan implementasi.

---

## Definition of Done

Sebuah task hanya dapat ditandai selesai apabila:

1. Implementasi sesuai requirements dan design yang telah disahkan.
2. Validasi input dan authorization diterapkan pada layer yang tepat.
3. Success dan error response mengikuti JSON envelope.
4. Unit/integration test yang relevan berhasil.
5. Tidak menimbulkan regression pada fitur lain.
6. Dokumentasi diperbarui bila ada perubahan kontrak atau keputusan.
7. Evidence tersedia jika task berkaitan dengan testing atau deployment.

**Catatan:** Task list ini merupakan rencana implementasi. Status seluruh task dimulai dari belum dikerjakan. Jangan menandai task selesai sebelum ada bukti implementasi dan pengujian.

